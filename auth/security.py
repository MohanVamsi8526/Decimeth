
import os
import base64
import hashlib

from cryptography.fernet import Fernet

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


def hash_password(password):

    return generate_password_hash(
        password,
        method="scrypt"
    )


def verify_password(password, password_hash):

    if not password_hash:
        return False

    return check_password_hash(
        password_hash,
        password
    )


def get_cipher():

    secret = os.environ["SECRET_KEY"]

    key = base64.urlsafe_b64encode(
        hashlib.sha256(
            ("decimeth-github-token:" + secret).encode()
        ).digest()
    )

    return Fernet(key)


def encrypt_token(token):

    return get_cipher().encrypt(
        token.encode()
    ).decode()


def decrypt_token(encrypted_token):

    return get_cipher().decrypt(
        encrypted_token.encode()
    ).decode()
