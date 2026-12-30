from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

keys_dir = Path("keys")
keys_dir.mkdir(exist_ok=True)

private_key_path = keys_dir / "private.pem"
public_key_path = keys_dir / "public.pem"

if private_key_path.exists() or public_key_path.exists():
    raise RuntimeError("Key files already exist. Refusing to overwrite.")


private_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)

private_pem = private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
)

public_pem = private_key.public_key().public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
)

private_key_path.write_bytes(private_pem)
public_key_path.write_bytes(public_pem)

print("RSA signing keys generated successfully.")
