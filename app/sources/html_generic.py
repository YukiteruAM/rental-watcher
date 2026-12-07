from urllib.parse import urljoin

from selectolax.parser import HTMLParser

from ..models import Listing
from ..parsing import make_listing
from .base import SourceAdapter


def _extract(node, selector: str | None) -> str:
    if not selector:
        return ""
    sel, _, attr = selector.partition("@")
    el = node.css_first(sel) if sel else node
    if el is None:
        return ""
    return (el.attributes.get(attr) or "").strip() if attr else el.text(strip=True)


class HtmlGenericAdapter(SourceAdapter):
    """Конфигурируемый адаптер списка объявлений. Селекторы задаются в config.yaml."""

    def parse(self, html: str) -> list[Listing]:
        c = self.cfg
        f = c["fields"]
        base = c.get("base_url") or c["url"]
        out = []
        for item in HTMLParser(html).css(c["item_selector"]):
            link = _extract(item, f.get("link"))
            if not link:
                continue
            url = urljoin(base, link)
            ext = item.attributes.get(c["id_attr"]) if c.get("id_attr") else None
            out.append(make_listing(
                self.name, ext or url, url, _extract(item, f.get("title")),
                price_text=_extract(item, f.get("price")),
                address=_extract(item, f.get("address")) or None,
                description=_extract(item, f.get("description")),
                currency=self.currency))
        return out

    def fetch(self) -> list[Listing]:
        return self.parse(self.http.get(self.cfg["url"]).text)
