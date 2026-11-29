/*
 * 原生弹窗：普通确认框 + 打包错误诊断框
 */

const displayModal = (title, description, buttonOptions = ['确定', '取消'], closeEvent = '关闭') => {
  const modalArea = document.getElementById('modal-area');
  modalArea.classList.remove('modal-coverage-hidden');

  const modalContent = document.createElement('div');
  modalContent.classList.add('modal-content');

  const header = document.createElement('div');
  header.classList.add('modal-section', 'modal-header');
  const closeButton = document.createElement('span');
  closeButton.classList.add('close-btn');
  closeButton.innerHTML = '&times;';
  header.appendChild(closeButton);
  const titleElement = document.createElement('h2');
  titleElement.innerText = title;
  header.appendChild(titleElement);

  const body = document.createElement('div');
  body.classList.add('modal-section', 'modal-body');
  const descriptionElement = document.createElement('p');
  descriptionElement.classList.add('modal-description');
  descriptionElement.innerText = description;
  body.appendChild(descriptionElement);

  const footer = document.createElement('div');
  footer.classList.add('modal-section', 'modal-footer');
  const footerButtons = [];
  buttonOptions.forEach((label) => {
    const button = document.createElement('button');
    button.classList.add('modal-btn');
    button.innerText = label;
    footer.appendChild(button);
    footerButtons.push(button);
  });

  modalContent.appendChild(header);
  modalContent.appendChild(body);
  modalContent.appendChild(footer);
  modalArea.appendChild(modalContent);

  const close = (result) => {
    modalArea.removeChild(modalContent);
    modalArea.classList.add('modal-coverage-hidden');
    return result;
  };

  return new Promise((resolve) => {
    closeButton.addEventListener('click', () => resolve(close(closeEvent)));
    footerButtons.forEach((button, index) => {
      button.addEventListener('click', () => resolve(close(buttonOptions[index])));
    });
  });
};

const displayErrorModal = (error, logFile) => {
  const modalArea = document.getElementById('error-modal-area');
  modalArea.classList.remove('modal-coverage-hidden');

  const data = error || {};
  const issues = data.issues || [];
  const location = data.location;

  const modalContent = document.createElement('div');
  modalContent.classList.add('modal-content', 'error-modal-content');

  const header = document.createElement('div');
  header.classList.add('modal-section', 'modal-header', 'error-header');
  const closeButton = document.createElement('span');
  closeButton.classList.add('close-btn');
  closeButton.innerHTML = '&times;';
  header.appendChild(closeButton);
  const heading = document.createElement('h2');
  heading.innerText = data.title ? `打包出错：${data.title}` : "打包出错";
  header.appendChild(heading);
  const subHeading = document.createElement('p');
  subHeading.classList.add('error-summary');
  subHeading.innerText = data.summary || '';
  header.appendChild(subHeading);

  const body = document.createElement('div');
  body.classList.add('modal-section', 'modal-body');

  if (location && location.file) {
    const locationBox = document.createElement('div');
    locationBox.classList.add('error-location');
    let position = location.file;
    if (location.line) position += ` 第 ${location.line} 行`;
    if (location.function) position += `（${location.function}）`;
    locationBox.innerText = `${getTranslation('error.location')}：${position}`;
    body.appendChild(locationBox);
  }

  issues.forEach((issue, index) => {
    const card = document.createElement('div');
    card.classList.add('error-issue');

    const issueTitle = document.createElement('h3');
    issueTitle.innerText = `${index + 1}. ${issue.title || '未知问题'}`;
    card.appendChild(issueTitle);

    const reason = document.createElement('p');
    reason.classList.add('error-reason');
    reason.innerText = issue.reason || '';
    card.appendChild(reason);

    if (issue.suggestion) {
      const suggestion = document.createElement('p');
      suggestion.classList.add('error-suggestion');
      suggestion.innerText = `${getTranslation('error.suggestion')}：${issue.suggestion}`;
      card.appendChild(suggestion);
    }

    if (issue.raw) {
      const rawLabel = document.createElement('div');
      rawLabel.classList.add('error-raw-label');
      rawLabel.innerText = getTranslation('error.raw');
      card.appendChild(rawLabel);

      const raw = document.createElement('pre');
      raw.classList.add('error-raw');
      raw.innerText = issue.raw;
      card.appendChild(raw);
    }

    body.appendChild(card);
  });

  if (data.raw) {
    const details = document.createElement('details');
    details.classList.add('error-details');
    const summary = document.createElement('summary');
    summary.innerText = '展开完整打包日志（最后 4000 字符）';
    details.appendChild(summary);
    const pre = document.createElement('pre');
    pre.classList.add('error-raw');
    pre.innerText = data.raw;
    details.appendChild(pre);
    body.appendChild(details);
  }

  const footer = document.createElement('div');
  footer.classList.add('modal-section', 'modal-footer');

  const copyButton = document.createElement('button');
  copyButton.classList.add('modal-btn');
  copyButton.innerText = getTranslation('error.copy');
  copyButton.addEventListener('click', async () => {
    const text = [
      data.title || '',
      data.summary || '',
      location ? `位置：${location.file}:${location.line}` : '',
      ...issues.map((i) => `[${i.title}]\n${i.reason}\n建议：${i.suggestion}\n${i.raw || ''}`),
      data.raw ? `\n完整日志：\n${data.raw}` : '',
    ].join('\n\n');
    const ok = await copyToClipboard(text);
    copyButton.innerText = ok ? '已复制 ✓' : '复制失败';
    setTimeout(() => (copyButton.innerText = getTranslation('error.copy')), 1600);
  });
  footer.appendChild(copyButton);

  if (logFile) {
    const logButton = document.createElement('button');
    logButton.classList.add('modal-btn');
    logButton.innerText = getTranslation('error.openLog');
    logButton.addEventListener('click', () => eel.open_log_file(logFile)());
    footer.appendChild(logButton);
  }

  const closeFooterButton = document.createElement('button');
  closeFooterButton.classList.add('modal-btn', 'modal-primary');
  closeFooterButton.innerText = getTranslation('error.close');
  footer.appendChild(closeFooterButton);

  modalContent.appendChild(header);
  modalContent.appendChild(body);
  modalContent.appendChild(footer);
  modalArea.appendChild(modalContent);

  const close = () => {
    modalArea.removeChild(modalContent);
    modalArea.classList.add('modal-coverage-hidden');
  };
  closeButton.addEventListener('click', close);
  closeFooterButton.addEventListener('click', close);
  return close;
};
