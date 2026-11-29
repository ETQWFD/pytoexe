"""pytoexe - 把 Python 脚本打包成可执行程序的图形化工具。

本项目基于 auto-py-to-exe（MIT License, Copyright (c) 2018 Brent Vollebregt）
进行二次开发，主要新增：内置虚拟打包环境、自动依赖检测与修复、全中文界面、
可配置的程序属性与版权/证书签名、打包后分发与中文错误诊断，
并内置自研打包引擎 pexe（fork 自 PyInstaller 6.22.3，GPL-2.0-or-later
WITH Bootloader-exception），不再依赖 pip 上安装的 PyInstaller。by ETC
"""

__version__ = "1.2.0"
__author__ = "ETC"
__license__ = "MIT"
