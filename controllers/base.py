from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any
class BaseEntity(ABC):
    def __init__(
        self,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.created_at: datetime = created_at or datetime.now()
        self.updated_at: datetime = updated_at or datetime.now()
@abstractmethod
def validate(self)-> bool:
    pass
@abstractmethod
def to_dict(self)-> dict[str,Any]:
    pass
