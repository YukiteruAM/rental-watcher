import logging

from ..models import Listing
from .base import SourceAdapter

log = logging.getLogger(__name__)


class AvitoStub(SourceAdapter):
    """ЗАГЛУШКА.
    TODO: насколько известно, официальное API ориентировано на владельцев объявлений, а не на
    поиск по чужим; проверьте ToS. Легальные варианты: партнёрский доступ по договору,
    RSS/подписки на поиск, если доступны. Скрейпинг при запрете в ToS и обход CAPTCHA —
    не реализуются.
    """

    def fetch(self) -> list[Listing]:
        log.warning("[%s] адаптер-заглушка: см. docstring", self.name)
        return []
