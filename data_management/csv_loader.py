# data/csv_loader.py
from __future__ import annotations

import pandas as pd
import chardet
from pathlib import Path


class CsvLoader:
    """
    CSV 文件加载器
    - 自动检测编码
    - 多策略读取
    - 返回 pandas.DataFrame
    """

    # --------------------------------------------------
    # 编码检测
    # --------------------------------------------------
    def detect_encoding(self, file_path: str | Path) -> str:
        file_path = Path(file_path)

        with file_path.open("rb") as f:
            raw = f.read(100_000)  # 只读前 100KB，足够判断
            result = chardet.detect(raw)

        encoding = result.get("encoding") or "utf-8"
        confidence = result.get("confidence", 0)

        # 低置信度时兜底
        if confidence < 0.6:
            return "utf-8"

        return encoding

    # --------------------------------------------------
    # CSV 读取（核心）
    # --------------------------------------------------
    def read_csv(self, file_path: str | Path) -> pd.DataFrame:
        file_path = Path(file_path)

        encoding = self.detect_encoding(file_path)

        # 尝试策略（按成功率排序）
        strategies = [
            {"encoding": encoding, "sep": ","},
            {"encoding": "utf-8", "sep": ","},
            {"encoding": "gbk", "sep": ","},
            {"encoding": encoding, "sep": ";"},
            {"encoding": encoding, "sep": "\t"},
        ]

        last_error: Exception | None = None

        for opt in strategies:
            try:
                df = pd.read_csv(
                    file_path,
                    encoding=opt["encoding"],
                    sep=opt["sep"],
                    engine="python",
                    on_bad_lines="skip"
                )

                if not df.empty:
                    return df

            except Exception as e:
                last_error = e

        raise ValueError(
            f"无法读取 CSV 文件：{file_path.name}\n{last_error}"
        )

    # --------------------------------------------------
    # 批量读取（可选，但非常实用）
    # --------------------------------------------------
    def read_multiple(self, paths: list[str | Path]) -> dict[str, pd.DataFrame]:
        result: dict[str, pd.DataFrame] = {}

        for path in paths:
            path = Path(path)
            df = self.read_csv(path)
            result[path.name] = df

        return result
