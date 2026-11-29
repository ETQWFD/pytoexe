"""代码签名证书校验：只接受真实的 .pfx / .p12 文件，并尽量解析出证书信息。"""

from __future__ import annotations

import datetime
import os
from typing import Dict, Optional

ALLOWED_SUFFIXES = (".pfx", ".p12")


class CertificateError(RuntimeError):
    """证书文件不合法。"""


def _read_head(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read(16)


def describe(path: str, password: Optional[str] = None, strict: bool = False) -> Dict[str, object]:
    """检查证书文件。

    strict=True 时（真正打包前）要求能被解析；strict=False 时（界面即时提示）
    只做格式和文件头校验，避免没有安装 cryptography 时误报。
    """
    result: Dict[str, object] = {
        "ok": False,
        "path": os.path.abspath(path or ""),
        "message": "",
        "commonName": "",
        "issuer": "",
        "notBefore": "",
        "notAfter": "",
        "expired": False,
        "parsed": False,
    }

    if not path:
        result["message"] = "还没有选择证书文件。代码签名必须提供 .pfx 或 .p12 证书。"
        return result

    if not os.path.isfile(path):
        result["message"] = "证书文件不存在：{}".format(path)
        return result

    if not path.lower().endswith(ALLOWED_SUFFIXES):
        result["message"] = "证书格式不正确：只支持 .pfx / .p12，当前是 {}".format(os.path.splitext(path)[1] or "未知格式")
        return result

    try:
        size = os.path.getsize(path)
    except OSError as e:
        result["message"] = "无法读取证书文件：{}".format(e)
        return result
    if size <= 0:
        result["message"] = "证书文件是空的（0 字节），请重新导出证书。"
        return result
    if size > 50 * 1024 * 1024:
        result["message"] = "证书文件过大（{}），正常证书一般不超过几十 KB，请确认文件是否正确。".format(size)
        return result

    head = _read_head(path)
    if not head.startswith(b"\x30"):
        result["message"] = "文件内容不是 PKCS#12 证书（文件头不匹配），请导出为 .pfx / .p12 后再上传。"
        return result

    parsed = _parse_pkcs12(path, password or "")
    if parsed is not None:
        result.update(parsed)
        result["ok"] = True
        result["parsed"] = True
        if parsed.get("expired"):
            result["ok"] = False
            result["message"] = "证书已过期（有效期至 {}），请更换有效证书。".format(parsed.get("notAfter", ""))
        else:
            result["message"] = "证书有效：{}（有效期至 {}）".format(
                parsed.get("commonName") or "未命名证书", parsed.get("notAfter") or "未知"
            )
        return result

    if strict or _crypto_available():
        result["message"] = (
            "无法解析该 .pfx/.p12 证书：证书密码错误，或文件已损坏。\n"
            "请确认密码正确，或在导出证书时选择包含私钥的 PKCS#12 格式。"
        )
        return result

    # 没有 cryptography 时只能做格式校验，打包前会再严格校验一次
    result["ok"] = True
    result["message"] = "证书格式正确（安装 cryptography 后可显示证书详情）。"
    return result


def _crypto_available() -> bool:
    try:
        import cryptography  # noqa: F401

        return True
    except Exception:
        return False


def _parse_pkcs12(path: str, password: str) -> Optional[Dict[str, object]]:
    try:
        from cryptography.hazmat.primitives.serialization import pkcs12
    except Exception:
        return None

    try:
        with open(path, "rb") as f:
            data = f.read()
        key, cert, extra = pkcs12.load_key_and_certificates(data, password.encode("utf-8") or None)
    except Exception:
        return None

    if cert is None and not extra:
        return None

    certificate = cert or (extra[0] if extra else None)
    if certificate is None:
        return None

    not_before = getattr(certificate, "not_valid_before_utc", None) or getattr(certificate, "not_valid_before")
    not_after = getattr(certificate, "not_valid_after_utc", None) or getattr(certificate, "not_valid_after")

    if isinstance(not_before, datetime.datetime):
        not_before_text = not_before.strftime("%Y-%m-%d")
    else:
        not_before_text = str(not_before)
    if isinstance(not_after, datetime.datetime):
        not_after_text = not_after.strftime("%Y-%m-%d")
        expired = not_after < datetime.datetime.now(not_after.tzinfo) if not_after.tzinfo else not_after < datetime.datetime.now()
    else:
        not_after_text = str(not_after)
        expired = False

    attributes = {}
    for attr in certificate.subject:
        attributes[attr.oid._name] = attr.value

    return {
        "commonName": attributes.get("commonName", ""),
        "issuer": certificate.issuer.rfc4514_string() if hasattr(certificate.issuer, "rfc4514_string") else "",
        "notBefore": not_before_text,
        "notAfter": not_after_text,
        "expired": expired,
        "hasPrivateKey": key is not None,
    }


def validate(path: str, password: str = "") -> Dict[str, object]:
    """打包前严格校验证书。"""
    return describe(path, password, strict=True)


def prepare_for_signing(path: str, password: str = "") -> Dict[str, object]:
    """校验通过后返回签名所需参数；不通过时抛 CertificateError。"""
    info = validate(path, password)
    if not info.get("ok"):
        raise CertificateError(str(info.get("message")))
    if not info.get("hasPrivateKey"):
        raise CertificateError("证书里没有私钥，无法签名。请导出包含私钥的 .pfx/.p12 后重试。")
    return info
