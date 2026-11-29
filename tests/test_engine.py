"""内置打包引擎 pexe 的测试：随包发行、不依赖 pip 上的 PyInstaller。"""

import os
import sys

import pytest

from pytoexe import engine


def test_engine_importable():
    assert engine.version(), "内置引擎 pexe 必须可以导入"
    info = engine.as_dict()
    assert info["name"] == "pexe"
    assert info["builtin"] is True
    assert info["basedOn"].startswith("PyInstaller")


def test_engine_dir_contains_bootloader():
    package_dir = os.path.join(engine.engine_dir(), "pexe")
    assert os.path.isdir(package_dir)
    boot = os.path.join(package_dir, "bootloader")
    assert os.path.isdir(boot)
    platforms = [name for name in os.listdir(boot) if os.path.isdir(os.path.join(boot, name))]
    assert platforms, "必须内置至少一个平台的 bootloader"


def test_bootloader_for_current_platform():
    import pexe

    path = os.path.join(engine.engine_dir(), "pexe", "bootloader", pexe.PLATFORM)
    assert os.path.isdir(path), "当前平台的 bootloader 必须存在：{}".format(pexe.PLATFORM)


def test_hooks_package_available():
    import pexe_hooks

    hooks = pexe_hooks.get_hook_dirs()
    assert hooks and all(os.path.isdir(item) for item in hooks)


def test_python_path_contains_engine():
    parts = engine.python_path().split(os.pathsep)
    assert engine.engine_dir() in parts


def test_project_does_not_depend_on_pyinstaller():
    import pytoexe

    root = os.path.dirname(os.path.dirname(os.path.abspath(pytoexe.__file__)))
    pyproject = os.path.join(root, "pyproject.toml")
    if not os.path.isfile(pyproject):
        pytest.skip("源码目录不存在 pyproject.toml")
    text = open(pyproject, encoding="utf-8").read()
    dependencies = text.split("dependencies = [", 1)[1].split("]", 1)[0]
    assert "pyinstaller" not in dependencies.lower(), "不能再把 PyInstaller 声明为依赖"


def test_cli_entry_exposed():
    import pexe.__main__ as main_module

    assert hasattr(main_module, "run")
