/*
 * 项目准备与内置虚拟打包环境（全自动，无需手动选择）
 */

const envState = {
  status: null,
  project: null,
  analysis: null,
  sync: null,
  ready: false,
  busy: false,
  source: '',
  preparing: false,
  token: 0,
};

const getEnvironmentConfiguration = () => {
  const dirNode = document.getElementById('env-dir');
  return {
    mode: 'venv',
    path: dirNode ? dirNode.value.trim() : '',
    python: (applicationInfo && applicationInfo.pythonExecutable) || '',
  };
};

const setEnvBusy = (busy, message) => {
  envState.busy = busy;
  ['env-prepare', 'env-detect', 'env-refresh', 'env-reset'].forEach((id) => {
    const node = document.getElementById(id);
    if (node) node.disabled = busy;
  });
  if (busy && message) {
    setBuildGate(false, message, 'wait');
  }
};

const renderEnvStatus = (status) => {
  const node = document.getElementById('env-status');
  if (!node) return;
  envState.status = status;

  if (!status || !status.exists) {
    node.innerHTML =
      '<span class="status-badge status-warn">环境未创建</span>' +
      `<span class="status-item">目录：${escapeHtml((status && status.path) || '')}</span>` +
      '<span class="status-item">选择脚本或压缩包后会自动创建并安装 PyInstaller。</span>';
    return;
  }

  node.innerHTML =
    '<span class="status-badge status-ok">环境就绪（自动创建）</span>' +
    `<span class="status-item">Python ${escapeHtml(status.pythonVersion || '')}</span>` +
    `<span class="status-item">PyInstaller ${escapeHtml(status.pyinstaller || '未安装')}</span>` +
    `<span class="status-item">已安装 ${status.packages} 个包</span>` +
    `<span class="status-item">占用 ${escapeHtml(status.size || '')}</span>` +
    `<span class="status-item status-path" title="${escapeHtml(status.path)}">${escapeHtml(status.path)}</span>`;
};

const renderProjectPanel = (project) => {
  const panel = document.getElementById('project-panel');
  if (!panel) return;
  if (!project) {
    panel.style.display = 'none';
    return;
  }

  const kindText = project.kind === 'archive' ? `压缩包（${escapeHtml(project.archiveName || '')}）` : '单个 Python 脚本';
  const dataCount = (project.dataFiles || []).length;
  const summary = (envState.analysis && envState.analysis.summary) || {};
  const filesScanned = (envState.analysis && envState.analysis.filesScanned) || 0;

  const entryRel = (project.entry || '').replace(project.root || '', '').replace(/^[/\\]/, '') || project.entry || '';
  panel.innerHTML =
    `<div class="project-title">项目信息</div>` +
    `<div>类型：${kindText}</div>` +
    `<div>入口：${escapeHtml(entryRel)}（压缩包内路径）</div>` +
    `<div>解压目录：${escapeHtml(project.root || '')}（临时目录，打包结束后可删除）</div>` +
    `<div>扫描：${filesScanned} 个 .py 文件；资源文件 ${dataCount} 个${dataCount ? '（打包时自动附带）' : ''}</div>`;
  panel.style.display = 'block';
};

const _depBadge = (dep) => {
  if (dep.local) return '<span class="status-badge status-neutral">本地模块</span>';
  if (dep.skip) return `<span class="status-badge status-neutral">平台跳过（${escapeHtml(dep.platformOnly || '')}）</span>`;
  if (dep.status === 'missing') return '<span class="status-badge status-warn">待安装</span>';
  if (dep.status === 'mismatch') return '<span class="status-badge status-warn">版本待纠正</span>';
  if (dep.status === 'unknown') return '<span class="status-badge status-warn">未识别（可能是可选导入）</span>';
  return '<span class="status-badge status-ok">已安装</span>';
};

const renderDependencyTable = (analysis) => {
  const panel = document.getElementById('dep-panel');
  const body = document.getElementById('dep-table-body');
  const summary = document.getElementById('dep-summary');
  if (!panel || !body || !summary) return;

  panel.style.display = 'block';
  body.innerHTML = '';
  envState.analysis = analysis;

  const stats = analysis.summary || {};
  summary.innerHTML =
    `<span class="status-badge status-ok">扫描 ${analysis.filesScanned || 0} 个 .py 文件</span>` +
    `<span class="status-badge ${stats.needs_install ? 'status-warn' : 'status-ok'}">第三方 ${stats.third_party || 0} 个</span>` +
    `<span class="status-badge status-ok">项目本地 ${stats.local || 0} 个</span>` +
    `<span class="status-badge ${stats.unresolved ? 'status-warn' : 'status-ok'}">未就绪 ${stats.unresolved || 0} 个</span>` +
    `<span class="status-badge ${stats.unknown ? 'status-warn' : 'status-ok'}">未识别 ${stats.unknown || 0} 个</span>` +
    `<span class="status-item">环境：${escapeHtml(analysis.envExists === false ? '未创建' : (analysis.envDir || ''))}</span>`;

  (analysis.dependencies || []).forEach((dep) => {
    const row = document.createElement('tr');
    row.innerHTML =
      `<td>${escapeHtml(dep.module)}</td>` +
      `<td>${escapeHtml(dep.distribution || '—')}</td>` +
      `<td>${dep.local || dep.skip ? '—' : escapeHtml(dep.envVersion || '—')}</td>` +
      `<td>${_depBadge(dep)}</td>` +
      `<td>${escapeHtml((dep.files && dep.files[0]) || '—')}</td>`;
    body.appendChild(row);
  });

  if ((analysis.dependencies || []).length === 0) {
    const row = document.createElement('tr');
    row.innerHTML = '<td colspan="5">没有检测到第三方依赖（只使用了标准库或项目内的模块）。</td>';
    body.appendChild(row);
  }
};

const setBuildGate = (ready, message, kind) => {
  const gate = document.getElementById('build-gate');
  const button = document.getElementById('package-button');
  if (gate) {
    gate.className = 'build-gate ' + (ready ? 'build-gate-ready' : kind === 'error' ? 'build-gate-error' : 'build-gate-wait');
    gate.innerHTML = escapeHtml(message || (ready ? '依赖已就绪，可以开始打包。' : '依赖尚未就绪，正在自动准备…'));
  }
  if (button && packagingState !== PACKAGING_STATE_PACKAGING && packagingState !== PACKAGING_STATE_COMPLETE) {
    button.disabled = !ready || envState.busy;
    button.innerHTML = ready ? '开始打包' : envState.busy ? '正在准备依赖…' : '等待依赖就绪…';
  }
};

const refreshBuildGate = () => {
  if (typeof certificateState !== 'undefined' && certificateState.enabled) {
    if (!certificateState.path) {
      setBuildGate(false, '已启用证书签名，但还没有上传 .pfx / .p12 证书。', 'error');
      return;
    }
    if (certificateState.valid === false) {
      setBuildGate(false, '证书校验未通过：' + (certificateState.message || '请重新选择证书。'), 'error');
      return;
    }
  }
  if (!envState.source) {
    setBuildGate(false, '请先选择脚本或压缩包，pytoexe 会自动检测并准备依赖。', 'wait');
    return;
  }
  if (!envState.ready) {
    setBuildGate(false, '依赖还没有全部安装成功，暂时不能打包。', 'error');
    return;
  }
  setBuildGate(true, '依赖已就绪，可以开始打包。');
};

const prepareProjectFor = async (source, options) => {
  options = options || {};
  const token = ++envState.token;
  envState.source = source || '';
  envState.ready = false;

  if (!source) {
    envState.project = null;
    renderProjectPanel(null);
    refreshBuildGate();
    return null;
  }

  setEnvBusy(true, '正在自动创建环境、扫描项目全部代码并安装依赖…');
  document.getElementById('package-button').disabled = true;

  let result;
  try {
    const env = getEnvironmentConfiguration();
    result = await eel.prepare_project(source, env.path || null, env.python || null)();
  } catch (error) {
    setEnvBusy(false);
    setBuildGate(false, '准备依赖时前端调用失败：' + String(error), 'error');
    return null;
  }

  if (token !== envState.token) return null; // 用户已经换了一个文件，丢弃旧结果
  setEnvBusy(false);

  if (!result || !result.ok) {
    envState.project = (result && result.project) || null;
    renderProjectPanel(envState.project);
    renderEnvStatus((result && result.environment) || null);
    const message = (result && result.message) || '未知错误';
    setBuildGate(false, message, 'error');
    await displayModal(result && result.stage === 'project' ? '项目无法打包' : '依赖准备失败', message, ['知道了']);
    return result;
  }

  envState.project = result.project;
  envState.analysis = result.analysis;
  envState.sync = result.sync;
  envState.ready = Boolean(result.ready);
  renderEnvStatus(result.environment);
  renderProjectPanel(result.project);
  renderDependencyTable(result.analysis);
  setBuildGate(result.ready, result.message, result.ready ? '' : 'error');
  if (typeof updateCurrentCommandDisplay === 'function') void updateCurrentCommandDisplay();

  if (!options.quiet && result.ready) {
    const sync = result.sync || {};
    const parts = [];
    if ((sync.installed || []).length) parts.push('新装 ' + sync.installed.length + ' 个');
    if ((sync.reinstalled || []).length) parts.push('修正 ' + sync.reinstalled.length + ' 个');
    if ((sync.removed || []).length) parts.push('清理 ' + sync.removed.length + ' 个');
    putMessageInOutput('\n[pytoexe] 依赖就绪' + (parts.length ? '（' + parts.join('，') + '）' : '') + '，可以开始打包。\n');
  }
  return result;
};

let _prepareTimer = null;
const scheduleProjectPrepare = () => {
  const source = document.getElementById('entry-script').value.trim();
  envState.source = source;
  envState.ready = false;
  if (source) {
    setBuildGate(false, '正在自动准备：创建环境 → 扫描项目全部代码 → 安装依赖…', 'wait');
  } else {
    refreshBuildGate();
  }
  if (_prepareTimer) clearTimeout(_prepareTimer);
  if (!source) {
    renderProjectPanel(null);
    return;
  }
  _prepareTimer = setTimeout(() => {
    void prepareProjectFor(source, { quiet: false });
  }, 700);
};

const prepareEnvironment = async () => {
  const source = document.getElementById('entry-script').value.trim();
  if (!source) {
    await displayModal('还没有选择项目', '请先在“脚本 / 项目压缩包”里选择 .py 或包含 main.py 的 .zip。', ['知道了']);
    return;
  }
  await prepareProjectFor(source, { quiet: false });
};

const resetEnvironment = async () => {
  const answer = await displayModal(
    '重置虚拟环境',
    '将删除整个虚拟环境目录并重新创建，已安装的依赖需要重新下载。是否继续？',
    ['继续重置', '取消']
  );
  if (answer !== '继续重置') return;

  const env = getEnvironmentConfiguration();
  setEnvBusy(true, '正在删除旧环境…');
  await eel.reset_environment(env.path || null)();
  setEnvBusy(false);
  await refreshEnvironmentStatus();
  const source = document.getElementById('entry-script').value.trim();
  if (source) await prepareProjectFor(source, { quiet: false });
};

const detectDependencies = async () => {
  await prepareEnvironment();
};

const refreshEnvironmentStatus = async () => {
  const env = getEnvironmentConfiguration();
  const status = await eel.environment_status(env.path || null)();
  renderEnvStatus(status);
  return status;
};

const setupEnvironmentEvents = () => {
  document.getElementById('env-dir-search').addEventListener('click', async () => {
    const folder = await askForFolder();
    if (folder) {
      document.getElementById('env-dir').value = folder;
      renderEnvStatus(null);
      const source = document.getElementById('entry-script').value.trim();
      if (source) await prepareProjectFor(source, { quiet: false });
    }
  });
  document.getElementById('env-prepare').addEventListener('click', prepareEnvironment);
  document.getElementById('env-detect').addEventListener('click', detectDependencies);
  document.getElementById('env-refresh').addEventListener('click', refreshEnvironmentStatus);
  document.getElementById('env-reset').addEventListener('click', resetEnvironment);
};
