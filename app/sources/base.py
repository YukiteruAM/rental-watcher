from abc import ABC, abstractmethod

from ..http_client import HttpClient
from ..models import Listing


class SourceAdapter(ABC):
    def __init__(self, cfg: dict, http: HttpClient, currency: str = "RUB"):
        self.cfg = cfg
        self.http = http
        self.currency = currency
        self.name: str = cfg["name"]

    @abstractmethod
    def fetch(self) -> list[Listing]:
        """Вернуть нормализованные объявления. Исключения обрабатывает планировщик."""
