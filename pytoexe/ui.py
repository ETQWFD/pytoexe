import json
import logging
import os
import platform
import stat
import sys

import eel
from eel import chrome, edge

from . import __version__, certificate, config, dialogs, env_manager, depscan, packaging, project, utils

LOGGING_HANDLER_NAME = "pytoexe logging handler"


# Setup eels root folder
eel.init(config.FRONTEND_ASSET_FOLDER)


def __setup_logging_ui_forwarding():
    pyinstaller_logger = logging.getLogger("PyInstaller")
    if not any([i.get_name() == LOGGING_HANDLER_NAME for i in pyinstaller_logger.handlers]):
        handler = logging.StreamHandler(utils.ForwardToFunctionStream(send_message_to_ui_output))
        handler.set_name(LOGGING_HANDLER_NAME)
        handler.setFormatter(logging.Formatter("%(relativeCreated)d %(levelname)s: %(message)s"))
        pyinstaller_logger.addHandler(handler)

    module_logger = logging.getLogger("pytoexe")
    if not any([i.get_name() == LOGGING_HANDLER_NAME for i in module_logger.handlers]):
        handler = logging.StreamHandler(utils.ForwardToFunctionStream(send_message_to_ui_output))
        handler.set_name(LOGGING_HANDLER_NAME)
        handler.setFormatter(logging.Formatter("%(message)s"))
        module_logger.addHandler(handler)


def __get_pyinstaller_options():
    options = packaging.get_pyinstaller_options()
    for option in options:
        if isinstance(option.get("choices"), set):
            option["choices"] = list(option["choices"])
    return options


def __can_use_chrome():
    return chrome.find_path() and os.path.exists(chrome.find_path())


def __can_use_edge():
    return edge.find_path()



def _enrich_analysis(analysis, installed):
    """把“环境里是否已安装/版本”补充进分析结果，供界面表格展示。"""
    import re as _re

    for item in analysis.get("dependencies", []):
        dist = (item.get("distribution") or "")
        if not dist:
            item["inEnv"] = False
            item["envVersion"] = ""
            continue
        base = _re.split(r"[<>=!;\[]", dist)[0].strip().lower().replace("_", "-")
        env_version = installed.get(base) or installed.get(base.replace("-", "_"))
        item["inEnv"] = bool(env_version)
        item["envVersion"] = env_version or ""
    analysis["envPackages"] = len(installed)
    return analysis


@eel.expose
def initialise():
    """界面打开后调用，返回初始化数据。"""
    __setup_logging_ui_forwarding()

    return {
        "appName": config.APP_NAME,
        "appTitle": config.APP_TITLE,
        "appVersion": __version__,
        "author": config.APP_AUTHOR,
        "website": config.APP_WEBSITE,
        "platform": platform.system(),
        "pythonVersion": sys.version.split()[0],
        "pythonExecutable": sys.executable,
        "filename": config.package_filename,
        "suppliedUiConfiguration": config.supplied_ui_configuration,
        "options": __get_pyinstaller_options(),
        "warnings": utils.get_warnings(),
        "pathSeparator": os.pathsep,
        "defaultOutputFolder": config.default_output_directory,
        "defaultEnvDir": os.path.abspath(config.DEFAULT_ENV_DIR),
        "envStatus": env_manager.status(config.DEFAULT_ENV_DIR),
        "interpreters": depscan.list_interpreters(),
        "languageHint": "zh",
        "propertiesDefaults": {
            "enabled": False,
            "productName": "",
            "fileDescription": "",
            "companyName": "",
            "copyright": "",
            "productVersion": "1.0.0.0",
            "fileVersion": "",
            "internalName": "",
            "originalFilename": "",
            "trademarks": "",
            "comments": "",
        },
    }


@eel.expose
def open_output_in_explorer(output_directory, input_filename, is_one_file):
    utils.open_output_in_explorer(output_directory, input_filename, is_one_file)


@eel.expose
def open_path(path):
    """在文件管理器里打开指定文件或目录。"""
    if not path or not os.path.exists(path):
        return False
    if platform.system() == "Windows":
        os.startfile(path)  # type: ignore[attr-defined]
    elif platform.system() == "Darwin":
        os.system('open "{}"'.format(path))
    else:
        os.system('xdg-open "{}" &'.format(path))
    return True


@eel.expose
def ask_file(file_type):
    return dialogs.ask_file(file_type)


@eel.expose
def ask_files():
    return dialogs.ask_files()


@eel.expose
def ask_folder():
    return dialogs.ask_folder()


@eel.expose
def does_file_exist(file_path):
    return os.path.isfile(file_path)


@eel.expose
def does_folder_exist(path):
    return os.path.isdir(path)


@eel.expose
def is_file_an_ico(file_path):
    if not os.path.isfile(file_path):
        return None
    with open(file_path, "rb") as f:
        return f.read(4) == b"\x00\x00\x01\x00"


@eel.expose
def convert_path_to_absolute(path: str) -> str:
    if not os.path.exists(path):
        return path
    return os.path.abspath(path)


@eel.expose
def import_configuration():
    file_path = dialogs.ask_file("json")
    if file_path is not None:
        with open(file_path, encoding="utf-8") as f:
            return json.load(f)
    return None


@eel.expose
def export_configuration(configuration):
    file_path = dialogs.ask_file_save_location("json")
    if file_path is not None:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(configuration, f, indent=2, ensure_ascii=False)


@eel.expose
def export_script_configuration(command):
    file_path = dialogs.ask_file_save_location("script")
    if file_path is not None:
        with open(file_path, "w", encoding="utf-8") as f:
            if os.name == "nt":
                f.write("@echo off\nREM ")
            else:
                f.write("#!/bin/bash\n# ")
            f.write("本文件由 pytoexe 生成（by ETC）。\n")
            f.write(command)
            f.write("\n")
            f.write("pause\n" if os.name == "nt" else 'read -p "按回车键关闭..."\n')
        if os.name != "nt":
            try:
                current_mode = os.stat(file_path).st_mode
                os.chmod(file_path, current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            except Exception:
                pass


@eel.expose
def will_packaging_overwrite_existing(file_path, manual_name, one_file, output_folder):
    return packaging.will_packaging_overwrite_existing(file_path, manual_name, one_file, output_folder)


@eel.expose
def analyse_dependencies(script_path, env_dir=None):
    """检测脚本依赖，并对比虚拟环境里的安装情况。"""
    if not script_path or not os.path.isfile(script_path):
        return {"ok": False, "message": "请先选择存在的 Python 脚本。"}

    env_dir = env_dir or config.DEFAULT_ENV_DIR
    installed = env_manager.pip_list(env_dir) if env_manager.env_exists(env_dir) else {}
    analysis = depscan.analyse_script(script_path, target_installed=installed)
    _enrich_analysis(analysis, installed)

    analysis["ok"] = True
    analysis["envDir"] = os.path.abspath(env_dir)
    analysis["envExists"] = env_manager.env_exists(env_dir)
    return analysis


@eel.expose
def prepare_environment(env_dir=None, base_python=None):
    """创建/修复虚拟打包环境并同步 PyInstaller。"""
    env_dir = os.path.abspath(env_dir or config.DEFAULT_ENV_DIR)

    def log(message):
        send_message_to_ui_output(str(message) + "\n")

    try:
        env_manager.create_env(env_dir, base_python=base_python, log=log)
        env_manager.ensure_pyinstaller(env_dir, log=log)
        log("打包环境已就绪。")
        return {"ok": True, "status": env_manager.status(env_dir)}
    except Exception as e:
        return {"ok": False, "message": str(e), "status": env_manager.status(env_dir)}


@eel.expose
def environment_status(env_dir=None):
    return env_manager.status(os.path.abspath(env_dir or config.DEFAULT_ENV_DIR))


@eel.expose
def reset_environment(env_dir=None):
    env_dir = os.path.abspath(env_dir or config.DEFAULT_ENV_DIR)
    try:
        env_manager.destroy(env_dir)
        return {"ok": True, "status": env_manager.status(env_dir)}
    except Exception as e:
        return {"ok": False, "message": str(e)}


@eel.expose
def get_interpreters():
    return depscan.list_interpreters()


@eel.expose
def package(command, non_pyinstaller_options):
    """UI 调用：执行打包。"""
    options = {
        "increaseRecursionLimit": bool(non_pyinstaller_options.get("increaseRecursionLimit")),
        "outputDirectory": non_pyinstaller_options.get("outputDirectory") or config.default_output_directory,
        "environment": non_pyinstaller_options.get("environment") or {},
        "properties": non_pyinstaller_options.get("properties") or {},
        "distribution": non_pyinstaller_options.get("distribution") or {},
        "certificate": non_pyinstaller_options.get("certificate") or {},
        "project": non_pyinstaller_options.get("project") or {},
    }

    def on_stage(stage_name, detail):
        try:
            eel.setBuildStage(stage_name, detail)()
        except Exception:
            pass

    result = packaging.package(
        pyinstaller_command=command,
        options=options,
        on_output=send_message_to_ui_output,
        on_stage=on_stage,
    )

    send_message_to_ui_output("\n")
    try:
        eel.signalPackagingComplete(result)()
    except Exception:
        pass

    if not result.get("ok"):
        try:
            eel.showPackagingError(result.get("error") or {})()
        except Exception:
            pass
        if config.ui_open_mode == config.UIOpenMode.NONE:
            error = result.get("error") or {}
            dialogs.message_box(error.get("title", "打包失败"), error.get("summary", "请查看日志"))
    return result


def _work_dir(name: str) -> str:
    base = getattr(config, "temporary_directory", "") or ""
    root = os.path.join(base or os.path.join(os.path.expanduser("~"), ".pytoexe", "tmp"), "projects")
    os.makedirs(root, exist_ok=True)
    return os.path.join(root, name)


@eel.expose
def prepare_project(source_path, env_dir=None, base_python=None):
    """选择脚本/压缩包后全自动：解压 → 建环境 → 扫描全部代码 → 安装依赖 → 复检。

    返回 ready=True 才允许点击“开始打包”；未就绪时前端会禁用按钮并说明原因。
    """
    if not source_path:
        return {"ok": False, "ready": False, "stage": "project", "message": "请先选择 .py 脚本或包含 main.py 的 .zip 压缩包。"}

    env_dir = os.path.abspath(env_dir or config.DEFAULT_ENV_DIR)
    base_python = base_python or sys.executable

    def log(message):
        send_message_to_ui_output(str(message) + "\n")

    try:
        project_info = project.prepare(source_path, _work_dir("current"))
    except project.ProjectError as e:
        return {"ok": False, "ready": False, "stage": "project", "message": str(e)}
    except Exception as e:
        return {"ok": False, "ready": False, "stage": "project", "message": "处理项目失败：{}".format(e)}

    try:
        env_manager.create_env(env_dir, base_python=base_python, log=log)
        env_manager.ensure_pyinstaller(env_dir, log=log)
    except Exception as e:
        return {
            "ok": False, "ready": False, "stage": "environment",
            "message": "准备虚拟打包环境失败：{}".format(e),
            "project": project_info, "environment": env_manager.status(env_dir),
        }

    try:
        installed = env_manager.pip_list(env_dir)
        analysis = depscan.analyse_project(project_info["root"], entry=project_info["entry"], target_installed=installed)
        sync = {"installed": [], "reinstalled": [], "removed": [], "problems": []}
        if analysis["requirements"]:
            log("正在安装缺失依赖：{}".format("、".join(
                (d.get("distribution") or d["module"]) for d in analysis["requirements"]
            )))
            sync = env_manager.sync_requirements(env_dir, analysis["requirements"], log=log)

        installed = env_manager.pip_list(env_dir)
        analysis = depscan.analyse_project(project_info["root"], entry=project_info["entry"], target_installed=installed)
        _enrich_analysis(analysis, installed)

        modules = [d["module"] for d in analysis["dependencies"] if (not d["local"]) and d["status"] in ("missing", "mismatch")]
        module_check = env_manager.modules_available(env_dir, modules)
        unresolved = [
            d for d in analysis["dependencies"]
            if (not d["local"]) and d["status"] in ("missing", "mismatch") and not module_check.get(d["module"], False)
        ]

        analysis["envDir"] = env_dir
        analysis["envExists"] = True

        ready = not unresolved and not (sync.get("problems") or [])
        if ready:
            message = "依赖已就绪，可以开始打包。"
        elif unresolved:
            message = "还有 {} 个依赖没有安装成功：{}".format(
                len(unresolved), "、".join(d["module"] for d in unresolved)
            )
        else:
            message = "依赖同步过程中出现问题：{}".format("；".join((sync.get("problems") or [])[:2]))

        return {
            "ok": True,
            "ready": ready,
            "stage": "ready" if ready else "dependencies",
            "message": message,
            "project": project_info,
            "analysis": _enrich_analysis(analysis, installed),
            "sync": sync,
            "environment": env_manager.status(env_dir),
        }
    except Exception as e:
        return {
            "ok": False, "ready": False, "stage": "environment",
            "message": "准备依赖失败：{}".format(e),
            "project": project_info, "environment": env_manager.status(env_dir),
        }


@eel.expose
def validate_certificate(path, password=""):
    """界面即时校验证书格式；打包前还会做一次更严格的解析校验。"""
    return certificate.describe(path, password, strict=False)


@eel.expose
def project_info(source_path):
    """只解析项目来源，不创建环境（用于快速展示项目信息）。"""
    try:
        return {"ok": True, "project": project.prepare(source_path, _work_dir("current"))}
    except project.ProjectError as e:
        return {"ok": False, "message": str(e)}
    except Exception as e:
        return {"ok": False, "message": "处理项目失败：{}".format(e)}


@eel.expose
def about():
    return {
        "name": config.APP_TITLE,
        "version": __version__,
        "author": config.APP_AUTHOR,
        "description": "基于 auto-py-to-exe 二次开发的 Python 打包工具：内置虚拟打包环境、自动依赖检测与修复、中文界面、程序属性与证书签名、打包后分发。",
        "license": "MIT",
        "website": config.APP_WEBSITE,
    }


@eel.expose
def open_log_file(path):
    return open_path(path)


def send_message_to_ui_output(message):
    try:
        eel.putMessageInOutput(message)()
    except Exception:
        pass


def start(open_mode):
    """启动 Eel 界面。"""
    try:
        chrome_available = bool(__can_use_chrome())
        edge_available = bool(__can_use_edge())

        if open_mode == config.UIOpenMode.CHROME_OR_EDGE and chrome_available:
            print("正在新的 Chrome 窗口中打开界面，请勿关闭此终端。")
            eel.start("index.html", size=(760, 860), port=0, mode="chrome")
        elif open_mode == config.UIOpenMode.CHROME_OR_EDGE and edge_available:
            print("正在新的 Edge 窗口中打开界面，请勿关闭此终端。")
            eel.start("index.html", size=(760, 860), port=0, mode="edge")
        elif open_mode == config.UIOpenMode.DEFAULT_BROWSER or (
            open_mode == config.UIOpenMode.CHROME_OR_EDGE and not chrome_available and not edge_available
        ):
            print("正在系统默认浏览器中打开界面，请勿关闭此终端。")
            eel.start("index.html", size=(760, 860), port=0, mode="user default")
        else:
            port = utils.get_port()
            print("服务已启动：http://localhost:{}/index.html".format(port))
            print("使用 Ctrl+C 结束。")
            eel.start("index.html", host="localhost", port=port, mode=None, close_callback=lambda x, y: None)
    except (SystemExit, KeyboardInterrupt):
        pass
