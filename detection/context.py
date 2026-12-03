from dataclasses import dataclass, field
from .extractors import ExtractedEntity, extract_amounts, extract_entities
from .normalize import normalize_text


@dataclass(frozen=True)
class ScanContext:
    text: str
    entities: list[ExtractedEntity] = field(default_factory=list)
    amounts: list[int] = field(default_factory=list)

    @classmethod
    def from_raw(cls, raw: str) -> "ScanContext":
        text = normalize_text(raw)
        return cls(text=text, entities=extract_entities(text), amounts=extract_amounts(text))