/*
 * 静态区域的交互事件
 */

const scriptLocationChange = async (event) => {
  colourInput(event.target, false, true, false);
  void updateCurrentCommandDisplay();
  if (typeof scheduleProjectPrepare === 'function') scheduleProjectPrepare();
};

const scriptLocationSearch = async () => {
  const entryScriptNode = document.getElementById('entry-script');
  const value = await askForFile('project');
  if (value !== null) {
    entryScriptNode.value = value;
    await scriptLocationChange({ target: entryScriptNode });
  }
};

const oneFileOptionChange = (option) => () => {
  const onefileAdditionalFilesNote = document.getElementById('onefileAdditionalFilesNote');
  onefileAdditionalFilesNote.style.display = option === 'one-file' ? 'block' : 'none';

  const oneFileButton = document.getElementById('one-file-button');
  oneFileButton.classList.add(option === 'one-file' ? 'selected' : 'unselected');
  oneFileButton.classList.remove(option !== 'one-file' ? 'selected' : 'unselected');

  const oneDirectoryButton = document.getElementById('one-directory-button');
  oneDirectoryButton.classList.add(option === 'one-directory' ? 'selected' : 'unselected');
  oneDirectoryButton.classList.remove(option !== 'one-directory' ? 'selected' : 'unselected');
  void updateCurrentCommandDisplay();
};

const consoleWindowOptionChange = (option) => () => {
  const consoleButton = document.getElementById('console-based-button');
  consoleButton.classList.add(option === 'console' ? 'selected' : 'unselected');
  consoleButton.classList.remove(option !== 'console' ? 'selected' : 'unselected');

  const windowButton = document.getElementById('window-based-button');
  windowButton.classList.add(option === 'window' ? 'selected' : 'unselected');
  windowButton.classList.remove(option !== 'window' ? 'selected' : 'unselected');
  void updateCurrentCommandDisplay();
};

const iconLocationChange = async (event) => {
  const valid = await colourInput(event.target, true, true, false);
  void updateCurrentCommandDisplay();

  const warningElement = document.getElementById('icon-invalid-warning');
  if (valid && event.target.value !== '') {
    const isIcoFile = await isFileAnIco(event.target.value);
    warningElement.style.display = isIcoFile === false ? 'block' : 'none';
  } else {
    warningElement.style.display = 'none';
  }
};

const iconLocationSearch = async () => {
  const iconPathNode = document.getElementById('icon-path');
  const value = await askForFile('icon');
  if (value !== null) {
    iconPathNode.value = value;
    await iconLocationChange({ target: iconPathNode });
  }
};

const additionalFilesAddFiles = async () => {
  const files = await askForFiles();
  if (files !== null) {
    const datasListNode = document.getElementById('datas-list');
    files.forEach((file) => addDoubleInputForSrcDst(datasListNode, 'datas', file, '.', true, true));
  }
};

const additionalFilesAddFolder = async () => {
  const folder = await askForFolder();
  if (folder !== '') {
    const datasListNode = document.getElementById('datas-list');
    const destinationFolder = folder.split(/[/\\]/);
    addDoubleInputForSrcDst(
      datasListNode,
      'datas',
      folder,
      `${destinationFolder[destinationFolder.length - 1]}/`,
      true,
      true
    );
  }
};

const additionalFilesAddBlank = () => {
  const datasListNode = document.getElementById('datas-list');
  addDoubleInputForSrcDst(datasListNode, 'datas', '', '.', true, true);
};

const outputDirectorySearch = async () => {
  const folder = await askForFolder();
  if (folder !== '') {
    document.getElementById('output-directory').value = folder;
  }
};

const recursionLimitToggle = (enabled) => {
  const button = document.getElementById('recursion-limit-switch');
  button.classList.toggle('selected', enabled);
  button.classList.toggle('unselected', !enabled);
};

const rawArgumentsChange = () => void updateCurrentCommandDisplay();

const packageScript = async () => {
  if (packagingState === PACKAGING_STATE_PACKAGING) return;
  if (packagingState === PACKAGING_STATE_COMPLETE) {
    setPackagingState(PACKAGING_STATE_READY);
    return;
  }

  if (typeof envState !== 'undefined' && (!envState.ready || !envState.source)) {
    await displayModal(
      '依赖还没有就绪',
      'pytoexe 会先把项目里的全部依赖装进虚拟环境，装好之前不能打包，否则产物一运行就会报错。\n请稍等自动准备完成，或点“重新扫描并安装依赖”。',
      ['知道了']
    );
    return;
  }

  const currentConfiguration = await getCurrentConfiguration();
  const entryScriptConfig = currentConfiguration.find((c) => c.optionDest === 'filenames');
  const entryScript = entryScriptConfig ? entryScriptConfig.value : '';

  if (!entryScript) {
    await displayModal('还没有选择脚本', getTranslation('nonDom.alert.noScriptsLocationProvided'), ['知道了']);
    return;
  }

  const nameConfig = currentConfiguration.find((c) => c.optionDest === 'name');
  const onefileConfig = currentConfiguration.find((c) => c.optionDest === 'onefile');
  const fallbackName =
    typeof envState !== 'undefined' && envState.project && envState.project.kind === 'archive'
      ? envState.project.suggestedName || null
      : null;
  const willOverwrite = await eel.will_packaging_overwrite_existing(
    entryScript,
    (nameConfig && nameConfig.value) || fallbackName,
    onefileConfig ? onefileConfig.value : false,
    getNonPyinstallerConfiguration().outputDirectory
  )();
  if (willOverwrite) {
    const answer = await displayModal(
      '输出目录已有同名程序',
      getTranslation('nonDom.alert.overwritePreviousOutput'),
      ['继续打包', '取消']
    );
    if (answer !== '继续打包') return;
  }

  await startPackaging();
};

const openOutputFolder = async () => {
  const currentConfiguration = await getCurrentConfiguration();
  const entryScriptConfig = currentConfiguration.find((c) => c.optionDest === 'filenames');
  const onefileConfig = currentConfiguration.find((c) => c.optionDest === 'onefile');
  eel.open_output_in_explorer(
    getNonPyinstallerConfiguration().outputDirectory,
    entryScriptConfig ? entryScriptConfig.value : '',
    onefileConfig ? onefileConfig.value : false
  )();
};

const setupEvents = () => {
  document.getElementById('entry-script').addEventListener('input', scriptLocationChange);
  document.getElementById('entry-script-search').addEventListener('click', scriptLocationSearch);

  document.getElementById('one-directory-button').addEventListener('click', oneFileOptionChange('one-directory'));
  document.getElementById('one-file-button').addEventListener('click', oneFileOptionChange('one-file'));

  document.getElementById('console-based-button').addEventListener('click', consoleWindowOptionChange('console'));
  document.getElementById('window-based-button').addEventListener('click', consoleWindowOptionChange('window'));

  document.getElementById('icon-path').addEventListener('input', iconLocationChange);
  document.getElementById('icon-path-search').addEventListener('click', iconLocationSearch);

  document.getElementById('additional-files-add-files-button').addEventListener('click', additionalFilesAddFiles);
  document.getElementById('additional-files-add-folder').addEventListener('click', additionalFilesAddFolder);
  document.getElementById('additional-files-add-blank').addEventListener('click', additionalFilesAddBlank);

  document.getElementById('output-directory-search').addEventListener('click', outputDirectorySearch);
  document.getElementById('recursion-limit-switch').addEventListener('click', (e) =>
    recursionLimitToggle(e.target.classList.contains('unselected'))
  );
  document.getElementById('raw-arguments').addEventListener('input', rawArgumentsChange);
  document.getElementById('configuration-import').addEventListener('click', () => onConfigurationImport());
  document.getElementById('configuration-export').addEventListener('click', () => onConfigurationExport());
  document.getElementById('configuration-script-export').addEventListener('click', () => onConfigurationScriptExport());

  document.getElementById('package-button').addEventListener('click', packageScript);
  document.getElementById('open-output-folder-button').addEventListener('click', openOutputFolder);

  // 基础参数读取
  configurationGetters.push(() => [
    'filenames',
    (typeof envState !== 'undefined' && envState.project && envState.project.entry) ||
      document.getElementById('entry-script').value,
  ]);
  configurationGetters.push(() => [
    'onefile',
    document.getElementById('one-directory-button').classList.contains('unselected'),
  ]);
  configurationGetters.push(() => [
    'console',
    document.getElementById('window-based-button').classList.contains('unselected'),
  ]);
  configurationGetters.push(() => {
    const path = document.getElementById('icon-path').value;
    return path === '' ? null : ['icon_file', path];
  });

  // 配置回填
  const setEntryScript = (value) => {
    document.getElementById('entry-script').value = value;
    scriptLocationChange({ target: document.getElementById('entry-script') });
  };
  const setOnefile = (value) => {
    if (value) {
      document.getElementById('one-directory-button').classList.add('unselected');
      document.getElementById('one-file-button').classList.remove('unselected');
      document.getElementById('onefileAdditionalFilesNote').style.display = 'block';
    } else {
      document.getElementById('one-directory-button').classList.remove('unselected');
      document.getElementById('one-file-button').classList.add('unselected');
      document.getElementById('onefileAdditionalFilesNote').style.display = 'none';
    }
  };
  const setConsole = (value) => {
    if (value) {
      document.getElementById('console-based-button').classList.remove('unselected');
      document.getElementById('window-based-button').classList.add('unselected');
    } else {
      document.getElementById('console-based-button').classList.add('unselected');
      document.getElementById('window-based-button').classList.remove('unselected');
    }
  };
  const setAdditionalFile = (value) => {
    const datasListNode = document.getElementById('datas-list');
    const [val1, val2] = String(value).split(pathSeparator);
    addDoubleInputForSrcDst(datasListNode, 'datas', val1, val2, true, true);
  };
  const setIcon = (value) => {
    document.getElementById('icon-path').value = value;
    document.getElementById('icon-path').dispatchEvent(new Event('input'));
  };

  configurationSetters['filenames'] = setEntryScript;
  configurationSetters['onefile'] = setOnefile;
  configurationSetters['console'] = setConsole;
  configurationSetters['datas'] = setAdditionalFile;
  configurationSetters['icon_file'] = setIcon;

  configurationCleaners.push(() => setEntryScript(''));
  configurationCleaners.push(() => setOnefile(false));
  configurationCleaners.push(() => setConsole(true));
  configurationCleaners.push(() => setIcon(''));

  setEntryScript('');
  setOnefile(false);
  setConsole(true);
};
