import hashlib
import os
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.schemas.auth import LoginRequest, PasswordResetConfirm, PasswordResetRequest, UserCreate


PASSWORD_RESET_TTL_MINUTES = 30


def _hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _send_password_reset_email(user: User, token: str) -> None:
    smtp_host = os.getenv("SMTP_HOST")
    if not smtp_host:
        return

    frontend_url = os.getenv(
        "FRONTEND_URL",
        "http://127.0.0.1:5173",
    ).rstrip("/")
    reset_url = f"{frontend_url}/reset-password?token={token}"
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    smtp_from = os.getenv("SMTP_FROM", smtp_username or "price-alerts@localhost")

    message = EmailMessage()
    message["Subject"] = "Reset your PriceTrack password"
    message["From"] = smtp_from
    message["To"] = user.email
    message.set_content(
        "We received a request to reset your PriceTrack password.\n\n"
        f"Reset it using this link: {reset_url}\n\n"
        f"This link expires in {PASSWORD_RESET_TTL_MINUTES} minutes. "
        "If you did not request it, ignore this email.\n"
    )

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as smtp:
            smtp.ehlo()
            if os.getenv("SMTP_USE_TLS", "true").lower() == "true":
                smtp.starttls(context=context)
            if smtp_username:
                smtp.login(smtp_username, smtp_password or "")
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError):
        # Do not reveal whether a reset email exists or was delivered.
        return


def register_user(db: Session, user_data: UserCreate) -> User:
    existing_user = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if existing_user:
        raise ValueError("Email is already registered")

    user = User(
        first_name=user_data.first_name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def authenticate_user(db: Session, credentials: LoginRequest) -> User | None:
    user = db.scalar(
        select(User).where(User.email == credentials.email)
    )
    if user is None or not verify_password(
        credentials.password,
        user.hashed_password,
    ):
        return None

    return user


def request_password_reset(db: Session, reset_request: PasswordResetRequest) -> None:
    user = db.scalar(select(User).where(User.email == reset_request.email))
    if user is None:
        return

    token = secrets.token_urlsafe(48)
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({PasswordResetToken.used_at: datetime.now(timezone.utc)})

    db.add(PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_reset_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(
            minutes=PASSWORD_RESET_TTL_MINUTES
        ),
    ))
    db.commit()
    _send_password_reset_email(user, token)


def confirm_password_reset(db: Session, reset_confirm: PasswordResetConfirm) -> bool:
    token_hash = _hash_reset_token(reset_confirm.token)
    reset_token = db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
        )
    )
    if (
        reset_token is None
        or reset_token.used_at is not None
        or reset_token.expires_at <= datetime.now(timezone.utc)
    ):
        return False

    user = db.get(User, reset_token.user_id)
    if user is None:
        return False

    user.hashed_password = hash_password(reset_confirm.new_password)
    reset_token.used_at = datetime.now(timezone.utc)
    db.commit()
    return True