"""依赖检测：静态扫描脚本目录中的 import，并把模块名映射到可安装的发行包名。"""

from __future__ import annotations

import ast
import os
import re
import sys
from functools import lru_cache
from typing import Dict, List, Optional, Set

# Python 3.8 没有 sys.stdlib_module_names，这里给一份兜底清单（Python 3.8 标准库顶层模块）
_STDLIB_38 = {
    "__future__", "_abc", "_ast", "_bisect", "_blake2", "_bootlocale", "_bz2", "_codecs", "_codecs_cn",
    "_codecs_hk", "_codecs_iso2022", "_codecs_jp", "_codecs_kr", "_codecs_tw", "_collections", "_compat_pickle",
    "_compression", "_contextvars", "_crypt", "_csv", "_ctypes", "_curses", "_datetime", "_dbm", "_decimal",
    "_dummy_thread", "_elementtree", "_functools", "_hashlib", "_heapq", "_imp", "_io", "_json", "_locale",
    "_lsprof", "_lzma", "_markupbase", "_md5", "_msi", "_multibytecodec", "_multiprocessing", "_opcode",
    "_operator", "_osx_support", "_pickle", "_posixshmem", "_posixsubprocess", "_py_abc", "_pydecimal",
    "_pyio", "_queue", "_random", "_sha1", "_sha256", "_sha3", "_sha512", "_signal", "_sitebuiltins",
    "_socket", "_sqlite3", "_sre", "_ssl", "_stat", "_statistics", "_string", "_strptime", "_struct",
    "_symtable", "_thread", "_threading_local", "_tkinter", "_tracemalloc", "_uuid", "_warnings", "_weakref",
    "_weakrefset", "_winapi", "abc", "aifc", "antigravity", "argparse", "array", "ast", "asynchat", "asyncio",
    "asyncore", "atexit", "audioop", "base64", "bdb", "binascii", "binhex", "bisect", "builtins", "bz2",
    "cProfile", "calendar", "cgi", "cgitb", "chunk", "cmath", "cmd", "code", "codecs", "codeop", "collections",
    "colorsys", "compileall", "concurrent", "configparser", "contextlib", "contextvars", "copy", "copyreg",
    "crypt", "csv", "ctypes", "curses", "dataclasses", "datetime", "dbm", "decimal", "difflib", "dis",
    "distutils", "doctest", "dummy_threading", "email", "encodings", "ensurepip", "enum", "errno", "faulthandler",
    "fcntl", "filecmp", "fileinput", "fnmatch", "formatter", "fractions", "ftplib", "functools", "gc", "getopt",
    "getpass", "gettext", "glob", "graphlib", "grp", "gzip", "hashlib", "heapq", "hmac", "html", "http",
    "idlelib", "imaplib", "imghdr", "imp", "importlib", "inspect", "io", "ipaddress", "itertools", "json",
    "keyword", "lib2to3", "linecache", "locale", "logging", "lzma", "mailbox", "mailcap", "marshal", "math",
    "mimetypes", "mmap", "modulefinder", "msilib", "msvcrt", "multiprocessing", "netrc", "nis", "nntplib",
    "nt", "ntpath", "nturl2path", "numbers", "opcode", "operator", "optparse", "os", "ossaudiodev", "parser",
    "pathlib", "pdb", "pickle", "pickletools", "pipes", "pkgutil", "platform", "plistlib", "poplib", "posix",
    "posixpath", "pprint", "profile", "pstats", "pty", "pwd", "py_compile", "pyclbr", "pydoc", "pydoc_data",
    "pyexpat", "queue", "quopri", "random", "re", "readline", "reprlib", "resource", "rlcompleter", "runpy",
    "sched", "secrets", "select", "selectors", "shelve", "shlex", "shutil", "signal", "site", "smtpd", "smtplib",
    "sndhdr", "socket", "socketserver", "spwd", "sqlite3", "sre_compile", "sre_constants", "sre_parse", "ssl",
    "stat", "statistics", "string", "stringprep", "struct", "subprocess", "sunau", "symbol", "symtable", "sys",
    "sysconfig", "syslog", "tabnanny", "tarfile", "telnetlib", "tempfile", "termios", "test", "textwrap",
    "threading", "time", "timeit", "tkinter", "token", "tokenize", "trace", "traceback", "tracemalloc", "tty",
    "turtle", "turtledemo", "types", "typing", "unicodedata", "unittest", "urllib", "uu", "uuid", "venv",
    "warnings", "wave", "weakref", "webbrowser", "winreg", "winsound", "wsgiref", "xdrlib", "xml", "xmlrpc",
    "zipapp", "zipfile", "zipimport", "zlib", "zoneinfo",
}

# 常见的 import 名 -> 发行包名（元数据缺失时的补充映射）
_KNOWN_DISTRIBUTIONS = {
    "PIL": "Pillow",
    "cv2": "opencv-python",
    "yaml": "PyYAML",
    "bs4": "beautifulsoup4",
    "sklearn": "scikit-learn",
    "skimage": "scikit-image",
    "Crypto": "pycryptodome",
    "Cryptodome": "pycryptodomex",
    "OpenSSL": "pyOpenSSL",
    "dateutil": "python-dateutil",
    "docx": "python-docx",
    "pptx": "python-pptx",
    "fitz": "PyMuPDF",
    "win32api": "pywin32",
    "win32con": "pywin32",
    "win32gui": "pywin32",
    "win32com": "pywin32",
    "pythoncom": "pywin32",
    "serial": "pyserial",
    "usb": "pyusb",
    "jwt": "PyJWT",
    "jose": "python-jose",
    "magic": "python-magic",
    "pkg_resources": "setuptools",
    "setuptools": "setuptools",
    "pytest": "pytest",
    "requests_toolbelt": "requests-toolbelt",
    "google": "protobuf",
    "grpc": "grpcio",
    "zmq": "pyzmq",
    "wx": "wxPython",
    "PyQt5": "PyQt5",
    "PyQt6": "PyQt6",
    "PySide2": "PySide2",
    "PySide6": "PySide6",
    "gi": "PyGObject",
    "pygame": "pygame",
    "numpy": "numpy",
    "pandas": "pandas",
    "matplotlib": "matplotlib",
    "scipy": "scipy",
    "moviepy": "moviepy",
    "imageio": "imageio",
    "sounddevice": "sounddevice",
    "pyaudio": "PyAudio",
    "pydub": "pydub",
    "mss": "mss",
    "pyautogui": "PyAutoGUI",
    "keyboard": "keyboard",
    "mouse": "mouse",
    "psutil": "psutil",
    "tabulate": "tabulate",
    "tqdm": "tqdm",
    "rich": "rich",
    "colorama": "colorama",
    "loguru": "loguru",
    "dotenv": "python-dotenv",
    "toml": "toml",
    "tomllib": "tomli; python_version<'3.11'",
    "tomli": "tomli",
    "ujson": "ujson",
    "orjson": "orjson",
    "lxml": "lxml",
    "html5lib": "html5lib",
    "markdown": "Markdown",
    "jinja2": "Jinja2",
    "werkzeug": "Werkzeug",
    "flask": "Flask",
    "django": "Django",
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "pydantic": "pydantic",
    "aiohttp": "aiohttp",
    "httpx": "httpx",
    "websockets": "websockets",
    "paramiko": "paramiko",
    "fabric": "fabric",
    "boto3": "boto3",
    "botocore": "botocore",
    "sqlalchemy": "SQLAlchemy",
    "pymysql": "PyMySQL",
    "psycopg2": "psycopg2-binary",
    "redis": "redis",
    "pymongo": "pymongo",
    "elasticsearch": "elasticsearch",
    "openpyxl": "openpyxl",
    "xlrd": "xlrd",
    "xlwt": "xlwt",
    "xlsxwriter": "XlsxWriter",
    "pyperclip": "pyperclip",
    "send2trash": "Send2Trash",
    "watchdog": "watchdog",
    "youtube_dl": "youtube-dl",
    "yt_dlp": "yt-dlp",
    "instaloader": "instaloader",
    "telethon": "telethon",
    "telebot": "pyTelegramBotAPI",
    "discord": "discord.py",
    "pytz": "pytz",
    "tzlocal": "tzlocal",
    "babel": "Babel",
    "chardet": "chardet",
    "charset_normalizer": "charset-normalizer",
    "certifi": "certifi",
    "idna": "idna",
    "urllib3": "urllib3",
    "six": "six",
    "attr": "attrs",
    "attrs": "attrs",
    "cattrs": "cattrs",
    "click": "click",
    "typer": "typer",
    "textual": "textual",
    "prompt_toolkit": "prompt_toolkit",
}

_IGNORED_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    "build", "dist", "output", "node_modules", "venv", ".venv", "env", ".env", "site-packages",
    "pytoexe_env", ".pytoexe",
}

_HEAVY_EXCLUDES = {"test", "tests", "idlelib", "tkinter.test", "unittest"}

# 只在特定平台存在的模块：跨平台打包时跳过，避免 pip 安装必然失败
PLATFORM_ONLY = {
    "win32api": "Windows", "win32con": "Windows", "win32gui": "Windows", "win32com": "Windows",
    "win32file": "Windows", "win32pipe": "Windows", "win32process": "Windows", "win32event": "Windows",
    "win32service": "Windows", "win32serviceutil": "Windows", "win32clipboard": "Windows",
    "pythoncom": "Windows", "pywintypes": "Windows", "winreg": "Windows", "_winapi": "Windows",
    "msvcrt": "Windows", "winsound": "Windows", "nt": "Windows",
    "AppKit": "Darwin", "Foundation": "Darwin", "Cocoa": "Darwin", "objc": "Darwin", "Quartz": "Darwin",
    "fcntl": "Linux", "pwd": "Linux", "grp": "Linux", "termios": "Linux", "tty": "Linux",
    "posix": "Linux", "resource": "Linux", "syslog": "Linux", "ossaudiodev": "Linux",
}



def stdlib_modules() -> Set[str]:
    names = getattr(sys, "stdlib_module_names", None)
    if names:
        return set(names)
    return set(_STDLIB_38)


@lru_cache(maxsize=1)
def _metadata_mapping() -> Dict[str, str]:
    """从当前环境已安装的发行包元数据里构建 import 名 -> 发行包名映射。"""
    mapping: Dict[str, str] = {}

    try:  # Python 3.10+
        from importlib.metadata import packages_distributions

        for module, dists in packages_distributions().items():
            if dists:
                mapping.setdefault(module, dists[0])
    except Exception:
        pass

    if not mapping:
        try:  # Python 3.8 / 3.9
            from importlib.metadata import distributions

            for dist in distributions():
                name = dist.metadata["Name"]
                if not name:
                    continue
                top_level = dist.read_text("top_level.txt")
                if top_level:
                    for line in top_level.splitlines():
                        module = line.strip()
                        if module:
                            mapping.setdefault(module, name)
                else:
                    files = dist.files or []
                    for f in files:
                        parts = str(f).replace("\\", "/").split("/")
                        if len(parts) > 1 and parts[0] not in ("..",):
                            mapping.setdefault(parts[0], name)
        except Exception:
            pass

    for module, dist in _KNOWN_DISTRIBUTIONS.items():
        mapping.setdefault(module, dist)

    return mapping


def distribution_for_module(module: str) -> Optional[str]:
    """把 import 名映射为发行包名，找不到时返回 None。"""
    mapping = _metadata_mapping()
    if module in mapping:
        return mapping[module]
    try:
        from importlib.metadata import distribution

        dist = distribution(module)
        return dist.metadata["Name"]
    except Exception:
        return None


def installed_version(distribution: str) -> Optional[str]:
    if not distribution:
        return None
    base = re.split(r"[<>=!;\[]", distribution)[0].strip()
    try:
        from importlib.metadata import version

        return version(base)
    except Exception:
        return None


def _module_available(module: str) -> bool:
    try:
        from importlib.util import find_spec

        return find_spec(module) is not None
    except Exception:
        return False


def local_module_names(root: str) -> Set[str]:
    """找出脚本目录里自带的模块/包，这些不需要当作第三方依赖。"""
    names: Set[str] = set()
    if not os.path.isdir(root):
        return names
    try:
        entries = os.listdir(root)
    except OSError:
        return names
    for entry in entries:
        full = os.path.join(root, entry)
        if entry.endswith(".py") or entry.endswith(".pyw"):
            names.add(entry.rsplit(".", 1)[0])
        elif os.path.isdir(full) and os.path.isfile(os.path.join(full, "__init__.py")):
            names.add(entry)
    return names


def collect_imports(root: str, max_files: int = 2000) -> Dict[str, Set[str]]:
    """递归扫描 root 下的 .py 文件，返回 {顶层模块名: {出现该 import 的文件}}。"""
    imports: Dict[str, Set[str]] = {}
    if not os.path.isdir(root):
        return imports

    scanned = 0
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _IGNORED_DIRS and not d.startswith(".")]
        for filename in files:
            if not filename.endswith((".py", ".pyw")):
                continue
            scanned += 1
            if scanned > max_files:
                return imports
            path = os.path.join(current, filename)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    source = f.read()
                tree = ast.parse(source, filename=path)
            except (SyntaxError, ValueError, OSError):
                continue

            for node in ast.walk(tree):
                module_name = None
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        module_name = alias.name.split(".")[0]
                        if module_name:
                            imports.setdefault(module_name, set()).add(os.path.relpath(path, root))
                elif isinstance(node, ast.ImportFrom):
                    if node.level:  # 相对导入属于项目自身
                        continue
                    if node.module:
                        module_name = node.module.split(".")[0]
                        if module_name:
                            imports.setdefault(module_name, set()).add(os.path.relpath(path, root))
    return imports


def project_local_modules(root: str) -> Set[str]:
    """项目里自带的模块/包（任意层级），这些不算第三方依赖。"""
    names: Set[str] = set()
    if not os.path.isdir(root):
        return names
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _IGNORED_DIRS and not d.startswith(".")]
        for filename in files:
            if filename.endswith((".py", ".pyw")):
                names.add(os.path.splitext(filename)[0])
        if current != root and "__init__.py" in files:
            names.add(os.path.basename(current))
    return names


def analyse_project(
    root: str,
    entry: Optional[str] = None,
    target_installed: Optional[Dict[str, str]] = None,
    platform_name: Optional[str] = None,
) -> Dict[str, object]:
    """扫描整个项目目录（含所有 .py），输出第三方依赖清单。

    target_installed 传目标打包环境里已安装的包（{名称小写: 版本}）；
    None 表示以当前 Python 环境为准，{} 表示目标环境是空的。
    """
    root = os.path.abspath(root)
    stdlib = stdlib_modules()
    local = project_local_modules(root)
    imports = collect_imports(root)
    platform_name = platform_name or sys.platform
    if platform_name.startswith("win"):
        platform_key = "Windows"
    elif platform_name == "darwin":
        platform_key = "Darwin"
    else:
        platform_key = "Linux"

    dependencies: List[Dict[str, object]] = []
    for module in sorted(imports):
        if module in stdlib:
            continue
        is_local = module in local
        distribution = distribution_for_module(module)
        available = _module_available(module)
        version = installed_version(distribution) if distribution else None
        target_version = None
        if distribution and target_installed is not None:
            base = re.split(r"[<>=!;\[]", distribution)[0].strip().lower().replace("_", "-")
            target_version = target_installed.get(base) or target_installed.get(base.replace("-", "_"))

        platform_only = PLATFORM_ONLY.get(module)
        skip = bool(platform_only and platform_only != platform_key)

        if skip:
            status = "platform"
        elif distribution is None and not available:
            status = "unknown"
        elif distribution is None:
            status = "ok"
        elif target_installed is None:
            status = "installed" if version else "unknown"
        elif not target_version:
            status = "missing"
        elif version and target_version != version:
            status = "mismatch"
        else:
            status = "installed"

        dependencies.append(
            {
                "module": module,
                "distribution": distribution,
                "version": version,
                "targetVersion": target_version or "",
                "local": is_local,
                "stdlib": False,
                "status": status,
                "platformOnly": platform_only or "",
                "skip": skip,
                "files": sorted(imports[module])[:5],
            }
        )

    needs_install = [
        d
        for d in dependencies
        if (not d["local"]) and d["distribution"] and d["status"] in ("missing", "mismatch", "unknown") and not d["skip"]
    ]
    unresolved = [d for d in dependencies if (not d["local"]) and d["status"] in ("missing", "mismatch") and not d["skip"]]
    unknown = [d for d in dependencies if (not d["local"]) and d["status"] == "unknown"]

    scanned_files = 0
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _IGNORED_DIRS and not d.startswith(".")]
        scanned_files += len([f for f in files if f.endswith((".py", ".pyw"))])

    return {
        "entry": os.path.abspath(entry) if entry else "",
        "root": root,
        "filesScanned": scanned_files,
        "dependencies": dependencies,
        "requirements": needs_install,
        "unresolved": [{"module": d["module"], "distribution": d["distribution"]} for d in unresolved],
        "unknown": [{"module": d["module"], "files": d["files"]} for d in unknown],
        "summary": {
            "total_imports": len(imports),
            "third_party": len([d for d in dependencies if not d["local"]]),
            "local": len([d for d in dependencies if d["local"]]),
            "needs_install": len(needs_install),
            "unresolved": len(unresolved),
            "unknown": len(unknown),
            "skipped": len([d for d in dependencies if d["skip"]]),
            "target": "target_env" if target_installed is not None else "current_env",
        },
    }


def analyse_script(script_path: str, target_installed: Optional[Dict[str, str]] = None) -> Dict[str, object]:
    """分析单个入口脚本所在目录，向后兼容旧接口。"""
    script_path = os.path.abspath(script_path)
    root = os.path.dirname(script_path) or os.getcwd()
    result = analyse_project(root, entry=script_path, target_installed=target_installed)
    result["script"] = script_path
    return result


def list_interpreters() -> List[Dict[str, str]]:
    """扫描系统中可用的 Python 解释器，便于用户选择打包所用的 Python 版本。"""
    candidates: List[str] = []
    seen: Set[str] = set()

    def add(path: Optional[str]):
        if not path:
            return
        real = os.path.realpath(path)
        if real in seen or not os.path.isfile(real):
            return
        seen.add(real)
        candidates.append(real)

    add(sys.executable)
    paths = os.environ.get("PATH", "").split(os.pathsep)
    names = ["python3.14", "python3.13", "python3.12", "python3.11", "python3.10", "python3.9", "python3.8", "python3", "python"]
    for name in names:
        for directory in paths:
            candidate = os.path.join(directory, name)
            if os.path.isfile(candidate):
                add(candidate)

    result = []
    for exe in candidates:
        try:
            import subprocess
            import json as _json

            out = subprocess.run(
                [exe, "-c", "import sys,json;print(json.dumps([sys.version_info.major,sys.version_info.minor,sys.version_info.micro]))"],
                capture_output=True,
                text=True,
                timeout=8,
            )
            if out.returncode != 0:
                continue
            info = _json.loads(out.stdout.strip().splitlines()[-1])
            version = ".".join(str(i) for i in info)
            result.append({"path": exe, "version": version, "label": "Python {} ({})".format(version, exe)})
        except Exception:
            continue

    result.sort(key=lambda item: [int(x) for x in item["version"].split(".")], reverse=True)
    return result
