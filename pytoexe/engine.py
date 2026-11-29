"""内置打包引擎 pexe。

pexe 是随 pytoexe 一起发行的打包引擎（fork 自 PyInstaller 6.22.3，
按 GPL-2.0-or-later WITH Bootloader-exception 分发）。它内置在包里，
不再从 pip 安装 PyInstaller，因此不会出现“pip 上的版本缺文件/缺钩子/
和当前环境不匹配”的问题，参数与钩子也由我们固定，升级只看 pytoexe 版本。
"""

from __future__ import annotations

import os
import sys
from typing import List

ENGINE_NAME = "pexe"
ENGINE_BASED_ON = "PyInstaller 6.22.3"


def engine_dir() -> str:
    """返回包含 pexe 包的目录（用于给子进程设置 PYTHONPATH）。"""
    import pexe  # noqa: F401

    return os.path.dirname(os.path.dirname(os.path.abspath(pexe.__file__)))


def extra_paths() -> List[str]:
    paths = [engine_dir()]
    try:
        import pexe_hooks

        hook_dir = os.path.dirname(os.path.dirname(os.path.abspath(pexe_hooks.__file__)))
        if hook_dir not in paths:
            paths.append(hook_dir)
    except Exception:
        pass
    return paths


def python_path() -> str:
    return os.pathsep.join(extra_paths())


def version() -> str:
    """内置引擎的版本号；导入失败时返回空字符串。"""
    try:
        import pexe

        return str(getattr(pexe, "__version__", ""))
    except Exception:
        return ""


def describe() -> str:
    ver = version()
    return "pexe {}（内置，基于 {}）".format(ver or "未知", ENGINE_BASED_ON)


def as_dict() -> dict:
    return {
        "name": ENGINE_NAME,
        "version": version(),
        "basedOn": ENGINE_BASED_ON,
        "builtin": True,
        "python": "{}.{}.{}".format(*sys.version_info[:3]),
    }
