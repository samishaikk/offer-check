import re
import unicodedata

ZERO_WIDTH = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")
WHITESPACE = re.compile(r"\s+")

def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = ZERO_WIDTH.sub("", text)
    text = WHITESPACE.sub(" ", text)
    return text.strip()