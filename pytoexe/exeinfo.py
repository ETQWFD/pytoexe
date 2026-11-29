"""程序属性（版本信息资源）生成与代码签名。"""

from __future__ import annotations

import glob
import hashlib
import os
import platform
import shutil
import subprocess
from typing import Dict, List, Optional, Tuple

# 版本信息字段的中文含义
FIELD_LABELS = {
    "CompanyName": "公司名称",
    "FileDescription": "文件描述",
    "FileVersion": "文件版本",
    "InternalName": "内部名称",
    "LegalCopyright": "版权信息",
    "OriginalFilename": "原始文件名",
    "ProductName": "产品名称",
    "ProductVersion": "产品版本",
    "Comments": "备注",
    "LegalTrademarks": "商标声明",
}

DEFAULT_PROPERTIES = {
    "enabled": False,
    "productName": "",
    "fileDescription": "",
    "companyName": "",
    "copyright": "",
    "productVersion": "1.0.0.0",
    "fileVersion": "",
    "internalName": "",
    "originalFilename": "",
    "trademarks": "",
    "comments": "",
    "language": "zh",
}


def parse_version_tuple(version: str, fallback: str = "1.0.0.0") -> Tuple[int, int, int, int]:
    """把 1.2 / 1.2.3 / 1.2.3.4 形式的版本号补成四元组。"""
    raw = str(version or "").strip()
    parts: List[int] = []
    for chunk in raw.replace(",", ".").split("."):
        if not chunk:
            continue
        digits = "".join(ch for ch in chunk if ch.isdigit())
        if digits:
            parts.append(int(digits))
    while len(parts) < 4:
        parts.append(0)
    parts = parts[:4]
    if all(p == 0 for p in parts):
        return parse_version_tuple(fallback, "0.0.0.0")
    return tuple(parts)  # type: ignore[return-value]


def _escape(value: str) -> str:
    return repr(str(value or ""))


def build_version_file(properties: Dict[str, str], output_path: str) -> str:
    """生成 PyInstaller 可用的版本信息文件（--version-file）。"""
    product_name = properties.get("productName") or "pytoexe-app"
    file_description = properties.get("fileDescription") or product_name
    company = properties.get("companyName") or ""
    copyright_text = properties.get("copyright") or ""
    product_version = parse_version_tuple(properties.get("productVersion") or "1.0.0.0")
    file_version = parse_version_tuple(properties.get("fileVersion") or properties.get("productVersion") or "1.0.0.0")
    internal_name = properties.get("internalName") or product_name
    original_filename = properties.get("originalFilename") or "{}.exe".format(product_name)
    trademarks = properties.get("trademarks") or ""
    comments = properties.get("comments") or ""

    is_chinese = str(properties.get("language") or "zh").startswith("zh")
    table_key = "080404b0" if is_chinese else "040904b0"
    lang_id = 2052 if is_chinese else 1033

    strings = [
        ("CompanyName", company),
        ("FileDescription", file_description),
        ("FileVersion", properties.get("fileVersion") or ".".join(str(v) for v in file_version)),
        ("InternalName", internal_name),
        ("LegalCopyright", copyright_text),
        ("LegalTrademarks", trademarks),
        ("OriginalFilename", original_filename),
        ("ProductName", product_name),
        ("ProductVersion", properties.get("productVersion") or ".".join(str(v) for v in product_version)),
        ("Comments", comments),
    ]

    string_lines = ",\n".join(
        "          StringStruct({}, {})".format(_escape(key), _escape(value)) for key, value in strings if value or key in ("CompanyName", "FileDescription", "ProductName")
    )

    content = """VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={filevers},
    prodvers={prodvers},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        {table_key},
        [
{string_lines}
        ]
      )
    ]),
    VarFileInfo([VarStruct('Translation', [{lang_id}, 1200])])
  ]
)
""".format(
        filevers=file_version,
        prodvers=product_version,
        table_key=_escape(table_key),
        string_lines=string_lines,
        lang_id=lang_id,
    )

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    return output_path


def find_signing_tool() -> Optional[str]:
    """找出系统里可用的签名工具。"""
    for name in ("signtool", "osslsigncode"):
        path = shutil.which(name)
        if path:
            return path

    if platform.system() == "Windows":
        patterns = [
            os.path.join(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"), "Windows Kits", "10", "bin", "*", "x64", "signtool.exe"),
            os.path.join(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"), "Windows Kits", "10", "bin", "*", "x86", "signtool.exe"),
        ]
        for pattern in patterns:
            matches = sorted(glob.glob(pattern), reverse=True)
            if matches:
                return matches[0]
    return None


def sign_executable(
    file_path: str,
    certificate: str,
    password: str = "",
    timestamp_url: str = "http://timestamp.digicert.com",
    description: str = "",
    website: str = "",
) -> Dict[str, object]:
    """给打好的可执行文件做代码签名。没有可用工具时返回明确提示而不是抛异常。"""
    result: Dict[str, object] = {"signed": False, "tool": "", "message": ""}

    if not certificate or not os.path.isfile(certificate):
        result["message"] = "未找到证书文件：{}".format(certificate)
        return result

    tool = find_signing_tool()
    if not tool:
        result["message"] = (
            "系统中没有可用的签名工具。Windows 请安装 Windows SDK 的 signtool，"
            "Linux/macOS 请安装 osslsigncode（apt install osslsigncode）。"
        )
        return result

    result["tool"] = tool
    lower = os.path.basename(tool).lower()

    try:
        if lower.startswith("signtool"):
            command = [
                tool,
                "sign",
                "/f",
                certificate,
                "/fd",
                "SHA256",
            ]
            if password:
                command += ["/p", password]
            if timestamp_url:
                command += ["/tr", timestamp_url, "/td", "SHA256"]
            command.append(file_path)
        else:
            command = [tool, "sign", "-pkcs12", certificate]
            if password:
                command += ["-pass", password]
            if timestamp_url:
                command += ["-t", timestamp_url]
            if description:
                command += ["-n", description]
            if website:
                command += ["-i", website]
            command += ["-in", file_path, "-out", file_path + ".signed"]
        completed = subprocess.run(command, capture_output=True, text=True, timeout=600)
        output = ((completed.stdout or "") + "\n" + (completed.stderr or "")).strip()

        if lower.startswith("osslsigncode") and completed.returncode == 0:
            signed_path = file_path + ".signed"
            if os.path.isfile(signed_path):
                shutil.move(signed_path, file_path)

        if completed.returncode != 0:
            result["message"] = "签名失败（退出码 {}）：\n{}".format(completed.returncode, output[-1500:])
            return result

        result["signed"] = True
        result["message"] = "签名成功：{}".format(os.path.basename(file_path))
        return result
    except Exception as e:
        result["message"] = "签名过程出错：{}".format(e)
        return result


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
