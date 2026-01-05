# rules/executor.py
from analyzers.flagAnalyzer import FlagAnalyzer
#from analyzers.timer import TimerAnalyzer
from rules.models import Rule


class RuleExecutor:
    """
    根据规则类型调度 Analyzer 执行分析
    """

    def __init__(self):
        self._analyzers = {
            "生效标识类": FlagAnalyzer(),
            #"定时器类": TimerAnalyzer(),
        }

    def execute(self, rule: Rule, df):
        analyzer = self._analyzers.get(rule.type)

        if not analyzer:
            raise ValueError(f"不支持的规则类型：{rule.type}")

        return analyzer.analyze(
            df=df,
            column=rule.column,
            params=rule.params,
        )
