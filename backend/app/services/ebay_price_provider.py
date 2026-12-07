import base64
import json
import os
import re
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

from app.core.config import load_environment
from app.services.store_support import supports_automatic_price_checks

load_environment()

MAX_RESPONSE_BYTES = 1_000_000
LEGACY_ITEM_ID_PATTERN = re.compile(r"^\d{9,14}$")
EBAY_API_BASE_URL = os.environ["EBAY_API_BASE_URL"]
EBAY_MARKETPLACE_ID = os.environ["EBAY_MARKETPLACE_ID"]
EBAY_SCOPE = os.environ["EBAY_SCOPE"]
REQUEST_TIMEOUT_SECONDS = int(os.environ["EBAY_REQUEST_TIMEOUT_SECONDS"])


class EbayPriceProviderError(Exception):
    pass


class EbayConfigurationError(EbayPriceProviderError):
    pass


class EbayListingNotFoundError(EbayPriceProviderError):
    pass


class UnsupportedStoreError(EbayPriceProviderError):
    pass


class EbayUnavailableError(EbayPriceProviderError):
    pass


@dataclass(frozen=True)
class EbayPrice:
    amount: Decimal
    currency: str


_token: str | None = None
_token_expires_at = 0.0
_token_lock = Lock()


def extract_legacy_item_id(product_url: str) -> str:
    parsed_url = urlsplit(product_url)
    if not supports_automatic_price_checks(product_url):
        raise UnsupportedStoreError(
            "Automatic price checks are currently supported only for eBay US listings."
        )

    path_segments = parsed_url.path.strip("/").split("/")
    for segment in reversed(path_segments):
        if LEGACY_ITEM_ID_PATTERN.fullmatch(segment):
            return segment

    query_item_id = parse_qs(parsed_url.query).get("item", [""])[0]
    if LEGACY_ITEM_ID_PATTERN.fullmatch(query_item_id):
        return query_item_id

    raise ValueError("The eBay URL does not contain a supported item ID.")


def _read_json_response(request: Request) -> dict:
    with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        body = response.read(MAX_RESPONSE_BYTES + 1)

    if len(body) > MAX_RESPONSE_BYTES:
        raise EbayUnavailableError("The eBay API returned an oversized response.")

    try:
        payload = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise EbayUnavailableError("The eBay API returned an invalid response.") from error

    if not isinstance(payload, dict):
        raise EbayUnavailableError("The eBay API returned an invalid response.")
    return payload


def _get_access_token() -> str:
    global _token, _token_expires_at

    client_id = os.getenv("EBAY_CLIENT_ID")
    client_secret = os.getenv("EBAY_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise EbayConfigurationError(
            "Set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET in backend/.env."
        )

    with _token_lock:
        if _token and time.monotonic() < _token_expires_at:
            return _token

        credentials = base64.b64encode(
            f"{client_id}:{client_secret}".encode("utf-8")
        ).decode("ascii")
        request = Request(
            f"{EBAY_API_BASE_URL}/identity/v1/oauth2/token",
            data=urlencode(
                {"grant_type": "client_credentials", "scope": EBAY_SCOPE}
            ).encode("ascii"),
            headers={
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )

        try:
            payload = _read_json_response(request)
        except HTTPError as error:
            raise EbayUnavailableError(
                f"eBay authentication failed with status {error.code}."
            ) from error
        except (URLError, TimeoutError) as error:
            raise EbayUnavailableError("Could not reach eBay authentication.") from error

        access_token = payload.get("access_token")
        expires_in = payload.get("expires_in")
        if not isinstance(access_token, str) or not access_token:
            raise EbayUnavailableError("eBay authentication returned no access token.")
        if not isinstance(expires_in, (int, float)) or expires_in <= 0:
            raise EbayUnavailableError("eBay authentication returned an invalid expiry.")

        _token = access_token
        _token_expires_at = time.monotonic() + expires_in - 60
        return _token


def fetch_ebay_price(product_url: str) -> EbayPrice:
    item_id = extract_legacy_item_id(product_url)
    token = _get_access_token()
    query = urlencode({"legacy_item_id": item_id})
    request = Request(
        f"{EBAY_API_BASE_URL}/buy/browse/v1/item/get_item_by_legacy_id?{query}",
        headers={
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": EBAY_MARKETPLACE_ID,
            "Accept": "application/json",
        },
    )

    try:
        payload = _read_json_response(request)
    except HTTPError as error:
        if error.code == 404:
            raise EbayListingNotFoundError("The eBay listing was not found.") from error
        raise EbayUnavailableError(
            f"eBay price lookup failed with status {error.code}."
        ) from error
    except (URLError, TimeoutError) as error:
        raise EbayUnavailableError("Could not reach the eBay price API.") from error

    price = payload.get("price")
    if not isinstance(price, dict):
        raise EbayUnavailableError("The eBay listing did not include a price.")

    try:
        amount = Decimal(str(price["value"]))
    except (KeyError, InvalidOperation, TypeError, ValueError) as error:
        raise EbayUnavailableError("The eBay listing returned an invalid price.") from error

    currency = price.get("currency")
    if (
        not amount.is_finite()
        or amount <= 0
        or amount.as_tuple().exponent < -2
        or amount.adjusted() > 9
        or not isinstance(currency, str)
        or not re.fullmatch(r"[A-Z]{3}", currency)
    ):
        raise EbayUnavailableError("The eBay listing returned an invalid price.")

    return EbayPrice(amount=amount, currency=currency)
