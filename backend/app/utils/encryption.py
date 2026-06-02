from cryptography.fernet import Fernet, InvalidToken
from app.config import get_settings

settings = get_settings()
_fernet: Fernet = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = settings.ENCRYPTION_KEY
        if not key:
            # Generate a key at startup if none configured (dev mode)
            key = Fernet.generate_key().decode()
        _fernet = Fernet(key.encode() if isinstance(key, str) else key)
    return _fernet


def encrypt(value: str) -> str:
    if not value:
        return ""
    return _get_fernet().encrypt(value.encode()).decode()


def decrypt(token: str) -> str:
    if not token:
        return ""
    try:
        return _get_fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        raise ValueError(
            "Encryption key mismatch: Unable to decrypt credentials. "
            "Please re-enter or update your API Key or Integration Tokens in settings."
        )

