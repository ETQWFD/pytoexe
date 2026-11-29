import ast
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _python_files():
    for base, dirs, files in os.walk(os.path.join(ROOT, "pytoexe")):
        dirs[:] = [d for d in dirs if d != "web"]
        for name in files:
            if name.endswith(".py"):
                yield os.path.join(base, name)


@pytest.mark.parametrize("path", list(_python_files()))
def test_syntax_is_python38_compatible(path):
    """确保全部源码都能被 Python 3.8 的语法解析（本项目最低支持 3.8）。"""
    with open(path, encoding="utf-8") as f:
        source = f.read()
    ast.parse(source, filename=path, feature_version=(3, 8))


def test_python_requirement_declared():
    pyproject = os.path.join(ROOT, "pyproject.toml")
    with open(pyproject, encoding="utf-8") as f:
        content = f.read()
    assert 'requires-python = ">=3.8"' in content
