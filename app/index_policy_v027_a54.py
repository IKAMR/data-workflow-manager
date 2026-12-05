"""Bounded optional document extraction limits, shared by GUI and runner.

Defaults preserve A53 identity. Explicitly changed policy gets a new index
revision. Limits are not mutable global parser state in the parent process.
"""
from dataclasses import asdict, dataclass
from collections.abc import Mapping

MIB = 1024 * 1024
KEY = 'noark5_document_index_limits'


@dataclass(frozen=True)
class Limits:
    file_bytes: int = 128 * MIB
    text_chars: int = 2_000_000
    pdf_pages: int = 2000
    xml_bytes: int = 48 * MIB
    timeout: int = 45
    worker_rss: int = 768 * MIB
    entries: int = 500_000
    depth: int = 64
    reserve: int = 64 * MIB

    def __post_init__(self):
        for name, (minimum, maximum) in BOUNDS.items():
            value = getattr(self, name)
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError(f'Ugyldig ressursgrense {name}: {minimum}–{maximum}')

    def as_dict(self):
        return asdict(self)


# Allow narrower resource limits. The existing parser ceilings are retained;
# longer timeouts are a policy choice, not permission to increase parser RAM.
BOUNDS = {'file_bytes': (MIB,128*MIB), 'text_chars': (1000,2_000_000),
          'pdf_pages': (1,2000), 'xml_bytes': (MIB,48*MIB), 'timeout': (1,600),
          'worker_rss': (128*MIB,768*MIB), 'entries': (100,500_000),
          'depth': (1,64), 'reserve': (64*MIB,16_384*MIB)}
DEFAULT = Limits()


def from_settings(settings):
    raw = settings.get(KEY, {})
    if not isinstance(raw, Mapping) or set(raw) - set(BOUNDS):
        raise ValueError('Ugyldig dokumentindekspolicy i Setup')
    policy = Limits(**dict(raw))
    return None if policy == DEFAULT else policy


def current():
    from settings import load_config
    return from_settings(load_config())
