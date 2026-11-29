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
    docLink.addEventListener('click', async () => {
      await displayModal(
        '使用说明',
        [
          '1. 在“脚本位置”选择要打包的 .py 文件；',
          '2. 选择“单文件 / 单目录”和“显示 / 隐藏控制台”；',
          '3. 需要中文属性、版权、签名时展开“程序属性 · 版权 · 证书签名”；',
          '4. 首次打包建议保持“内置虚拟环境”，点击“创建 / 修复环境”；',
          '5. 点击“开始打包”，出错会弹出中文诊断和出错位置。',
          '',
          '命令行用法：pytoexe --cli 你的脚本.py --onefile --name 程序名 --bundle',
          '环境自检：pytoexe --doctor',
        ].join('\n'),
        ['知道了'],
        '关闭'
      );
    });
  }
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
    setupLanguageSelection();

    populateInterpreters(initialisationData.interpreters || []);
    const envDirNode = document.getElementById('env-dir');
    if (envDirNode && !envDirNode.value) envDirNode.value = initialisationData.defaultEnvDir || '';
    renderEnvStatus(initialisationData.envStatus);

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
