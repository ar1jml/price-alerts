from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.dashboard import DashboardSummary, StoreSummary
from app.services.dashboard_service import (
    get_dashboard_summary,
    list_store_summaries,
)

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard/summary", response_model=DashboardSummary)
def read_dashboard_summary(
    period_days: int = Query(default=7, ge=7, le=90),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    if period_days not in {7, 30, 90}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="period_days must be one of 7, 30, or 90.",
        )
    return get_dashboard_summary(db, current_user.id, period_days)


@router.get("/stores", response_model=list[StoreSummary])
def read_stores(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StoreSummary]:
    return list_store_summaries(db, current_user.id)
