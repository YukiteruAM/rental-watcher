import re
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

from .models import Listing

_PRICE = re.compile(r"(\d[\d\s\u00a0\u202f.,]*\d|\d)\s*(?:₽|руб|р\b|р\.|rub|\$|€|usd|eur|₸|тг|₴|грн)", re.I)
_ROOMS = re.compile(r"(\d)\s*-?\s*(?:к(?![а-яa-z])|комн|room|bedroom)", re.I)
_AREA = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:м²|м2|кв\.?\s*м|m²|m2|sq)", re.I)
_NEG = ("посуточ", "на сутки", "по часам", "краткосрочн", "short-term", "daily")
_POS = ("длительн", "долгосрочн", "long-term", "long term", "от года", "на год")


def parse_price(text: str | None) -> int | None:
    if not text:
        return None
    m = _PRICE.search(text)
    raw = m.group(1) if m else (text if len(text) <= 20 else "")
    digits = re.sub(r"\D", "", raw)
    return int(digits) if digits else None


def parse_rooms(text: str | None) -> int | None:
    if not text:
        return None
    if re.search(r"студи|studio", text, re.I):
        return 0
    m = _ROOMS.search(text)
    return int(m.group(1)) if m else None


def parse_area(text: str | None) -> float | None:
    m = _AREA.search(text or "")
    return float(m.group(1).replace(",", ".")) if m else None


def detect_long_term(text: str) -> bool | None:
    t = text.lower()
    if any(k in t for k in _NEG):
        return False
    if any(k in t for k in _POS):
        return True
    return None


def normalize_url(url: str) -> str:
    p = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(p.query) if not k.lower().startswith(("utm_", "yclid", "fbclid"))]
    return urlunsplit((p.scheme, p.netloc.lower(), p.path.rstrip("/"), urlencode(q), ""))


def make_listing(source: str, external_id: str, url: str, title: str, *,
                 price_text: str = "", address: str | None = None, description: str = "",
                 district: str | None = None, currency: str = "RUB",
                 published_at: str | None = None) -> Listing:
    blob = f"{title} {price_text} {description}"
    return Listing(
        source=source,
        external_id=str(external_id or url),
        url=normalize_url(url),
        title=title.strip(),
        price=parse_price(price_text) or parse_price(blob),
        currency=currency,
        rooms=parse_rooms(blob),
        area=parse_area(blob),
        district=district,
        address=address,
        description=description.strip(),
        long_term=detect_long_term(blob),
        published_at=published_at,
    )
