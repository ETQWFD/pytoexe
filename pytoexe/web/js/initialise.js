/*
 * 界面初始化
 */

let options = [];
let pathSeparator = '';
let applicationInfo = {};

const buildUpOptions = (providedOptions) => {
  return providedOptions.map((option) => {
    const name = option.dest;

    let placement = OPTION_SHOW;
    if (options_ignored.indexOf(name) !== -1) {
      placement = OPTION_IGNORED;
    } else if (options_static.indexOf(name) !== -1) {
      placement = OPTION_STATIC;
    } else if (options_overridden.indexOf(name) !== -1) {
      placement = OPTION_OVERRIDDEN;
    }

    let inputType = OPTION_INPUT_TYPE_INPUT;
    if (option.nargs === 0) {
      inputType = OPTION_INPUT_TYPE_SWITCH;
    } else if (option.choices !== null && option.choices !== undefined) {
      inputType = OPTION_INPUT_TYPE_DROPDOWN;
    } else if (option.dest === 'datas' || option.dest === 'binaries') {
      inputType = OPTION_INPUT_TYPE_DOUBLE_MULTIPLE_INPUT;
    } else if (option.default !== null || option.dest === 'upx_exclude') {
      inputType = OPTION_INPUT_TYPE_MULTIPLE_INPUT;
    }

    const allowedInputValues = [];
    if (options_inputTypeFile.indexOf(name) !== -1) allowedInputValues.push(OPTION_INPUT_VALUE_FILE);
    if (options_inputTypeDirectory.indexOf(name) !== -1) allowedInputValues.push(OPTION_INPUT_VALUE_DIRECTORY);
    if (options_inputTypeDoubleFileDest.indexOf(name) !== -1) allowedInputValues.push(OPTION_INPUT_VALUE_DOUBLE_FILE_DEST);
    if (options_inputTypeDoubleDirectoryDest.indexOf(name) !== -1)
      allowedInputValues.push(OPTION_INPUT_VALUE_DOUBLE_DIRECTORY_DEST);
    if (allowedInputValues.length === 0) allowedInputValues.push(OPTION_INPUT_VALUE_TEXT);

    return { ...option, placement, inputType, allowedInputValues };
  });
};

const setupAboutLinks = () => {
  const aboutLink = document.getElementById('about-link');
  if (aboutLink) {
    aboutLink.addEventListener('click', async () => {
      const info = await eel.about()();
      await displayModal(
        getTranslation('about.title'),
        [
          `版本：${info.version}`,
          `作者：${info.author}`,
          `开源协议：${info.license}`,
          `项目主页：${info.website}`,
          '',
          info.description,
        ].join('\n'),
        ['知道了'],
        '关闭'
      );
    });
  }

  const docLink = document.getElementById('doc-link');
  if (docLink) {
    docLink.addEventListener('click', () => void showUsageGuide());
  }
};

const USAGE_GUIDE_TEXT = [
  '第一次使用（完整流程）',
  '',
  '① 选择项目：点“浏览”选 .py 脚本；多文件项目请压缩成 .zip，并确保压缩包根目录有 main.py 作为主程序（也可以是“项目名/main.py”这样套一层文件夹）。',
  '② 自动准备：不用手动建环境。pytoexe 会自动检测虚拟环境，没有就创建、自动安装 PyInstaller，然后扫描项目里所有 .py 的 import，把缺失的依赖装进去、版本不对的纠正、重复的多余包卸载。',
  '③ 依赖闸门：依赖没有全部装好之前，“开始打包”按钮是禁用的，下方橙色提示会说明缺什么；装齐后变绿才可点击，避免产物一运行就报 ModuleNotFoundError。',
  '④ 选项：选择“单文件 / 单目录”“显示 / 隐藏控制台”，需要图标就在“程序图标”里选。',
  '⑤ 程序属性：展开“程序属性 · 版权 · 证书签名”，填产品名称、文件描述、公司、版权、版本号等，会写进 Windows exe 的“属性 → 详细信息”。',
  '⑥ 证书签名：启用后必须上传包含私钥的 .pfx / .p12 证书；密码错误、格式不对或证书过期都会被拦下；时间戳服务器可留空（留空就不加时间戳）。',
  '⑦ 打包与分发：点“开始打包”。成功后自动生成 ZIP、SHA256 校验值和“使用说明.txt”。',
  '⑧ 出错时：弹出中文诊断弹窗，指出出错文件、行号和原因并给处理建议；完整日志在 ~/.pytoexe/logs。',
  '',
  '命令行用法：',
  '  pytoexe --cli 你的脚本.py --onefile --name 程序名 --bundle',
  '  pytoexe --cli 项目.zip --onefile --bundle',
  '环境自检：pytoexe --doctor',
].join('\n');

const showUsageGuide = async () => {
  await displayModal('使用说明（第一次使用必看）', USAGE_GUIDE_TEXT, ['知道了'], '关闭');
};



window.addEventListener('load', async () => {
  const spinner = document.getElementById('spinner-root');

  try {
    const initialisationData = await eel.initialise()();
    applicationInfo = initialisationData;

    options = buildUpOptions(initialisationData.options || []);
    pathSeparator = initialisationData.pathSeparator || ':';

    document.title = `${initialisationData.appTitle} ${initialisationData.appVersion} - Python 一键打包工具`;
    const footerVersion = document.getElementById('footer-version');
    if (footerVersion) footerVersion.innerText = initialisationData.appVersion;

    setupTheme();
    setupEvents();
    setupPropertiesEvents();
    setupEnvironmentEvents();
    setupAboutLinks();

    const guideLink = document.getElementById('guide-link');
    if (guideLink) guideLink.addEventListener('click', () => void showUsageGuide());
    setupLanguageSelection();

    const envDirNode = document.getElementById('env-dir');
    if (envDirNode && !envDirNode.value) envDirNode.value = initialisationData.defaultEnvDir || '';
    renderEnvStatus(initialisationData.envStatus);
    if (typeof setBuildGate === 'function') {
      setBuildGate(false, '请先选择脚本或压缩包，pytoexe 会自动检测并准备依赖。', 'wait');
    }

    constructAdvancedSection(options);

    if (initialisationData.suppliedUiConfiguration !== null) {
      importConfiguration(initialisationData.suppliedUiConfiguration);
    }

    if (document.getElementById('output-directory').value === '') {
      document.getElementById('output-directory').value = initialisationData.defaultOutputFolder;
    }

    if (initialisationData.filename !== null) {
      configurationSetters['filenames'](initialisationData.filename);
    }

    setupWarnings(initialisationData.warnings);
    await updateCurrentCommandDisplay();
    translate(initialisationData.languageHint);

    if (window.eel && window.eel._websocket) {
      window.eel._websocket.addEventListener('close', () => window.close());
    }

    if (spinner) spinner.style.display = 'none';
  } catch (error) {
    if (spinner) {
      spinner.innerHTML =
        '<div class="fatal-error">界面初始化失败：' +
        escapeHtml(error && error.message ? error.message : String(error)) +
        '<br/>请关闭窗口后重新运行 pytoexe。</div>';
    }
    console.error(error);
  }
});
