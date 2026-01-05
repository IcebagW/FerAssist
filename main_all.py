import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import os
import chardet
from io import StringIO
import numpy as np
import xml.etree.ElementTree as ET
from xml.dom import minidom


class P3FerAnalyzer:
    def __init__(self, root):
        self.root = root
        self.root.title("P3特性生效分析工具")
        self.root.geometry("1200x800")
        self.root.configure(bg='#f0f0f0')

        # 存储数据
        self.file_data = {}  # {文件名: DataFrame}
        self.current_files = []  # 当前打开的文件列表
        self.selected_columns = {}  # {文件名: [选中的列列表]}
        self.switch_points = {}  # 存储开关切换点 {文件名_列名: 切换点位置}
        self.analysis_rules = []  # 存储分析规则

        # 创建界面
        self.create_main_interface()

    def create_main_interface(self):
        # 主容器
        main_container = tk.Frame(self.root, bg='#f0f0f0', padx=10, pady=10)
        main_container.pack(fill=tk.BOTH, expand=True)

        # 标题
        title_frame = tk.Frame(main_container, bg='#f0f0f0')
        title_frame.pack(fill=tk.X, pady=(0, 10))

        title_label = tk.Label(title_frame, text="P3特性生效分析工具",
                               font=('Arial', 14, 'bold'), bg='#f0f0f0', fg='#2c3e50')
        title_label.pack()

        # 主内容区域
        content_frame = tk.Frame(main_container, bg='#f0f0f0')
        content_frame.pack(fill=tk.BOTH, expand=True)

        # 创建左侧面板的容器（带滚动条）
        left_container = tk.Frame(content_frame, bg='#f0f0f0')
        left_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))

        # 创建滚动条
        left_scrollbar = tk.Scrollbar(left_container, orient=tk.VERTICAL)
        left_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 创建画布用于滚动
        self.left_canvas = tk.Canvas(left_container, bg='#ffffff', yscrollcommand=left_scrollbar.set,
                                     width=280, highlightthickness=0)
        self.left_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        left_scrollbar.config(command=self.left_canvas.yview)

        # 创建左侧面板框架（放在画布上）
        self.left_panel = tk.Frame(self.left_canvas, bg='#ffffff', relief=tk.RAISED, bd=1)
        self.left_canvas_window = self.left_canvas.create_window((0, 0), window=self.left_panel, anchor="nw")

        # 绑定事件以调整画布滚动区域
        def configure_canvas(event):
            self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all"))
            # 修复：设置画布窗口的宽度为画布的宽度
            self.left_canvas.itemconfig(self.left_canvas_window, width=self.left_canvas.winfo_width())

        self.left_panel.bind("<Configure>", configure_canvas)

        # 绑定画布大小变化事件
        def on_canvas_configure(event):
            # 当画布大小变化时，调整内部窗口的宽度
            self.left_canvas.itemconfig(self.left_canvas_window, width=event.width)

        self.left_canvas.bind("<Configure>", on_canvas_configure)

        # 绑定鼠标滚轮事件
        def on_mousewheel(event):
            self.left_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self.left_canvas.bind("<MouseWheel>", on_mousewheel)
        self.left_panel.bind("<MouseWheel>", on_mousewheel)

        # 文件操作区域
        file_section = tk.LabelFrame(self.left_panel, text="📁 UDT管理", font=('Arial', 9, 'bold'),
                                     bg='#ffffff', fg='#2c3e50', padx=8, pady=8)
        file_section.pack(fill=tk.X, padx=8, pady=(8, 4))

        # 文件操作按钮
        btn_style = {'bg': '#3498db', 'fg': 'white', 'font': ('Arial', 8),
                     'relief': tk.FLAT, 'padx': 10, 'pady': 6}

        tk.Button(file_section, text="打开UDT文件", command=self.open_csv_files, **btn_style).pack(fill=tk.X, pady=3)
        tk.Button(file_section, text="重新加载文件", command=self.reload_files,
                  bg='#95a5a6', fg='white', font=('Arial', 8), relief=tk.FLAT, padx=10, pady=6).pack(fill=tk.X, pady=3)

        # 文件列表
        file_list_frame = tk.Frame(file_section, bg='#ffffff', height=100)
        file_list_frame.pack(fill=tk.BOTH, expand=True, pady=6)
        file_list_frame.pack_propagate(False)

        self.file_listbox = tk.Listbox(file_list_frame, selectmode=tk.MULTIPLE,
                                       font=('Arial', 8), bg='#f8f9fa', relief=tk.SUNKEN, bd=1)
        file_scrollbar = tk.Scrollbar(file_list_frame, orient=tk.VERTICAL, command=self.file_listbox.yview)
        self.file_listbox.config(yscrollcommand=file_scrollbar.set)

        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        file_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 列选择区域
        column_section = tk.LabelFrame(self.left_panel, text="📊 字段选择", font=('Arial', 9, 'bold'),
                                       bg='#ffffff', fg='#2c3e50', padx=8, pady=8)
        column_section.pack(fill=tk.X, padx=8, pady=4)

        # 按钮容器
        column_btn_frame = tk.Frame(column_section, bg='#ffffff')
        column_btn_frame.pack(fill=tk.X, pady=3)

        # 选择观测字段按钮
        tk.Button(column_btn_frame, text="选择观测字段", command=self.select_columns,
                  bg='#2ecc71', fg='white', font=('Arial', 8), relief=tk.FLAT, padx=10, pady=6).pack(side=tk.LEFT,
                                                                                                     padx=(0, 5))

        # 删除选中字段按钮
        tk.Button(column_btn_frame, text="删除选中字段", command=self.delete_selected_columns,
                  bg='#e74c3c', fg='white', font=('Arial', 8), relief=tk.FLAT, padx=10, pady=6).pack(side=tk.LEFT)

        # 选中的列列表
        selected_cols_frame = tk.Frame(column_section, bg='#ffffff', height=100)
        selected_cols_frame.pack(fill=tk.BOTH, expand=True, pady=6)
        selected_cols_frame.pack_propagate(False)

        self.selected_cols_listbox = tk.Listbox(selected_cols_frame, font=('Arial', 8),
                                                bg='#f8f9fa', relief=tk.SUNKEN, bd=1)
        selected_scrollbar = tk.Scrollbar(selected_cols_frame, orient=tk.VERTICAL)
        self.selected_cols_listbox.config(yscrollcommand=selected_scrollbar.set)
        selected_scrollbar.config(command=self.selected_cols_listbox.yview)

        self.selected_cols_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        selected_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        # 分析设置区域
        analysis_section = tk.LabelFrame(self.left_panel, text="⚡ 分析设置", font=('Arial', 9, 'bold'),
                                         bg='#ffffff', fg='#2c3e50', padx=8, pady=8)
        analysis_section.pack(fill=tk.X, padx=8, pady=(4, 8))

        # 分析规则模板选择
        rule_template_frame = tk.Frame(analysis_section, bg='#ffffff')
        rule_template_frame.pack(fill=tk.X, pady=4)

        tk.Label(rule_template_frame, text="分析模板:", bg='#ffffff', font=('Arial', 8)).pack(side=tk.LEFT)

        self.rule_template_var = tk.StringVar(value="生效标识类")
        rule_template_combo = ttk.Combobox(rule_template_frame, textvariable=self.rule_template_var,
                                           values=["生效标识类", "定时器类"], state="readonly", width=12)
        rule_template_combo.pack(side=tk.LEFT, padx=5)
        rule_template_combo.bind("<<ComboboxSelected>>", self.on_rule_template_change)

        # 规则参数配置区域
        self.rule_params_frame = tk.Frame(analysis_section, bg='#ffffff')
        self.rule_params_frame.pack(fill=tk.X, pady=4)

        # 初始化规则参数界面
        self.create_flag_rule_params()

        # 添加规则按钮
        add_rule_btn_style = {'bg': '#9b59b6', 'fg': 'white', 'font': ('Arial', 8),
                             'relief': tk.FLAT, 'padx': 10, 'pady': 4}
        tk.Button(analysis_section, text="添加分析规则", command=self.add_analysis_rule,
                 **add_rule_btn_style).pack(fill=tk.X, pady=3)

        # 分析规则显示区域
        rules_display_frame = tk.Frame(analysis_section, bg='#ffffff')
        rules_display_frame.pack(fill=tk.BOTH, expand=True, pady=4)

        tk.Label(rules_display_frame, text="当前分析规则:", bg='#ffffff', font=('Arial', 8, 'bold')).pack(anchor=tk.W,
                                                                                                          pady=(3, 0))

        # 分析规则列表
        self.rules_listbox = tk.Listbox(rules_display_frame, font=('Arial', 7),
                                        bg='#f8f9fa', relief=tk.SUNKEN, bd=1, height=4)
        rules_scrollbar = tk.Scrollbar(rules_display_frame, orient=tk.VERTICAL)
        self.rules_listbox.config(yscrollcommand=rules_scrollbar.set)
        rules_scrollbar.config(command=self.rules_listbox.yview)

        self.rules_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        rules_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 规则操作按钮 - 重新布局为一行
        rule_ops_frame = tk.Frame(analysis_section, bg='#ffffff')
        rule_ops_frame.pack(fill=tk.X, pady=2)

        # 按钮样式
        small_btn_style = {'fg': 'white', 'font': ('Arial', 7), 'relief': tk.FLAT, 'padx': 5, 'pady': 2}

        # 删除规则按钮
        tk.Button(rule_ops_frame, text="删除规则", command=self.delete_analysis_rule,
                  bg='#e74c3c', **small_btn_style).pack(side=tk.LEFT, padx=(0, 2))

        # 清空规则按钮
        tk.Button(rule_ops_frame, text="清空规则", command=self.clear_analysis_rules,
                  bg='#e67e22', **small_btn_style).pack(side=tk.LEFT, padx=2)

        # 导入规则按钮
        tk.Button(rule_ops_frame, text="导入规则", command=self.import_analysis_rules_template,
                  bg='#3498db', **small_btn_style).pack(side=tk.LEFT, padx=2)

        # 导出规则按钮
        tk.Button(rule_ops_frame, text="导出规则", command=self.export_analysis_rules_template,
                  bg='#f39c12', **small_btn_style).pack(side=tk.LEFT, padx=2)

        # 分析按钮
        analyze_btn_style = {'bg': '#e74c3c', 'fg': 'white', 'font': ('Arial', 9, 'bold'),
                             'relief': tk.FLAT, 'padx': 15, 'pady': 8}
        tk.Button(analysis_section, text="开始分析", command=self.analyze_data,
                  **analyze_btn_style).pack(fill=tk.X, pady=8)

        # 右侧面板
        right_panel = tk.Frame(content_frame, bg='#ffffff', relief=tk.RAISED, bd=1)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # 创建笔记本控件
        self.notebook = ttk.Notebook(right_panel)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # 数据观测标签页
        self.data_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.data_frame, text="📈 生效观测")

        # 创建数据表格
        self.data_tree = ttk.Treeview(self.data_frame, show="headings")
        data_scrollbar_y = ttk.Scrollbar(self.data_frame, orient=tk.VERTICAL, command=self.data_tree.yview)
        data_scrollbar_x = ttk.Scrollbar(self.data_frame, orient=tk.HORIZONTAL, command=self.data_tree.xview)
        self.data_tree.configure(yscrollcommand=data_scrollbar_y.set, xscrollcommand=data_scrollbar_x.set)

        self.data_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        data_scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        data_scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)

        # 分析结果标签页 - 详细分析结果表格
        self.result_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.result_frame, text="📊 分析结果")

        # 新增：分析结果数据表格标签页
        self.result_table_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.result_table_frame, text="📋 结果表格")

        # 在分析结果数据表格标签页中创建表格
        self.result_table_tree = ttk.Treeview(self.result_table_frame, show="headings")
        result_table_scrollbar_y = ttk.Scrollbar(self.result_table_frame, orient=tk.VERTICAL,
                                                 command=self.result_table_tree.yview)
        result_table_scrollbar_x = ttk.Scrollbar(self.result_table_frame, orient=tk.HORIZONTAL,
                                                 command=self.result_table_tree.xview)
        self.result_table_tree.configure(yscrollcommand=result_table_scrollbar_y.set,
                                         xscrollcommand=result_table_scrollbar_x.set)

        self.result_table_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        result_table_scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        result_table_scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)

        # 配置分析结果表格的列
        #self.setup_result_table_columns()



        # 状态栏
        self.status_var = tk.StringVar(value="就绪 - 请打开UDT文件并选择要分析的字段")
        status_bar = tk.Label(main_container, textvariable=self.status_var, relief=tk.SUNKEN,
                              bg='#34495e', fg='white', font=('Arial', 8))
        status_bar.pack(fill=tk.X, pady=(8, 0))

        # 初始配置画布
        self.left_panel.update_idletasks()
        self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all"))

    def create_flag_rule_params(self):
        """创建生效flag标识类规则参数界面"""
        # 清空现有参数控件
        for widget in self.rule_params_frame.winfo_children():
            widget.destroy()

        # 生效值配置
        active_value_frame = tk.Frame(self.rule_params_frame, bg='#ffffff')
        active_value_frame.pack(fill=tk.X, pady=2)

        tk.Label(active_value_frame, text="生效值:", bg='#ffffff', font=('Arial', 8)).pack(side=tk.LEFT)
        self.flag_active_var = tk.StringVar(value="1")
        tk.Entry(active_value_frame, textvariable=self.flag_active_var, width=8,
                 font=('Arial', 8), relief=tk.SUNKEN, bd=1).pack(side=tk.LEFT, padx=5)

        # 失效值配置
        inactive_value_frame = tk.Frame(self.rule_params_frame, bg='#ffffff')
        inactive_value_frame.pack(fill=tk.X, pady=2)

        tk.Label(inactive_value_frame, text="失效值:", bg='#ffffff', font=('Arial', 8)).pack(side=tk.LEFT)
        self.flag_inactive_var = tk.StringVar(value="0")
        tk.Entry(inactive_value_frame, textvariable=self.flag_inactive_var, width=8,
                 font=('Arial', 8), relief=tk.SUNKEN, bd=1).pack(side=tk.LEFT, padx=5)

        # 稳定性阈值
        threshold_frame = tk.Frame(self.rule_params_frame, bg='#ffffff')
        threshold_frame.pack(fill=tk.X, pady=2)

        tk.Label(threshold_frame, text="稳定性阈值:", bg='#ffffff', font=('Arial', 8)).pack(side=tk.LEFT)
        self.flag_threshold_var = tk.StringVar(value="0.8")
        tk.Entry(threshold_frame, textvariable=self.flag_threshold_var, width=8,
                 font=('Arial', 8), relief=tk.SUNKEN, bd=1).pack(side=tk.LEFT, padx=5)

    def create_timer_rule_params(self):
        """创建时延定时器类规则参数界面"""
        # 清空现有参数控件
        for widget in self.rule_params_frame.winfo_children():
            widget.destroy()

        # 时间阈值配置
        time_threshold_frame = tk.Frame(self.rule_params_frame, bg='#ffffff')
        time_threshold_frame.pack(fill=tk.X, pady=2)

        tk.Label(time_threshold_frame, text="时间阈值(ms):", bg='#ffffff', font=('Arial', 8)).pack(side=tk.LEFT)
        self.timer_threshold_var = tk.StringVar(value="1000")
        tk.Entry(time_threshold_frame, textvariable=self.timer_threshold_var, width=8,
                 font=('Arial', 8), relief=tk.SUNKEN, bd=1).pack(side=tk.LEFT, padx=5)

        # 允许误差
        tolerance_frame = tk.Frame(self.rule_params_frame, bg='#ffffff')
        tolerance_frame.pack(fill=tk.X, pady=2)

        tk.Label(tolerance_frame, text="允许误差(ms):", bg='#ffffff', font=('Arial', 8)).pack(side=tk.LEFT)
        self.timer_tolerance_var = tk.StringVar(value="50")
        tk.Entry(tolerance_frame, textvariable=self.timer_tolerance_var, width=8,
                 font=('Arial', 8), relief=tk.SUNKEN, bd=1).pack(side=tk.LEFT, padx=5)

        # 时间单位
        unit_frame = tk.Frame(self.rule_params_frame, bg='#ffffff')
        unit_frame.pack(fill=tk.X, pady=2)

        tk.Label(unit_frame, text="时间单位:", bg='#ffffff', font=('Arial', 8)).pack(side=tk.LEFT)
        self.timer_unit_var = tk.StringVar(value="毫秒")
        unit_combo = ttk.Combobox(unit_frame, textvariable=self.timer_unit_var,
                                values=["毫秒", "秒", "分钟"], state="readonly", width=8)
        unit_combo.pack(side=tk.LEFT, padx=5)

    def on_rule_template_change(self, event=None):
        """规则模板切换事件"""
        template = self.rule_template_var.get()
        if template == "生效标识类":
            self.create_flag_rule_params()
        else:  # 定时器类
            self.create_timer_rule_params()

    def add_analysis_rule(self):
        """添加分析规则"""
        if not self.selected_columns:
            messagebox.showwarning("警告", "请先选择要分析的列")
            return

        template = self.rule_template_var.get()
        rule_config = {
            'type': template,
            'columns': self.selected_columns.copy()
        }

        try:
            if template == "生效标识类":
                rule_config.update({
                    'active_value': self.flag_active_var.get(),
                    'inactive_value': self.flag_inactive_var.get(),
                    'threshold': float(self.flag_threshold_var.get())
                })
            else:  # 定时器类
                rule_config.update({
                    'time_threshold': int(self.timer_threshold_var.get()),
                    'tolerance': int(self.timer_tolerance_var.get()),
                    'unit': self.timer_unit_var.get()
                })

            self.analysis_rules.append(rule_config)
            self.update_rules_display()
            self.status_var.set(f"已添加{template}分析规则")

        except ValueError as e:
            messagebox.showerror("错误", f"参数格式错误: {str(e)}")

    def delete_analysis_rule(self):
        """删除选中的分析规则"""
        selection = self.rules_listbox.curselection()
        if selection:
            index = selection[0]
            self.analysis_rules.pop(index)
            self.update_rules_display()
            self.status_var.set("已删除分析规则")

    def clear_analysis_rules(self):
        """清空所有分析规则"""
        if self.analysis_rules:
            result = messagebox.askyesno("确认", "确定要清空所有分析规则吗？")
            if result:
                self.analysis_rules.clear()
                self.update_rules_display()
                self.status_var.set("已清空所有分析规则")

    def update_rules_display(self):
        """更新分析规则显示"""
        self.rules_listbox.delete(0, tk.END)

        for i, rule in enumerate(self.analysis_rules):
            rule_text = f"{i + 1}. {rule['type']} - "
            if rule['type'] == "生效标识类":
                rule_text += f"生效值:{rule['active_value']}, 阈值:{rule['threshold']}"
            else:
                rule_text += f"时延:{rule['time_threshold']}ms, 容差:{rule['tolerance']}ms"

            # 添加列信息
            col_info = []
            for filename, columns in rule['columns'].items():
                col_info.append(f"{filename}:{','.join(columns)}")
            rule_text += f" ({'; '.join(col_info)})"

            self.rules_listbox.insert(tk.END, rule_text)

    def import_analysis_rules_template(self):
        """导入分析规则模板"""
        file_path = filedialog.askopenfilename(
            title="导入分析规则模板",
            filetypes=[("XML文件", "*.xml"), ("所有文件", "*.*")]
        )

        if not file_path:
            return

        try:
            # 解析XML文件
            tree = ET.parse(file_path)
            root = tree.getroot()

            # 验证根元素
            if root.tag != "AnalysisRules":
                raise ValueError("无效的分析规则文件格式")

            imported_rules = []
            imported_count = 0

            # 解析每个规则
            for rule_elem in root.findall("Rule"):
                rule_config = {}

                # 获取规则类型
                rule_type = rule_elem.get("type")
                if rule_type not in ["生效标识类", "定时器类"]:
                    continue

                rule_config['type'] = rule_type

                # 解析参数
                params_elem = rule_elem.find("Parameters")
                if params_elem is None:
                    continue

                if rule_type == "生效标识类":
                    rule_config.update({
                        'active_value': params_elem.find("ActiveValue").text if params_elem.find("ActiveValue") is not None else "1",
                        'inactive_value': params_elem.find("InactiveValue").text if params_elem.find("InactiveValue") is not None else "0",
                        'threshold': float(params_elem.find("Threshold").text) if params_elem.find("Threshold") is not None else 0.8
                    })
                else:  # 定时器类
                    rule_config.update({
                        'time_threshold': int(params_elem.find("TimeThreshold").text) if params_elem.find("TimeThreshold") is not None else 1000,
                        'tolerance': int(params_elem.find("Tolerance").text) if params_elem.find("Tolerance") is not None else 50,
                        'unit': params_elem.find("Unit").text if params_elem.find("Unit") is not None else "毫秒"
                    })

                # 解析文件列映射
                columns_config = {}
                file_columns_elem = rule_elem.find("FileColumns")
                if file_columns_elem is not None:
                    for file_elem in file_columns_elem.findall("File"):
                        filename = file_elem.get("name")
                        columns = []
                        for col_elem in file_elem.findall("Column"):
                            columns.append(col_elem.text)
                        if filename and columns:
                            columns_config[filename] = columns

                rule_config['columns'] = columns_config
                imported_rules.append(rule_config)
                imported_count += 1

            if imported_count == 0:
                messagebox.showwarning("警告", "文件中没有找到有效的分析规则")
                return

            # 询问用户如何导入
            if self.analysis_rules:
                choice = messagebox.askyesnocancel("导入选项", 
                    f"找到 {imported_count} 个规则。是否清空现有规则后再导入？\n\n"
                    f"点击'是'：清空现有规则后导入\n"
                    f"点击'否'：追加到现有规则\n"
                    f"点击'取消'：取消导入")
                
                if choice is None:  # 取消
                    return
                elif choice:  # 清空后导入
                    self.analysis_rules.clear()
                    self.analysis_rules.extend(imported_rules)
                else:  # 追加导入
                    self.analysis_rules.extend(imported_rules)
            else:
                # 没有现有规则，直接导入
                self.analysis_rules.extend(imported_rules)

            self.update_rules_display()
            self.status_var.set(f"成功导入 {imported_count} 个分析规则")
            messagebox.showinfo("导入成功", f"成功导入 {imported_count} 个分析规则")

        except Exception as e:
            messagebox.showerror("导入失败", f"导入分析规则时出错:\n{str(e)}")
            self.status_var.set("导入失败")

    def export_analysis_rules_template(self):
        """导出分析规则模板为XML格式"""
        if not self.analysis_rules:
            messagebox.showwarning("警告", "没有可导出的分析规则")
            return

        # 选择保存路径
        file_path = filedialog.asksaveasfilename(
            title="导出分析规则模板",
            defaultextension=".xml",
            filetypes=[("XML文件", "*.xml"), ("所有文件", "*.*")]
        )

        if not file_path:
            return

        try:
            # 创建XML根元素
            root = ET.Element("AnalysisRules")
            root.set("version", "1.0")
            root.set("tool", "P3特性生效分析工具")
            
            # 添加创建时间信息
            import datetime
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            root.set("created", timestamp)
            
            # 添加规则数量信息
            root.set("rule_count", str(len(self.analysis_rules)))

            # 为每个规则创建XML元素
            for i, rule in enumerate(self.analysis_rules):
                rule_element = ET.SubElement(root, "Rule")
                rule_element.set("id", str(i + 1))
                rule_element.set("type", rule['type'])

                # 添加规则参数
                params_element = ET.SubElement(rule_element, "Parameters")
                
                if rule['type'] == "生效标识类":
                    ET.SubElement(params_element, "ActiveValue").text = str(rule['active_value'])
                    ET.SubElement(params_element, "InactiveValue").text = str(rule['inactive_value'])
                    ET.SubElement(params_element, "Threshold").text = str(rule['threshold'])
                else:  # 定时器类
                    ET.SubElement(params_element, "TimeThreshold").text = str(rule['time_threshold'])
                    ET.SubElement(params_element, "Tolerance").text = str(rule['tolerance'])
                    ET.SubElement(params_element, "Unit").text = rule['unit']

                # 添加文件列映射
                columns_element = ET.SubElement(rule_element, "FileColumns")
                for filename, cols in rule['columns'].items():
                    file_element = ET.SubElement(columns_element, "File")
                    file_element.set("name", filename)
                    for col in cols:
                        ET.SubElement(file_element, "Column").text = col

            # 美化XML格式
            rough_string = ET.tostring(root, encoding='utf-8')
            reparsed = minidom.parseString(rough_string)
            pretty_xml = reparsed.toprettyxml(indent="  ", encoding='utf-8')

            # 保存文件
            with open(file_path, 'wb') as f:
                f.write(pretty_xml)

            self.status_var.set(f"分析规则模板已导出到: {file_path}")
            messagebox.showinfo("导出成功", f"分析规则模板已成功导出到:\n{file_path}")

        except Exception as e:
            messagebox.showerror("导出失败", f"导出分析规则模板时出错:\n{str(e)}")
            self.status_var.set("导出失败")

    def analyze_data(self):
        """执行数据分析"""
        if not self.analysis_rules:
            messagebox.showwarning("警告", "请先添加分析规则")
            return

        if not self.selected_columns:
            messagebox.showwarning("警告", "请先选择要分析的列")
            return

        self.status_var.set("正在分析数据...")
        self.root.update()

        try:
            # 清空分析结果标签页
            for widget in self.result_frame.winfo_children():
                widget.destroy()

            # 创建分析结果表格
            columns = ["规则类型", "文件", "列名", "分析结果", "详细信息", "状态"]
            result_tree = ttk.Treeview(self.result_frame, columns=columns, show="headings", height=20)

            for col in columns:
                result_tree.heading(col, text=col)
                result_tree.column(col, width=120)

            # 执行每个分析规则
            all_results = []

            for rule in self.analysis_rules:
                if rule['type'] == "生效标识类":
                    results = self.analyze_flag_rule(rule)
                else:
                    results = self.analyze_timer_rule(rule)

                all_results.extend(results)

            # 显示分析结果
            for result in all_results:
                result_tree.insert("", "end", values=(
                    result['rule_type'],
                    result['filename'],
                    result['column'],
                    result['result'],
                    result['details'],
                    result['status']
                ))

            # 添加滚动条
            scrollbar_y = ttk.Scrollbar(self.result_frame, orient=tk.VERTICAL, command=result_tree.yview)
            scrollbar_x = ttk.Scrollbar(self.result_frame, orient=tk.HORIZONTAL, command=result_tree.xview)
            result_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

            result_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
            scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)

            # 切换到分析结果标签页
            self.notebook.select(1)
            self.status_var.set(f"分析完成，共处理 {len(all_results)} 个分析项")

        except Exception as e:
            messagebox.showerror("错误", f"分析失败: {str(e)}")
            self.status_var.set("分析失败")



    def analyze_flag_rule(self, rule):
        """分析生效flag标识类规则"""
        results = []

        for filename, columns in rule['columns'].items():
            if filename not in self.file_data:
                continue

            df = self.file_data[filename]
            active_value = rule['active_value']
            inactive_value = rule['inactive_value']
            threshold = rule['threshold']

            for column in columns:
                if column not in df.columns:
                    continue

                try:
                    series = df[column].astype(str)
                    active_count = (series == active_value).sum()
                    inactive_count = (series == inactive_value).sum()
                    total_count = len(series)

                    if total_count > 0:
                        active_ratio = active_count / total_count
                        if active_ratio >= threshold:
                            status = "✓ 通过"
                            result_text = f"生效比例: {active_ratio:.1%}"
                        else:
                            status = "⚠ 警告"
                            result_text = f"生效比例不足: {active_ratio:.1%}"
                    else:
                        status = "❌ 错误"
                        result_text = "无数据"

                    # 在第三个标签页显示每个数据点的详细状态
                    self.display_data_points_in_table(filename, column, series, active_value, inactive_value)

                    results.append({
                        'rule_type': '生效标识',
                        'filename': filename,
                        'column': column,
                        'result': result_text,
                        'details': f"生效值:{active_value}, 失效值:{inactive_value}",
                        'status': status
                    })

                except Exception as e:
                    results.append({
                        'rule_type': '生效标识',
                        'filename': filename,
                        'column': column,
                        'result': '分析错误',
                        'details': str(e),
                        'status': '❌ 错误'
                    })

        return results

    def display_data_points_in_table(self, filename, column, series, active_value, inactive_value):
        """在第三个标签页中显示每个数据点的状态"""
        # 清空表格
        for item in self.result_table_tree.get_children():
            self.result_table_tree.delete(item)

        # 设置表格列
        columns = ["序号", "文件", "字段名", "数据值", "状态", "时间戳"]
        self.result_table_tree["columns"] = columns

        # 设置列标题
        for col in columns:
            self.result_table_tree.heading(col, text=col)
            self.result_table_tree.column(col, width=100)

        # 配置字体颜色标签
        self.result_table_tree.tag_configure('active', foreground='green')
        self.result_table_tree.tag_configure('inactive', foreground='black')
        self.result_table_tree.tag_configure('unknown', foreground='gray')

        # 添加每个数据点
        for i, value in enumerate(series):
            # 判断状态
            if value == active_value:
                status = "生效"
                tag = 'active'  # 绿色
            elif value == inactive_value:
                status = "未生效"
                tag = 'inactive'  # 黑色
            else:
                status = "未知"
                tag = 'unknown'  # 灰色

            # 添加时间戳
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S")

            # 插入数据行
            self.result_table_tree.insert("", "end", values=(
                i + 1,  # 序号
                filename,
                column,
                value,
                status,
                timestamp
            ), tags=(tag,))

        # 切换到第三个标签页
        self.notebook.select(2)

    def analyze_timer_rule(self, rule):
        """分析时延定时器类规则"""
        results = []

        for filename, columns in rule['columns'].items():
            if filename not in self.file_data:
                continue

            df = self.file_data[filename]
            time_threshold = rule['time_threshold']
            tolerance = rule['tolerance']

            for column in columns:
                if column not in df.columns:
                    continue

                try:
                    # 尝试将列转换为数值类型（时间数据）
                    series = pd.to_numeric(df[column], errors='coerce')
                    valid_times = series.dropna()

                    if len(valid_times) > 0:
                        avg_time = valid_times.mean()
                        min_time = valid_times.min()
                        max_time = valid_times.max()

                        if abs(avg_time - time_threshold) <= tolerance:
                            status = "✓ 通过"
                            result_text = f"平均时延: {avg_time:.1f}ms"
                        else:
                            status = "⚠ 超时"
                            result_text = f"平均时延: {avg_time:.1f}ms"

                        details = f"范围: {min_time:.1f}-{max_time:.1f}ms"
                    else:
                        status = "❌ 错误"
                        result_text = "无效时间数据"
                        details = "无法解析时间数据"

                    results.append({
                        'rule_type': '定时器类',
                        'filename': filename,
                        'column': column,
                        'result': result_text,
                        'details': details,
                        'status': status
                    })

                except Exception as e:
                    results.append({
                        'rule_type': '定时器类',
                        'filename': filename,
                        'column': column,
                        'result': '分析错误',
                        'details': str(e),
                        'status': '❌ 错误'
                    })

        return results

    def detect_file_encoding(self, file_path):
        """自动检测文件编码"""
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read()
                result = chardet.detect(raw_data)
                return result['encoding'] if result['confidence'] > 0.7 else 'utf-8'
        except:
            return 'utf-8'

    def read_csv_with_fallback(self, file_path):
        """使用多种方法尝试读取CSV文件"""
        encoding = self.detect_file_encoding(file_path)

        attempts = [
            {'encoding': encoding, 'delimiter': ','},
            {'encoding': 'utf-8', 'delimiter': ','},
            {'encoding': 'gbk', 'delimiter': ','},
            {'encoding': encoding, 'delimiter': ';'},
            {'encoding': encoding, 'delimiter': '\t'},
        ]

        for attempt in attempts:
            try:
                df = pd.read_csv(file_path, encoding=attempt['encoding'],
                                 delimiter=attempt['delimiter'], on_bad_lines='skip', engine='python')
                if len(df) > 0:
                    return df
            except:
                continue

        # 最后尝试宽松读取
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            lines = [line for line in content.split('\n') if line.strip()]
            if lines:
                return pd.read_csv(StringIO('\n'.join(lines)), engine='python')
        except Exception as e:
            raise ValueError(f"无法读取文件: {str(e)}")

        raise ValueError("无法读取文件")

    def open_csv_files(self):
        """打开CSV文件"""
        file_paths = filedialog.askopenfilenames(
            title="选择CSV文件",
            filetypes=[("CSV文件", "*.csv"), ("所有文件", "*.*")]
        )

        if file_paths:
            new_files_count = 0
            failed_files = []

            for file_path in file_paths:
                if file_path not in self.current_files:
                    try:
                        df = self.read_csv_with_fallback(file_path)
                        filename = os.path.basename(file_path)
                        self.file_data[filename] = df
                        self.current_files.append(file_path)
                        self.file_listbox.insert(tk.END, f"{filename} ({len(df)}行, {len(df.columns)}列)")
                        new_files_count += 1
                    except Exception as e:
                        failed_files.append(f"{os.path.basename(file_path)}: {str(e)}")

            if new_files_count > 0:
                self.status_var.set(f"成功打开 {new_files_count} 个文件")
                if new_files_count == 1:
                    # 自动选择第一个文件
                    self.file_listbox.selection_set(0)

            if failed_files:
                error_msg = "以下文件打开失败:\n" + "\n".join(failed_files[:3])
                if len(failed_files) > 3:
                    error_msg += f"\n... 还有 {len(failed_files) - 3} 个文件失败"
                messagebox.showerror("打开文件失败", error_msg)

    def reload_files(self):
        """重新加载文件"""
        if not self.current_files:
            messagebox.showwarning("警告", "没有打开的文件")
            return

        result = messagebox.askyesno("确认", "确定要重新加载所有文件吗？")
        if result:
            old_files = self.current_files.copy()
            self.file_data.clear()
            self.current_files.clear()
            self.selected_columns.clear()
            self.file_listbox.delete(0, tk.END)
            self.selected_cols_listbox.delete(0, tk.END)
            self.clear_data_table()

            for file_path in old_files:
                try:
                    df = self.read_csv_with_fallback(file_path)
                    filename = os.path.basename(file_path)
                    self.file_data[filename] = df
                    self.current_files.append(file_path)
                    self.file_listbox.insert(tk.END, f"{filename} ({len(df)}行, {len(df.columns)}列)")
                except Exception as e:
                    messagebox.showerror("错误", f"重新加载失败: {str(e)}")

            self.status_var.set("文件重新加载完成")

    def select_columns(self):
        """选择要观测的列"""
        selected_indices = self.file_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("警告", "请先选择一个文件")
            return

        index = selected_indices[0]
        filename = self.file_listbox.get(index).split(' (')[0]
        df = self.file_data[filename]

        select_window = tk.Toplevel(self.root)
        select_window.title(f"选择列 - {filename}")
        select_window.geometry("350x400")
        select_window.configure(bg='#f0f0f0')
        select_window.transient(self.root)
        select_window.grab_set()

        # 列选择区域
        col_frame = tk.LabelFrame(select_window, text="选择要分析的列", font=('Arial', 9, 'bold'),
                                  bg='#ffffff', padx=12, pady=12)
        col_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        columns = list(df.columns)
        col_listbox = tk.Listbox(col_frame, selectmode=tk.MULTIPLE, font=('Arial', 9),
                                 bg='#f8f9fa', relief=tk.SUNKEN, bd=1)

        for col in columns:
            col_listbox.insert(tk.END, col)

        col_scrollbar = tk.Scrollbar(col_frame, orient=tk.VERTICAL, command=col_listbox.yview)
        col_listbox.config(yscrollcommand=col_scrollbar.set)

        col_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        col_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 按钮区域
        btn_frame = tk.Frame(select_window, bg='#f0f0f0')
        btn_frame.pack(fill=tk.X, padx=8, pady=8)

        def select_all():
            """全选所有列"""
            col_listbox.selection_set(0, tk.END)

        def clear_selection():
            """清空选择"""
            col_listbox.selection_clear(0, tk.END)

        def confirm_selection():
            """确认选择"""
            selected_indices = col_listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("警告", "请至少选择一列")
                return

            selected_cols = [columns[i] for i in selected_indices]
            self.selected_columns[filename] = selected_cols
            self.update_selected_columns_list()
            select_window.destroy()
            self.status_var.set(f"已为 {filename} 选择 {len(selected_cols)} 个列")
            self.show_data()  # 自动显示数据

        def cancel_selection():
            """取消选择"""
            select_window.destroy()

        # 按钮样式
        btn_style = {'fg': 'white', 'font': ('Arial', 8), 'relief': tk.FLAT, 'padx': 8, 'pady': 4}

        tk.Button(btn_frame, text="全选", command=select_all, bg='#3498db', **btn_style).pack(side=tk.LEFT, padx=(0, 3))
        tk.Button(btn_frame, text="清空", command=clear_selection, bg='#3498db', **btn_style).pack(side=tk.LEFT,
                                                                                                   padx=(0, 3))
        tk.Button(btn_frame, text="确认选择", command=confirm_selection, bg='#2ecc71', **btn_style).pack(side=tk.LEFT,
                                                                                                         padx=(0, 3))
        tk.Button(btn_frame, text="取消", command=cancel_selection, bg='#e74c3c', **btn_style).pack(side=tk.LEFT,
                                                                                                    padx=(0, 3))

        # 默认选择前3列
        if len(columns) > 0:
            col_listbox.selection_set(0, min(2, len(columns) - 1))

    def delete_selected_columns(self):
        """删除选中的字段"""
        if not self.selected_columns:
            messagebox.showwarning("警告", "没有可删除的字段")
            return

        # 获取选中的列表项
        selection = self.selected_cols_listbox.curselection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要删除的字段")
            return

        index = selection[0]
        selected_text = self.selected_cols_listbox.get(index)

        # 解析选中的文本格式："文件名: 列1,列2,列3"
        if ':' in selected_text:
            filename = selected_text.split(':')[0].strip()
            if filename in self.selected_columns:
                # 确认删除
                result = messagebox.askyesno("确认删除", f"确定要删除 {filename} 的所有选中字段吗？")
                if result:
                    # 从字典中删除
                    del self.selected_columns[filename]
                    # 更新显示
                    self.update_selected_columns_list()
                    # 刷新数据表格显示
                    self.show_data()
                    # 更新分析规则显示（如果有的话）
                    if hasattr(self, 'update_rules_display'):
                        self.update_rules_display()
                    self.status_var.set(f"已删除 {filename} 的选中字段")
        else:
            messagebox.showwarning("警告", "无法解析选中的字段信息")

    def update_selected_columns_list(self):
        """更新已选中列的列表显示"""
        self.selected_cols_listbox.delete(0, tk.END)

        for filename, columns in self.selected_columns.items():
            if columns:
                display_text = f"{filename}: {', '.join(columns)}"
                self.selected_cols_listbox.insert(tk.END, display_text)

    def clear_data_table(self):
        """清空数据表格"""
        for item in self.data_tree.get_children():
            self.data_tree.delete(item)
        self.data_tree["columns"] = []

    def show_data(self):
        """显示选中的数据"""
        if not self.selected_columns:
            return

        self.clear_data_table()
        self.status_var.set("正在加载数据...")
        self.root.update()

        try:
            all_data = []
            for filename, columns in self.selected_columns.items():
                if filename in self.file_data:
                    df = self.file_data[filename][columns].copy()
                    df.insert(0, '数据来源', filename)
                    all_data.append(df)

            if all_data:
                combined_df = pd.concat(all_data, ignore_index=True)
                self.display_data_table(combined_df)

            self.status_var.set("数据加载完成")
        except Exception as e:
            messagebox.showerror("错误", f"加载数据失败: {str(e)}")
            self.status_var.set("数据加载失败")

    def display_data_table(self, df):
        """在表格中显示数据"""
        self.clear_data_table()

        # 设置列
        columns = list(df.columns)
        self.data_tree["columns"] = columns

        # 设置列标题
        for col in columns:
            self.data_tree.heading(col, text=col)
            self.data_tree.column(col, width=100)

        # 配置字体颜色标签
        self.data_tree.tag_configure('switch_on', foreground='green')
        self.data_tree.tag_configure('switch_off', foreground='black')

        # 添加数据（限制显示前500行）
        for i, row in df.head(500).iterrows():
            values = [str(x) if pd.notna(x) else "" for x in row]
            item = self.data_tree.insert("", "end", values=values)

            # 应用字体颜色标注
            #self.apply_color_coding(item, values, i)


# 运行程序
if __name__ == "__main__":
    root = tk.Tk()
    app = P3FerAnalyzer(root)
    root.mainloop()