import hashlib
import re
from dataclasses import dataclass, asdict


@dataclass
class Listing:
    source: str
    external_id: str
    url: str
    title: str
    price: int | None = None
    currency: str = "RUB"
    rooms: int | None = None      # 0 = студия
    area: float | None = None
    district: str | None = None
    address: str | None = None
    description: str = ""
    long_term: bool | None = None
    published_at: str | None = None

    @property
    def content_hash(self) -> str:
        norm = lambda s: re.sub(r"\W+", "", (s or "").lower())
        key = "|".join([norm(self.title), str(self.price), str(self.rooms),
                        str(self.area), norm(self.address)])
        return hashlib.sha1(key.encode()).hexdigest()

    @property
    def text(self) -> str:
        return f"{self.title} {self.district or ''} {self.address or ''} {self.description}".lower()

    def to_dict(self) -> dict:
        return asdict(self)
