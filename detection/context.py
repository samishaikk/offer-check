from dataclasses import dataclass, field
from .extractors import ExtractedEntity, extract_amounts, extract_entities
from .normalize import normalize_text

@dataclass(frozen=True)
class CompanyInfo:
    name: str
    aliases: tuple[str, ...]
    domains: tuple[str, ...]

@dataclass(frozen=True)
class DomainInfo:
    domain: str
    age_days: int | None
    has_mx: bool | None

@dataclass(frozen=True)
class ScanContext:
    '''Everything the rules need, computed once per scan.'''
    text: str
    entities: list[ExtractedEntity] = field(default_factory=list)
    amounts: list[int] = field(default_factory=list)
    known_companies: tuple[CompanyInfo, ...] = ()
    domain_info: tuple[DomainInfo, ...] = () 
    blocklisted: frozenset[tuple[str, str]] = frozenset()  

    @classmethod
    def from_raw(cls, raw: str, known_companies: tuple[CompanyInfo, ...] = ()) -> "ScanContext":
        text = normalize_text(raw)
        return cls(
            text=text,
            entities=extract_entities(text),
            amounts=extract_amounts(text),
            known_companies=known_companies,
        )