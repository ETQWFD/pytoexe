

def test_ensure_console_encoding_adds_replace_for_latin1(monkeypatch):
    from pytoexe import utils

    class FakeStream:
        encoding = "cp1252"

        def __init__(self):
            self.calls = []

        def reconfigure(self, **kwargs):
            self.calls.append(kwargs)

    out, err = FakeStream(), FakeStream()
    monkeypatch.setattr(utils.sys, "stdout", out)
    monkeypatch.setattr(utils.sys, "stderr", err)

    utils.ensure_console_encoding()

    assert out.calls == [{"errors": "replace"}]
    assert err.calls == [{"errors": "replace"}]


def test_ensure_console_encoding_leaves_gbk_untouched(monkeypatch):
    from pytoexe import utils

    class FakeStream:
        encoding = "gbk"

        def reconfigure(self, **kwargs):
            raise AssertionError("不应改动 GBK 控制台")

    monkeypatch.setattr(utils.sys, "stdout", FakeStream())
    utils.ensure_console_encoding()
