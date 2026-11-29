"""项目来源处理：直接选择 .py，或上传包含 main.py 的 .zip 压缩包。

压缩包会被安全解压到临时目录，自动定位入口 main.py，并把除 Python 源码以外的
资源文件整理成 PyInstaller 的 --add-data 列表。
"""

from __future__ import annotations

import ast
import os
import platform
import shutil
import zipfile
from typing import Dict, List, Optional, Tuple


class ProjectError(RuntimeError):
    """项目来源不合法（压缩包缺 main.py、路径越界、文件过大等）。"""


MAX_UNCOMPRESSED_SIZE = 800 * 1024 * 1024  # 解压后上限 800 MB
MAX_ARCHIVE_FILES = 4000
MAX_DATA_FILES = 400

_IGNORED_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    ".idea", ".vscode", "venv", ".venv", "env", ".env", "node_modules", "build", "dist",
    "output", ".pytoexe",
}

_DATA_SUFFIXES_SKIP = (".py", ".pyw", ".pyc", ".pyo", ".pyd", ".so", ".dll", ".dylib")


def is_zip(path: str) -> bool:
    return str(path or "").lower().endswith(".zip")


def _validate_members(zf: zipfile.ZipFile) -> List[zipfile.ZipInfo]:
    members = zf.infolist()
    if not members:
        raise ProjectError("压缩包是空的，请把项目代码（包含 main.py）重新压缩后再上传。")
    if len(members) > MAX_ARCHIVE_FILES:
        raise ProjectError("压缩包内文件过多（{} 个），请只上传项目源码，最多 {} 个文件。".format(len(members), MAX_ARCHIVE_FILES))

    total = 0
    for member in members:
        name = member.filename.replace("\\", "/")
        if name.startswith("/") or (len(name) > 1 and name[1] == ":"):
            raise ProjectError("压缩包内存在绝对路径：{}，请重新压缩。".format(member.filename))
        if ".." in name.split("/"):
            raise ProjectError("压缩包内存在越界路径：{}，请重新压缩。".format(member.filename))
        total += member.file_size
        if total > MAX_UNCOMPRESSED_SIZE:
            raise ProjectError("压缩包解压后超过 800 MB，请精简项目后再上传。")
    return members


def extract_archive(archive_path: str, target_dir: str) -> str:
    """把 zip 安全解压到 target_dir，返回解压后的根目录。"""
    if os.path.isdir(target_dir):
        shutil.rmtree(target_dir, ignore_errors=True)
    os.makedirs(target_dir, exist_ok=True)

    try:
        with zipfile.ZipFile(archive_path) as zf:
            _validate_members(zf)
            bad = zf.testzip()
            if bad is not None:
                raise ProjectError("压缩包已损坏（{} 校验失败），请重新压缩。".format(bad))
            zf.extractall(target_dir)
    except zipfile.BadZipFile:
        raise ProjectError("这不是有效的 ZIP 压缩包：{}".format(archive_path))
    return target_dir


def _find_main_py(root: str) -> Tuple[str, str]:
    """在解压目录中定位 main.py，返回 (项目根目录, main.py 路径)。"""
    direct = None
    for entry in os.listdir(root):
        if entry.lower() == "main.py" and os.path.isfile(os.path.join(root, entry)):
            direct = os.path.join(root, entry)
            break
    if direct:
        return root, direct

    # 压缩时多套了一层文件夹（常见：项目名/main.py）
    candidates: List[str] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _IGNORED_DIRS and not d.startswith(".")]
        for filename in files:
            if filename.lower() == "main.py":
                candidates.append(os.path.join(current, filename))
        if len(candidates) > 8:
            break

    if not candidates:
        raise ProjectError(
            "压缩包里没有找到 main.py。\n"
            "请把主程序命名为 main.py 并放在压缩包根目录（例如 main.py、其他模块、资源文件一起压缩）。"
        )
    if len(candidates) > 1:
        # 选择层级最浅的那个；如果仍有多个，说明结构不明确
        depths = {c: len(os.path.relpath(c, root).split(os.sep)) for c in candidates}
        min_depth = min(depths.values())
        shallow = [c for c in candidates if depths[c] == min_depth]
        if len(shallow) > 1:
            raise ProjectError(
                "压缩包里找到了多个 main.py，无法确定入口：\n  {}\n"
                "请只保留一个 main.py 放在压缩包根目录。".format("\n  ".join(os.path.relpath(c, root) for c in shallow))
            )
        candidates = shallow

    main_path = candidates[0]
    return os.path.dirname(main_path), main_path


def _check_entry_syntax(main_path: str):
    try:
        with open(main_path, "r", encoding="utf-8", errors="replace") as f:
            source = f.read()
        ast.parse(source, filename=main_path)
    except SyntaxError as e:
        raise ProjectError(
            "main.py 有语法错误，无法打包：\n{} 第 {} 行：{}".format(os.path.basename(main_path), e.lineno, e.msg)
        )
    except Exception:
        pass


def collect_data_files(root: str, limit: int = MAX_DATA_FILES) -> List[str]:
    """收集需要随程序一起分发的资源文件（相对路径，使用 / 分隔）。"""
    result: List[str] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _IGNORED_DIRS and not d.startswith(".")]
        for filename in files:
            if filename.startswith(".") or filename.lower().endswith(_DATA_SUFFIXES_SKIP):
                continue
            full = os.path.join(current, filename)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            result.append(rel)
            if len(result) >= limit:
                return sorted(result)
    return sorted(result)


def prepare(source: str, work_dir: str) -> Dict[str, object]:
    """准备项目：.py 直接用，.zip 解压并定位 main.py。"""
    source = os.path.abspath(source or "")
    if not os.path.isfile(source):
        raise ProjectError("找不到文件：{}".format(source or "未选择"))

    if is_zip(source):
        archive_name = os.path.splitext(os.path.basename(source))[0]
        extract_root = os.path.join(work_dir, "project")
        extract_archive(source, extract_root)
        root, entry = _find_main_py(extract_root)
        _check_entry_syntax(entry)
        data_files = collect_data_files(root)
        return {
            "kind": "archive",
            "source": source,
            "archiveName": archive_name,
            "root": root,
            "entry": entry,
            "dataFiles": data_files,
            "suggestedName": archive_name,
            "warnings": [] if data_files else [],
        }

    if not source.lower().endswith((".py", ".pyw")):
        raise ProjectError("只支持 .py 脚本或包含 main.py 的 .zip 压缩包，当前文件是：{}".format(os.path.basename(source)))

    _check_entry_syntax(source)
    return {
        "kind": "script",
        "source": source,
        "archiveName": "",
        "root": os.path.dirname(source),
        "entry": source,
        "dataFiles": [],
        "suggestedName": os.path.splitext(os.path.basename(source))[0],
        "warnings": [],
    }


def describe_platform() -> str:
    return platform.system()
