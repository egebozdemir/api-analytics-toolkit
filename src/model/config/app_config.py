from dataclasses import dataclass
from typing import TypeVar, Generic

T = TypeVar("T")


@dataclass
class AppConfig(Generic[T]):
    script: str
    script_config: T
