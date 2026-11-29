import os
import sys

from pytoexe import env_manager, packaging


def test_env_python_path():
    path = env_manager.env_python("/tmp/whatever")
    if sys.platform == "win32":
        assert path.endswith(os.path.join("Scripts", "python.exe"))
    else:
        assert path.endswith("bin/python")


def test_parse_pip_check():
    output = (
        "pyinstaller 6.0.0 has requirement setuptools>=42.0.0, but you have setuptools 40.0.0.\n"
        "requests 2.31.0 has requirement charset-normalizer<4,>=2, but you have charset-normalizer 4.0.0.\n"
        "No broken requirements found.\n"
    )
    conflicts = env_manager._parse_pip_check(output)
    assert len(conflicts) == 2
    assert conflicts[0]["package"] == "pyinstaller"
    assert conflicts[0]["have"] == "40.0.0"


def test_create_env_and_status(tmp_path):
    env_dir = str(tmp_path / "venv")
    env_manager.create_env(env_dir, base_python=sys.executable, log=lambda m: None)
    assert env_manager.env_exists(env_dir)

    status = env_manager.status(env_dir)
    assert status["exists"] is True
    assert status["pythonVersion"]
    assert status["path"] == os.path.abspath(env_dir)


def test_split_command_windows_paths():
    args = packaging._split_command(
        'pyinstaller --noconfirm --name "我的 程序" "C:\\Users\\et\\main.py"', windows=True
    )
    assert args[-1] == r"C:\Users\et\main.py"
    assert "我的 程序" in args


def test_split_command():
    args = packaging._split_command('pyinstaller --noconfirm --onefile --name "我的程序" "main.py"')
    assert args[0] == "--noconfirm"
    assert args[-1] == "main.py"


def test_get_arg_value_and_flag():
    args = ["--onefile", "--name", "demo", "--icon=app.ico"]
    assert packaging._get_arg_value(args, ("-n", "--name")) == "demo"
    assert packaging._get_arg_value(args, ("-i", "--icon")) == "app.ico"
    assert packaging._has_flag(args, ("-F", "--onefile")) is True


def test_will_overwrite(tmp_path):
    output = tmp_path / "output"
    output.mkdir()
    (output / "demo.exe").write_bytes(b"x")
    assert packaging.will_packaging_overwrite_existing(str(tmp_path / "demo.py"), None, True, str(output)) is True
    assert packaging.will_packaging_overwrite_existing(str(tmp_path / "other.py"), None, True, str(output)) is False


def test_find_artifact(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "demo").write_bytes(b"bin")
    found = packaging._find_artifact(str(dist), "demo", True)
    assert found is not None
    assert os.path.basename(found) == "demo"


def test_fallback_options_are_complete():
    for option in packaging._FALLBACK_OPTIONS:
        assert set(option) >= {"dest", "option_strings", "nargs", "const", "default", "choices", "help", "metavar"}
