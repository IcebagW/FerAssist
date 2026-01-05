# app.py
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
from typing import Optional

from data_management.csv_loader import CsvLoader


class P3FerAnalyzer:
    """
    最小 CSV 应用
    - 使用自定义 CsvLoader
    - 打开 CSV
    - 表格显示
    """

    def __init__(self, root: tk.Tk):
        self.root = root

        self.csv_loader = CsvLoader()

        # 数据
        self.df: Optional[pd.DataFrame] = None

        self._build_ui()

    # --------------------------------------------------
    # UI
    # --------------------------------------------------
    def _build_ui(self):
        

        # 顶部工具栏
        toolbar = tk.Frame(self.root, padx=8, pady=8)
        toolbar.pack(fill=tk.X)

        tk.Button(
            toolbar,
            text="打开 UDT",
            command=self.open_csv
        ).pack(side=tk.LEFT)

        self.file_label = tk.Label(toolbar, text="未选择文件")
        self.file_label.pack(side=tk.LEFT, padx=10)

        # 表格区域
        table_frame = tk.Frame(self.root)
        table_frame.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(table_frame, show="headings")
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        y_scroll = ttk.Scrollbar(
            table_frame, orient=tk.VERTICAL, command=self.tree.yview
        )
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        x_scroll = ttk.Scrollbar(
            self.root, orient=tk.HORIZONTAL, command=self.tree.xview
        )
        x_scroll.pack(fill=tk.X)

        self.tree.configure(
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )

    # --------------------------------------------------
    # CSV 操作
    # --------------------------------------------------
    def open_csv(self):
        file_path = filedialog.askopenfilename(
            title="选择 CSV 文件",
            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")]
        )

        if not file_path:
            return

        try:
            self.df = self.csv_loader.read_csv(file_path)
            self.file_label.config(text=file_path.split("/")[-1])
            self._show_dataframe(self.df)

        except Exception as e:
            messagebox.showerror("读取失败", str(e))

    def _show_dataframe(self, df: pd.DataFrame):
        # 清空旧表格
        self.tree.delete(*self.tree.get_children())

        # 设置列
        self.tree["columns"] = list(df.columns)

        for col in df.columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)

        # 插入数据（限制前 200 行）
        for _, row in df.head(200).iterrows():
            self.tree.insert("", tk.END, values=list(row))
