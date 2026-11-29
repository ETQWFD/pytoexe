"""真实打包自检：打包 examples/hello.py，并运行产物确认可用。"""

import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pytoexe import config, packaging  # noqa: E402

config.temporary_directory = tempfile.mkdtemp()
script = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), "examples", "hello.py"))

result = packaging.package(
    'pyinstaller --noconfirm --onefile --console --name hello "{}"'.format(script),
    {
        "outputDirectory": os.path.abspath("output/verify"),
        "environment": {"mode": "current"},
        "properties": {"enabled": False},
        "distribution": {"enabled": True, "zip": True, "sha256": True, "readme": True},
    },
    on_output=lambda message: None,
)

if not result.get("ok"):
    print("打包失败：", result.get("error"))
    sys.exit(1)

print("产物：", result["artifact"], result["size"])
run = subprocess.run([result["artifact"]], input="\n", capture_output=True, text=True, timeout=30)
print(run.stdout.strip())
assert "你好" in run.stdout, run.stdout
print("自检通过：打包产物可正常启动。")
