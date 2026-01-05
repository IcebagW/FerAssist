# rules/io.py
import json
from rules.models import Rule


class RuleIO:
    """
    规则导入 / 导出
    """

    @staticmethod
    def export_to_json(rules: list[Rule], file_path: str):
        data = [
            {
                "name": r.name,
                "type": r.type,
                "column": r.column,
                "params": r.params,
            }
            for r in rules
        ]
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @staticmethod
    def import_from_json(file_path: str) -> list[Rule]:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return [
            Rule(
                name=item["name"],
                type=item["type"],
                column=item["column"],
                params=item["params"],
            )
            for item in data
        ]
