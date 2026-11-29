from pytoexe import exeinfo


def test_parse_version_tuple():
    assert exeinfo.parse_version_tuple("1.2.3") == (1, 2, 3, 0)
    assert exeinfo.parse_version_tuple("1.2.3.4") == (1, 2, 3, 4)
    assert exeinfo.parse_version_tuple("v2.0") == (2, 0, 0, 0)
    assert exeinfo.parse_version_tuple("") == (1, 0, 0, 0)


def test_build_version_file(tmp_path):
    properties = {
        "productName": "我的工具",
        "fileDescription": "批量处理文件",
        "companyName": "ETC",
        "copyright": "Copyright © 2026 ETC",
        "productVersion": "1.2.3.4",
        "internalName": "MyTool",
        "originalFilename": "MyTool.exe",
        "trademarks": "ETC™",
        "comments": "稳定版",
        "language": "zh",
    }
    output = tmp_path / "version_info.txt"
    exeinfo.build_version_file(properties, str(output))
    content = output.read_text(encoding="utf-8")

    assert "VSVersionInfo(" in content
    assert "filevers=(1, 2, 3, 4)" in content
    assert "prodvers=(1, 2, 3, 4)" in content
    assert "我的工具" in content
    assert "'080404b0'" in content
    assert "[2052, 1200]" in content

    # PyInstaller 用 eval 读取该文件，语法必须能通过
    compiled = compile(content, str(output), "eval")
    assert compiled is not None


def test_build_version_file_fallbacks(tmp_path):
    output = tmp_path / "version_info.txt"
    exeinfo.build_version_file({"productName": "Demo"}, str(output))
    content = output.read_text(encoding="utf-8")
    assert "Demo.exe" in content
    assert "prodvers=(1, 0, 0, 0)" in content


def test_sha256_file(tmp_path):
    target = tmp_path / "a.bin"
    target.write_bytes(b"pytoexe")
    digest = exeinfo.sha256_file(str(target))
    assert len(digest) == 64
    assert digest == "26c19ab3873b0d92820eac5e84018d51260a9c8c4dd5ad6b69fcd0ab93c30ea3"


def test_version_file_is_valid_for_pyinstaller(tmp_path):
    """用与 PyInstaller 相同的 eval 方式验证文件结构（不依赖 Windows）。"""

    class _Node:
        def __init__(self, *args, **kwargs):
            self.args = args
            self.kwargs = kwargs

    namespace = {
        "VSVersionInfo": _Node,
        "FixedFileInfo": _Node,
        "StringFileInfo": _Node,
        "StringTable": _Node,
        "StringStruct": lambda name, value: (name, value),
        "VarFileInfo": _Node,
        "VarStruct": lambda name, value: (name, value),
    }

    output = tmp_path / "version_info.txt"
    exeinfo.build_version_file(
        {
            "productName": "我的工具",
            "fileDescription": "演示",
            "companyName": "ETC",
            "copyright": "Copyright © 2026 ETC",
            "productVersion": "1.2.3.4",
            "fileVersion": "1.2.3.4",
            "language": "zh",
        },
        str(output),
    )

    result = eval(output.read_text(encoding="utf-8"), namespace)
    strings = dict(result.kwargs["kids"][0].args[0][0].args[1])
    assert strings["ProductName"] == "我的工具"
    assert strings["CompanyName"] == "ETC"
    assert strings["LegalCopyright"] == "Copyright © 2026 ETC"
    assert result.kwargs["ffi"].kwargs["filevers"] == (1, 2, 3, 4)
