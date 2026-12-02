from dataclasses import dataclass
from typing import Optional


@dataclass
class UserMemory:
    id: Optional[int]
    memory_key: str
    memory_value: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class Preference:
    id: Optional[int]
    preference_key: str
    preference_value: str