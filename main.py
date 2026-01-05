# main.py
import tkinter as tk
import sys
#from app import P3FerAnalyzer
from apptest import P3FerAnalyzer


def setup_root() -> tk.Tk:
    root = tk.Tk()
    root.title("P3 特性生效分析工具")

    # 初始窗口大小
    root.geometry("1200x800")

    # 高 DPI 适配（mac / windows）
    try:
        if sys.platform.startswith("win"):
            root.tk.call("tk", "scaling", 1.5)
        elif sys.platform == "darwin":
            root.tk.call("tk", "scaling", 1.2)
    except Exception:
        pass

    return root


def main():
    root = setup_root()
    app = P3FerAnalyzer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
