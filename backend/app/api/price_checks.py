from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.price_observation import PriceObservation
from app.models.user import User
from app.schemas.price_observation import PriceObservationResponse
from app.services.ebay_price_provider import (
    EbayConfigurationError,
    EbayListingNotFoundError,
    EbayPriceProviderError,
    UnsupportedStoreError,
)
from app.services.price_check_service import (
    PriceCurrencyMismatchError,
    ProductWatchNotFoundError,
    check_product_price,
    list_price_history,
)

router = APIRouter(prefix="/watches", tags=["Product Price Checks"])


def raise_not_found() -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Product watch or eBay listing not found",
    )


def raise_provider_error(error: EbayPriceProviderError) -> NoReturn:
    if isinstance(error, EbayConfigurationError):
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif isinstance(error, EbayListingNotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    else:
        status_code = status.HTTP_502_BAD_GATEWAY
    raise HTTPException(status_code=status_code, detail=str(error)) from error


@router.post(
    "/{watch_id}/price-check",
    response_model=PriceObservationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_price_check(
    watch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PriceObservation:
    try:
        return check_product_price(db, watch_id, current_user.id)
    except ProductWatchNotFoundError:
        raise_not_found()
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    except PriceCurrencyMismatchError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    except UnsupportedStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    except EbayPriceProviderError as error:
        raise_provider_error(error)


@router.get(
    "/{watch_id}/price-history",
    response_model=list[PriceObservationResponse],
)
def read_price_history(
    watch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PriceObservationResponse]:
    history = list_price_history(db, watch_id, current_user.id)
    if history is None:
        raise_not_found()
    return history
