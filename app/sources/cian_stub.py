import logging

from ..models import Listing
from .base import SourceAdapter

log = logging.getLogger(__name__)


class CianStub(SourceAdapter):
    """ЗАГЛУШКА.
    TODO: насколько известно, публичного API поиска у площадки нет — проверьте актуальные
    ToS и robots.txt. Легальные варианты: официальное партнёрское API/фид по договору;
    RSS/e-mail-подписки на сохранённый поиск, если площадка их отдаёт; ручной экспорт.
    Обход CAPTCHA и антибот-защиты не реализуется.
    После получения легального доступа реализуйте fetch() -> list[Listing] через make_listing().
    """

    def fetch(self) -> list[Listing]:
        log.warning("[%s] адаптер-заглушка: см. docstring", self.name)
        return []
