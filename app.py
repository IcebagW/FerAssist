# app.py
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from data_management.csv_loader import CsvLoader
from rules.repository import RuleRepository


class P3FerAnalyzer:
    """
    应用主控制器（完整版）
    """

    # ==========================================================
    # 初始化
    # ==========================================================
    def __init__(self, root: tk.Tk):
        self.root = root

        # ------------------ 应用状态 ------------------
        self.file_data: dict[str, object] = {}        # filename -> DataFrame
        self.file_columns: dict[str, list[str]] = {} # filename -> columns
        self.analysis_rules: list[dict] = []          # 规则列表
        self.results: list[tuple] = []                # 分析结果

        # ------------------ 模块 ------------------
        self.csv_loader = CsvLoader()
        self.rule_manager = RuleRepository()

        # ------------------ UI ------------------
        self._build_ui()

    # ==========================================================
    # UI 构建
    # ==========================================================
    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        main = ttk.Frame(self.root)
        main.grid(sticky="nsew")

        # ---------- 顶部工具栏 ----------
        toolbar = ttk.Frame(main)
        toolbar.grid(row=0, column=0, sticky="w", padx=5, pady=5)

        ttk.Button(toolbar, text="打开 CSV", command=self.open_csv_files).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(toolbar, text="添加规则", command=self.add_rule).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(toolbar, text="开始分析", command=self.run_analysis).pack(
            side=tk.LEFT, padx=4
        )

        # ---------- 主体 ----------
        body = ttk.PanedWindow(main, orient=tk.HORIZONTAL)
        body.grid(row=1, column=0, sticky="nsew")
        main.rowconfigure(1, weight=1)

        # 左：规则列表
        self.rule_list = tk.Listbox(body, height=15)
        body.add(self.rule_list, weight=1)

        # 右：结果显示
        self.result_tree = ttk.Treeview(
            body,
            columns=("file", "column", "result", "status"),
            show="headings"
        )
        for col, txt in zip(
            ("file", "column", "result", "status"),
            ("文件", "列", "结果", "状态")
        ):
            self.result_tree.heading(col, text=txt)
            self.result_tree.column(col, width=150)

        body.add(self.result_tree, weight=3)

    # ==========================================================
    # CSV 文件管理
    # ==========================================================
    def open_csv_files(self):
        paths = filedialog.askopenfilenames(
            title="选择 CSV 文件",
            filetypes=[("CSV 文件", "*.csv")]
        )
        if not paths:
            return

        self.file_data.clear()
        self.file_columns.clear()

        for path in paths:
            try:
                df = self.csv_loader.read_csv(path)
                name = path.split("/")[-1]
                self.file_data[name] = df
                self.file_columns[name] = list(df.columns)
            except Exception as e:
                messagebox.showerror("读取失败", f"{path}\n{e}")

        messagebox.showinfo(
            "完成",
            f"成功加载 {len(self.file_data)} 个 CSV 文件"
        )

    # ==========================================================
    # 规则管理
    # ==========================================================
    def add_rule(self):
        """
        示例规则（你后面可以替换成完整规则对话框）
        """
        if not self.file_columns:
            messagebox.showwarning("提示", "请先加载 CSV 文件")
            return

        # 简化示例：自动生成一个规则
        rule = {
            "name": f"规则 {len(self.analysis_rules) + 1}",
            "type": "生效标识类",
            "columns": {
                fname: cols[:1]
                for fname, cols in self.file_columns.items()
            },
            "active_value": "1",
            "inactive_value": "0",
            "threshold": 0.9
        }

        self.analysis_rules.append(rule)
        self.rule_list.insert(tk.END, rule["name"])

    # ==========================================================
    # 分析执行
    # ==========================================================
    def run_analysis(self):
        if not self.analysis_rules:
            messagebox.showwarning("提示", "没有分析规则")
            return

        self.result_tree.delete(*self.result_tree.get_children())
        self.results.clear()

        for rule in self.analysis_rules:
            for filename, cols in rule["columns"].items():
                df = self.file_data.get(filename)
                if df is None:
                    continue

                for col in cols:
                    try:
                        result, status = self.rule_manager.analyze(
                            rule, df, col
                        )
                    except Exception as e:
                        result, status = str(e), "❌ 错误"

                    self.results.append(
                        (filename, col, result, status)
                    )
                    self.result_tree.insert(
                        "",
                        tk.END,
                        values=(filename, col, result, status)
                    )

    # ==========================================================
    # 可扩展：导入 / 导出 / 刷新
    # ==========================================================
    def clear_results(self):
        self.results.clear()
        self.result_tree.delete(*self.result_tree.get_children())
