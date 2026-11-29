// pytoexe 全中文文案表（不再包含任何英文界面文本）
const TRANSLATIONS = {
  'dynamic.title.generalOptions': '通用选项',
  'dynamic.title.whatToBundleWhereToSearch': '打包什么 · 去哪里搜索',
  'dynamic.title.howToGenerate': '如何生成',
  'dynamic.title.windowsAndMacOsXSpecificOptions': 'Windows / macOS 通用选项',
  'dynamic.title.windowsSpecificOptions': 'Windows 专属选项',
  'dynamic.title.macOsxSpecificOptions': 'macOS 专属选项',
  'dynamic.title.rarelyUsedSpecialOptions': '很少使用的特殊选项',
  'dynamic.title.other': '其他选项',

  'dynamic.button.enable': '启用',
  'dynamic.button.disable': '关闭',
  'dynamic.button.browseForFile': '选择文件',
  'dynamic.button.browseForFolder': '选择目录',
  'dynamic.button.converting': '正在打包…',
  'dynamic.button.clearOutput': '清空日志',
  'dynamic.button.addNew': '新增一项',
  'dynamic.button.remove': '删除',

  'dynamic.modal.configModalTitle': '导入配置',
  'dynamic.modal.configModalDescription': '当前界面已经配置了打包参数，导入会覆盖这些设置，是否继续？',
  'dynamic.modal.configModalConfirmButton': '继续导入',
  'dynamic.modal.configModalCancelButton': '取消',

  'nonDom.alert.noScriptsLocationProvided': '请先选择要打包的 Python 脚本。',
  'nonDom.alert.overwritePreviousOutput': '输出目录里已经存在同名程序，继续打包会覆盖它，是否继续？',

  'build.stage.environment': '准备虚拟打包环境',
  'build.stage.pyinstaller': '检查 PyInstaller',
  'build.stage.analysis': '检测项目依赖',
  'build.stage.sync': '同步依赖（安装缺失 / 清理冲突）',
  'build.stage.properties': '生成程序属性',
  'build.stage.build': '调用 PyInstaller 打包',
  'build.stage.package': '整理打包产物',
  'build.stage.sign': '代码签名',
  'build.stage.distribute': '生成分发文件',
  'build.stage.done': '打包完成',

  'ui.button.convert': '开始打包',
  'ui.title.output': '输出日志',
  'ui.notes.somethingWrongWithOutput': '打包出问题？请查看弹窗里的中文诊断。',

  'about.title': '关于 pytoexe',
  'about.author': '作者',
  'about.version': '版本',
  'about.license': '开源协议',
  'about.website': '项目主页',
  'about.description': '说明',

  'error.title': '打包出错',
  'error.location': '出错位置',
  'error.suggestion': '处理建议',
  'error.raw': '原始日志',
  'error.copy': '复制完整诊断',
  'error.close': '知道了',
  'error.openLog': '打开日志文件',
};

const supportedLanguages = [{ name: '简体中文', code: 'zh' }];
const _defaultLanguage = 'zh';
let currentLanguage = 'zh';

const getTranslation = (path) => {
  if (TRANSLATIONS[path] !== undefined) {
    return TRANSLATIONS[path];
  }
  return path;
};

const _getLanguage = () => 'zh';

const _checkLanguageIsSupportedOrDefault = (language) => {
  return supportedLanguages.map((x) => x.code).indexOf(language) !== -1 ? language : _defaultLanguage;
};

const translate = (language) => {
  currentLanguage = _checkLanguageIsSupportedOrDefault(language || currentLanguage);

  const languageSelectNode = document.getElementById('language-selection');
  if (languageSelectNode) {
    languageSelectNode.value = currentLanguage;
  }

  document.querySelectorAll('[data-i18n]').forEach((element) => {
    element.innerHTML = getTranslation(element.dataset.i18n);
  });
  document.querySelectorAll('[data-i18n_placeholder]').forEach((element) => {
    element.placeholder = getTranslation(element.dataset.i18n_placeholder);
  });
  document.querySelectorAll('[data-i18n_title]').forEach((element) => {
    element.title = getTranslation(element.dataset.i18n_title);
  });
};
