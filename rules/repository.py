# rules/repository.py
from typing import Optional
from typing import List
from rules.models import Rule


class RuleRepository:
    """
    规则仓库
    - 负责规则的新增 / 删除 / 查询
    """

    def __init__(self):
        self._rules: List[Rule] = []

    def add(self, rule: Rule):
        self._rules.append(rule)

    def remove(self, rule_name: str):
        self._rules = [r for r in self._rules if r.name != rule_name]

    def get_all(self) -> List[Rule]:
        return list(self._rules)

    def get_by_name(self, rule_name: str) -> Optional[Rule]:
        for rule in self._rules:
            if rule.name == rule_name:
                return rule
        return None

    def clear(self):
        self._rules.clear()
