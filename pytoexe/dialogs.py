import os
import platform
import sys
from pathlib import Path

_FALLBACK_HINT = {
    "python": "只能选择 Python 脚本（*.py / *.pyw）",
    "project": "请选择 Python 脚本（*.py / *.pyw）或包含 main.py 的项目压缩包（*.zip）",
    "icon": "只能选择图标文件（*.ico）",
    "json": "只能选择 JSON 配置文件（*.json）",
    "cert": "只能选择证书文件（*.pfx / *.p12）",
}


def _get_tk():
    """延迟加载 tkinter，避免在没有图形界面的环境下导入即崩溃。"""
    try:
        from tkinter import Tk

        root = Tk()
        root.withdraw()
        if platform.system() == "Windows":
            try:
                root.iconbitmap(str(Path(__file__).parent / "web" / "favicon.ico"))
            except Exception:
                pass
        root.wm_attributes("-topmost", 1)
        return root
    except Exception as e:  # pragma: no cover - 仅在没有 tk 的环境触发
        raise RuntimeError(
            "无法打开文件选择对话框：当前环境缺少可用的 Tk 图形库。\n"
            "Linux 请执行 sudo apt install python3-tk，或直接在输入框中手动填写路径。\n"
            "原始错误：{}".format(e)
        )


def _file_types(file_type):
    if file_type == "python":
        return [("Python 脚本", "*.py *.pyw"), ("所有文件", "*")]
    if file_type == "project":
        return [("Python 脚本或项目压缩包", "*.py *.pyw *.zip"), ("所有文件", "*")]
    if file_type == "icon":
        return [("图标文件", "*.ico"), ("所有文件", "*")]
    if file_type == "json":
        return [("JSON 配置文件", "*.json"), ("所有文件", "*")]
    if file_type == "cert":
        return [("代码签名证书", "*.pfx *.p12"), ("所有文件", "*")]
    return [("所有文件", "*")]


def ask_file(file_type):
    """让用户选择一个文件。"""
    root = _get_tk()
    try:
        from tkinter.filedialog import askopenfilename

        file_path = askopenfilename(title="选择文件", filetypes=_file_types(file_type))
        root.update()
    finally:
        root.destroy()

    return file_path if file_path else None


def ask_files():
    """让用户选择多个文件。"""
    root = _get_tk()
    try:
        from tkinter.filedialog import askopenfilenames

        file_paths = askopenfilenames(title="选择文件（可多选）")
        root.update()
    finally:
        root.destroy()

    return list(file_paths) if file_paths else None


def ask_folder():
    """让用户选择一个文件夹。"""
    root = _get_tk()
    try:
        from tkinter.filedialog import askdirectory

        folder = askdirectory(title="选择文件夹")
        root.update()
    finally:
        root.destroy()

    return folder if folder else None


def ask_file_save_location(file_type):
    """让用户选择保存位置。"""
    root = _get_tk()
    try:
        from tkinter.filedialog import asksaveasfilename

        if file_type == "json":
            file_types = _file_types("json")
        elif file_type == "script":
            extension = "bat" if os.name == "nt" else "sh"
            file_types = [("脚本文件", "*.{}".format(extension)), ("所有文件", "*")]
        else:
            file_types = [("所有文件", "*")]

        file_path = asksaveasfilename(title="选择保存位置", filetypes=file_types)
        root.update()
    finally:
        root.destroy()

    if file_path:
        if file_type == "json" and not file_path.endswith(".json"):
            return file_path + ".json"
        return file_path
    return None


def message_box(title, message):
    """在没有浏览器窗口时用系统弹窗提示错误。"""
    try:
        import tkinter.messagebox as mb

        root = _get_tk()
        mb.showerror(title, message)
        root.destroy()
    except Exception:
        print("[{}] {}".format(title, message), file=sys.stderr)
