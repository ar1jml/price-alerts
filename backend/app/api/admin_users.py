from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.admin_user import AdminUserCreate, AdminUserUpdate
from app.schemas.auth import UserResponse
from app.services.admin_user_service import (
    AdminUserConflictError,
    AdminUserNotFoundError,
    create_user,
    delete_user,
    list_users,
    update_user,
)

router = APIRouter(prefix="/admin/users", tags=["Administrator User Management"])


def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )
    return current_user


def raise_not_found() -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="User not found.",
    )


def raise_conflict(error: AdminUserConflictError) -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(error),
    ) from error


@router.get("", response_model=list[UserResponse])
def read_users(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> list[User]:
    return list_users(db)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_user(
    user_data: AdminUserCreate,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> User:
    try:
        return create_user(db, user_data)
    except AdminUserConflictError as error:
        raise_conflict(error)


@router.patch("/{user_id}", response_model=UserResponse)
def edit_user(
    user_id: int,
    user_data: AdminUserUpdate,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> User:
    try:
        return update_user(db, user_id, user_data)
    except AdminUserNotFoundError:
        raise_not_found()
    except AdminUserConflictError as error:
        raise_conflict(error)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_user(
    user_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> Response:
    try:
        delete_user(db, user_id, current_admin.id)
    except AdminUserNotFoundError:
        raise_not_found()
    except AdminUserConflictError as error:
        raise_conflict(error)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
