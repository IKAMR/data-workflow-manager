"""Read-only report defaults from the existing Work delivery and user/profile data."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import json
import re

METADATA_REL = 'metadata/depot_metadata.json'
MAX_METADATA = 2_000_000
REPORT_DIR = 'report'
REGISTER_MODEL = 'dwm.system-profile-register.v1'


def text(value, maximum=250):
    if isinstance(value, (list, tuple)):
        value = '; '.join(v.strip() for v in value if isinstance(v, str) and v.strip())
    if not isinstance(value, str):
        return ''
    value = value.strip()
    return value if len(value) <= maximum and not any(ord(c) < 32 and c not in '\r\n\t' for c in value) else ''


def norm(value):
    return ' '.join(text(value, 5000).casefold().split())


def read_delivery_context(work, snapshot):
    """Read only the selected job's already-imported metadata (no source scan).
    Use curated current values, then unambiguous imported values, then canonical
    identity. Never substitute PRODUCER or METS CREATOR for archive creator.
    """
    root = Path(work).resolve()
    path = root / METADATA_REL
    ident = snapshot.get('reported_identity') or {}
    identity = snapshot.get('work_identity') or {}
    result = dict(archive_creator=text(ident.get('archive_creators_from_canonical') or ident.get('archive_creator_from_canonical')),
                  archive_owner=text(ident.get('archive_owner_from_canonical')),
                  depot='', system_name='', system_version='', system_id='', local_history='',
                  submission_agreement='', package_number='', sha256='', warning='', sources={})
    if not path.exists() and not path.is_symlink():
        return result
    try:
        for candidate in (path, path.parent):
            if candidate.is_symlink() or getattr(candidate, 'is_junction', lambda: False)():
                raise ValueError('Lenke i leveransemetadata.')
        if not path.is_file() or not path.resolve().is_relative_to(root) or path.stat().st_size > MAX_METADATA:
            raise ValueError('Ugyldig leveransemetadata.')
        raw = path.read_bytes()
        if len(raw) > MAX_METADATA:
            raise ValueError('Leveransemetadata er for stor.')
        data = json.loads(raw.decode('utf-8-sig'))
        if (not isinstance(data, dict) or data.get('file_type') != 'dwm-depot-metadata'
                or data.get('format_version') not in (1, 2, 3)
                or not identity.get('job_id') or str(data.get('job_id')) != str(identity['job_id'])
                or not isinstance(data.get('current'), dict)):
            raise ValueError('Leveransemetadata tilhører ikke entydig valgt jobb.')
        # If supplied by a future model, an explicit UID must match too.
        if data.get('job_uid') and data['job_uid'] != identity.get('job_uid'):
            raise ValueError('Leveransemetadata har feil Work-UID.')
        current = data['current']
        imports = data.get('source_imports') or []
        imported = [r.get('fields') for r in imports if isinstance(r,dict) and
                    r.get('kind') == 'dias-mets' and isinstance(r.get('fields'),dict)] if isinstance(imports,list) else []
        conflicts = []
        for out, keys, maximum in (
            ('archive_creator', ('archive_creators',),250),
            ('archive_owner', ('owner_org',),250),
            ('depot', ('recipient','preserver'),250),
            ('system_name',('system',),250),
            ('system_version',('system_version',),250),
            ('system_id',('system_id',),250),
            ('local_history',('delivery_information',),5000),
            ('submission_agreement',('submission_agreement',),120),
            ('package_number',('package_number',),120)):
            value = next((v for key in keys if (v := text(current.get(key),maximum))), '')
            if value:
                result[out] = value; result['sources'][out] = 'Work: current'; continue
            candidates = {v for row in imported for key in keys if (v := text(row.get(key),maximum))}
            if len(candidates) == 1:
                result[out] = next(iter(candidates)); result['sources'][out] = 'Work: importert info.xml'
            elif len(candidates) > 1:
                conflicts.append(out)
        # ARCHIVIST is archive-responsible organization, not necessarily creator.
        # Offer it only as a clearly flagged suggestion when explicit creator is absent.
        if not result['archive_creator'] and 'archive_creator' not in conflicts:
            archivist=text(current.get('archivist_org'))
            candidates={text(row.get('archivist_org')) for row in imported} - {''}
            if archivist or len(candidates)==1:
                result['archive_creator']=archivist or next(iter(candidates))
                result['sources']['archive_creator']='Work: ARCHIVIST (forslag)'
                result['warning']='Arkivskaper er foreslått fra METS ARCHIVIST; kontroller rollen.'
        result['sha256'] = sha256(raw).hexdigest()
        if conflicts:
            result['warning'] = (' '.join(filter(None,(result['warning'], 'Ulike importerte verdier; kontroller ' + ', '.join(conflicts) + '.'))))
    except (OSError, ValueError, UnicodeError, TypeError) as exc:
        result['warning'] = 'Leveransemetadata kunne ikke benyttes: ' + str(exc)
    return result


def depot_context(delivery, user, selected_profile=None):
    """PRESERVATION in the info file is a depot actor, not a report audience."""
    delivered = text(delivery.get('depot'))
    org = text(getattr(user,'organization',''))
    short = text(getattr(user,'organization_short_name',''))
    profile = text(getattr(selected_profile,'organization_name','')) if not getattr(selected_profile,'is_template',False) else ''
    return delivered or org or profile


def depot_disagreements(delivery, user, selected_profile, actual):
    expected = [('info.xml / leveransemetadata', text(delivery.get('depot'))),
                ('brukerens organisasjon', text(getattr(user,'organization',''))),
                ('valgt depotprofil', text(getattr(selected_profile,'organization_name','')) if not getattr(selected_profile,'is_template',False) else '')]
    # A registered short name is an exact, explicitly user-supplied alias only.
    org = norm(getattr(user,'organization','')); short = norm(getattr(user,'organization_short_name',''))
    def canonical(value):
        v = norm(value)
        return org if org and short and v == short else v
    return [(label,value) for label,value in expected if value and canonical(actual) != canonical(value)]


def select_system_profile(profiles, *, system_id='', system_name='', vendor=''):
    """No fuzzy, first-result or producer/company guessing for automatic inheritance."""
    if text(system_id):
        ids = [k for k in profiles if norm(k) == norm(system_id)]
        if len(ids) == 1:
            key=ids[0]; name=profiles[key].get('name','')
            if not system_name or not name or norm(name)==norm(system_name):
                return key
        return None
    if not text(system_name):
        return None
    keys = [key for key,row in profiles.items() if norm(row.get('name'))==norm(system_name)
            and (not vendor or norm(row.get('vendor'))==norm(vendor))]
    return keys[0] if len(keys)==1 else None


def load_system_register(path):
    """DWM import contract: one bounded versioned list of existing a11 system envelopes."""
    from app import reusable_profiles_v032_a11 as profiles
    with Path(path).open('rb') as f:
        raw=f.read(8_000_001)
    if len(raw)>8_000_000:raise ValueError('Systemregisteret er for stort.')
    value=json.loads(raw.decode('utf-8-sig'))
    if not isinstance(value,dict) or set(value)!= {'model','profiles'} or value['model']!=REGISTER_MODEL:
        raise ValueError('Ukjent systemregisterformat.')
    rows=value['profiles']
    if not isinstance(rows,list) or not rows or len(rows)>2000:
        raise ValueError('Systemregisteret må ha 1–2000 profiler.')
    result={}
    seen=set()
    for row in rows:
        valid=profiles.validate(row,'system')
        key=valid['name']
        if norm(key) in seen:raise ValueError('Duplisert system-ID i registeret.')
        seen.add(norm(key));result[key]=valid['data']
    return result


def repository_report_parent(work):
    """Canonical DIAS folder outside app Work; no guessed ancestor or creation."""
    root=Path(work).resolve()
    for ancestor in root.parents:
        if ancestor.name.casefold() != 'repository_operations':
            continue
        rel=root.relative_to(ancestor)
        if len(rel.parts) and rel.parts[0].casefold()=='dwm':
            return ancestor / REPORT_DIR
        break
    return None
