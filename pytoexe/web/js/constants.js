/** 这些参数由界面固定处理，不进入高级选项列表 */
const options_ignored = ['help', 'shorthand_manifest', 'filenames', 'specpath', 'distpath', 'workpath', 'noconfirm'];
const options_static = ['filenames', 'onefile', 'console', 'icon_file', 'datas'];
const options_overridden = ['specpath', 'distpath', 'workpath', 'noconfirm'];

/** 需要文件类型输入的参数 */
const options_inputTypeFile = [
  'runtime_hooks',
  'version_file',
  'manifest',
  'resources',
  'splash',
  'entitlements_file',
  'icon_file',
];
/** 需要目录类型输入的参数 */
const options_inputTypeDirectory = ['upx_dir', 'pathex', 'hookspath'];
/** 源文件 + 目标路径 */
const options_inputTypeDoubleFileDest = ['datas', 'binaries'];
/** 源目录 + 目标路径 */
const options_inputTypeDoubleDirectoryDest = ['datas'];

/** 高级选项分组（全部中文标题） */
const advancedSections = [
  {
    titleI18nPath: 'dynamic.title.generalOptions',
    options: ['name', 'contents_directory', 'upx_dir', 'clean_build', 'loglevel'],
  },
  {
    titleI18nPath: 'dynamic.title.whatToBundleWhereToSearch',
    options: [
      'binaries',
      'datas',
      'pathex',
      'hiddenimports',
      'collect_submodules',
      'collect_data',
      'collect_binaries',
      'collect_all',
      'copy_metadata',
      'recursive_copy_metadata',
      'splash',
      'hookspath',
      'runtime_hooks',
      'excludes',
      'key',
    ],
  },
  {
    titleI18nPath: 'dynamic.title.howToGenerate',
    options: ['debug', 'optimize', 'python_options', 'strip', 'noupx', 'upx_exclude'],
  },
  {
    titleI18nPath: 'dynamic.title.windowsAndMacOsXSpecificOptions',
    options: ['hide_console', 'disable_windowed_traceback'],
  },
  {
    titleI18nPath: 'dynamic.title.windowsSpecificOptions',
    options: ['version_file', 'manifest', 'embed_manifest', 'resources', 'uac_admin', 'uac_uiaccess'],
  },
  {
    titleI18nPath: 'dynamic.title.macOsxSpecificOptions',
    options: ['argv_emulation', 'bundle_identifier', 'target_arch', 'codesign_identity', 'entitlements_file'],
  },
  {
    titleI18nPath: 'dynamic.title.rarelyUsedSpecialOptions',
    options: ['runtime_tmpdir', 'bootloader_ignore_signals'],
  },
];

/** PyInstaller 参数的中文名称与说明 */
const pyinstallerZh = {
  name: { label: '程序名称', help: '生成的可执行文件名称，默认与脚本同名。' },
  contents_directory: { label: '依赖目录名', help: '单目录打包时，存放依赖的文件夹名称（默认 _internal）。' },
  upx_dir: { label: 'UPX 目录', help: 'UPX 压缩工具所在目录；留空则使用系统 PATH 中的 upx。' },
  clean_build: { label: '清理缓存后打包', help: '打包前删除缓存与临时文件，避免旧缓存导致的奇怪问题。' },
  loglevel: { label: '日志等级', help: '控制 PyInstaller 输出的日志详细程度。' },
  binaries: { label: '附加二进制', help: '把额外的 .dll/.so 等二进制文件一起打包，需填写 源路径:目标路径。' },
  datas: { label: '附加数据', help: '把图片、配置、模型等数据文件一起打包，需填写 源路径:目标路径。' },
  pathex: { label: '模块搜索路径', help: '额外的 import 搜索路径，适合项目里有自定义包结构的场景。' },
  hiddenimports: { label: '隐藏导入', help: 'PyInstaller 自动分析漏掉的模块，在这里手动补上（最常用的修复手段）。' },
  collect_submodules: { label: '收集子模块', help: '强制收集某个包的全部子模块。' },
  collect_data: { label: '收集数据文件', help: '收集某个包内部的非代码数据文件。' },
  collect_binaries: { label: '收集二进制', help: '收集某个包内部的动态库文件。' },
  collect_all: { label: '收集整个包', help: '一次性收集某个包的数据、二进制和子模块（体积会变大）。' },
  copy_metadata: { label: '复制包元数据', help: '复制发行包的元数据（dist-info），有些库运行时会读取版本信息。' },
  recursive_copy_metadata: { label: '递归复制元数据', help: '连同依赖包的元数据一起复制。' },
  splash: { label: '启动画面', help: '为程序加一个启动时的图片（仅 Windows/Linux）。' },
  splash_center: { label: '启动画面居中', help: '让启动画面显示在屏幕中央。' },
  hookspath: { label: '额外 Hook 目录', help: '自定义 PyInstaller hook 的目录。' },
  runtime_hooks: { label: '运行时 Hook', help: '程序启动时执行的 Python 脚本，可在打包后的环境里做初始化。' },
  excludes: { label: '排除模块', help: '不打包的模块，可显著减小体积（例如 tkinter、test）。' },
  key: { label: '加密密钥', help: '用指定密钥加密 Python 字节码（仅部分平台有效）。' },
  debug: { label: '调试模式', help: '输出更详细的调试日志，便于定位打包问题。' },
  optimize: { label: '字节码优化等级', help: '相当于 python -O 的优化级别，可选 0/1/2。' },
  python_options: { label: 'Python 启动参数', help: '程序启动时传给 Python 解释器的参数。' },
  strip: { label: '剥离符号表', help: '去掉符号信息以减小体积（Linux/macOS）。' },
  noupx: { label: '不使用 UPX', help: '关闭 UPX 压缩，可避免部分杀毒软件误报。' },
  upx_exclude: { label: '不压缩的文件', help: '指定不参与 UPX 压缩的文件名模式。' },
  hide_console: { label: '隐藏控制台方式', help: 'Windows 下隐藏控制台的具体方式（hide / minimize / close）。' },
  disable_windowed_traceback: { label: '关闭窗口模式报错框', help: '窗口模式下程序异常时不弹出 PyInstaller 的报错窗口。' },
  version_file: { label: '版本信息文件', help: '包含产品名称、版权、版本号的资源文件（Windows）。' },
  manifest: { label: '清单文件', help: '嵌入自定义的 Windows 清单（UAC、高 DPI 等）。' },
  embed_manifest: { label: '嵌入清单', help: '把清单直接写进 exe 资源。' },
  resources: { label: '额外资源', help: '额外写入 exe 资源的文件，格式 源文件,资源类型,资源名称。' },
  uac_admin: { label: '请求管理员权限', help: '程序启动时请求管理员权限（UAC）。' },
  uac_uiaccess: { label: 'UI 辅助权限', help: '允许程序访问其他窗口（需要签名并放在受信任目录）。' },
  argv_emulation: { label: 'argv 模拟', help: 'macOS 下模拟命令行参数行为。' },
  bundle_identifier: { label: 'Bundle 标识', help: 'macOS 应用的唯一标识，例如 com.etc.app。' },
  target_arch: { label: '目标架构', help: 'macOS 通用二进制架构（x86_64 / arm64 / universal2）。' },
  codesign_identity: { label: '签名身份', help: 'macOS 代码签名证书名称。' },
  entitlements_file: { label: '权限配置文件', help: 'macOS 的 entitlements 文件。' },
  runtime_tmpdir: { label: '运行时临时目录', help: '单文件程序运行时解压到的目录。' },
  bootloader_ignore_signals: { label: '忽略启动器信号', help: '让引导程序忽略信号，通常用于特殊场景。' },
};

// 常量
OPTION_IGNORED = 'OPTION_IGNORED';
OPTION_STATIC = 'OPTION_STATIC';
OPTION_OVERRIDDEN = 'OPTION_OVERRIDDEN';
OPTION_SHOW = 'OPTION_SHOW';

OPTION_INPUT_TYPE_SWITCH = 'OPTION_INPUT_TYPE_SWITCH';
OPTION_INPUT_TYPE_DROPDOWN = 'OPTION_INPUT_TYPE_DROPDOWN';
OPTION_INPUT_TYPE_INPUT = 'OPTION_INPUT_TYPE_INPUT';
OPTION_INPUT_TYPE_MULTIPLE_INPUT = 'OPTION_INPUT_TYPE_MULTIPLE_INPUT';
OPTION_INPUT_TYPE_DOUBLE_MULTIPLE_INPUT = 'OPTION_INPUT_TYPE_DOUBLE_MULTIPLE_INPUT';

OPTION_INPUT_VALUE_TEXT = 'OPTION_INPUT_VALUE_TEXT';
OPTION_INPUT_VALUE_FILE = 'OPTION_INPUT_VALUE_FILE';
OPTION_INPUT_VALUE_DIRECTORY = 'OPTION_INPUT_VALUE_DIRECTORY';
OPTION_INPUT_VALUE_DOUBLE_FILE_DEST = 'OPTION_INPUT_VALUE_DOUBLE_FILE_DEST';
OPTION_INPUT_VALUE_DOUBLE_DIRECTORY_DEST = 'OPTION_INPUT_VALUE_DOUBLE_DIRECTORY_DEST';

PACKAGING_STATE_READY = 'PACKAGING_STATE_READY';
PACKAGING_STATE_PACKAGING = 'PACKAGING_STATE_PACKAGING';
PACKAGING_STATE_COMPLETE = 'PACKAGING_STATE_COMPLETE';
