from __future__ import annotations

import datetime
import os
import platform
import shlex
import shutil
import subprocess
import sys
import time
import zipfile
from typing import Callable, Dict, List, Optional

from . import __version__ as version
from . import config, depscan, diagnostics, env_manager, exeinfo
from . import certificate as certlib
from . import project
from .utils import human_size, sanitize_filename

LogFn = Callable[[str], None]
StageFn = Callable[[str, str], None]


# ---------------------------------------------------------------------------
# PyInstaller 参数（供界面动态生成高级选项）
# ---------------------------------------------------------------------------

_FALLBACK_OPTIONS = [
    {"dest": "name", "option_strings": ["-n", "--name"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "生成的可执行文件名称", "metavar": "NAME"},
    {"dest": "onefile", "option_strings": ["-F", "--onefile"], "nargs": 0, "const": True, "default": False, "choices": None, "help": "打包成单个文件", "metavar": None},
    {"dest": "onedir", "option_strings": ["-D", "--onedir"], "nargs": 0, "const": True, "default": True, "choices": None, "help": "打包成文件夹（默认）", "metavar": None},
    {"dest": "console", "option_strings": ["-c", "--console", "--nowindowed"], "nargs": 0, "const": True, "default": True, "choices": None, "help": "显示控制台窗口（默认）", "metavar": None},
    {"dest": "windowed", "option_strings": ["-w", "--windowed", "--noconsole"], "nargs": 0, "const": True, "default": False, "choices": None, "help": "隐藏控制台窗口（GUI 程序）", "metavar": None},
    {"dest": "icon_file", "option_strings": ["-i", "--icon"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "程序图标 (.ico/.icns)", "metavar": "FILE.ico"},
    {"dest": "datas", "option_strings": ["--add-data"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "附加文件或文件夹，格式 源路径:目标路径", "metavar": "SOURCE:DEST"},
    {"dest": "binaries", "option_strings": ["--add-binary"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "附加二进制文件", "metavar": "SOURCE:DEST"},
    {"dest": "hiddenimports", "option_strings": ["--hidden-import"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "隐藏导入：自动分析漏掉的模块", "metavar": "MODULENAME"},
    {"dest": "collect_all", "option_strings": ["--collect-all"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "收集指定包的全部数据、二进制和子模块", "metavar": "PACKAGENAME"},
    {"dest": "collect_data", "option_strings": ["--collect-data"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "收集指定包的数据文件", "metavar": "PACKAGENAME"},
    {"dest": "collect_binaries", "option_strings": ["--collect-binaries"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "收集指定包的二进制文件", "metavar": "PACKAGENAME"},
    {"dest": "collect_submodules", "option_strings": ["--collect-submodules"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "收集指定包的全部子模块", "metavar": "PACKAGENAME"},
    {"dest": "excludes", "option_strings": ["--exclude-module"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "排除不需要打包的模块（可减小体积）", "metavar": "MODULENAME"},
    {"dest": "upx_dir", "option_strings": ["--upx-dir"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "UPX 压缩工具所在目录", "metavar": "DIR"},
    {"dest": "noupx", "option_strings": ["--noupx"], "nargs": 0, "const": True, "default": False, "choices": None, "help": "不使用 UPX 压缩", "metavar": None},
    {"dest": "clean_build", "option_strings": ["--clean"], "nargs": 0, "const": True, "default": False, "choices": None, "help": "打包前清理缓存和临时文件", "metavar": None},
    {"dest": "debug", "option_strings": ["-d", "--debug"], "nargs": 1, "const": None, "default": None, "choices": ["all", "imports", "bootloader", "noarchive"], "help": "调试模式，输出更详细的日志", "metavar": "DEBUG"},
    {"dest": "strip", "option_strings": ["--strip"], "nargs": 0, "const": True, "default": False, "choices": None, "help": "对可执行文件和库执行符号剥离（Linux/macOS）", "metavar": None},
    {"dest": "loglevel", "option_strings": ["--log-level"], "nargs": 1, "const": None, "default": None, "choices": ["TRACE", "DEBUG", "INFO", "WARN", "DEPRECATION", "ERROR", "FATAL"], "help": "打包日志等级", "metavar": "LEVEL"},
    {"dest": "version_file", "option_strings": ["--version-file"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "版本信息文件（Windows）", "metavar": "FILE"},
    {"dest": "manifest", "option_strings": ["--manifest"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "嵌入的清单文件（Windows）", "metavar": "FILE"},
    {"dest": "uac_admin", "option_strings": ["--uac-admin"], "nargs": 0, "const": True, "default": False, "choices": None, "help": "请求管理员权限运行（Windows）", "metavar": None},
    {"dest": "runtime_tmpdir", "option_strings": ["--runtime-tmpdir"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "运行时解压目录", "metavar": "PATH"},
    {"dest": "paths", "option_strings": ["-p", "--paths"], "nargs": 1, "const": None, "default": None, "choices": None, "help": "额外的模块搜索路径", "metavar": "DIR"},
]


def _normalise_option(action) -> Dict[str, object]:
    return {
        "dest": action.dest,
        "option_strings": list(action.option_strings),
        "nargs": action.nargs,
        "const": action.const,
        "default": action.default,
        "choices": list(action.choices) if isinstance(action.choices, (set, tuple)) else (
            list(action.choices) if isinstance(action.choices, list) else action.choices
        ),
        "help": action.help or "",
        "metavar": action.metavar,
    }


def get_pyinstaller_options() -> List[Dict[str, object]]:
    """读取 PyInstaller 自身的参数表；导入失败时退回内置清单。"""
    try:
        import argparse

        from PyInstaller.building.build_main import __add_options as add_build_options
        from PyInstaller.building.makespec import __add_options as add_makespec_options
        from PyInstaller.log import __add_options as add_log_options

        parser = argparse.ArgumentParser()
        add_makespec_options(parser)
        add_build_options(parser)
        add_log_options(parser)
        parser.add_argument("filenames", metavar="scriptname", nargs="+")

        options = []
        for action in parser._actions:
            if action.help == argparse.SUPPRESS:
                continue
            options.append(_normalise_option(action))
        return options
    except Exception:
        return list(_FALLBACK_OPTIONS)


# ---------------------------------------------------------------------------
# 打包
# ---------------------------------------------------------------------------


def will_packaging_overwrite_existing(file_path: str, manual_name: Optional[str], one_file: bool, output_folder: str):
    """检查输出目录里是否已有同名产物。"""
    if not output_folder or not os.path.exists(output_folder):
        return False

    no_extension = manual_name if manual_name else os.path.splitext(os.path.basename(file_path))[0]
    names = os.listdir(output_folder)
    if one_file:
        return any(name in names for name in ("{}.exe".format(no_extension), no_extension))
    return no_extension in names


def _split_command(command: str, windows: Optional[bool] = None) -> List[str]:
    """拆分命令行。Windows 下不能用 POSIX 规则，否则路径里的反斜杠会被吃掉。"""
    if not command:
        return []

    if windows is None:
        windows = os.name == "nt"

    if windows:
        args = shlex.split(command, posix=False)
        args = [
            token[1:-1] if len(token) >= 2 and token[0] == token[-1] and token[0] in ("\"", "'") else token
            for token in args
        ]
    else:
        args = shlex.split(command)

    if args and os.path.basename(args[0]).lower().startswith("pyinstaller"):
        args = args[1:]
    return args


def _get_arg_value(args: List[str], names: tuple, default=None):
    for index, arg in enumerate(args):
        if arg in names and index + 1 < len(args):
            return args[index + 1]
        for name in names:
            if arg.startswith(name + "="):
                return arg.split("=", 1)[1]
    return default


def _has_flag(args: List[str], names: tuple) -> bool:
    return any(arg in names for arg in args)


def _log_to_file(lines: List[str], prefix: str = "build") -> str:
    os.makedirs(config.LOG_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(config.LOG_DIR, "{}-{}.log".format(prefix, stamp))
    with open(path, "w", encoding="utf-8", errors="replace") as f:
        f.write("\n".join(lines))
    return path


def _build_env(
    env_dir: str,
    base_python: Optional[str],
    script: str,
    log: LogFn,
    stage: StageFn,
    project_info: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """准备虚拟环境、扫描整个项目并同步依赖（装缺失、纠正版本、清理冲突）。"""
    project_info = project_info or {}
    root = project_info.get("root") or os.path.dirname(script)
    entry = project_info.get("entry") or script

    stage("environment", "正在准备虚拟打包环境")
    env_manager.create_env(env_dir, base_python=base_python, log=log)

    stage("pyinstaller", "正在检查 PyInstaller")
    pyinstaller_version = env_manager.ensure_pyinstaller(env_dir, log=log)

    stage("analysis", "正在扫描项目全部代码，检测依赖")
    target_packages = env_manager.pip_list(env_dir)
    analysis = depscan.analyse_project(root, entry=entry, target_installed=target_packages)
    third_party = [d for d in analysis["dependencies"] if not d["local"]]
    scanned_files = set()
    for dep in analysis["dependencies"]:
        scanned_files.update(dep.get("files") or [])
    log("扫描 {} 个 Python 文件，检测到 {} 个第三方模块，其中 {} 个需要安装。".format(
        len(scanned_files), len(third_party), len(analysis["requirements"])
    ))

    sync_result = {"installed": [], "reinstalled": [], "removed": [], "problems": []}
    if analysis["requirements"]:
        stage("sync", "正在同步依赖（安装缺失 / 清理冲突）")
        sync_result = env_manager.sync_requirements(env_dir, analysis["requirements"], log=log)

    # 安装完再扫一遍，确认没有遗漏
    target_packages = env_manager.pip_list(env_dir)
    analysis = depscan.analyse_project(root, entry=entry, target_installed=target_packages)

    def _still_unresolved(current):
        modules = [
            d["module"]
            for d in current["dependencies"]
            if (not d["local"]) and d["status"] in ("missing", "mismatch")
        ]
        check = env_manager.modules_available(env_dir, modules)
        return [d for d in current["dependencies"] if (not d["local"]) and d["status"] in ("missing", "mismatch") and not check.get(d["module"], False)], check

    unresolved, module_check = _still_unresolved(analysis)
    if unresolved:
        log("仍有依赖未安装成功，再尝试同步一次：{}".format(", ".join(d["module"] for d in unresolved)))
        sync_result = env_manager.sync_requirements(env_dir, analysis["requirements"], log=log)
        target_packages = env_manager.pip_list(env_dir)
        analysis = depscan.analyse_project(root, entry=entry, target_installed=target_packages)
        unresolved, module_check = _still_unresolved(analysis)

    return {
        "path": os.path.abspath(env_dir),
        "python": env_manager.env_python(env_dir),
        "pyinstaller": pyinstaller_version,
        "analysis": analysis,
        "sync": sync_result,
        "moduleCheck": module_check,
        "unresolved": unresolved,
    }


def _distribution_package(
    artifact_path: str,
    output_dir: str,
    options: Dict[str, object],
    properties: Dict[str, object],
    log: LogFn,
) -> Dict[str, object]:
    """打包后可分发：ZIP + SHA256 + 使用说明。"""
    result: Dict[str, object] = {"zip": "", "sha256": "", "readme": "", "size": ""}
    if not options.get("enabled"):
        return result

    name = properties.get("productName") or os.path.splitext(os.path.basename(artifact_path))[0]
    version_text = str(properties.get("productVersion") or "1.0.0")
    platform_tag = {"Windows": "windows", "Darwin": "macos", "Linux": "linux"}.get(platform.system(), platform.system().lower())

    if os.path.isdir(artifact_path):
        folder = artifact_path
        size = sum(
            os.path.getsize(os.path.join(base, f))
            for base, _, files in os.walk(folder)
            for f in files
        )
    else:
        folder = ""
        size = os.path.getsize(artifact_path)
    result["size"] = human_size(size)

    if options.get("sha256", True):
        if folder:
            hashes = []
            for base, _, files in os.walk(folder):
                for f in files:
                    full = os.path.join(base, f)
                    rel = os.path.relpath(full, folder)
                    hashes.append("{}  {}".format(exeinfo.sha256_file(full), rel))
            hash_text = "\n".join(hashes)
        else:
            hash_text = "{}  {}".format(exeinfo.sha256_file(artifact_path), os.path.basename(artifact_path))
        path = os.path.join(output_dir, "SHA256SUMS.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(hash_text + "\n")
        result["sha256"] = path
        log("已生成 SHA256 校验文件：{}".format(path))

    if options.get("readme", True):
        readme_path = os.path.join(output_dir, "使用说明.txt")
        lines = [
            "{} {}".format(name, version_text),
            "=" * 40,
            "作者 / 版权：{}".format(properties.get("copyright") or "未填写"),
            "公司：{}".format(properties.get("companyName") or "未填写"),
            "",
            "本程序由 pytoexe 打包生成（by ETC）。",
            "",
            "运行方式：",
        ]
        if folder:
            lines.append("  进入程序文件夹，双击其中的主程序即可启动。")
        else:
            lines.append("  双击 {} 即可启动。".format(os.path.basename(artifact_path)))
        lines += ["", "校验方式：", "  使用 SHA256SUMS.txt 校验文件完整性，避免文件被篡改。"]
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        result["readme"] = readme_path

    if options.get("zip", True):
        zip_name = "{}-{}-{}.zip".format(sanitize_filename(name), sanitize_filename(version_text), platform_tag)
        zip_path = os.path.join(output_dir, zip_name)
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            if folder:
                folder_name = os.path.basename(folder.rstrip("/\\")) or sanitize_filename(name)
                for base, _, files in os.walk(folder):
                    for f in files:
                        full = os.path.join(base, f)
                        zf.write(full, os.path.join(folder_name, os.path.relpath(full, folder)))
            else:
                zf.write(artifact_path, os.path.basename(artifact_path))
            for extra in (result.get("sha256"), result.get("readme")):
                if extra and os.path.isfile(extra):
                    zf.write(extra, os.path.basename(extra))
        result["zip"] = zip_path
        log("已生成分发压缩包：{}".format(zip_path))

    return result


def package(
    pyinstaller_command: str,
    options: Dict[str, object],
    on_output: Optional[LogFn] = None,
    on_stage: Optional[StageFn] = None,
):
    """执行打包。返回结构化结果，失败时包含中文诊断信息。"""
    started = time.time()
    lines: List[str] = []

    def log(message: str):
        text = str(message)
        lines.append(text)
        if on_output:
            try:
                on_output(text + ("\n" if not text.endswith("\n") else ""))
            except Exception:
                pass

    def stage(name: str, detail: str):
        if on_stage:
            try:
                on_stage(name, detail)
            except Exception:
                pass

    options = options or {}
    properties = options.get("properties") or {}
    environment_options = options.get("environment") or {}
    distribution_options = options.get("distribution") or {}
    certificate = options.get("certificate") or {}
    project_info = options.get("project") or {}

    output_directory = os.path.abspath(options.get("outputDirectory") or "output")
    env_dir = os.path.abspath(environment_options.get("path") or config.DEFAULT_ENV_DIR)
    use_venv = environment_options.get("mode", "venv") != "current"
    base_python = environment_options.get("python") or sys.executable

    log("pytoexe v{} - 打包开始".format(version))
    log("工作目录：{}".format(config.temporary_directory))

    # 1. 解析命令
    args = _split_command(pyinstaller_command)
    if not args:
        return _failure("没有提供有效的打包命令。", lines, "command")

    script = None
    if project_info.get("entry") and os.path.isfile(str(project_info["entry"])):
        script = str(project_info["entry"])
    if script is None:
        for candidate in reversed(args):
            if candidate.endswith((".py", ".pyw", ".spec")):
                script = candidate
                break
    if script is None or not os.path.isfile(script):
        diagnosis = {
            "ok": False,
            "exitCode": 2,
            "title": "找不到入口脚本",
            "summary": "命令里没有找到存在的 .py 脚本：{}".format(script or "未填写"),
            "location": None,
            "issues": [
                {
                    "title": "脚本路径无效",
                    "reason": "「脚本位置」为空或指向的文件不存在。",
                    "suggestion": "在「脚本位置」里选择真实的 .py 文件后重新打包。",
                    "raw": pyinstaller_command,
                }
            ],
            "hint": "",
            "raw": pyinstaller_command,
            "extra": "",
        }
        return _failure_with_diagnosis(diagnosis, lines)

    script = os.path.abspath(script)
    script_root = os.path.dirname(script)
    one_file = _has_flag(args, ("-F", "--onefile"))
    default_name = os.path.splitext(os.path.basename(script))[0]
    name_from_args = _get_arg_value(args, ("-n", "--name"), None)
    if name_from_args:
        name = name_from_args
    elif project_info.get("kind") == "archive" and project_info.get("archiveName"):
        # 压缩包项目默认用压缩包名，而不是入口文件 main.py
        name = sanitize_filename(str(project_info["archiveName"])) or default_name
        args += ["--name", name]
        log("压缩包项目默认使用压缩包名作为程序名：{}".format(name))
    else:
        name = default_name

    # 1.5 证书严格校验（启用签名必须提供真实可用的 .pfx/.p12）
    if certificate.get("enabled"):
        cert_path = str(certificate.get("path") or "")
        try:
            cert_info = certlib.prepare_for_signing(cert_path, str(certificate.get("password") or ""))
            log("证书校验通过：{}（有效期至 {}）".format(cert_info.get("commonName") or os.path.basename(cert_path), cert_info.get("notAfter") or "未知"))
        except certlib.CertificateError as e:
            diagnosis = {
                "ok": False,
                "exitCode": 2,
                "title": "证书校验失败",
                "summary": str(e),
                "location": None,
                "issues": [
                    {
                        "title": "代码签名证书不可用",
                        "reason": str(e),
                        "suggestion": "重新选择包含私钥的 .pfx/.p12 证书；密码错误时请填写正确密码。不需要签名可以关闭“打包完成后使用证书签名”。",
                        "raw": cert_path,
                    }
                ],
                "hint": "",
                "raw": "",
                "extra": "",
            }
            return _failure_with_diagnosis(diagnosis, lines)

    # 2. 打包环境
    env_info: Dict[str, object] = {}
    warnings: List[str] = []
    if use_venv:
        try:
            env_info = _build_env(env_dir, base_python, script, log, stage, project_info=project_info)
        except Exception as e:
            return _failure_with_diagnosis(diagnostics.friendly_exception(e, "准备打包环境"), lines)
        python_exe = env_info["python"]
    else:
        stage("analysis", "正在检测项目依赖（当前环境模式）")
        analysis = depscan.analyse_script(script)
        env_info = {"path": sys.executable, "python": sys.executable, "pyinstaller": "", "analysis": analysis, "sync": {}}
        python_exe = sys.executable
        missing = [d for d in analysis["dependencies"] if not d["local"] and d["status"] in ("missing", "unknown")]
        if missing:
            warnings.append("当前环境缺少模块：{}。建议切换到内置虚拟环境打包。".format(", ".join(m["module"] for m in missing)))

    # 2.0 依赖闸门：依赖没有全部装进虚拟环境，就不允许打包
    if use_venv:
        unresolved = env_info.get("unresolved") or []
        if unresolved:
            issues = [
                {
                    "title": "依赖未安装：{}".format(d["module"]),
                    "reason": "项目代码 import 了 {}，但虚拟环境里仍然找不到它，打包后运行必然报错。".format(d["module"]),
                    "suggestion": "检查网络后重试；或手动执行：{} -m pip install {}。".format(
                        env_manager.env_python(env_dir), d.get("distribution") or d["module"]
                    ),
                    "raw": "",
                }
                for d in unresolved
            ]
            diagnosis = {
                "ok": False,
                "exitCode": 2,
                "title": "依赖不就绪，已停止打包",
                "summary": "还有 {} 个依赖没有装进虚拟环境：{}".format(
                    len(unresolved), "、".join(d["module"] for d in unresolved)
                ),
                "location": None,
                "issues": issues,
                "hint": "依赖缺失会导致打出来的程序一运行就报错，所以 pytoexe 会先拦住。",
                "raw": "",
                "extra": "",
            }
            return _failure_with_diagnosis(diagnosis, lines)

    # 3. 版本信息（Windows 资源）
    version_file = None
    if properties.get("enabled"):
        if platform.system() == "Windows":
            stage("properties", "正在生成程序属性")
            version_file = os.path.join(config.temporary_directory, "pytoexe_version_info.txt")
            exeinfo.build_version_file(properties, version_file)
            log("已生成版本信息文件：{}".format(version_file))
        else:
            warnings.append("程序属性（版权/版本信息）只对 Windows 的 exe 生效，当前系统已跳过该步骤。")

    # 4. 组装 PyInstaller 命令
    dist_path = os.path.join(config.temporary_directory, "application")
    build_path = os.path.join(config.temporary_directory, "build")
    extra_args = [
        "--distpath", dist_path,
        "--workpath", build_path,
        "--specpath", config.temporary_directory,
        "--noconfirm",
    ]
    final_args = list(args)

    # 压缩包项目：自动带上项目资源文件与模块搜索路径
    if project_info.get("kind") == "archive":
        if not _has_flag(final_args, ("-p", "--paths")):
            final_args += ["--paths", script_root]
        data_files = list(project_info.get("dataFiles") or [])
        if data_files:
            for rel in data_files[:400]:
                source = os.path.join(script_root, rel)
                dest = os.path.dirname(rel).replace("\\", "/") or "."
                final_args += ["--add-data", "{}{}{}".format(source, os.pathsep, dest)]
            log("已自动附带 {} 个项目资源文件（程序里请用 sys._MEIPASS 读取）。".format(len(data_files[:400])))

    if version_file and not _has_flag(final_args, ("--version-file",)):
        final_args += ["--version-file", version_file]
    final_args += extra_args

    stage("build", "正在调用 PyInstaller 打包")
    log("执行的命令：{} -m PyInstaller {}".format(python_exe, " ".join(final_args)))

    high_recursion = bool(options.get("increaseRecursionLimit"))
    sys.setrecursionlimit(5000 if high_recursion else config.DEFAULT_RECURSION_LIMIT)

    code, output = _run_build(python_exe, final_args, script_root, log, recursion_limit=high_recursion)
    if code != 0:
        diagnosis = diagnostics.diagnose(output, code)
        return _failure_with_diagnosis(diagnosis, lines)

    # 5. 找到产物
    stage("package", "正在整理打包产物")
    artifact = _find_artifact(dist_path, name, one_file)
    if artifact is None:
        diagnosis = diagnostics.diagnose(output + "\nERROR: PyInstaller 报告成功，但没有找到生成的程序。", 1)
        diagnosis["title"] = "打包异常：没有找到生成的程序"
        return _failure_with_diagnosis(diagnosis, lines)

    os.makedirs(output_directory, exist_ok=True)
    final_artifact = _copy_artifact(artifact, output_directory)
    log("产物已输出到：{}".format(final_artifact))

    # 6. 签名
    signature: Dict[str, object] = {}
    if certificate.get("enabled") and certificate.get("path"):
        stage("sign", "正在进行代码签名")
        signature = exeinfo.sign_executable(
            final_artifact if os.path.isfile(final_artifact) else artifact,
            certificate.get("path", ""),
            certificate.get("password", ""),
            certificate.get("timestamp") or "",
            properties.get("productName") or name,
            "https://github.com/ETQWFD/pytoexe",
        )
        log(signature.get("message", ""))
        if not signature.get("signed"):
            warnings.append(signature.get("message", "签名未完成"))

    # 7. 分发打包
    stage("distribute", "正在生成分发文件")
    distribution = _distribution_package(final_artifact, output_directory, distribution_options, properties, log)

    artifact_size = ""
    try:
        if os.path.isdir(final_artifact):
            total = sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(final_artifact) for f in fs)
            artifact_size = human_size(total)
        else:
            artifact_size = human_size(os.path.getsize(final_artifact))
    except Exception:
        pass

    duration = round(time.time() - started, 1)
    log("打包完成，用时 {} 秒。".format(duration))

    log_path = _log_to_file(lines)
    stage("done", "打包完成")

    return {
        "ok": True,
        "artifact": final_artifact,
        "artifactName": os.path.basename(final_artifact),
        "outputDirectory": output_directory,
        "size": artifact_size,
        "duration": duration,
        "oneFile": one_file,
        "logFile": log_path,
        "warnings": warnings,
        "signature": signature,
        "distribution": distribution,
        "environment": {
            "mode": "venv" if use_venv else "current",
            "path": env_info.get("path", ""),
            "python": env_info.get("python", ""),
            "pyinstaller": env_info.get("pyinstaller", ""),
            "analysis": env_info.get("analysis", {}),
            "sync": env_info.get("sync", {}),
        },
    }


def _run_build(python_exe: str, args: List[str], cwd: str, log: LogFn, recursion_limit: bool = False):
    env = os.environ.copy()
    env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    env["PYINSTALLER_CONFIG_DIR"] = os.path.join(config.LOG_DIR, "pyinstaller")

    if recursion_limit:
        # 用 -c 引导脚本在子进程里提高递归上限，让“提高递归上限”真正生效
        command = [
            python_exe,
            "-c",
            "import sys; sys.setrecursionlimit(5000); "
            "from PyInstaller.__main__ import run; run()",
        ] + args
        log("已启用提高递归上限（子进程递归上限 5000）。")
    else:
        command = [python_exe, "-m", "PyInstaller"] + args

    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        cwd=cwd,
        env=env,
    )
    collected: List[str] = []
    assert process.stdout is not None
    for line in process.stdout:
        clean = line.rstrip("\n")
        collected.append(clean)
        log(clean)
    process.wait()
    return process.returncode or 0, "\n".join(collected)


def _find_artifact(dist_path: str, name: str, one_file: bool) -> Optional[str]:
    if not os.path.isdir(dist_path):
        return None

    candidates = [name, name + ".exe", name + ".app"]
    for candidate in candidates:
        path = os.path.join(dist_path, candidate)
        if os.path.exists(path):
            return path
    if one_file:
        files = [os.path.join(dist_path, f) for f in os.listdir(dist_path)]
        files = [f for f in files if os.path.isfile(f)]
        if files:
            return files[0]
    folders = [os.path.join(dist_path, d) for d in os.listdir(dist_path)]
    folders = [d for d in folders if os.path.isdir(d)]
    return folders[0] if folders else None


def _copy_artifact(artifact: str, output_directory: str) -> str:
    target = os.path.join(output_directory, os.path.basename(artifact))
    if os.path.exists(target):
        if os.path.isdir(target):
            shutil.rmtree(target)
        else:
            os.remove(target)
    if os.path.isdir(artifact):
        shutil.copytree(artifact, target)
    else:
        shutil.copy2(artifact, target)
    return target


def _failure(message: str, lines: List[str], stage: str):
    diagnosis = {
        "ok": False,
        "exitCode": 1,
        "title": "打包失败",
        "summary": message,
        "location": None,
        "issues": [{"title": "打包失败", "reason": message, "suggestion": "请检查输入后重试。", "raw": ""}],
        "hint": "",
        "raw": "\n".join(lines[-200:]),
        "extra": stage,
    }
    return _failure_with_diagnosis(diagnosis, lines)


def _failure_with_diagnosis(diagnosis: Dict[str, object], lines: List[str]):
    log_path = _log_to_file(lines, prefix="error")
    return {
        "ok": False,
        "error": diagnosis,
        "logFile": log_path,
        "outputDirectory": "",
        "artifact": "",
    }


def analyse(script: str) -> Dict[str, object]:
    """界面调用：只检测依赖，不安装。"""
    return depscan.analyse_script(script)
