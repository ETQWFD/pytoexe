"""内置虚拟打包环境：创建 venv、安装 PyInstaller、同步与清理依赖。"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from typing import Callable, Dict, Iterable, List, Optional

LogFn = Callable[[str], None]


class EnvironmentError_(RuntimeError):
    """虚拟环境操作失败。"""


PROTECTED = {"pip", "setuptools", "wheel", "pyinstaller", "pyinstaller-hooks-contrib", "pytoexe"}


def _log(log: Optional[LogFn], message: str):
    if log is None:
        return
    try:
        log(message)
    except Exception:
        pass


def env_python(env_dir: str) -> str:
    if platform.system() == "Windows":
        return os.path.join(env_dir, "Scripts", "python.exe")
    return os.path.join(env_dir, "bin", "python")


def env_exists(env_dir: str) -> bool:
    return os.path.isfile(env_python(env_dir))


def create_env(env_dir: str, base_python: Optional[str] = None, log: Optional[LogFn] = None):
    """创建（或重建）虚拟环境。"""
    base_python = base_python or sys.executable
    if env_exists(env_dir):
        _log(log, "虚拟环境已存在，直接复用：{}".format(env_dir))
        return

    parent = os.path.dirname(os.path.abspath(env_dir))
    os.makedirs(parent, exist_ok=True)
    _log(log, "正在创建虚拟打包环境：{}".format(env_dir))
    _log(log, "使用的 Python：{}".format(base_python))

    result = subprocess.run(
        [base_python, "-m", "venv", env_dir],
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0:
        output = ((result.stdout or "") + "\n" + (result.stderr or "")).strip()
        hint = ""
        if "ensurepip" in output.lower():
            hint = (
                "\n\n原因：该 Python 缺少 ensurepip，无法创建虚拟环境。"
                "\nLinux 请安装对应的 venv 包（例如 sudo apt install python3-venv / python3.10-venv），"
                "Windows/macOS 请使用 python.org 官方安装包并勾选 pip。"
            )
        raise EnvironmentError_("创建虚拟环境失败（退出码 {}）。\n{}{}".format(result.returncode, output, hint))

    if not env_exists(env_dir):
        raise EnvironmentError_("虚拟环境创建后仍未找到 Python 解释器：{}".format(env_python(env_dir)))

    _log(log, "虚拟环境创建完成。")
    _upgrade_pip(env_dir, log)


def _upgrade_pip(env_dir: str, log: Optional[LogFn]):
    _log(log, "正在升级虚拟环境中的 pip ...")
    code, output = run_in_env(env_dir, ["-m", "pip", "install", "--upgrade", "pip", "--disable-pip-version-check"], timeout=600)
    if code != 0:
        _log(log, "pip 升级失败，继续使用自带版本：\n{}".format(output[-800:]))


def run_in_env(
    env_dir: str,
    args: List[str],
    log: Optional[LogFn] = None,
    timeout: int = 1800,
    cwd: Optional[str] = None,
) -> tuple:
    """在虚拟环境中执行命令，实时把输出转发到界面。"""
    python = env_python(env_dir)
    if not os.path.isfile(python):
        raise EnvironmentError_("虚拟环境不存在或已损坏：{}".format(env_dir))

    env = os.environ.copy()
    env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"

    process = subprocess.Popen(
        [python] + args,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        cwd=cwd,
        env=env,
    )

    lines: List[str] = []
    try:
        assert process.stdout is not None
        for line in process.stdout:
            lines.append(line.rstrip("\n"))
            _log(log, line.rstrip("\n"))
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        return 124, "\n".join(lines)
    except Exception:
        process.kill()
        process.wait()
        raise
    finally:
        try:
            if process.stdout:
                process.stdout.close()
        except Exception:
            pass

    return process.returncode or 0, "\n".join(lines)


def pip_list(env_dir: str) -> Dict[str, str]:
    """返回虚拟环境中已安装的发行包 {名称(小写): 版本}。"""
    try:
        result = subprocess.run(
            [env_python(env_dir), "-m", "pip", "list", "--format=json", "--disable-pip-version-check"],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0:
            return {}
        data = json.loads(result.stdout or "[]")
        return {item["name"].lower(): item["version"] for item in data if item.get("name")}
    except Exception:
        return {}


def pip_install(env_dir: str, specs: Iterable[str], log: Optional[LogFn] = None, timeout: int = 1800) -> tuple:
    specs = [s for s in specs if s]
    if not specs:
        return 0, ""
    _log(log, "正在安装依赖：{}".format(" ".join(specs)))
    args = ["-m", "pip", "install", "--disable-pip-version-check", "--no-input"] + specs
    return run_in_env(env_dir, args, log=log, timeout=timeout)


def pip_uninstall(env_dir: str, names: Iterable[str], log: Optional[LogFn] = None) -> tuple:
    names = [n for n in names if n and n.lower() not in PROTECTED]
    if not names:
        return 0, ""
    _log(log, "正在移除冲突依赖：{}".format(" ".join(names)))
    return run_in_env(env_dir, ["-m", "pip", "uninstall", "-y"] + names, log=log, timeout=600)


def ensure_pyinstaller(env_dir: str, log: Optional[LogFn] = None) -> str:
    """确保虚拟环境里有可用的 PyInstaller，返回版本号。"""
    code, output = run_in_env(
        env_dir,
        ["-c", "import PyInstaller,sys;print(PyInstaller.__version__)"],
        timeout=120,
    )
    if code == 0 and output.strip():
        version = output.strip().splitlines()[-1].strip()
        _log(log, "虚拟环境中的 PyInstaller 版本：{}".format(version))
        return version

    spec = "pyinstaller"
    try:
        import PyInstaller  # noqa: F401

        spec = "pyinstaller=={}".format(PyInstaller.__version__)
    except Exception:
        if sys.version_info < (3, 9):
            spec = "pyinstaller>=5.13.2,<7"

    _log(log, "虚拟环境中缺少 PyInstaller，开始安装：{}".format(spec))
    code, output = pip_install(env_dir, [spec], log=log)
    if code != 0:
        raise EnvironmentError_("安装 PyInstaller 失败：\n{}".format(output[-2000:]))

    # 新版 setuptools 移除了 pkg_resources，会让部分 PyInstaller 钩子失败，这里固定到兼容版本
    code, _ = run_in_env(env_dir, ["-c", "import pkg_resources"], timeout=60)
    if code != 0:
        _log(log, "补充安装 setuptools<81（提供 pkg_resources）")
        pip_install(env_dir, ["setuptools<81"], log=log)

    code, output = run_in_env(
        env_dir, ["-c", "import PyInstaller;print(PyInstaller.__version__)"], timeout=120
    )
    if code != 0:
        raise EnvironmentError_("PyInstaller 安装后仍无法导入：\n{}".format(output[-2000:]))
    return output.strip().splitlines()[-1].strip()


def _providers(env_dir: str, module: str) -> List[str]:
    """找出虚拟环境里提供某个 import 名的所有发行包。"""
    providers = []
    try:
        result = subprocess.run(
            [
                env_python(env_dir),
                "-c",
                (
                    "import json\n"
                    "from importlib.metadata import distributions\n"
                    "mod={!r}\n"
                    "out=[]\n"
                    "for d in distributions():\n"
                    "    n=d.metadata['Name']\n"
                    "    t=d.read_text('top_level.txt') or ''\n"
                    "    if mod in [l.strip() for l in t.splitlines()]:\n"
                    "        out.append(n)\n"
                    "print(json.dumps(out))\n"
                ).format(module),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            providers = json.loads(result.stdout.strip().splitlines()[-1] or "[]")
    except Exception:
        providers = []
    return [p for p in providers if p]


def _parse_pip_check(output: str) -> List[Dict[str, str]]:
    """解析 pip check 输出中的版本冲突。"""
    conflicts = []
    pattern = re.compile(
        r"^(?P<package>.+?) (?P<pkgver>\S+) has requirement (?P<req>.+?), but you have (?P<have_name>\S+) (?P<have>[^\s]+)"
    )
    for line in (output or "").splitlines():
        match = pattern.match(line.strip())
        if match:
            conflicts.append(
                {
                    "package": match.group("package"),
                    "requirement": match.group("req").strip(),
                    "have": match.group("have").strip().rstrip("."),
                    "haveName": match.group("have_name").strip(),
                    "line": line.strip(),
                }
            )
    return conflicts


def sync_requirements(
    env_dir: str,
    requirements: List[Dict[str, object]],
    log: Optional[LogFn] = None,
) -> Dict[str, object]:
    """把检测到的依赖同步进虚拟环境：缺的装上、版本不符的纠正、冲突的移除。"""
    installed = pip_list(env_dir)
    installed_new: List[str] = []
    reinstalled: List[str] = []
    removed: List[str] = []
    problems: List[str] = []

    # 1. 安装缺失 / 纠正版本
    for req in requirements:
        dist = (req.get("distribution") or "").strip()
        if not dist:
            continue
        base = re.split(r"[<>=!;\[]", dist)[0].strip()
        key = base.lower()
        want = (req.get("version") or "").strip()
        have = installed.get(key)

        if have and (not want or have == want):
            continue

        spec = "{}=={}".format(base, want) if want else base
        code, output = pip_install(env_dir, [spec], log=log)
        if code == 0:
            if have:
                reinstalled.append("{} {} → {}".format(base, have, want))
            else:
                installed_new.append("{} {}".format(base, want or ""))
        else:
            # 指定版本装不上时退回不锁版本再试一次
            if want:
                _log(log, "指定版本 {} 安装失败，改为安装最新版本重试".format(spec))
                code, output = pip_install(env_dir, [base], log=log)
                if code == 0:
                    installed_new.append(base)
                    continue
            problems.append("安装 {} 失败：{}".format(spec, output[-800:]))

    installed = pip_list(env_dir)

    # 2. 同一个 import 名被多个包提供时，保留需要的那个，删掉多余的
    for req in requirements:
        module = (req.get("module") or "").strip()
        dist = (req.get("distribution") or "").strip()
        if not module or not dist:
            continue
        providers = _providers(env_dir, module)
        extra = [p for p in providers if p.lower().replace("_", "-") != dist.lower().replace("_", "-")]
        if extra:
            code, output = pip_uninstall(env_dir, extra, log=log)
            if code == 0:
                removed.extend(extra)

    # 3. pip check 发现版本冲突：需要的包升级版本，不需要的包直接移除
    code, output = run_in_env(env_dir, ["-m", "pip", "check"], timeout=300)
    conflicts = _parse_pip_check(output)
    needed_names = {
        (r.get("distribution") or "").split("==")[0].lower().replace("_", "-")
        for r in requirements
        if r.get("distribution")
    }
    for conflict in conflicts:
        req_spec = conflict["requirement"]
        pkg = conflict["package"].lower().replace("_", "-")
        if pkg in needed_names:
            code, install_output = pip_install(env_dir, [req_spec], log=log)
            if code == 0:
                reinstalled.append(req_spec)
            else:
                problems.append("修复 {} 失败：{}".format(req_spec, install_output[-500:]))
        elif pkg not in PROTECTED:
            code, _ = run_in_env(env_dir, ["-m", "pip", "uninstall", "-y", conflict["package"]], timeout=300)
            if code == 0:
                removed.append(conflict["package"])
                _log(log, "已移除不匹配的依赖：{}".format(conflict["line"]))

    return {
        "installed": installed_new,
        "reinstalled": reinstalled,
        "removed": removed,
        "problems": problems,
        "python": env_python(env_dir),
        "packages": pip_list(env_dir),
    }


def status(env_dir: str) -> Dict[str, object]:
    """返回虚拟环境状态，供界面展示。"""
    info: Dict[str, object] = {
        "path": os.path.abspath(env_dir),
        "exists": env_exists(env_dir),
        "python": "",
        "pythonVersion": "",
        "pyinstaller": "",
        "packages": 0,
        "size": "",
    }
    if not info["exists"]:
        return info

    try:
        result = subprocess.run(
            [env_python(env_dir), "-c", "import sys;print(sys.executable);print(sys.version.split()[0])"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0:
            lines = [line.strip() for line in result.stdout.strip().splitlines() if line.strip()]
            if len(lines) >= 2:
                info["python"] = lines[0]
                info["pythonVersion"] = lines[1]
    except Exception:
        pass

    try:
        result = subprocess.run(
            [env_python(env_dir), "-c", "import PyInstaller;print(PyInstaller.__version__)"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0:
            info["pyinstaller"] = result.stdout.strip().splitlines()[-1]
    except Exception:
        pass

    packages = pip_list(env_dir)
    info["packages"] = len(packages)

    total = 0
    for base, _, files in os.walk(env_dir):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(base, f))
            except OSError:
                pass
    from .utils import human_size

    info["size"] = human_size(total)
    return info


def destroy(env_dir: str, log: Optional[LogFn] = None):
    """删除虚拟环境（用于环境损坏时重建）。"""
    if not os.path.isdir(env_dir):
        return
    _log(log, "正在删除旧环境：{}".format(env_dir))
    shutil.rmtree(env_dir, ignore_errors=True)


def modules_available(env_dir: str, modules: List[str]) -> Dict[str, bool]:
    """在虚拟环境里实际检查这些 import 名能否被找到（比只看 pip list 更可靠）。"""
    modules = [m for m in dict.fromkeys(modules) if m]
    if not modules:
        return {}
    code = (
        "import json, sys\n"
        "from importlib.util import find_spec\n"
        "result = {}\n"
        "for name in sys.argv[1:]:\n"
        "    try:\n"
        "        result[name] = find_spec(name) is not None\n"
        "    except Exception:\n"
        "        result[name] = False\n"
        "print(json.dumps(result))\n"
    )
    try:
        completed = subprocess.run(
            [env_python(env_dir), "-c", code] + modules,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if completed.returncode != 0:
            return {}
        import json

        return json.loads(completed.stdout.strip().splitlines()[-1] or "{}")
    except Exception:
        return {}


def pip_check_conflicts(env_dir: str) -> List[Dict[str, str]]:
    """返回虚拟环境里 pip check 报告的版本冲突。"""
    code, output = run_in_env(env_dir, ["-m", "pip", "check"], timeout=300)
    return _parse_pip_check(output)
