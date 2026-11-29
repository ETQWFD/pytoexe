# pytoexe

**把 Python 脚本打包成可执行程序的中文图形工具 —— by ETC**

pytoexe 基于开源项目 [auto-py-to-exe](https://github.com/brentvollebregt/auto-py-to-exe)（MIT License）二次开发，
保留了它成熟的 PyInstaller 参数体系，并针对“打包出来体积大、缺依赖、界面夹英文、改不了版权信息”这些痛点做了重写：

- **内置虚拟打包环境**：每个项目使用独立的 venv，PyInstaller 与依赖都装在里面，不再污染系统 Python，也不会因为本机缺包而打出残缺的程序。
- **自动依赖检测与修复**：打包前递归扫描项目里的 `import`，把模块名映射成真正的发行包名，缺的自动安装、版本不对的按本机版本纠正、重复提供同一模块或版本冲突的包自动删除。
- **全中文界面**：从主界面到 PyInstaller 的每一个高级参数（约 40 项）都有中文名称和中文说明，不再出现半截英文。
- **程序属性 / 版权 / 证书签名**：新增“程序属性”面板，可写入产品名称、文件描述、公司、版权、产品版本、商标等 exe 资源；支持 `.pfx / .p12` 证书签名与时间戳。
- **打包后分发**：一键生成 ZIP 压缩包、SHA256 校验文件、`使用说明.txt`，直接发给别人即可。
- **中文错误诊断**：打包失败时自动解析 PyInstaller 日志，翻译成中文原因、定位到具体文件和行号、给出处理建议，并弹出窗口提示。
- **真实可用**：内置示例与测试，CI 覆盖 Python 3.8 ~ 3.13；打包产物会做启动验证。

> 命令行安装后直接输入 `pytoexe` 即可打开界面。

## 界面预览

**依赖检测：自动区分标准库 / 项目本地模块 / 第三方库，并比较虚拟环境里的安装情况**

![依赖检测](docs/screenshots/dependencies.png)

**打包成功：产物路径、体积、耗时、依赖变更与分发文件一目了然**

![打包结果](docs/screenshots/result.png)

**打包失败：中文诊断 + 出错位置 + 处理建议弹窗**

![错误弹窗](docs/screenshots/error.png)

**程序属性：产品名称、版权、版本号、代码签名证书、自动分发，全部可填**

![程序属性](docs/screenshots/properties.png)

**高级选项：PyInstaller 全部参数均为中文名称与中文说明**

![高级选项](docs/screenshots/advanced.png)

---

## 安装

方式一（推荐，立即可用）：直接从 GitHub Release 安装

```bash
pip install https://github.com/ETQWFD/pytoexe/releases/download/v1.0.0/pytoexe_gui-1.0.0-py3-none-any.whl
```

方式二：PyPI 发布后（`pytoexe-gui`）

```bash
pip install pytoexe-gui
```

> PyPI 上的 `pytoexe` 名称已被另一个无关项目占用，所以发行包名为 **pytoexe-gui**，
> 安装后的命令仍然是 **`pytoexe`** 和 `pytoexe-gui`。

要求 Python **3.8 及以上**（已在 3.8 / 3.9 / 3.10 / 3.11 / 3.12 / 3.13 / 3.14 上适配）。

Linux 如果缺少图形库：

```bash
sudo apt install python3-tk python3-venv
```

## 发布到 PyPI（维护者）

PyPI 上 `pytoexe` 已被另一个项目占用，本项目的发行名是 `pytoexe-gui`。首次发布二选一：

1. **Trusted Publishing（推荐，无需 token）**
   在 https://pypi.org/manage/account/publishing/ 添加：
   Owner `ETQWFD` / Repository `pytoexe` / Workflow `publish.yml` / Environment `pypi`。
   然后在 GitHub Actions 手动运行 `publish`，`confirm` 输入 `yes`。
2. **API Token**
   `PYPI_API_TOKEN=pypi-xxxx bash scripts/publish.sh`

## 快速开始

```bash
pytoexe
```

1. 在“脚本位置”选择要打包的 `.py` 文件；
2. 选择“单文件 / 单目录”和“显示 / 隐藏控制台”；
3. 首次使用建议点一下“创建 / 修复环境”，它会建好 `~/.pytoexe/venv` 并安装 PyInstaller；
4. 需要版权、公司、版本号，就展开“程序属性 · 版权 · 证书签名”填写；
5. 点“开始打包”。成功后会显示产物大小、用时、依赖安装情况和分发文件；失败会弹出中文诊断。

## 内置虚拟打包环境

- 默认目录：`~/.pytoexe/venv`（可在界面修改）。
- 打包时使用该环境里的 Python + PyInstaller 执行，因此“本机没装某个库”不会影响打包结果。
- 创建环境所用的 Python 可以在下拉框里选（自动扫描系统中的 3.8 ~ 3.14）。
- 依赖检测会递归扫描脚本所在目录的 `import`（跳过 `venv`、`build`、`dist`、缓存目录），并区分：
  - 标准库：直接跳过；
  - 项目本地模块/包：不当作第三方依赖；
  - 第三方模块：映射为发行包名（如 `PIL → Pillow`、`cv2 → opencv-python`、`yaml → PyYAML`）。
- 同步策略：
  1. 缺失的包装进环境；
  2. 版本与本机不一致的，按本机版本重装（保证“本机能跑，打包后也能跑”）；
  3. 同一个 import 名被多个包提供时，只保留需要的那个；
  4. 执行 `pip check`，把不匹配又不需要的包移除，需要的则升级到满足要求的版本。

## 程序属性与证书签名

“程序属性”会生成 PyInstaller 的 `--version-file`，写入 exe 的“属性 → 详细信息”：

| 字段 | 对应资源名 |
| --- | --- |
| 产品名称 | ProductName |
| 文件描述 | FileDescription |
| 公司 / 作者 | CompanyName |
| 版权信息 | LegalCopyright |
| 产品版本 / 文件版本 | ProductVersion / FileVersion |
| 内部名称 | InternalName |
| 原始文件名 | OriginalFilename |
| 商标声明 | LegalTrademarks |
| 备注 | Comments |

- 版本信息只对 **Windows exe** 生效，其它系统会自动跳过并给出提示。
- 证书签名：Windows 调用 `signtool`（Windows SDK 自带），Linux/macOS 调用 `osslsigncode`。
  没有安装签名工具时不会中断打包，而是在结果里给出中文提示。

## 打包后分发

勾选“打包后分发”后会在输出目录生成：

- `程序名-版本-平台.zip`：可直接分发的压缩包；
- `SHA256SUMS.txt`：完整性校验值；
- `使用说明.txt`：运行方式、版权、校验方法。

## 命令行用法

```bash
# 环境自检（Python、虚拟环境、PyInstaller、可用解释器）
pytoexe --doctor

# 无界面直接打包（适合 CI）
pytoexe --cli main.py --onefile --windowed --name MyTool --bundle \
        --product-name "我的工具" --company "ETC" \
        --copyright "Copyright © 2026 ETC" --version-string 1.2.3.0

# 不用内置环境，改用当前 Python
pytoexe --cli main.py --no-venv
```

## 出错时会发生什么

打包失败后会自动做这些事：

1. 从日志里找出异常类型、模块名、出错文件和行号；
2. 翻译成中文原因（例如 “缺少 Python 模块：pandas”“位数不匹配”“没有写入权限”）；
3. 给出针对性的处理建议；
4. 弹出“打包出错”窗口，展示原因、出错位置、建议，并提供“复制完整诊断”“打开日志文件”；
5. 完整日志同时写入 `~/.pytoexe/logs/`。

## 兼容性

- Python 3.8 ~ 3.14
- Windows / Linux / macOS
- PyInstaller 5.8 及以上（Python 3.8 环境会自动选择 5.x/6.x 兼容版本）
- 界面基于 Eel，需要 Chrome / Edge 或系统默认浏览器

## 开发

```bash
git clone https://github.com/ETQWFD/pytoexe.git
cd pytoexe
pip install -e ".[dev]"
pytest
python -m pytoexe
```

构建发行包：

```bash
python -m build
twine check dist/*

# 发布到 PyPI（需要先在 pypi.org 创建 API Token）
PYPI_API_TOKEN=pypi-xxxx bash scripts/publish.sh
```

> 如果 PyPI 上出现 CalledSetup 错误，说明该版本号已存在，修改 `pyproject.toml` 里的 version 后重新构建即可。

## 目录结构

```
pytoexe/
├── pytoexe/
│   ├── __main__.py      # 入口（GUI / CLI / doctor）
│   ├── packaging.py     # 打包主流程
│   ├── env_manager.py   # 虚拟环境创建、依赖同步与清理
│   ├── depscan.py       # import 扫描与模块→发行包映射
│   ├── exeinfo.py       # 版本信息资源生成、证书签名
│   ├── diagnostics.py   # 英文报错 → 中文诊断
│   ├── ui.py            # Eel 后端接口
│   └── web/             # 全中文界面（HTML/CSS/JS）
├── examples/            # 可直接打包的示例
├── tests/               # 单元测试
└── .github/workflows/   # 测试与发布流水线
```

## 致谢与许可

- 本项目基于 **auto-py-to-exe**（Copyright © 2018 Brent Vollebregt，MIT License）二次开发，
  原始版权声明保留在 `LICENSE` 中。
- 打包引擎为 [PyInstaller](https://pyinstaller.org/)。
- 本项目同样使用 MIT License，作者 **by ETC**。
