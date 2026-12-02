import hashlib
import hmac
from django.conf import settings

def hash_identifier(value: str) -> str:
    return hmac.new(
        settings.ID_HASH_KEY.encode(),
        value.encode(),
        hashlib.sha256,
    ).hexdigest()