import secrets
import string

ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 8


def generate_short_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
