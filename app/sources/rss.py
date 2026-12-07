import xml.etree.ElementTree as ET

from ..models import Listing
from ..parsing import make_listing
from .base import SourceAdapter

ATOM = "{http://www.w3.org/2005/Atom}"


def parse_feed(xml_text: str, source: str, currency: str) -> list[Listing]:
    root = ET.fromstring(xml_text)
    out = []
    for it in list(root.iter("item")) + list(root.iter(f"{ATOM}entry")):
        g = lambda tag: (it.findtext(tag) or it.findtext(ATOM + tag) or "").strip()
        link = g("link")
        if not link:
            le = it.find(f"{ATOM}link")
            link = le.get("href", "") if le is not None else ""
        if not link:
            continue
        title = g("title")
        desc = g("description") or g("summary")
        ext = g("guid") or g("id") or link
        out.append(make_listing(source, ext, link, title, description=desc,
                                currency=currency, published_at=g("pubDate") or g("updated") or None))
    return out


class RssAdapter(SourceAdapter):
    def fetch(self) -> list[Listing]:
        r = self.http.get(self.cfg["url"])
        return parse_feed(r.text, self.name, self.currency)
