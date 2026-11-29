import sys

from pytoexe import depscan


def _write(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def test_stdlib_filtered(tmp_path):
    script = tmp_path / "main.py"
    _write(script, "import os\nimport json\nfrom typing import List\n")
    result = depscan.analyse_script(str(script))
    assert result["dependencies"] == []
    assert result["summary"]["needs_install"] == 0


def test_local_module_not_dependency(tmp_path):
    (tmp_path / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    script = tmp_path / "main.py"
    _write(script, "import helper\nimport pkg\n")
    result = depscan.analyse_script(str(script))
    modules = {d["module"]: d for d in result["dependencies"]}
    assert modules["helper"]["local"] is True
    assert modules["pkg"]["local"] is True


def test_third_party_has_distribution(tmp_path):
    script = tmp_path / "main.py"
    _write(script, "import requests\nfrom PIL import Image\n")
    result = depscan.analyse_script(str(script))
    modules = {d["module"]: d["distribution"] for d in result["dependencies"]}
    assert modules["requests"] == "requests"
    assert modules["PIL"] == "Pillow"


def test_ignores_relative_imports_and_bad_syntax(tmp_path):
    (tmp_path / "broken.py").write_text("def broken(:\n", encoding="utf-8")
    script = tmp_path / "main.py"
    _write(script, "from . import something\nimport requests\n")
    result = depscan.analyse_script(str(script))
    assert [d["module"] for d in result["dependencies"]] == ["requests"]


def test_ignored_directories(tmp_path):
    venv_dir = tmp_path / "venv" / "lib"
    venv_dir.mkdir(parents=True)
    (venv_dir / "site.py").write_text("import pandas\n", encoding="utf-8")
    script = tmp_path / "main.py"
    _write(script, "print('hi')\n")
    result = depscan.analyse_script(str(script))
    assert result["dependencies"] == []


def test_python_version_floor():
    assert sys.version_info >= (3, 8)


def test_target_env_missing_and_mismatch(tmp_path):
    script = tmp_path / "main.py"
    _write(script, "import requests\n")
    result = depscan.analyse_script(str(script), target_installed={})
    dep = result["dependencies"][0]
    assert dep["status"] == "missing"
    assert result["requirements"]

    result = depscan.analyse_script(str(script), target_installed={"requests": "0.0.1"})
    dep = result["dependencies"][0]
    assert dep["status"] == "mismatch"
    assert result["requirements"][0]["distribution"] == "requests"


def test_project_scan_covers_all_files_and_skips_platform_modules(tmp_path, monkeypatch):
    from pytoexe import depscan

    (tmp_path / "main.py").write_text("import requests\nimport local_helper\n", encoding="utf-8")
    (tmp_path / "local_helper.py").write_text("VALUE = 1\n", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "worker.py").write_text("import yaml\nimport win32api\n", encoding="utf-8")

    monkeypatch.setattr(depscan, "_metadata_mapping", lambda: {"requests": "requests", "yaml": "PyYAML", "win32api": "pywin32"})
    result = depscan.analyse_project(str(tmp_path), entry=str(tmp_path / "main.py"), target_installed={}, platform_name="linux")

    modules = {d["module"]: d for d in result["dependencies"]}
    assert "local_helper" in modules and modules["local_helper"]["local"] is True
    assert modules["requests"]["status"] == "missing"
    assert modules["yaml"]["status"] == "missing"
    assert modules["win32api"]["status"] == "platform"
    assert result["filesScanned"] == 3
    assert sorted(r["module"] for r in result["requirements"]) == ["requests", "yaml"]
