/*
 * 界面交互与高级选项动态生成
 */

const expandSection = (sectionName) => {
  const root = document.getElementById(`section-${sectionName}`);
  if (!root) return;
  const chevron = root.querySelector('.header img');
  const content = root.querySelector('.content');

  if (root.getAttribute('data-expanded') === null) {
    if (chevron) chevron.style.transform = 'rotate(0deg)';
    content.style.display = 'block';
    root.setAttribute('data-expanded', '');
  } else {
    if (chevron) chevron.style.transform = 'rotate(180deg)';
    content.style.display = 'none';
    root.removeAttribute('data-expanded');
  }
};

const colourInput = async (inputNode, allowedToBeEmpty, allowedToBeFile, allowedToBeADirectory) => {
  const { value } = inputNode;
  if (
    (allowedToBeEmpty && value === '') ||
    (!allowedToBeEmpty && value !== '' && !allowedToBeFile && !allowedToBeADirectory) ||
    (allowedToBeFile && (await doesFileExist(value))) ||
    (allowedToBeADirectory && (await doesFolderExist(value)))
  ) {
    inputNode.style.border = '';
    return true;
  }
  inputNode.style.border = '1px solid rgb(244, 67, 54)';
  return false;
};

const addDoubleInputForSrcDst = (
  parentNode,
  optionDest,
  source,
  destination,
  sourceCanBeFile,
  sourceCanBeDirectory
) => {
  const wrapper = document.createElement('div');
  parentNode.appendChild(wrapper);
  const sourceInput = document.createElement('input');
  wrapper.appendChild(sourceInput);
  const destinationInput = document.createElement('input');
  wrapper.appendChild(destinationInput);
  const removeButton = document.createElement('img');
  wrapper.appendChild(removeButton);
  wrapper.classList.add('dual-value');

  sourceInput.value = source;
  sourceInput.addEventListener('input', () => {
    colourInput(sourceInput, false, sourceCanBeFile, sourceCanBeDirectory);
    void updateCurrentCommandDisplay();
  });
  colourInput(sourceInput, false, sourceCanBeFile, sourceCanBeDirectory);

  destinationInput.value = destination;
  destinationInput.addEventListener('input', () => void updateCurrentCommandDisplay());

  const configurationGetter = () => [optionDest, `${sourceInput.value}${pathSeparator}${destinationInput.value}`];
  configurationGetters.push(configurationGetter);

  const onRemove = () => {
    wrapper.remove();
    const index = configurationGetters.indexOf(configurationGetter);
    if (index !== -1) configurationGetters.splice(index, 1);
    const cleanerIndex = configurationCleaners.indexOf(onRemove);
    if (cleanerIndex !== -1) configurationCleaners.splice(cleanerIndex, 1);
    void updateCurrentCommandDisplay();
  };
  removeButton.src = 'img/remove.svg';
  removeButton.title = getTranslation('dynamic.button.remove');
  removeButton.addEventListener('click', onRemove);
  configurationCleaners.push(onRemove);

  void updateCurrentCommandDisplay();
};

const _optionLabel = (option) => {
  const flag = chooseOptionString(option.option_strings);
  const zh = pyinstallerZh[option.dest];
  return zh && zh.label ? `${flag}　${zh.label}` : flag;
};

const _optionHelp = (option) => {
  const zh = pyinstallerZh[option.dest];
  if (zh && zh.help) return zh.help;
  return (option.help || '').replace(/R\|/, '');
};

const _createSubSectionInAdvanced = (title, i18nPath, optionsToRender) => {
  if (!optionsToRender || optionsToRender.length === 0) return;

  const parent = document.querySelector('#section-advanced .content');
  const subSectionNode = document.createElement('div');
  parent.appendChild(subSectionNode);

  const subSectionTitleNode = document.createElement('h3');
  subSectionTitleNode.textContent = title;
  subSectionTitleNode.classList.add('noselect');
  subSectionNode.appendChild(subSectionTitleNode);

  optionsToRender.forEach((o) => {
    const container = document.createElement('div');
    subSectionNode.appendChild(container);
    container.classList.add('option-container');

    const optionNode = document.createElement('span');
    container.appendChild(optionNode);
    optionNode.textContent = _optionLabel(o);

    const helpNode = document.createElement('span');
    optionNode.appendChild(helpNode);
    helpNode.title = _optionHelp(o);
    helpNode.classList.add('info_icon');

    if (o.inputType === OPTION_INPUT_TYPE_SWITCH) {
      container.classList.add('switch');
      const enableButton = document.createElement('button');
      container.appendChild(enableButton);
      enableButton.dataset.i18n = o.const === true ? 'dynamic.button.enable' : 'dynamic.button.disable';
      enableButton.textContent = getTranslation(enableButton.dataset.i18n);
      enableButton.classList.add('unselected');

      const setValue = (enabled) => {
        enableButton.classList.toggle('selected', enabled);
        enableButton.classList.toggle('unselected', !enabled);
        void updateCurrentCommandDisplay();
      };

      enableButton.addEventListener('click', () => setValue(!enableButton.classList.contains('selected')));

      configurationGetters.push(() => [o.dest, !enableButton.classList.contains('unselected')]);
      configurationSetters[o.dest] = setValue;
      configurationCleaners.push(() => setValue(false));

      if (o.default === true) setValue(true);
    } else if (o.inputType === OPTION_INPUT_TYPE_DROPDOWN) {
      container.classList.add('choice');
      const selectNode = document.createElement('select');
      container.appendChild(selectNode);
      selectNode.addEventListener('change', () => void updateCurrentCommandDisplay());

      const emptyOption = document.createElement('option');
      emptyOption.textContent = '（默认）';
      emptyOption.value = '';
      selectNode.appendChild(emptyOption);

      const choices = Array.isArray(o.choices) ? o.choices : Object.keys(o.choices || {});
      choices.forEach((choice) => {
        const optionNode = document.createElement('option');
        optionNode.textContent = choice;
        optionNode.value = choice;
        selectNode.appendChild(optionNode);
      });

      configurationGetters.push(() => (selectNode.value === '' ? null : [o.dest, selectNode.value]));
      configurationSetters[o.dest] = (value) => {
        selectNode.value = choices.indexOf(value) !== -1 ? value : '';
        selectNode.dispatchEvent(new Event('change'));
      };
      configurationCleaners.push(() => {
        selectNode.value = '';
        selectNode.dispatchEvent(new Event('change'));
      });
    } else if (o.inputType === OPTION_INPUT_TYPE_INPUT) {
      container.classList.add('input');
      const isOptionFileBased = o.allowedInputValues.indexOf(OPTION_INPUT_VALUE_FILE) !== -1;
      const isOptionDirectoryBased = o.allowedInputValues.indexOf(OPTION_INPUT_VALUE_DIRECTORY) !== -1;

      const inputNode = document.createElement('input');
      container.appendChild(inputNode);
      inputNode.placeholder = o.metavar || '请输入';
      inputNode.addEventListener('input', () => {
        void updateCurrentCommandDisplay();
        if (isOptionFileBased || isOptionDirectoryBased) {
          colourInput(inputNode, true, isOptionFileBased, isOptionDirectoryBased);
        }
      });

      if (isOptionFileBased || isOptionDirectoryBased) {
        container.classList.add('with-browse');
        const searchButton = document.createElement('button');
        container.appendChild(searchButton);
        searchButton.dataset.i18n = isOptionFileBased ? 'dynamic.button.browseForFile' : 'dynamic.button.browseForFolder';
        searchButton.textContent = getTranslation(searchButton.dataset.i18n);
        searchButton.addEventListener('click', async () => {
          const value = isOptionFileBased ? await askForFile(null) : await askForFolder();
          if (value !== null) {
            inputNode.value = value;
            inputNode.dispatchEvent(new Event('input'));
          }
        });
      }

      configurationGetters.push(() => (inputNode.value === '' ? null : [o.dest, inputNode.value]));
      configurationSetters[o.dest] = (value) => {
        inputNode.value = value;
        inputNode.dispatchEvent(new Event('input'));
      };
      configurationCleaners.push(() => {
        inputNode.value = '';
        inputNode.dispatchEvent(new Event('input'));
      });
    } else if (o.inputType === OPTION_INPUT_TYPE_MULTIPLE_INPUT) {
      container.classList.add('multiple-input');
      const isOptionFileBased = o.allowedInputValues.indexOf(OPTION_INPUT_VALUE_FILE) !== -1;
      const isOptionDirectoryBased = o.allowedInputValues.indexOf(OPTION_INPUT_VALUE_DIRECTORY) !== -1;

      const addButton = document.createElement('img');
      container.appendChild(addButton);
      addButton.src = 'img/plus.svg';
      addButton.title = getTranslation('dynamic.button.addNew');

      const valuesContainer = document.createElement('div');
      container.appendChild(valuesContainer);

      const addValue = (value) => {
        const valueContainer = document.createElement('div');
        valuesContainer.appendChild(valueContainer);

        const inputNode = document.createElement('input');
        valueContainer.appendChild(inputNode);
        inputNode.value = value;
        inputNode.placeholder = o.metavar || '请输入';
        colourInput(inputNode, false, isOptionFileBased, isOptionDirectoryBased);
        inputNode.addEventListener('input', () => {
          colourInput(inputNode, false, isOptionFileBased, isOptionDirectoryBased);
          void updateCurrentCommandDisplay();
        });

        const configurationGetter = () => [o.dest, inputNode.value];
        configurationGetters.push(configurationGetter);

        const removeButtonNode = document.createElement('img');
        removeButtonNode.src = 'img/remove.svg';
        removeButtonNode.title = getTranslation('dynamic.button.remove');
        valueContainer.appendChild(removeButtonNode);
        const onRemove = () => {
          valueContainer.remove();
          const index = configurationGetters.indexOf(configurationGetter);
          if (index !== -1) configurationGetters.splice(index, 1);
          const cleanerIndex = configurationCleaners.indexOf(onRemove);
          if (cleanerIndex !== -1) configurationCleaners.splice(cleanerIndex, 1);
          void updateCurrentCommandDisplay();
        };
        removeButtonNode.addEventListener('click', onRemove);
        configurationCleaners.push(onRemove);
        void updateCurrentCommandDisplay();
      };

      addButton.addEventListener('click', async () => {
        let initialValue = '';
        if (isOptionFileBased || isOptionDirectoryBased) {
          initialValue = isOptionFileBased ? await askForFile(null) : await askForFolder();
          if (initialValue === null) return;
        }
        addValue(initialValue);
      });

      configurationSetters[o.dest] = (value) => addValue(value);
    } else if (o.inputType === OPTION_INPUT_TYPE_DOUBLE_MULTIPLE_INPUT) {
      container.classList.add('multiple-input');
      const isOptionFileBased = o.allowedInputValues.indexOf(OPTION_INPUT_VALUE_DOUBLE_FILE_DEST) !== -1;

      const addButton = document.createElement('img');
      container.appendChild(addButton);
      addButton.src = 'img/plus.svg';
      addButton.title = getTranslation('dynamic.button.addNew');

      const valuesContainer = document.createElement('div');
      container.appendChild(valuesContainer);

      addButton.addEventListener('click', async () => {
        let initialValue = '';
        if (isOptionFileBased) {
          initialValue = await askForFile(null);
          if (initialValue === null) return;
        }
        addDoubleInputForSrcDst(valuesContainer, o.dest, initialValue, '.', true, false);
      });

      configurationSetters[o.dest] = (value) => {
        const [val1, val2] = String(value).split(pathSeparator);
        addDoubleInputForSrcDst(valuesContainer, o.dest, val1, val2, true, false);
      };
    }
  });
};

const constructAdvancedSection = () => {
  advancedSections.forEach((section) =>
    _createSubSectionInAdvanced(
      getTranslation(section.titleI18nPath),
      section.titleI18nPath,
      options.filter((o) => section.options.indexOf(o.dest) !== -1)
    )
  );

  const usedSectionOptions = flatMap(advancedSections.map((s) => s.options));
  const extraOptions = options.filter(
    (option) =>
      usedSectionOptions.indexOf(option.dest) === -1 &&
      option.placement !== OPTION_IGNORED &&
      option.placement !== OPTION_STATIC &&
      option.placement !== OPTION_OVERRIDDEN
  );
  if (extraOptions.length > 0) {
    _createSubSectionInAdvanced(getTranslation('dynamic.title.other'), 'dynamic.title.other', extraOptions);
  }
};

const setupWarnings = (warnings) => {
  if (!warnings || warnings.length === 0) return;
  const warningsRootNode = document.getElementById('warnings');
  warnings.forEach((warningContent) => {
    const wrapperNode = document.createElement('div');
    warningsRootNode.appendChild(wrapperNode);
    const messageNode = document.createElement('p');
    wrapperNode.appendChild(messageNode);
    messageNode.innerHTML = escapeHtml(warningContent).replace(/&lt;a href/g, '<a href');
  });
};

const setupLanguageSelection = () => {
  const languageSelectNode = document.getElementById('language-selection');
  if (!languageSelectNode) return;
  languageSelectNode.innerHTML = '';
  supportedLanguages.forEach((language) => {
    const option = document.createElement('option');
    option.innerText = language.name;
    option.value = language.code;
    languageSelectNode.appendChild(option);
  });
  languageSelectNode.value = currentLanguage;
  languageSelectNode.addEventListener('change', (event) => translate(event.target.value));
};

const _toggleTheme = () => {
  const root = document.querySelector('body');
  const onDarkThemeButton = document.querySelector('#on-dark-theme-button');
  const onLightThemeButton = document.querySelector('#on-light-theme-button');

  if (root.classList.contains('dark-theme')) {
    onLightThemeButton.style.display = 'inline';
    onDarkThemeButton.style.display = 'none';
  } else {
    onLightThemeButton.style.display = 'none';
    onDarkThemeButton.style.display = 'inline';
  }
  root.classList.toggle('dark-theme');
};

const setupTheme = () => {
  const toggle = document.getElementById('theme-toggle');
  if (toggle) toggle.addEventListener('click', _toggleTheme);
  if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    _toggleTheme();
  }
};
