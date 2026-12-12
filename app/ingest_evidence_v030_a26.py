"""Receipt-bound checksum and externally reported operation evidence.

A recorded statement is not execution of antivirus, decryption or unpacking.
Only the checksum comparison is performed by DWM. No quarantine release.
"""
from datetime import datetime
from pathlib import Path
import re
from uuid import uuid4

from app.verified_transfer_v030_a25 import directory, digest, existing_file, signature

KINDS = {'antivirus': 'Antivirusundersøkelse', 'decryption': 'Dekryptering',
         'unpack': 'Utpakking', 'receipt': 'Tidligere mottak'}
OUTCOMES = {'reported_ok', 'reported_error', 'unknown'}


def context(request):
    from app.ingest_controller_v020_a3 import available_profiles
    from app.grouped_ingest import resolve_group, _expected_receipt, _owner, _number
    from noark5_workflow.sinks.event_store import read_event_store
    profile = next((p for p in available_profiles(request.setup_file)
                    if p.profile_id == request.profile_id), None)
    if profile is None:
        raise ValueError('Velg gyldig mottaksprofil')
    disk, group = resolve_group(request.disk, request.group, profile)
    number = _number(request.receipt_number, _owner(request.owner_code))
    receipt = directory(_expected_receipt(disk, group, number, profile))
    ledger = receipt / profile.receipt_log
    existing_file(ledger)
    events = read_event_store(ledger)
    matches = [e for e in events if e.get('kind') == 'ingest.receipt.created'
            and (e.get('data') or {}).get('receipt_number') == number]
    if len(matches) != 1:
        raise ValueError('Mottakets opprettelsesidentitet er ikke entydig i loggen')
    return receipt, ledger, number, matches[0]['event_id']


def checked_artifact(receipt, ledger, file):
    p = Path(file).absolute()
    parent = directory(p.parent)
    p = parent / p.name
    if not p.is_relative_to(receipt) or p == ledger or p.name in ('depot-log.txt', 'ingest.events.jsonl'):
        raise ValueError('Velg en faktisk mottaksfil innenfor mottaksområdet, ikke loggen')
    if p.is_symlink():
        raise ValueError('Lenket fil er ikke tillatt')
    return p


def append(request, file, *, expected=None, operation=None, performed_at=None,
           outcome=None, engine='', note='', actor=None, cancelled=lambda:False):
    from noark5_workflow.core.events import WorkflowEvent
    from noark5_workflow.sinks.event_store import GenericEventStoreSink, read_event_store
    receipt, ledger, number, parent = context(request)
    path = checked_artifact(receipt, ledger, file)
    if expected is not None:
        expected = expected.strip().lower()
        if not re.fullmatch(r'[0-9a-f]{64}', expected):
            raise ValueError('Forventet SHA-256 må være 64 heksadesimale tegn')
        name = 'Sammenlign ekstern SHA-256'
        event_kind = 'ingest.checksum.compared'
    else:
        if operation not in KINDS or outcome not in OUTCOMES or not engine.strip() or not note.strip():
            raise ValueError('Velg operasjon, oppgitt resultat, verktøy/utførende og dokumentert grunnlag')
        try:
            dt = datetime.fromisoformat(performed_at)
            if dt.tzinfo is None or dt > datetime.now().astimezone():
                raise ValueError()
        except (TypeError, ValueError):
            raise ValueError('Oppgi faktisk tidligere tidspunkt med tidssone (ISO 8601)')
        name = KINDS[operation]
        event_kind = 'ingest.external.reported'
    sha, st = digest(path, cancelled, source=True)
    if cancelled():
        raise InterruptedError('Avbrutt før loggføring')
    # Revalidate receipt identity and file after potentially long hash.
    if context(request) != (receipt, ledger, number, parent) or signature(path.lstat()) != signature(st):
        raise ValueError('Mottak eller fil endret under undersøkelse')
    equal = sha == expected if expected is not None else None
    data = dict(receipt_number=number, receiving_path=str(receipt),
                artifact=str(path.relative_to(receipt)), sha256=sha, size=st.st_size,
                expected_sha256=expected, checksum_match=equal,
                external_operation=operation, performed_at=performed_at, reported_outcome=outcome,
                tool_or_actor=engine.strip(), evidence_note=note.strip(),
                quarantine_release=False)
    event = WorkflowEvent.now(event_kind, run_id='INGEST-'+uuid4().hex,
        parent_event_id=parent, operation_id=event_kind, operation_name=name,
        user=actor, success=(equal if expected is not None else True),
        message=('SHA-256 samsvarer' if equal else 'SHA-256-avvik') if expected is not None
                else 'Ekstern opplysning registrert – ikke utført eller verifisert av DWM',
        data=data)
    GenericEventStoreSink(ledger).handle(event)
    # Existing canonical JSONL is authoritative if readable projection fails.
    from app.ingest_operation_log import format_record
    record = read_event_store(ledger)[-1]
    if record.get('event_id') != event.event_id:
        raise RuntimeError('Hendelse loggført; ny samtidig hendelse – kontroller kanonisk logg')
    readable = receipt / 'depot-log.txt'
    if readable.exists():
        existing_file(readable)
        with readable.open('a',encoding='utf-8',newline='\n') as handle:
            handle.write(format_record(record))
    else:
        with readable.open('x',encoding='utf-8',newline='\n') as handle:
            for row in read_event_store(ledger):
                handle.write(format_record(row))
    return record
