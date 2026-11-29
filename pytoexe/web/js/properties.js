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
  const value = (id) => {
    const node = document.getElementById(id);
    return node ? node.value.trim() : '';
  };
  return {
    enabled: propertiesState.certEnabled,
    path: value('cert-path'),
    password: value('cert-password'),
    timestamp: value('cert-timestamp') || 'http://timestamp.digicert.com',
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
    propertiesState.certEnabled = Boolean(config.certificate.enabled);
    setSwitch(document.getElementById('cert-enabled'), propertiesState.certEnabled);
    setAreaDisabled(document.getElementById('cert-fields'), !propertiesState.certEnabled);
    if (config.certificate.path !== undefined) document.getElementById('cert-path').value = config.certificate.path;
    if (config.certificate.password !== undefined) document.getElementById('cert-password').value = config.certificate.password;
    if (config.certificate.timestamp !== undefined) document.getElementById('cert-timestamp').value = config.certificate.timestamp;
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
      const baseName = scriptPath ? scriptPath.split(/[/\\]/).pop().replace(/\.pyw?$/i, '') : '我的程序';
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
    propertiesState.certEnabled = !propertiesState.certEnabled;
    setSwitch(certButton, propertiesState.certEnabled);
    setAreaDisabled(document.getElementById('cert-fields'), !propertiesState.certEnabled);
  });

  document.getElementById('cert-path-search').addEventListener('click', async () => {
    const path = await eel.ask_file('cert')();
    if (path) document.getElementById('cert-path').value = path;
  });

  const distButton = document.getElementById('dist-enabled');
  distButton.addEventListener('click', () => {
    propertiesState.distEnabled = !propertiesState.distEnabled;
    setSwitch(distButton, propertiesState.distEnabled);
    setAreaDisabled(document.getElementById('dist-fields'), !propertiesState.distEnabled);
  });
};
