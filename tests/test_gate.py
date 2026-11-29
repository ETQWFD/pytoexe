import os

from pytoexe import config, packaging


def _script(tmp_path):
    script = tmp_path / "app.py"
    script.write_text("print('hi')\n", encoding="utf-8")
    return str(script)


def test_dependency_gate_blocks_build(tmp_path, monkeypatch):
    script = _script(tmp_path)
    config.temporary_directory = str(tmp_path / "tmp")
    os.makedirs(config.temporary_directory, exist_ok=True)

    monkeypatch.setattr(
        packaging,
        "_build_env",
        lambda *a, **k: {
            "python": "python",
            "pyinstaller": "6.0",
            "analysis": {"dependencies": []},
            "sync": {"problems": []},
            "unresolved": [{"module": "requests", "distribution": "requests"}],
        },
    )

    result = packaging.package(
        'pyinstaller --onefile "{}"'.format(script),
        {"outputDirectory": str(tmp_path / "out"), "environment": {"mode": "venv", "path": str(tmp_path / "env")}},
    )
    assert result["ok"] is False
    assert result["error"]["title"] == "依赖不就绪，已停止打包"
    assert "requests" in result["error"]["summary"]


def test_certificate_must_be_valid_before_build(tmp_path, monkeypatch):
    script = _script(tmp_path)
    config.temporary_directory = str(tmp_path / "tmp")
    os.makedirs(config.temporary_directory, exist_ok=True)

    called = {"env": False}

    def _fake_env(*a, **k):
        called["env"] = True
        return {}

    monkeypatch.setattr(packaging, "_build_env", _fake_env)

    fake_cert = tmp_path / "fake.pfx"
    fake_cert.write_bytes(b"not a real certificate")

    result = packaging.package(
        'pyinstaller --onefile "{}"'.format(script),
        {
            "outputDirectory": str(tmp_path / "out"),
            "environment": {"mode": "venv", "path": str(tmp_path / "env")},
            "certificate": {"enabled": True, "path": str(fake_cert), "password": ""},
        },
    )
    assert result["ok"] is False
    assert result["error"]["title"] == "证书校验失败"
    assert called["env"] is False


def test_certificate_enabled_without_path_blocks(tmp_path):
    script = _script(tmp_path)
    config.temporary_directory = str(tmp_path / "tmp")
    os.makedirs(config.temporary_directory, exist_ok=True)
    result = packaging.package(
        'pyinstaller --onefile "{}"'.format(script),
        {
            "outputDirectory": str(tmp_path / "out"),
            "environment": {"mode": "venv", "path": str(tmp_path / "env")},
            "certificate": {"enabled": True, "path": "", "password": ""},
        },
    )
    assert result["ok"] is False
    assert "还没有选择证书" in result["error"]["summary"]
