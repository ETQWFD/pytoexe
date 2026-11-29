/*
 * 内置虚拟打包环境面板
 */

const envState = {
  status: null,
  interpreters: [],
  analysis: null,
  busy: false,
};

const getEnvironmentConfiguration = () => {
  const modeNode = document.getElementById('env-mode');
  const dirNode = document.getElementById('env-dir');
  const pythonNode = document.getElementById('env-python');
  return {
    mode: modeNode ? modeNode.value : 'venv',
    path: dirNode ? dirNode.value.trim() : '',
    python: pythonNode ? pythonNode.value : '',
  };
};

const renderEnvStatus = (status) => {
  const node = document.getElementById('env-status');
  if (!node) return;
  envState.status = status;

  const modeNode = document.getElementById('env-mode');
  if (modeNode && modeNode.value === 'current') {
    node.innerHTML =
      '<span class="status-badge status-ok">当前环境模式</span>' +
      '<span class="status-item">将直接使用运行 pytoexe 的 Python 打包，不创建虚拟环境。</span>' +
      `<span class="status-item">Python：${escapeHtml((applicationInfo && applicationInfo.pythonVersion) || '')}</span>`;
    return;
  }

  if (!status || !status.exists) {
    node.innerHTML =
      '<span class="status-badge status-warn">环境未创建</span>' +
      `<span class="status-item">目录：${escapeHtml((status && status.path) || '')}</span>` +
      '<span class="status-item">点击“创建 / 修复环境”即可自动安装 PyInstaller。</span>';
    return;
  }

  node.innerHTML =
    '<span class="status-badge status-ok">环境就绪</span>' +
    `<span class="status-item">Python ${escapeHtml(status.pythonVersion || '')}</span>` +
    `<span class="status-item">PyInstaller ${escapeHtml(status.pyinstaller || '未安装')}</span>` +
    `<span class="status-item">已安装 ${status.packages} 个包</span>` +
    `<span class="status-item">占用 ${escapeHtml(status.size || '')}</span>` +
    `<span class="status-item status-path" title="${escapeHtml(status.path)}">${escapeHtml(status.path)}</span>`;
};

const refreshEnvironmentStatus = async () => {
  const env = getEnvironmentConfiguration();
  const status = await eel.environment_status(env.path || null)();
  renderEnvStatus(status);
  return status;
};

const setEnvBusy = (busy, message) => {
  envState.busy = busy;
  ['env-prepare', 'env-detect', 'env-refresh', 'env-reset'].forEach((id) => {
    const node = document.getElementById(id);
    if (node) node.disabled = busy;
  });
  const node = document.getElementById('env-status');
  if (node && message) {
    node.innerHTML = `<span class="status-badge status-warn">${escapeHtml(message)}</span>`;
  }
};

const prepareEnvironment = async () => {
  if (envState.busy) return;
  const env = getEnvironmentConfiguration();
  setEnvBusy(true, '正在创建 / 修复虚拟环境，请稍候…');

  const result = await eel.prepare_environment(env.path || null, env.python || null)();
  setEnvBusy(false);
  renderEnvStatus(result.status);

  if (!result.ok) {
    await displayModal('环境创建失败', result.message || '未知错误', ['知道了']);
  }
};

const resetEnvironment = async () => {
  const env = getEnvironmentConfiguration();
  const answer = await displayModal(
    '重置虚拟环境',
    '将删除整个虚拟环境目录并重新创建，已安装的依赖需要重新下载。是否继续？',
    ['继续重置', '取消']
  );
  if (answer !== '继续重置') return;

  setEnvBusy(true, '正在删除旧环境…');
  const result = await eel.reset_environment(env.path || null)();
  setEnvBusy(false);
  renderEnvStatus(result.status);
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
    `<span class="status-badge status-ok">共扫描 ${stats.total_imports || 0} 个导入</span>` +
    `<span class="status-badge ${stats.needs_install ? 'status-warn' : 'status-ok'}">第三方 ${stats.third_party || 0} 个</span>` +
    `<span class="status-badge status-ok">项目本地 ${stats.local || 0} 个</span>` +
    `<span class="status-badge ${stats.needs_install ? 'status-warn' : 'status-ok'}">需要安装 ${stats.needs_install || 0} 个</span>` +
    `<span class="status-item">环境：${escapeHtml(analysis.envExists ? analysis.envDir : '未创建（打包时会自动创建）')}</span>`;

  (analysis.dependencies || []).forEach((dep) => {
    const row = document.createElement('tr');
    let badge = '<span class="status-badge status-ok">已安装</span>';
    if (dep.local) badge = '<span class="status-badge status-neutral">本地模块</span>';
    else if (!dep.distribution) badge = '<span class="status-badge status-warn">未识别</span>';
    else if (dep.status === 'missing') badge = '<span class="status-badge status-warn">待安装</span>';
    else if (dep.status === 'mismatch') badge = '<span class="status-badge status-warn">版本待纠正</span>';
    else if (dep.status === 'unknown') badge = '<span class="status-badge status-warn">版本未知</span>';

    row.innerHTML =
      `<td>${escapeHtml(dep.module)}</td>` +
      `<td>${escapeHtml(dep.distribution || '—')}</td>` +
      `<td>${escapeHtml(dep.version || '—')}</td>` +
      `<td>${dep.local ? '—' : dep.inEnv ? '是 ' + escapeHtml(dep.envVersion || '') : '否'}</td>` +
      `<td>${badge}</td>`;
    body.appendChild(row);
  });

  if ((analysis.dependencies || []).length === 0) {
    const row = document.createElement('tr');
    row.innerHTML = '<td colspan="5">没有检测到第三方依赖（只使用了标准库或项目内的模块）。</td>';
    body.appendChild(row);
  }
};

const detectDependencies = async () => {
  const script = document.getElementById('entry-script').value;
  if (!script) {
    await displayModal('还没选择脚本', '请先在“脚本位置”里选择要打包的 .py 文件。', ['知道了']);
    return;
  }
  const env = getEnvironmentConfiguration();
  setEnvBusy(true, '正在扫描 import 并比对环境…');
  const analysis = await eel.analyse_dependencies(script, env.path || null)();
  setEnvBusy(false);
  await refreshEnvironmentStatus();
  if (!analysis.ok) {
    await displayModal('检测失败', analysis.message || '未知错误', ['知道了']);
    return;
  }
  renderDependencyTable(analysis);
};

const populateInterpreters = (interpreters) => {
  const node = document.getElementById('env-python');
  if (!node) return;
  node.innerHTML = '';
  (interpreters || []).forEach((item) => {
    const option = document.createElement('option');
    option.value = item.path;
    option.innerText = item.label;
    node.appendChild(option);
  });
  if (!interpreters || interpreters.length === 0) {
    const option = document.createElement('option');
    option.value = '';
    option.innerText = '当前 Python';
    node.appendChild(option);
  }
};

const setupEnvironmentEvents = () => {
  document.getElementById('env-dir-search').addEventListener('click', async () => {
    const folder = await askForFolder();
    if (folder) {
      document.getElementById('env-dir').value = folder;
      await refreshEnvironmentStatus();
    }
  });
  document.getElementById('env-prepare').addEventListener('click', prepareEnvironment);
  document.getElementById('env-detect').addEventListener('click', detectDependencies);
  document.getElementById('env-refresh').addEventListener('click', refreshEnvironmentStatus);
  document.getElementById('env-reset').addEventListener('click', resetEnvironment);

  document.getElementById('env-mode').addEventListener('change', (event) => {
    const venvMode = event.target.value === 'venv';
    refreshEnvironmentStatus();
    document.getElementById('env-dir').disabled = !venvMode;
    document.getElementById('env-python').disabled = !venvMode;
    document.getElementById('env-dir-search').disabled = !venvMode;
  });
};
