/*
 * 通用工具函数
 */

const flatMap = (xs) => xs.reduce((x, y) => x.concat(y), []);

const zip = (...arrays) => [...arrays[0]].map((_, index) => arrays.map((arr) => arr[index]));

const doesFileExist = async (path) => {
  try {
    return await eel.does_file_exist(path)();
  } catch (e) {
    return false;
  }
};

const doesFolderExist = async (path) => {
  try {
    return await eel.does_folder_exist(path)();
  } catch (e) {
    return false;
  }
};

const askForFile = async (fileType) => await eel.ask_file(fileType)();

const askForFiles = async () => await eel.ask_files()();

const askForFolder = async () => await eel.ask_folder()();

const isFileAnIco = async (filePath) => await eel.is_file_an_ico(filePath)();

const convertPathToAbsolute = async (path) => await eel.convert_path_to_absolute(path)();

const chooseOptionString = (optionStrings) => {
  if (optionStrings[0].length === 2 && optionStrings.length > 1) {
    return optionStrings[1];
  }
  return optionStrings[0];
};

const escapeHtml = (text) => {
  const div = document.createElement('div');
  div.innerText = String(text === undefined || text === null ? '' : text);
  return div.innerHTML;
};

const copyToClipboard = async (text) => {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (e) {
    const area = document.createElement('textarea');
    area.value = text;
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(area);
    return ok;
  }
};
