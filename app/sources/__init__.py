import logging

from .avito_stub import AvitoStub
from .base import SourceAdapter
from .cian_stub import CianStub
from .html_generic import HtmlGenericAdapter
from .rss import RssAdapter

log = logging.getLogger(__name__)

REGISTRY: dict[str, type[SourceAdapter]] = {
    "rss": RssAdapter,
    "html_generic": HtmlGenericAdapter,
    "cian_stub": CianStub,
    "avito_stub": AvitoStub,
}


def build_sources(cfg: dict, http) -> list[SourceAdapter]:
    out = []
    for s in cfg.get("sources", []):
        if not s.get("enabled", True):
            continue
        cls = REGISTRY.get(s["type"])
        if not cls:
            log.error("unknown source type %s", s["type"])
            continue
        out.append(cls(s, http, cfg.get("currency", "RUB")))
    return out
