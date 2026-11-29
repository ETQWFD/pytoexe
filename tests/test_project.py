import os
import zipfile

import pytest

from pytoexe import project


def _make_zip(path, files):
    with zipfile.ZipFile(path, "w") as zf:
        for name, content in files.items():
            zf.writestr(name, content)


def test_zip_project_with_root_main(tmp_path):
    archive = tmp_path / "demo.zip"
    _make_zip(
        archive,
        {
            "main.py": "import helper\nprint(helper.NAME)\n",
            "helper.py": "NAME = 'pytoexe'\n",
            "assets/logo.txt": "logo",
        },
    )
    info = project.prepare(str(archive), str(tmp_path / "work"))
    assert info["kind"] == "archive"
    assert os.path.basename(info["entry"]) == "main.py"
    assert info["root"] == os.path.dirname(info["entry"])
    assert info["suggestedName"] == "demo"
    assert "assets/logo.txt" in info["dataFiles"]


def test_zip_project_nested_folder(tmp_path):
    archive = tmp_path / "nested.zip"
    _make_zip(archive, {"项目/main.py": "print('hi')\n", "项目/sub/a.py": "X = 1\n"})
    info = project.prepare(str(archive), str(tmp_path / "work"))
    assert info["entry"].endswith("main.py")
    assert os.path.basename(info["root"]) == "项目"


def test_zip_without_main_raises(tmp_path):
    archive = tmp_path / "bad.zip"
    _make_zip(archive, {"app.py": "print(1)\n"})
    with pytest.raises(project.ProjectError) as e:
        project.prepare(str(archive), str(tmp_path / "work"))
    assert "main.py" in str(e.value)


def test_zip_path_traversal_rejected(tmp_path):
    archive = tmp_path / "evil.zip"
    _make_zip(archive, {"main.py": "print(1)\n", "../evil.py": "print(2)\n"})
    with pytest.raises(project.ProjectError):
        project.prepare(str(archive), str(tmp_path / "work"))


def test_main_syntax_error_reported(tmp_path):
    archive = tmp_path / "syntax.zip"
    _make_zip(archive, {"main.py": "print('unclosed\n"})
    with pytest.raises(project.ProjectError) as e:
        project.prepare(str(archive), str(tmp_path / "work"))
    assert "语法错误" in str(e.value)


def test_plain_script(tmp_path):
    script = tmp_path / "tool.py"
    script.write_text("print('ok')\n", encoding="utf-8")
    info = project.prepare(str(script), str(tmp_path / "work"))
    assert info["kind"] == "script"
    assert info["entry"] == str(script)
    assert info["suggestedName"] == "tool"
