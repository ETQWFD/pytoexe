from pytoexe import diagnostics


def test_missing_module():
    log = (
        "Traceback (most recent call last):\n"
        '  File "/work/main.py", line 3, in <module>\n'
        "    import pandas\n"
        "ModuleNotFoundError: No module named 'pandas'\n"
    )
    result = diagnostics.diagnose(log)
    assert "pandas" in result["title"]
    assert result["location"]["file"].endswith("main.py")
    assert result["location"]["line"] == "3"
    assert "pandas" in result["issues"][0]["suggestion"]


def test_permission_error():
    result = diagnostics.diagnose("PermissionError: [Errno 13] Permission denied: 'output/app.exe'")
    assert "权限" in result["title"]


def test_bitness_mismatch():
    result = diagnostics.diagnose("OSError: [WinError 193] %1 is not a valid Win32 application")
    assert "位数" in result["title"]


def test_unknown_error_has_fallback():
    result = diagnostics.diagnose("ERROR: something very strange happened")
    assert result["issues"]
    assert result["title"].startswith("打包失败")


def test_friendly_exception():
    result = diagnostics.friendly_exception(FileNotFoundError("no such file"), "准备环境")
    assert result["ok"] is False
    assert "找不到文件" in result["title"]


def test_pkg_resources_hint():
    result = diagnostics.diagnose("ModuleNotFoundError: No module named 'pkg_resources'")
    assert any("pkg_resources" in issue["title"] or "setuptools" in issue["title"] for issue in result["issues"])
