/*
 * 配置导入 / 导出
 */

const importConfiguration = (configuration) => {
  if (!configuration || typeof configuration !== 'object') return;

  [...configurationCleaners].forEach((cleaner) => cleaner());

  if ('pyinstallerOptions' in configuration) {
    configuration.pyinstallerOptions.forEach(({ optionDest, value }) => {
      if (Object.prototype.hasOwnProperty.call(configurationSetters, optionDest)) {
        configurationSetters[optionDest](value);
      }
    });
  }

  if ('nonPyinstallerOptions' in configuration) {
    const nonPy = configuration.nonPyinstallerOptions;

    if ('increaseRecursionLimit' in nonPy) recursionLimitToggle(nonPy.increaseRecursionLimit);
    if ('manualArguments' in nonPy) document.getElementById('raw-arguments').value = nonPy.manualArguments;
    if ('outputDirectory' in nonPy && nonPy.outputDirectory)
      document.getElementById('output-directory').value = nonPy.outputDirectory;

    if (nonPy.environment) {
      const mode = document.getElementById('env-mode');
      if (mode && nonPy.environment.mode) {
        mode.value = nonPy.environment.mode;
        mode.dispatchEvent(new Event('change'));
      }
      if (nonPy.environment.path !== undefined) document.getElementById('env-dir').value = nonPy.environment.path;
      const pythonNode = document.getElementById('env-python');
      if (pythonNode && nonPy.environment.python) pythonNode.value = nonPy.environment.python;
    }

    if (nonPy.properties || nonPy.certificate || nonPy.distribution) {
      applyPropertiesConfiguration({
        ...(nonPy.properties || {}),
        certificate: nonPy.certificate,
        distribution: nonPy.distribution,
      });
    }
  }
};

const _collectDataToExport = async () => {
  const nonPyinstallerConfiguration = getNonPyinstallerConfiguration();
  delete nonPyinstallerConfiguration.outputDirectory;

  return {
    version: 'pytoexe-configuration_v1',
    pyinstallerOptions: await getCurrentConfiguration(true),
    nonPyinstallerOptions: nonPyinstallerConfiguration,
  };
};

const onConfigurationImport = async () => {
  if (!(await isCommandDefault())) {
    const response = await displayModal(
      getTranslation('dynamic.modal.configModalTitle'),
      getTranslation('dynamic.modal.configModalDescription'),
      [getTranslation('dynamic.modal.configModalConfirmButton'), getTranslation('dynamic.modal.configModalCancelButton')]
    );
    if (response !== getTranslation('dynamic.modal.configModalConfirmButton')) return;
  }

  const data = await eel.import_configuration()();
  if (data !== null) importConfiguration(data);
};

const onConfigurationExport = async () => {
  const data = await _collectDataToExport();
  await eel.export_configuration(data)();
};

const onConfigurationScriptExport = async () => {
  const command = await getCurrentCommand();
  await eel.export_script_configuration(command)();
};
