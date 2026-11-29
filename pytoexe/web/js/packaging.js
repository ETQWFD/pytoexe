/*
 * 打包流程与结果展示
 */

let packagingState = PACKAGING_STATE_READY;
let lastResult = null;

const setPackagingState = (newState, result) => {
  packagingState = newState;

  const outputSectionNode = document.getElementById('output');
  const outputTextAreaNode = outputSectionNode.querySelector('textarea');
  const convertButtonNode = document.getElementById('package-button');
  const openOutputButtonNode = document.getElementById('open-output-folder-button');
  const commonIssueLinkNode = document.getElementById('common-issue-link');
  const stageBar = document.getElementById('build-stage');
  const resultCard = document.getElementById('result-card');

  switch (newState) {
    case PACKAGING_STATE_READY:
      outputSectionNode.classList.remove('show');
      outputTextAreaNode.value = '';
      outputTextAreaNode.classList.remove('failure');
      outputBuffer = '';
      convertButtonNode.dataset.i18n = 'ui.button.convert';
      convertButtonNode.innerHTML = getTranslation('ui.button.convert');
      convertButtonNode.disabled = typeof envState === 'undefined' ? false : !envState.ready;
      convertButtonNode.innerHTML =
        typeof envState === 'undefined' || envState.ready ? getTranslation('ui.button.convert') : '等待依赖就绪…';
      openOutputButtonNode.classList.remove('show');
      commonIssueLinkNode.classList.remove('show');
      if (stageBar) stageBar.style.display = 'none';
      if (resultCard) resultCard.style.display = 'none';
      return;
    case PACKAGING_STATE_PACKAGING:
      convertButtonNode.disabled = true;
      convertButtonNode.dataset.i18n = 'dynamic.button.converting';
      convertButtonNode.innerHTML = getTranslation('dynamic.button.converting');
      outputSectionNode.classList.add('show');
      if (resultCard) resultCard.style.display = 'none';
      return;
    case PACKAGING_STATE_COMPLETE:
      convertButtonNode.disabled = false;
      convertButtonNode.dataset.i18n = 'dynamic.button.clearOutput';
      convertButtonNode.innerHTML = getTranslation('dynamic.button.clearOutput');
      openOutputButtonNode.classList.add('show');
      commonIssueLinkNode.classList.add('show');
      if (stageBar) stageBar.style.display = 'none';
      if (result && !result.ok) {
        outputTextAreaNode.classList.add('failure');
      }
      if (result && result.ok) {
        renderResultCard(result);
      }
      return;
  }
};

const _row = (label, value) =>
  value === undefined || value === null || value === '' ? '' : `<div class="result-row"><span>${label}</span><b>${escapeHtml(value)}</b></div>`;

const renderResultCard = (result) => {
  const card = document.getElementById('result-card');
  if (!card) return;
  lastResult = result;

  const dist = result.distribution || {};
  const env = result.environment || {};
  const sync = env.sync || {};
  const warnings = result.warnings || [];

  const extras = [];
  if (dist.zip) extras.push(`<button class="link-button" data-open="${escapeHtml(dist.zip)}">打开分发包</button>`);
  if (dist.sha256) extras.push(`<button class="link-button" data-open="${escapeHtml(dist.sha256)}">打开 SHA256</button>`);
  if (result.artifact) extras.push(`<button class="link-button" data-open="${escapeHtml(result.artifact)}">打开产物</button>`);
  if (result.logFile) extras.push(`<button class="link-button" data-open="${escapeHtml(result.logFile)}">打开完整日志</button>`);

  card.innerHTML =
    `<div class="result-title">✅ 打包成功</div>` +
    _row('生成的文件', result.artifactName) +
    _row('所在目录', result.outputDirectory) +
    _row('文件大小', result.size) +
    _row('打包用时', `${result.duration} 秒`) +
    _row('打包环境', env.mode === 'venv' ? '内置虚拟环境' : '当前 Python 环境') +
    _row('PyInstaller', env.pyinstaller) +
    _row('新增安装依赖', (sync.installed || []).length) +
    _row('修正版本', (sync.reinstalled || []).length) +
    _row('清理冲突包', (sync.removed || []).length) +
    (warnings.length ? `<div class="result-warnings">${warnings.map((w) => `⚠️ ${escapeHtml(w)}`).join('<br/>')}</div>` : '') +
    `<div class="result-actions">${extras.join('')}<button class="link-button" id="copy-artifact-path">复制产物路径</button></div>`;

  card.style.display = 'block';
  card.querySelectorAll('[data-open]').forEach((button) => {
    button.addEventListener('click', () => eel.open_path(button.dataset.open)());
  });
  const copyButton = document.getElementById('copy-artifact-path');
  if (copyButton) {
    copyButton.addEventListener('click', async () => {
      const ok = await copyToClipboard(result.artifact || '');
      copyButton.innerText = ok ? '已复制 ✓' : '复制失败';
    });
  }
};

const startPackaging = async () => {
  const command = await getCurrentCommand();
  const configuration = getNonPyinstallerConfiguration();

  outputBuffer = '';
  setPackagingState(PACKAGING_STATE_PACKAGING);
  setBuildStage('analysis', '正在准备…');

  eel
    .package(command, configuration)()
    .catch((error) => {
      setPackagingComplete({
        ok: false,
        logFile: '',
        error: {
          title: '打包调用失败',
          summary: String(error),
          issues: [{ title: '前端调用异常', reason: String(error), suggestion: '请重新运行 pytoexe。', raw: '' }],
        },
      });
    });
};

const setPackagingComplete = (result) => {
  setPackagingState(PACKAGING_STATE_COMPLETE, result);
};
