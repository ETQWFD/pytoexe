/*
 * 与后端通信：日志、进度、结果、错误弹窗
 */

let lastBuildLogFile = '';
let outputBuffer = '';
const MAX_OUTPUT_CHARS = 400000;

eel.expose(putMessageInOutput);
function putMessageInOutput(message) {
  const outputNode = document.querySelector('#output textarea');
  if (!outputNode) return;

  outputBuffer += message;
  if (outputBuffer.length > MAX_OUTPUT_CHARS) {
    outputBuffer = outputBuffer.slice(-MAX_OUTPUT_CHARS);
  }
  refreshOutput();
}

let refreshScheduled = false;
const refreshOutput = () => {
  if (refreshScheduled) return;
  refreshScheduled = true;
  requestAnimationFrame(() => {
    refreshScheduled = false;
    const outputNode = document.querySelector('#output textarea');
    if (!outputNode) return;
    outputNode.value = outputBuffer;
    const lineCount = outputBuffer.split('\n').length;
    outputNode.rows = Math.max(6, Math.min(20, lineCount));
    outputNode.scrollTop = outputNode.scrollHeight;
    window.scrollTo(0, document.body.scrollHeight);
  });
};

eel.expose(setBuildStage);
function setBuildStage(stageName, detail) {
  const bar = document.getElementById('build-stage');
  const text = document.getElementById('stage-text');
  if (!bar || !text) return;
  bar.style.display = 'flex';
  const label = getTranslation(`build.stage.${stageName}`);
  text.innerText = `${label && label !== `build.stage.${stageName}` ? label : '处理中'} — ${detail}`;

  const outputSection = document.getElementById('output');
  if (outputSection) outputSection.classList.add('show');
  refreshOutput();
}

eel.expose(signalPackagingComplete);
function signalPackagingComplete(result) {
  lastBuildLogFile = (result && result.logFile) || '';
  setPackagingComplete(result || { ok: false });
  refreshOutput();
}

eel.expose(showPackagingError);
function showPackagingError(error, logFile) {
  displayErrorModal(error || {}, logFile || lastBuildLogFile);
}
