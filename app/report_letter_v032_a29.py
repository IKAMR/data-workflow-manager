"""Per-delivery correspondence fields; never a reusable profile or decision."""
from datetime import date
from hashlib import sha256
import json

FIELDS = {
    'submission_agreement': 'Avtale / avtalenummer',
    'package_number': 'Pakke-ID',
    'journal_reference': 'Journalreferanse',
    'received_date': 'Mottatt dato',
}


def defaults():
    return dict.fromkeys(FIELDS, '')


def validate(value):
    if not isinstance(value, dict) or set(value) != set(FIELDS):
        raise ValueError('Ugyldige brevfelt.')
    result = {}
    for key, label in FIELDS.items():
        text = value[key]
        if not isinstance(text, str) or len(text) > 120 or any(ord(c) < 32 for c in text):
            raise ValueError('Ugyldig felt: '+label)
        result[key] = text.strip()
    if result['received_date']:
        try:
            if date.fromisoformat(result['received_date']).isoformat() != result['received_date']:
                raise ValueError()
        except ValueError:
            raise ValueError('Mottatt dato må være en gyldig dato (ÅÅÅÅ-MM-DD).') from None
    return result


def digest(value):
    return sha256(json.dumps(validate(value), ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf-8')).hexdigest()


def verify_manifest(manifest):
    value = manifest.get('report_letter_context')
    if manifest.get('report_front_page') != 'letter' or manifest.get('report_letter_context_sha256') != digest(value):
        raise ValueError('Brevfeltene samsvarer ikke med frosset rapport.')
