/*
 * 程序属性、版权、证书签名与分发选项
 */

const PROPERTY_INPUTS = {
  productName: 'prop-product-name',
  fileDescription: 'prop-description',
  companyName: 'prop-company',
  copyright: 'prop-copyright',
  productVersion: 'prop-product-version',
  fileVersion: 'prop-file-version',
  internalName: 'prop-internal-name',
  originalFilename: 'prop-original-filename',
  trademarks: 'prop-trademarks',
  comments: 'prop-comments',
};

let propertiesState = {
  enabled: false,
  certEnabled: false,
  distEnabled: true,
};

const certificateState = {
  enabled: false,
  path: '',
  password: '',
  valid: null,
  message: '',
};

const setSwitch = (button, enabled) => {
  if (!button) return;
  if (enabled) {
    button.classList.add('selected');
    button.classList.remove('unselected');
    button.innerText = '启用';
  } else {
    button.classList.remove('selected');
    button.classList.add('unselected');
    button.innerText = '启用';
  }
};

const setAreaDisabled = (area, disabled) => {
  if (!area) return;
  area.classList.toggle('disabled-area', disabled);
  area.querySelectorAll('input, select, button').forEach((node) => {
    node.disabled = disabled;
  });
};

const getPropertiesConfiguration = () => {
  const value = (id) => {
    const node = document.getElementById(id);
    return node ? node.value.trim() : '';
  };
  return {
    enabled: propertiesState.enabled,
    productName: value('prop-product-name'),
    fileDescription: value('prop-description'),
    companyName: value('prop-company'),
    copyright: value('prop-copyright'),
    productVersion: value('prop-product-version') || '1.0.0.0',
    fileVersion: value('prop-file-version'),
    internalName: value('prop-internal-name'),
    originalFilename: value('prop-original-filename'),
    trademarks: value('prop-trademarks'),
    comments: value('prop-comments'),
    language: 'zh',
  };
};

const getCertificateConfiguration = () => {
  const timestampNode = document.getElementById('cert-timestamp');
  return {
    enabled: certificateState.enabled,
    path: certificateState.path,
    password: certificateState.password,
    // 时间戳可选：勾选启用但留空时不添加时间戳
    timestamp: timestampNode ? timestampNode.value.trim() : '',
  };
};

const getDistributionConfiguration = () => {
  const checked = (id) => {
    const node = document.getElementById(id);
    return node ? node.checked : true;
  };
  return {
    enabled: propertiesState.distEnabled,
    zip: checked('dist-zip'),
    sha256: checked('dist-sha256'),
    readme: checked('dist-readme'),
  };
};

const renderCertificateStatus = () => {
  const node = document.getElementById('cert-status');
  if (!node) return;
  if (!certificateState.enabled) {
    node.className = 'cert-status span-2';
    node.innerText = '未启用证书签名。启用后必须上传有效的 .pfx / .p12 证书。';
    return;
  }
  if (!certificateState.path) {
    node.className = 'cert-status span-2 bad';
    node.innerText = '⚠ 还没有选择证书文件。代码签名必须上传包含私钥的 .pfx / .p12。';
    return;
  }
  if (certificateState.valid === false) {
    node.className = 'cert-status span-2 bad';
    node.innerText = '⚠ ' + (certificateState.message || '证书校验未通过。');
    return;
  }
  if (certificateState.valid === true) {
    node.className = 'cert-status span-2 ok';
    node.innerText = '✓ ' + (certificateState.message || '证书格式正确。') + '（打包前还会再做一次严格校验）';
    return;
  }
  node.className = 'cert-status span-2';
  node.innerText = '正在校验证书…';
  return;
};

const validateCertificate = async () => {
  const pathNode = document.getElementById('cert-path');
  const passwordNode = document.getElementById('cert-password');
  certificateState.path = pathNode ? pathNode.value.trim() : '';
  certificateState.password = passwordNode ? passwordNode.value : '';
  certificateState.valid = null;
  renderCertificateStatus();

  if (!certificateState.enabled || !certificateState.path) {
    if (typeof refreshBuildGate === 'function') refreshBuildGate();
    return;
  }

  try {
    const result = await eel.validate_certificate(certificateState.path, certificateState.password)();
    certificateState.valid = Boolean(result && result.ok);
    certificateState.message = (result && result.message) || '';
  } catch (error) {
    certificateState.valid = false;
    certificateState.message = String(error);
  }
  renderCertificateStatus();
  if (typeof refreshBuildGate === 'function') refreshBuildGate();
};

let _certTimer = null;
const scheduleCertificateValidation = () => {
  if (_certTimer) clearTimeout(_certTimer);
  _certTimer = setTimeout(() => void validateCertificate(), 500);
};

const applyPropertiesConfiguration = (config) => {
  if (!config) return;
  propertiesState.enabled = Boolean(config.enabled);
  setSwitch(document.getElementById('prop-enabled'), propertiesState.enabled);
  setAreaDisabled(document.getElementById('prop-fields'), !propertiesState.enabled);

  Object.entries(PROPERTY_INPUTS).forEach(([key, id]) => {
    const node = document.getElementById(id);
    if (node && config[key] !== undefined) node.value = config[key];
  });

  if (config.certificate) {
    certificateState.enabled = Boolean(config.certificate.enabled);
    propertiesState.certEnabled = certificateState.enabled;
    setSwitch(document.getElementById('cert-enabled'), certificateState.enabled);
    setAreaDisabled(document.getElementById('cert-fields'), !certificateState.enabled);
    if (config.certificate.path !== undefined) document.getElementById('cert-path').value = config.certificate.path;
    if (config.certificate.password !== undefined) document.getElementById('cert-password').value = config.certificate.password;
    if (config.certificate.timestamp !== undefined) document.getElementById('cert-timestamp').value = config.certificate.timestamp;
    certificateState.path = document.getElementById('cert-path').value.trim();
    certificateState.password = document.getElementById('cert-password').value;
    void validateCertificate();
  }

  if (config.distribution) {
    propertiesState.distEnabled = Boolean(config.distribution.enabled);
    setSwitch(document.getElementById('dist-enabled'), propertiesState.distEnabled);
    setAreaDisabled(document.getElementById('dist-fields'), !propertiesState.distEnabled);
    document.getElementById('dist-zip').checked = config.distribution.zip !== false;
    document.getElementById('dist-sha256').checked = config.distribution.sha256 !== false;
    document.getElementById('dist-readme').checked = config.distribution.readme !== false;
  }
};

const setupPropertiesEvents = () => {
  const propButton = document.getElementById('prop-enabled');
  propButton.addEventListener('click', () => {
    propertiesState.enabled = !propertiesState.enabled;
    setSwitch(propButton, propertiesState.enabled);
    setAreaDisabled(document.getElementById('prop-fields'), !propertiesState.enabled);

    // 首次启用时用脚本名做默认值，减少手工填写
    if (propertiesState.enabled) {
      const scriptPath = document.getElementById('entry-script').value;
      const baseName = scriptPath
        ? scriptPath.split(/[/\\]/).pop().replace(/\.zip$/i, '').replace(/\.pyw?$/i, '')
        : '我的程序';
      const productName = document.getElementById('prop-product-name');
      if (!productName.value) productName.value = baseName;
      const description = document.getElementById('prop-description');
      if (!description.value) description.value = baseName;
      const internal = document.getElementById('prop-internal-name');
      if (!internal.value) internal.value = baseName;
      const original = document.getElementById('prop-original-filename');
      if (!original.value) original.value = `${baseName}.exe`;
      const company = document.getElementById('prop-company');
      if (!company.value) company.value = 'ETC';
      const copyrightNode = document.getElementById('prop-copyright');
      if (!copyrightNode.value) {
        const year = new Date().getFullYear();
        copyrightNode.value = `Copyright © ${year} ETC. All rights reserved.`;
      }
      const versionNode = document.getElementById('prop-product-version');
      if (!versionNode.value) versionNode.value = '1.0.0.0';
    }
  });

  const certButton = document.getElementById('cert-enabled');
  certButton.addEventListener('click', () => {
    certificateState.enabled = !certificateState.enabled;
    propertiesState.certEnabled = certificateState.enabled;
    setSwitch(certButton, certificateState.enabled);
    setAreaDisabled(document.getElementById('cert-fields'), !certificateState.enabled);
    if (certificateState.enabled) {
      void validateCertificate();
    } else {
      renderCertificateStatus();
      if (typeof refreshBuildGate === 'function') refreshBuildGate();
    }
  });

  document.getElementById('cert-path-search').addEventListener('click', async () => {
    const path = await eel.ask_file('cert')();
    if (path) {
      document.getElementById('cert-path').value = path;
      await validateCertificate();
    }
  });

  document.getElementById('cert-path').addEventListener('input', scheduleCertificateValidation);
  document.getElementById('cert-password').addEventListener('input', scheduleCertificateValidation);

  const distButton = document.getElementById('dist-enabled');
  distButton.addEventListener('click', () => {
    propertiesState.distEnabled = !propertiesState.distEnabled;
    setSwitch(distButton, propertiesState.distEnabled);
    setAreaDisabled(document.getElementById('dist-fields'), !propertiesState.distEnabled);
  });

  renderCertificateStatus();
};
