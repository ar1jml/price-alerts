import logging
import os

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.models.push_subscription import PushSubscription
from app.schemas.auth import (
    LoginRequest,
    NotificationPreferencesResponse,
    NotificationPreferencesUpdate,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetResponse,
    PushSubscriptionRequest,
    TokenResponse,
    UserCreate,
    UserProfileUpdate,
    UserResponse,
)
from app.services.avatar_storage import (
    MAX_AVATAR_BYTES,
    AvatarTooLargeError,
    AvatarValidationError,
    delete_avatar,
    save_avatar,
)
from app.services.auth_service import (
    authenticate_user,
    confirm_password_reset,
    register_user,
    request_password_reset,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)
logger = logging.getLogger(__name__)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    subject = decode_access_token(credentials.credentials)
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = int(subject)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    try:
        user = register_user(db, user_data)
        return user
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, credentials)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(access_token=create_access_token(str(user.id)))


@router.post(
    "/password-reset/request",
    response_model=PasswordResetResponse,
)
def password_reset_request(
    reset_request: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> PasswordResetResponse:
    request_password_reset(db, reset_request)
    return PasswordResetResponse(
        message="If an account exists for that email, a password reset link has been sent."
    )


@router.post(
    "/password-reset/confirm",
    response_model=PasswordResetResponse,
)
def password_reset_confirm(
    reset_confirm: PasswordResetConfirm,
    db: Session = Depends(get_db),
) -> PasswordResetResponse:
    if not confirm_password_reset(db, reset_confirm):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid or has expired.",
        )
    return PasswordResetResponse(message="Password reset successfully.")


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_current_user(
    profile_data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    current_user.first_name = profile_data.first_name
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me/notification-preferences", response_model=NotificationPreferencesResponse)
def get_notification_preferences(
    current_user: User = Depends(get_current_user),
) -> NotificationPreferencesResponse:
    vapid_public_key = os.getenv("VAPID_PUBLIC_KEY")
    return NotificationPreferencesResponse(
        email_notifications_enabled=current_user.email_notifications_enabled,
        browser_notifications_enabled=current_user.browser_notifications_enabled,
        browser_push_supported=bool(vapid_public_key),
        vapid_public_key=vapid_public_key,
    )


@router.patch("/me/notification-preferences", response_model=NotificationPreferencesResponse)
def update_notification_preferences(
    preferences: NotificationPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationPreferencesResponse:
    current_user.email_notifications_enabled = preferences.email_notifications_enabled
    current_user.browser_notifications_enabled = preferences.browser_notifications_enabled
    db.commit()
    db.refresh(current_user)
    vapid_public_key = os.getenv("VAPID_PUBLIC_KEY")
    return NotificationPreferencesResponse(
        email_notifications_enabled=current_user.email_notifications_enabled,
        browser_notifications_enabled=current_user.browser_notifications_enabled,
        browser_push_supported=bool(vapid_public_key),
        vapid_public_key=vapid_public_key,
    )


@router.put("/me/push-subscription", status_code=status.HTTP_204_NO_CONTENT)
def save_push_subscription(
    subscription: PushSubscriptionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    p256dh = subscription.keys.get("p256dh")
    auth_key = subscription.keys.get("auth")
    if not p256dh or not auth_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid push subscription")

    existing = db.query(PushSubscription).filter_by(
        user_id=current_user.id,
        endpoint=subscription.endpoint,
    ).first()
    if existing is None:
        db.add(PushSubscription(
            user_id=current_user.id,
            endpoint=subscription.endpoint,
            p256dh=p256dh,
            auth=auth_key,
        ))
    else:
        existing.p256dh = p256dh
        existing.auth = auth_key
    db.commit()


@router.delete("/me/push-subscription", status_code=status.HTTP_204_NO_CONTENT)
def delete_push_subscription(
    endpoint: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    db.query(PushSubscription).filter_by(
        user_id=current_user.id,
        endpoint=endpoint,
    ).delete(synchronize_session=False)
    db.commit()


@router.put("/me/avatar", response_model=UserResponse)
def upload_current_user_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    content = file.file.read(MAX_AVATAR_BYTES + 1)
    if len(content) > MAX_AVATAR_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Avatar image must be 5 MB or smaller",
        )

    try:
        avatar_url, saved_path = save_avatar(content)
    except AvatarTooLargeError as error:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(error),
        ) from error
    except AvatarValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    old_avatar_url = current_user.avatar_url
    current_user.avatar_url = avatar_url
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        try:
            saved_path.unlink(missing_ok=True)
        except OSError:
            logger.exception("Could not remove unreferenced avatar file")
        raise
    db.refresh(current_user)

    if old_avatar_url and old_avatar_url != avatar_url:
        try:
            delete_avatar(old_avatar_url)
        except OSError:
            logger.exception("Could not remove replaced avatar for user %s", current_user.id)

    return current_user