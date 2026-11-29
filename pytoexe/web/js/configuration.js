/*
 * 配置读取：把界面状态转换成 PyInstaller 命令 / JSON 配置
 */

const configurationGetters = [];
const configurationSetters = {};
const configurationCleaners = [];

const getCurrentConfiguration = async (skipTransformations = false) => {
  const currentConfiguration = [{ optionDest: 'noconfirm', value: true }];

  configurationGetters.forEach((getter) => {
    const optionValuePair = getter();
    if (optionValuePair !== null && optionValuePair !== undefined) {
      currentConfiguration.push({ optionDest: optionValuePair[0], value: optionValuePair[1] });
    }
  });

  if (skipTransformations) return currentConfiguration;

  for (const item of currentConfiguration) {
    const option = options.find((o) => o.dest === item.optionDest);
    if (option === undefined) continue;

    const isFileOrDir =
      option.allowedInputValues &&
      [OPTION_INPUT_VALUE_FILE, OPTION_INPUT_VALUE_DIRECTORY].some((v) => option.allowedInputValues.includes(v));

    if (isFileOrDir || item.optionDest === 'filenames') {
      item.value = await convertPathToAbsolute(item.value);
    } else if (
      option.allowedInputValues &&
      [OPTION_INPUT_VALUE_DOUBLE_FILE_DEST, OPTION_INPUT_VALUE_DOUBLE_DIRECTORY_DEST].some((v) =>
        option.allowedInputValues.includes(v)
      )
    ) {
      const [src, dest] = String(item.value).split(pathSeparator);
      item.value = `${await convertPathToAbsolute(src)}${pathSeparator}${dest}`;
    }
  }

  return currentConfiguration;
};

const getNonPyinstallerConfiguration = () => {
  return {
    outputDirectory: document.getElementById('output-directory').value,
    increaseRecursionLimit: !document.getElementById('recursion-limit-switch').classList.contains('unselected'),
    manualArguments: document.getElementById('raw-arguments').value,
    environment: typeof getEnvironmentConfiguration === 'function' ? getEnvironmentConfiguration() : {},
    properties: typeof getPropertiesConfiguration === 'function' ? getPropertiesConfiguration() : {},
    distribution: typeof getDistributionConfiguration === 'function' ? getDistributionConfiguration() : {},
    certificate: typeof getCertificateConfiguration === 'function' ? getCertificateConfiguration() : {},
    project: typeof envState !== 'undefined' && envState.project ? envState.project : {},
  };
};

const getCurrentCommand = async () => {
  const currentConfiguration = await getCurrentConfiguration();

  const optionsAndValues = currentConfiguration
    .filter((item) => item.optionDest !== 'filenames')
    .map((item) => {
      const option = options.find((o) => o.dest === item.optionDest);
      if (!option) return null;

      if (option.nargs === 0) {
        const potentialOption = options.find((o) => o.dest === item.optionDest && o.const === item.value);
        return potentialOption ? chooseOptionString(potentialOption.option_strings) : null;
      }
      return `${chooseOptionString(option.option_strings)} "${item.value}"`;
    })
    .filter((x) => x !== null);

  const entryScriptConfig = currentConfiguration.find((c) => c.optionDest === 'filenames');
  const entryScript = entryScriptConfig === undefined ? '' : entryScriptConfig.value;
  const manual = getNonPyinstallerConfiguration().manualArguments;

  return `pyinstaller ${optionsAndValues.join(' ')} ${manual} "${entryScript}"`.replace(/\s+/g, ' ');
};

const updateCurrentCommandDisplay = async () => {
  const node = document.querySelector('#current-command textarea');
  if (node) node.value = await getCurrentCommand();
};

const isCommandDefault = async () => {
  return (await getCurrentCommand()).trim() === 'pyinstaller --noconfirm --onedir --console ""';
};
