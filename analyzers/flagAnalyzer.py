class FlagAnalyzer:
    """
    生效标识类分析器
    规则语义：
    - 判断某个标识值在数据中出现的比例是否达到阈值
    """

    def analyze(self, df, columns: list[str], params: dict):
        # ---------- 1. 基础防御 ----------
        if not columns:
            return "未指定分析列", "❌ 错误"

        column = columns[0]

        if column not in df.columns:
            return f"列不存在：{column}", "❌ 错误"

        # ---------- 2. 读取规则参数 ----------
        try:
            active_value = params["active_value"]
            threshold = params["threshold"]
        except KeyError as e:
            return f"缺少规则参数：{e.args[0]}", "❌ 错误"

        # ---------- 3. 数据准备 ----------
        series = df[column].astype(str)
        total = len(series)

        if total == 0:
            return "数据为空", "❌ 错误"

        # ---------- 4. 核心计算 ----------
        active_count = (series == str(active_value)).sum()
        ratio = active_count / total

        # ---------- 5. 结果判断 ----------
        if ratio >= threshold:
            status = "✓ 通过"
        else:
            status = "⚠ 未达标"

        result_text = (
            f"生效值占比 {ratio:.1%} "
            f"(阈值 {threshold:.1%}, 总数 {total})"
        )

        return result_text, status
