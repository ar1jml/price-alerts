import os

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User
from app.schemas.admin_user import AdminUserCreate, AdminUserUpdate


class AdminUserNotFoundError(Exception):
    pass


class AdminUserConflictError(Exception):
    pass


def list_users(db: Session) -> list[User]:
    return list(
        db.scalars(
            select(User).order_by(User.created_at.desc(), User.id.desc())
        )
    )


def create_user(db: Session, user_data: AdminUserCreate) -> User:
    email = str(user_data.email)
    if _email_exists(db, email):
        raise AdminUserConflictError("Email is already registered.")

    user = User(
        first_name=user_data.first_name,
        email=email,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
        is_active=user_data.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(
    db: Session,
    user_id: int,
    user_data: AdminUserUpdate,
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise AdminUserNotFoundError

    changes = user_data.changes()
    email = changes.get("email")
    if email is not None:
        normalized_email = str(email)
        if normalized_email.lower() != user.email.lower() and _email_exists(
            db,
            normalized_email,
        ):
            raise AdminUserConflictError("Email is already registered.")
        changes["email"] = normalized_email

    next_role = changes.get("role", user.role)
    next_active = changes.get("is_active", user.is_active)
    removing_admin = user.role == "admin" and (
        next_role != "admin" or not next_active
    )
    if removing_admin:
        if _is_configured_admin(user):
            raise AdminUserConflictError(
                "The configured administrator cannot be demoted or deactivated."
            )
        if user.is_active and _count_active_admins(db) <= 1:
            raise AdminUserConflictError(
                "At least one active administrator must remain."
            )
    if _is_configured_admin(user) and "email" in changes:
        raise AdminUserConflictError(
            "The configured administrator email cannot be changed here."
        )

    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int, acting_user_id: int) -> None:
    user = db.get(User, user_id)
    if user is None:
        raise AdminUserNotFoundError
    if user.id == acting_user_id:
        raise AdminUserConflictError("You cannot delete your own account here.")
    if _is_configured_admin(user):
        raise AdminUserConflictError(
            "The configured administrator cannot be deleted."
        )
    if user.role == "admin" and user.is_active:
        if _count_active_admins(db) <= 1:
            raise AdminUserConflictError(
                "At least one active administrator must remain."
            )

    db.delete(user)
    db.commit()


def bootstrap_admin(db: Session, email: str | None = None) -> User:
    configured_email = email or os.getenv("ADMIN_EMAIL")
    if not configured_email:
        raise AdminUserConflictError(
            "Set ADMIN_EMAIL in backend/.env before bootstrapping an administrator."
        )

    user = db.scalar(
        select(User).where(func.lower(User.email) == configured_email.lower())
    )
    if user is None:
        raise AdminUserNotFoundError(
            "Register the configured ADMIN_EMAIL account before bootstrapping it."
        )

    user.role = "admin"
    user.is_active = True
    db.commit()
    db.refresh(user)
    return user


def _email_exists(db: Session, email: str) -> bool:
    return db.scalar(
        select(User.id).where(func.lower(User.email) == email.lower())
    ) is not None


def _count_active_admins(db: Session) -> int:
    return db.scalar(
        select(func.count(User.id)).where(
            User.role == "admin",
            User.is_active.is_(True),
        )
    ) or 0


def _is_configured_admin(user: User) -> bool:
    configured_email = os.getenv("ADMIN_EMAIL")
    return bool(configured_email) and user.email.lower() == configured_email.lower()
