from urllib.parse import urlsplit


def supports_automatic_price_checks(product_url: str) -> bool:
    parsed_url = urlsplit(product_url)
    return (
        parsed_url.scheme == "https"
        and parsed_url.hostname in {"ebay.com", "www.ebay.com"}
    )
