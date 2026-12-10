import hashlib
import hmac
from django.conf import settings
from rest_framework.throttling import BaseThrottle

def hash_identifier(value: str) -> str:
    return hmac.new(
        settings.ID_HASH_KEY.encode(),
        value.encode(),
        hashlib.sha256,
    ).hexdigest()
    
def client_ip(request) -> str:
    return BaseThrottle().get_ident(request)