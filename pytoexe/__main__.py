import argparse
import logging
import os
import shutil
import sys
import tempfile

from . import __version__, config, utils, validation


def _run_gui(args):
    from . import ui

    logging.basicConfig(level=getattr(logging, args.logging_level), format="%(message)s")

    config.temporary_directory = args.build_directory_override or tempfile.mkdtemp()
    config.package_filename = args.filename
    config.supplied_ui_configuration = args.config
    config.default_output_directory = os.path.abspath(args.output_dir)
    config.language_hint = "zh"

    if args.no_ui:
        config.ui_open_mode = config.UIOpenMode.NONE
    elif args.default_browser:
        config.ui_open_mode = config.UIOpenMode.DEFAULT_BROWSER
    else:
        config.ui_open_mode = config.UIOpenMode.CHROME_OR_EDGE

    ui.start(config.ui_open_mode)

    if args.build_directory_override is None:
        shutil.rmtree(config.temporary_directory, ignore_errors=True)


def _run_cli(args):
    """命令行打包模式，便于自动化与 CI 使用。"""
    from . import packaging, project

    config.temporary_directory = tempfile.mkdtemp()
    source = os.path.abspath(args.filename)
    if not os.path.isfile(source):
        print("错误：文件不存在：{}".format(source), file=sys.stderr)
        return 2

    try:
        project_info = project.prepare(source, os.path.join(config.temporary_directory, "projects", "cli"))
    except project.ProjectError as e:
        print("项目无法打包：{}".format(e), file=sys.stderr)
        return 2

    script = project_info["entry"]
    name = args.name or project_info.get("suggestedName") or os.path.splitext(os.path.basename(script))[0]
    parts = ["pyinstaller", "--noconfirm"]
    parts.append("--onefile" if args.onefile else "--onedir")
    parts.append("--windowed" if args.windowed else "--console")
    parts += ["--name", name]
    if args.icon:
        parts += ["--icon", os.path.abspath(args.icon)]
    parts += args.extra_args if args.extra_args else []
    parts.append(script)

    options = {
        "project": project_info,
        "outputDirectory": os.path.abspath(args.output_dir),
        "increaseRecursionLimit": False,
        "environment": {
            "mode": "current" if args.no_venv else "venv",
            "path": os.path.abspath(args.env_dir or config.DEFAULT_ENV_DIR),
            "python": args.python or sys.executable,
        },
        "properties": {
            "enabled": bool(args.product_name or args.copyright),
            "productName": args.product_name or name,
            "fileDescription": args.description or "",
            "companyName": args.company or "",
            "copyright": args.copyright or "",
            "productVersion": args.version_string or "1.0.0.0",
        },
        "distribution": {"enabled": args.bundle, "zip": True, "sha256": True, "readme": True},
        "certificate": {"enabled": bool(args.certificate), "path": args.certificate or "", "password": args.cert_password or ""},
    }

    result = packaging.package(
        pyinstaller_command=" ".join(parts),
        options=options,
        on_output=lambda message: print(message, end=""),
    )

    if result.get("ok"):
        print("\n打包成功：{}（{}）".format(result.get("artifact"), result.get("size")))
        print("日志：{}".format(result.get("logFile")))
        if result.get("distribution", {}).get("zip"):
            print("分发包：{}".format(result["distribution"]["zip"]))
        return 0

    error = result.get("error") or {}
    print("\n打包失败：{}".format(error.get("title", "")))
    print(error.get("summary", ""))
    for issue in error.get("issues", []):
        print("- {}：{}".format(issue.get("title"), issue.get("suggestion")))
    if error.get("location"):
        location = error["location"]
        position = location.get("file") or ""
        if location.get("line"):
            position += " 第 {} 行".format(location["line"])
        if location.get("function"):
            position += "（{}）".format(location["function"])
        print("出错位置：{}".format(position))
    print("完整日志：{}".format(result.get("logFile")))
    return 1


def _run_doctor():
    """环境自检。"""
    import platform

    from . import depscan, env_manager

    print("pytoexe {} (by ETC)".format(__version__))
    print("Python：{} ({})".format(sys.version.split()[0], sys.executable))
    print("系统：{} {}".format(platform.system(), platform.release()))
    print("默认虚拟环境：{}（{}）".format(config.DEFAULT_ENV_DIR, "已存在" if env_manager.env_exists(config.DEFAULT_ENV_DIR) else "未创建"))
    status = env_manager.status(config.DEFAULT_ENV_DIR)
    if status["exists"]:
        print("  环境 Python：{} / PyInstaller：{} / 包数量：{} / 体积：{}".format(
            status["pythonVersion"], status["pyinstaller"] or "未安装", status["packages"], status["size"]
        ))
    print("可用解释器：")
    for interpreter in depscan.list_interpreters():
        print("  - {}".format(interpreter["label"]))
    return 0


def run():
    utils.ensure_console_encoding()
    parser = argparse.ArgumentParser(prog="pytoexe", description="把 Python 脚本打包成可执行程序（by ETC）")
    parser.add_argument("filename", nargs="?", type=validation.argparse_file_exists, default=None, help="要打包的 Python 脚本")
    parser.add_argument("-db", "--default-browser", action="store_true", help="使用系统默认浏览器打开界面")
    parser.add_argument("-nu", "--no-ui", action="store_true", help="不打开浏览器，仅启动本地服务")
    parser.add_argument("-c", "--config", type=validation.argparse_file_json, default=None, help="用 JSON 配置预填界面")
    parser.add_argument("-o", "--output-dir", default="output", help="输出目录（默认 output）")
    parser.add_argument("-bdo", "--build-directory-override", default=None, help="构建临时目录")
    parser.add_argument("--logging-level", default="ERROR", choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
    parser.add_argument("-v", "--version", action="version", version="pytoexe {}".format(__version__))

    parser.add_argument("--cli", action="store_true", help="命令行打包模式（不打开界面）")
    parser.add_argument("--doctor", action="store_true", help="输出当前环境自检信息")
    parser.add_argument("--onefile", action="store_true", help="命令行模式：打包成单文件")
    parser.add_argument("--windowed", action="store_true", help="命令行模式：隐藏控制台窗口")
    parser.add_argument("--name", default=None, help="命令行模式：程序名称")
    parser.add_argument("--icon", default=None, help="命令行模式：图标文件")
    parser.add_argument("--no-venv", action="store_true", help="命令行模式：不使用内置虚拟环境")
    parser.add_argument("--env-dir", default=None, help="命令行模式：虚拟环境目录")
    parser.add_argument("--python", default=None, help="命令行模式：创建虚拟环境所用的 Python 解释器")
    parser.add_argument("--bundle", action="store_true", help="命令行模式：生成 ZIP / SHA256 / 使用说明")
    parser.add_argument("--product-name", default=None, help="命令行模式：产品名称")
    parser.add_argument("--description", default=None, help="命令行模式：文件描述")
    parser.add_argument("--company", default=None, help="命令行模式：公司名称")
    parser.add_argument("--copyright", default=None, help="命令行模式：版权信息")
    parser.add_argument("--version-string", default=None, help="命令行模式：产品版本，如 1.0.0.0")
    parser.add_argument("--certificate", default=None, help="命令行模式：代码签名证书（.pfx/.p12）")
    parser.add_argument("--cert-password", default=None, help="命令行模式：证书密码")
    parser.add_argument("--extra-args", nargs=argparse.REMAINDER, default=[], help="命令行模式：追加给 PyInstaller 的参数")

    args = parser.parse_args()

    if args.doctor:
        sys.exit(_run_doctor())

    if args.cli:
        if not args.filename:
            parser.error("命令行打包模式必须提供脚本路径：pytoexe --cli 你的脚本.py")
        sys.exit(_run_cli(args))

    if (args.build_directory_override is not None) and (not os.path.isdir(args.build_directory_override)):
        parser.error("--build-directory-override 必须是已存在的目录")

    _run_gui(args)


if __name__ == "__main__":
    run()
