"""把内置打包引擎 pexe / pip 的英文报错翻译成中文，并定位出错位置。"""

from __future__ import annotations

import re
from typing import Dict, List, Optional


def _find_location(output: str) -> Optional[Dict[str, str]]:
    """从 traceback 中找出最后一个业务代码位置。"""
    pattern = re.compile(r'File "([^"]+)", line (\d+)(?:, in (.+))?')
    matches = pattern.findall(output or "")
    for path, line, func in reversed(matches):
        if "pexe" in path or "site-packages" in path or "importlib" in path:
            continue
        return {"file": path, "line": line, "function": (func or "").strip()}
    if matches:
        path, line, func = matches[-1]
        return {"file": path, "line": line, "function": (func or "").strip()}
    return None


def _extract_module(output: str) -> Optional[str]:
    match = re.search(r"No module named '([^']+)'", output or "")
    if match:
        return match.group(1)
    return None


def _first_error_line(output: str) -> str:
    for line in (output or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("ERROR:") or stripped.startswith("error:"):
            return stripped
    for line in reversed((output or "").splitlines()):
        if line.strip():
            return line.strip()
    return ""


def diagnose(output: str, exit_code: int = 1, extra: Optional[str] = None) -> Dict[str, object]:
    """分析打包日志，返回中文诊断结果。"""
    text = output or ""
    location = _find_location(text)
    if location is None:
        match = re.search(r"Syntax error in (.+)", text)
        if match:
            location = {"file": match.group(1).strip(), "line": "", "function": ""}
    issues: List[Dict[str, str]] = []

    def add(title: str, reason: str, suggestion: str, raw: str = ""):
        issues.append(
            {
                "title": title,
                "reason": reason,
                "suggestion": suggestion,
                "raw": raw or _first_error_line(text),
            }
        )

    if "unrecognized arguments" in text or "error: the following arguments are required" in text:
        add(
            "打包参数不被识别",
            "内置引擎 pexe 读不懂某条打包参数，通常是高级选项里手工填了引擎不支持的写法，或者参数值里带了空格/引号。",
            "① 到「高级」把手工追加的参数先清空，只用界面上的开关；② 参数值里带空格时用英文引号包起来；③ 重新执行一次打包看日志里的“执行的命令”一行，确认没有重复的程序名。",
        )

    module = _extract_module(text)
    if module:
        add(
            "缺少 Python 模块：{}".format(module),
            "打包时找不到模块 “{}”，通常是没有在打包环境里安装，或者这个模块是动态导入/局部导入，内置引擎 pexe 没有自动发现。".format(module),
            "① 在「打包环境」里安装该模块（或先用「检测依赖」功能）；② 在「高级 → 隐藏导入」里加入 {}；③ 确认脚本里没有拼写错误。".format(module),
        )

    if re.search(r"DLL load failed", text, re.IGNORECASE):
        add(
            "动态链接库（DLL）加载失败",
            "程序运行需要的 C 扩展库没有被正确打包，常见于 numpy / PyQt / opencv / 数据库驱动等带二进制的库，或者位数（32/64 位）不匹配。",
            "确认打包用的 Python 与依赖都是同一架构；在「高级」里加上 --collect-binaries 对应库；升级该库到支持当前 Python 的版本。",
        )

    if re.search(r"WinError 193|not a valid Win32 application", text):
        add(
            "程序位数不匹配",
            "生成的可执行文件与依赖的 DLL 位数不一致（32 位程序加载了 64 位 DLL，或反过来）。",
            "使用同一份 Python 环境重新打包（推荐直接用 pytoexe 的内置虚拟环境），不要混用 32/64 位的依赖。",
        )

    if re.search(r"PermissionError|Access is denied|Errno 13|权限", text):
        add(
            "没有写入权限",
            "打包过程需要写入输出目录或临时目录，但当前账户没有权限，或者文件被杀毒软件/安全软件占用。",
            "换一个可写的输出目录（不要放在 C:\\Program Files 或 C:\\Windows）；关闭正在占用该文件的程序；必要时以管理员身份运行。",
        )

    if re.search(r"FileNotFoundError|No such file or directory|Errno 2", text):
        add(
            "找不到文件",
            "命令里引用的脚本、图标、附加文件或证书路径不存在，或者使用了相对路径但工作目录不对。",
            "检查「脚本位置」「图标」「附加文件」里的路径是否真实存在，建议使用绝对路径后重新打包。",
        )

    if re.search(r"RecursionError|maximum recursion depth exceeded", text):
        add(
            "递归层数超限",
            "代码或依赖在导入阶段递归过深，内置引擎 pexe 分析模块时触发了 Python 的递归上限。",
            "在「设置」里打开「提高递归上限」，然后重新打包；如果仍然报错，检查代码里是否有循环导入。",
        )

    if re.search(r"SyntaxError|IndentationError", text):
        add(
            "脚本语法错误",
            "Python 在解析源码时失败，通常是缩进、括号、中文标点或 Python 版本不兼容的语法导致的。",
            "根据上面给出的文件名和行号修正代码；确认脚本能在当前 Python 版本下直接运行：python 你的脚本.py",
        )

    if re.search(r"UnicodeDecodeError|UnicodeEncodeError|gbk.*codec|utf-8.*codec", text):
        add(
            "编码问题",
            "读取源码或数据文件时使用了错误的编码，Windows 默认 GBK 时最容易出现。",
            "在读写文件时显式指定 encoding='utf-8'，或在脚本开头加上 # -*- coding: utf-8 -*-。",
        )

    if re.search(r"pkg_resources", text):
        add(
            "缺少 pkg_resources（setuptools）",
            "新版 setuptools 已经移除了 pkg_resources，部分打包钩子和老库仍然依赖它。",
            "pytoexe 会自动安装 setuptools<81；也可以手动执行：pip install \"setuptools<81\"。",
        )

    if re.search(r"Failed to execute script|Failed to run script", text):
        add(
            "打包成功但程序启动即退出",
            "可执行文件已经生成，但运行时缺少隐藏导入、数据文件或运行库，导致入口脚本执行失败。",
            "查看弹窗里的具体异常；用 --hidden-import 补上缺失模块；把程序运行需要的数据文件加到「附加文件」。",
        )

    if re.search(r"MemoryError|out of memory|内存不足", text, re.IGNORECASE):
        add(
            "内存不足",
            "打包过程占用内存较大（尤其是大型科学计算/深度学习项目），当前可用内存不够。",
            "关闭其他占用内存的程序；改用 --onefile 之外的 --onedir 模式分步打包；增加虚拟内存。",
        )

    if re.search(r"UPX|upx", text) and re.search(r"not found|failed|error", text, re.IGNORECASE):
        add(
            "UPX 压缩工具异常",
            "启用了 UPX 压缩，但本机没有安装 upx，或者 upx 与当前系统不兼容，导致压缩失败。",
            "在「高级 → UPX 目录」留空，或关闭 UPX 压缩（勾选 --noupx）后重新打包。",
        )

    if re.search(r"Tcl|tkinter|Tk data", text) and re.search(r"error|cannot|not found", text, re.IGNORECASE):
        add(
            "Tkinter / Tcl 资源缺失",
            "使用了 tkinter 界面，但打包环境里缺少 Tcl/Tk 运行库（多见于精简版 Python 或 Linux 缺少 python3-tk）。",
            "使用官方完整版 Python；Linux 执行 sudo apt install python3-tk；然后清空环境重新打包。",
        )

    if not issues:
        add(
            "打包失败",
            "打包引擎 pexe 返回了非零退出码，日志里没有匹配到已知的错误类型。",
            "把下面的原始日志发出来即可定位；常见原因是依赖缺失、路径含中文/空格、杀毒软件拦截或 Python 位数不匹配。",
        )

    title = issues[0]["title"]
    summary = issues[0]["reason"]

    return {
        "ok": False,
        "exitCode": exit_code,
        "title": title,
        "summary": summary,
        "location": location,
        "issues": issues,
        "hint": "以上为自动诊断结果，按建议处理后重新打包即可。",
        "raw": text[-4000:],
        "extra": extra or "",
    }


def friendly_exception(exc: Exception, stage: str = "") -> Dict[str, object]:
    """把 Python 异常转成中文诊断结构。"""
    message = str(exc) or exc.__class__.__name__
    title = "{}失败".format(stage) if stage else "操作失败"
    reason = message
    suggestion = "请根据上面的信息检查后重试。"

    if isinstance(exc, PermissionError):
        title = "{}失败：没有写入权限".format(stage) if stage else "没有写入权限"
        suggestion = "换一个可写目录，或关闭占用文件的程序后重试。"
    elif isinstance(exc, FileNotFoundError):
        title = "{}失败：找不到文件".format(stage) if stage else "找不到文件"
        suggestion = "检查路径是否正确，建议使用绝对路径。"
    elif isinstance(exc, TimeoutError):
        title = "{}超时".format(stage) if stage else "操作超时"
        suggestion = "网络较慢或依赖体积较大，请重试；也可以换用国内镜像源。"
    elif "venv" in message.lower():
        suggestion = "确认当前 Python 自带 venv 模块（Linux 需安装 python3-venv），或换一个 Python 解释器。"

    return {
        "ok": False,
        "exitCode": 1,
        "title": title,
        "summary": reason,
        "location": None,
        "issues": [
            {
                "title": title,
                "reason": reason,
                "suggestion": suggestion,
                "raw": message,
            }
        ],
        "hint": "以上为自动诊断结果。",
        "raw": message,
        "extra": stage,
    }
