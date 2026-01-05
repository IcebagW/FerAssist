# rules/models.py
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Rule:
    name: str
    type: str
    columns: list[str]               # 支持单列 / 多列
    params: dict[str, Any] = field(default_factory=dict)
