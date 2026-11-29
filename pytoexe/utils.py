from __future__ import print_function

import io
import os
import platform
import re
import socket
import sys
from pathlib import Path


class ForwardToFunctionStream(io.TextIOBase):
    """把写入内容转发到指定函数（用于把日志推送到前端输出区）。"""

    def __init__(self, output_function=print):
        self.output_function = output_function

    def write(self, string):
        self.output_function(string)
        return len(string)


def open_output_in_explorer(output_directory, input_filename, is_one_file):
    """在系统文件管理器中打开输出目录（Windows 下会选中生成的程序）。"""
    folder_directory = os.path.abspath(output_directory)
    if not os.path.isdir(folder_directory):
        return False

    if platform.system() == "Windows":
        target_name = Path(input_filename).stem + (".exe" if is_one_file else "")
        target_path = Path(folder_directory) / target_name
        if target_path.exists():
            os.popen('explorer /select,"{}"'.format(target_path))
        else:
            os.startfile(folder_directory, "explore")  # type: ignore[attr-defined]
    elif platform.system() == "Linux":
        os.system('xdg-open "{}" &'.format(folder_directory))
    elif platform.system() == "Darwin":
        os.system('open "{}"'.format(folder_directory))
    else:
        return False
    return True


def get_port():
    """获取一个空闲端口。"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("localhost", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def human_size(num_bytes):
    """把字节数格式化成易读的大小。"""
    try:
        num_bytes = float(num_bytes)
    except (TypeError, ValueError):
        return str(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(num_bytes) < 1024.0:
            return "{:.1f} {}".format(num_bytes, unit) if unit != "B" else "{} B".format(int(num_bytes))
        num_bytes /= 1024.0
    return "{:.1f} PB".format(num_bytes)


def sanitize_filename(name, fallback="pytoexe"):
    """去掉文件名中的非法字符。"""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(name or "")).strip(" .")
    return cleaned or fallback


def get_warnings():
    """返回当前环境的中文提示（不阻断使用）。"""
    warnings = []

    try:
        if Path.cwd() == Path("C:/Windows/system32"):
            warnings.append(
                "当前工作目录是 C:\\Windows\\system32，默认输出目录会落在系统目录中。"
                "\n建议从其他目录启动 pytoexe，或在“设置”里修改输出目录。"
            )
    except Exception:
        pass

    if r"Packages\PythonSoftwareFoundation.Python." in sys.executable:
        warnings.append(
            "检测到你正在使用微软商店版 Python：{}"
            "\n微软商店版 Python 打包时容易出现 win32ctypes 相关错误，建议改用 python.org 官方安装包。".format(
                sys.executable
            )
        )

    if sys.version_info < (3, 8):
        warnings.append("当前 Python 版本为 {}，pytoexe 需要 Python 3.8 及以上版本。".format(sys.version.split()[0]))

    return warnings


def ensure_console_encoding():
    """避免中文在 CP1252/CP437 等控制台编码下抛出 UnicodeEncodeError。"""
    for stream in (sys.stdout, sys.stderr):
        encoding = getattr(stream, "encoding", None)
        if not encoding:
            continue
        try:
            "中文：测试".encode(encoding)
            continue
        except (UnicodeEncodeError, LookupError):
            pass
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(errors="replace")
        except Exception:
            pass
