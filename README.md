# pytoexe

**把 Python 脚本打包成可执行程序的中文图形工具 —— by ETC**

pytoexe 基于开源项目 [auto-py-to-exe](https://github.com/brentvollebregt/auto-py-to-exe)（MIT License）二次开发，
保留了它成熟的 PyInstaller 参数体系，并针对“打包出来体积大、缺依赖、界面夹英文、改不了版权信息”这些痛点做了重写：

- **全自动虚拟打包环境**：不用手动选环境、选解释器。选了脚本或压缩包之后，pytoexe 自动检测 venv，没有就创建，自动装好 PyInstaller，再把项目依赖装进去。
- **项目压缩包上传**：除了单个 `.py`，还可以直接上传 `.zip`。压缩包根目录必须有 `main.py`（也支持“项目名/main.py”套一层文件夹），程序会自动解压、定位入口，并把资源文件一起打进去。
- **全项目依赖扫描 + 打包闸门**：扫描压缩包/项目目录里**所有** `.py` 的 `import`，把模块名映射成真正的发行包名，缺的自动安装、版本不对的纠正、重复提供同一模块或版本冲突的包自动删除；**依赖没装齐之前“开始打包”按钮是禁用的**，避免产物一运行就报 `ModuleNotFoundError`。
- **全中文界面**：从主界面到 PyInstaller 的每一个高级参数（约 40 项）都有中文名称和中文说明，不再出现半截英文。
- **程序属性 / 版权 / 证书签名**：新增“程序属性”面板，可写入产品名称、文件描述、公司、版权、产品版本、商标等 exe 资源；证书签名必须上传真实可解析的 `.pfx / .p12`（密码错误、格式不对、证书过期都会拦下），时间戳服务器可选。
- **打包后分发**：一键生成 ZIP 压缩包、SHA256 校验文件、`使用说明.txt`，直接发给别人即可。
- **中文错误诊断**：打包失败时自动解析 PyInstaller 日志，翻译成中文原因、定位到具体文件和行号、给出处理建议，并弹出窗口提示。
- **真实可用**：内置示例与测试，CI 覆盖 Python 3.8 ~ 3.13；打包产物会做启动验证。

> 命令行安装后直接输入 `pytoexe` 即可打开界面。

## 界面预览

**压缩包项目：自动建环境、扫描全部代码、装齐依赖后按钮才可点**

![压缩包自动准备](docs/screenshots/zip-ready.png)

**第一次使用说明：界面内置完整步骤，压缩包必须含 main.py 也写得很清楚**

![首次使用说明](docs/screenshots/guide.png)

**依赖检测：自动区分标准库 / 项目本地模块 / 第三方库，并比较虚拟环境里的安装情况**

![依赖检测](docs/screenshots/dependencies.png)

**打包成功：产物路径、体积、耗时、依赖变更与分发文件一目了然**

![打包结果](docs/screenshots/result.png)

**打包失败：中文诊断 + 出错位置 + 处理建议弹窗**

![错误弹窗](docs/screenshots/error.png)

**证书校验：只接受真实可用的 .pfx / .p12，证书有问题会直接拦住打包**

![证书拦截](docs/screenshots/cert-block.png)

**程序属性：产品名称、版权、版本号、代码签名证书、自动分发，全部可填**

![程序属性](docs/screenshots/properties.png)

**高级选项：PyInstaller 全部参数均为中文名称与中文说明**

![高级选项](docs/screenshots/advanced.png)

---

## 安装

方式一（推荐，立即可用）：直接从 GitHub Release 安装

```bash
pip install https://github.com/ETQWFD/pytoexe/releases/download/v1.2.0/pytoexe_gui-1.2.0-py3-none-any.whl
```

方式二：PyPI（`pytoexe-gui`）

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

1. 在“脚本 / 项目压缩包”里选择 `.py` 脚本，或包含 `main.py` 的 `.zip`；
2. 等下方自动准备完成：建环境 → 装 PyInstaller → 扫描全部代码 → 安装/修复依赖；
3. 依赖齐了以后，“开始打包”按钮才会变成可点击（橙色提示会说明还缺什么）；
4. 选择“单文件 / 单目录”和“显示 / 隐藏控制台”；
5. 需要版权、公司、版本号，就展开“程序属性 · 版权 · 证书签名”填写；需要签名就上传 `.pfx/.p12`；
6. 点“开始打包”。成功后会显示产物大小、用时、依赖变更和分发文件；失败会弹出中文诊断。

更完整的步骤、压缩包规则、证书要求和命令行示例见 [docs/使用说明.md](docs/使用说明.md)。

## 内置打包引擎 pexe（不依赖 PyInstaller）

pytoexe 1.2.0 起自带打包引擎 **pexe**：内核 fork 自 PyInstaller 6.22.3，源码与三平台 bootloader
（Windows / Linux / macOS）随包发行，`pip install pytoexe-gui` 之后 **不会再安装 PyInstaller**。

- 不再受 pip 上 PyInstaller 版本缺文件、缺钩子、与当前 Python 不匹配的影响，参数与钩子随 pytoexe 版本固定。
- 依赖分析仍由 pytoexe 自己的扫描器负责（扫全部 `.py`、识别本地模块、平台专属模块跳过），pexe 只做归档与引导。
- 也可以单独调用引擎：`pexe --onefile main.py`（命令名 `pexe`，与 `pytoexe` 同一个包提供）。
- 许可证：pexe 内核为 GPL-2.0-or-later WITH Bootloader-exception，许可证原文随包分发（`pexe/COPYING.txt`）；
  pytoexe 自身仍是 MIT。商用分发打出来的程序不受 GPL 传染（bootloader 例外条款）。

## 内置虚拟打包环境（全自动）

- 默认目录：`~/.pytoexe/venv`（一般不用改；改目录后会自动重新准备）。
- **不需要手动选择环境或解释器**：自动使用当前运行的 Python 创建 venv，环境缺失就自动创建，并准备好内置引擎 pexe。
- 打包使用该环境里的 Python + PyInstaller 执行，所以“本机没装某个库”不会影响打包结果。
- 依赖检测覆盖整个项目：
  - 单个 `.py`：扫描它所在目录的所有代码；
  - `.zip`：解压后扫描压缩包内所有 `.py`；
  - 标准库直接跳过；项目自带模块/包不当作第三方；其他映射为发行包名（如 `PIL → Pillow`、`cv2 → opencv-python`、`yaml → PyYAML`）。
- 同步策略：
  1. 缺失的包装进环境；
  2. 版本不一致的按项目实际依赖纠正；
  3. 同一个 import 名被多个包提供时，只保留需要的那个；
  4. 执行 `pip check`，把不匹配又不需要的包移除，需要的升级到满足要求的版本；
  5. 其他平台专属模块（如 `win32api` 在 Linux）标记为“平台跳过”，不会硬装失败。
- **依赖闸门**：同步后还会在虚拟环境里用 `find_spec` 实际验证每个模块能否导入，仍有缺失就不允许打包。

## 程序属性与证书签名

“程序属性”会生成内置引擎 pexe 的 `--version-file`，写入 exe 的“属性 → 详细信息”：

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
- 证书必须上传 `.pfx / .p12`，打包前会解析校验证书与私钥、密码和有效期；不合格会直接拒绝打包。
- 时间戳服务器可选：留空则不添加时间戳；填写则使用该地址做 RFC3161 时间戳。
- 没有安装签名工具时不会中断打包，而是在结果里给出中文提示（证书本身仍会先校验）。

## 打包后分发

勾选“打包后分发”后会在输出目录生成：

- `程序名-版本-平台.zip`：可直接分发的压缩包；
- `SHA256SUMS.txt`：完整性校验值；
- `使用说明.txt`：运行方式、版权、校验方法。

## 命令行用法

```bash
# 环境自检（Python、虚拟环境、内置引擎 pexe、可用解释器）
pytoexe --doctor

# 无界面直接打包（适合 CI）
pytoexe --cli main.py --onefile --windowed --name MyTool --bundle \
        --product-name "我的工具" --company "ETC" \
        --copyright "Copyright © 2026 ETC" --version-string 1.2.3.0

# 打包项目压缩包（自动解压、找 main.py、带上资源文件）
pytoexe --cli 项目.zip --onefile --bundle --output-dir dist

# 不用内置环境，改用当前 Python（不推荐）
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
│   ├── packaging.py     # 打包主流程（依赖闸门、证书、分发）
│   ├── project.py       # .py / .zip 项目准备（main.py 定位、资源收集）
│   ├── certificate.py   # .pfx/.p12 证书校验
│   ├── env_manager.py   # 虚拟环境创建、依赖同步与清理
│   ├── depscan.py       # import 扫描与模块→发行包映射
│   ├── exeinfo.py       # 版本信息资源生成、证书签名
│   ├── diagnostics.py   # 英文报错 → 中文诊断
│   ├── ui.py            # Eel 后端接口
│   └── web/             # 全中文界面（HTML/CSS/JS）
├── pexe/                # 内置打包引擎（fork 自 PyInstaller，含三平台 bootloader）
├── pexe_hooks/          # 内置引擎的第三方库钩子
├── examples/            # 可直接打包的示例
├── tests/               # 单元测试
└── .github/workflows/   # 测试与发布流水线
```

## 致谢与许可

- 本项目基于 **auto-py-to-exe**（Copyright © 2018 Brent Vollebregt，MIT License）二次开发，
  原始版权声明保留在 `LICENSE` 中。
- 打包引擎 **pexe** fork 自 [PyInstaller](https://pyinstaller.org/) 6.22.3，
  按 GPL-2.0-or-later WITH Bootloader-exception 分发，许可证原文见 `pexe/COPYING.txt`；
  其钩子来自 pyinstaller-hooks-contrib（GPL-2.0-or-later），见 `pexe_hooks/LICENSE`。
- pytoexe 自身使用 MIT License，作者 **by ETC**；用 pexe 打出来的程序不受 GPL 传染（bootloader 例外）。
