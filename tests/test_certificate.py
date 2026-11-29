import datetime
import os

import pytest

from pytoexe import certificate

cryptography = pytest.importorskip("cryptography")


def _make_pfx(path, password=b"secret", expired=False):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import BestAvailableEncryption, pkcs12
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "ETC Test Signer")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=10))
        .not_valid_after(now - datetime.timedelta(days=1) if expired else now + datetime.timedelta(days=365))
        .sign(key, hashes.SHA256())
    )
    data = pkcs12.serialize_key_and_certificates(b"etc", key, cert, None, BestAvailableEncryption(password))
    with open(path, "wb") as f:
        f.write(data)
    return path


def test_valid_pfx(tmp_path):
    path = _make_pfx(str(tmp_path / "sign.pfx"))
    info = certificate.validate(path, "secret")
    assert info["ok"] is True
    assert info["hasPrivateKey"] is True
    assert "ETC Test Signer" in info["commonName"]


def test_wrong_password(tmp_path):
    path = _make_pfx(str(tmp_path / "sign.p12"))
    info = certificate.validate(path, "wrong")
    assert info["ok"] is False
    assert "密码错误" in info["message"]


def test_missing_file(tmp_path):
    info = certificate.validate(str(tmp_path / "none.pfx"), "")
    assert info["ok"] is False
    assert "不存在" in info["message"]


def test_wrong_extension(tmp_path):
    path = tmp_path / "cert.txt"
    path.write_bytes(b"0")
    info = certificate.validate(str(path), "")
    assert info["ok"] is False
    assert ".pfx" in info["message"]


def test_fake_pfx_rejected(tmp_path):
    path = tmp_path / "fake.pfx"
    path.write_bytes(b"not a certificate")
    info = certificate.validate(str(path), "")
    assert info["ok"] is False


def test_expired_certificate(tmp_path):
    path = _make_pfx(str(tmp_path / "old.pfx"), expired=True)
    info = certificate.validate(path, "secret")
    assert info["ok"] is False
    assert "过期" in info["message"]
    assert info["expired"] is True
