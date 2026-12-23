"""Immutable, explicit editorial corrections to exact existing KS events.

One atomic correction file per action (also for a group). The original A13
events and their author/time/status/selection remain unchanged. Only the
current view projects corrected text; a later reassessment supersedes it.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4
from .qa_review_v021_a13 import ReviewError, MAX_COMMENT
from .qa_decision_v021_a12 import _rel
from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic

DIRECTORY = 'noark5_evidence/qa_text_corrections_v032_a33'
MODEL = 'ikamr.dwm.qa-text-correction.a33.v1'
MAX_BYTES = 4 * 1024 * 1024


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf-8')).hexdigest()


def _directory(work, create=False):
    root = Path(work).resolve(strict=True)
    folder = _rel(root, DIRECTORY)
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise ReviewError('Ugyldig katalog for tekstkorreksjoner')
    if create:
        if folder.parent.is_symlink() or not folder.parent.is_dir():
            raise ReviewError('Mangler trygg evidenskatalog')
        folder.mkdir(exist_ok=True)
    return folder


def read_corrections(work):
    folder = _directory(work)
    if not folder.exists():
        return []
    records = []
    for p in folder.iterdir():
        if p.is_symlink() or not p.is_file() or p.suffix != '.json' or p.stat().st_size > MAX_BYTES:
            raise ReviewError('Ugyldig fil i tekstkorreksjonsloggen')
        r = json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(r, dict):
            raise ReviewError('Ugyldig tekstkorreksjon')
        if set(r) != {'model_id','id','sequence','at','author','group_id','targets','comment','sha256'}:
            raise ReviewError('Ukjent tekstkorreksjonsformat')
        if (r['model_id'] != MODEL or r['id'] != p.stem or not re.fullmatch('[0-9a-f]{32}',r['id'])
                or type(r['sequence']) is not int or r['sequence']<1
                or not isinstance(r['author'],dict) or not r['author'].get('user_id')
                or not isinstance(r['comment'],str) or not 0<len(r['comment'].strip())<=MAX_COMMENT
                or not isinstance(r['targets'],list) or not 1<=len(r['targets'])<=101
                or not isinstance(r['group_id'],str)
                or digest({k:v for k,v in r.items() if k!='sha256'})!=r['sha256']):
            raise ReviewError('Tekstkorreksjonens integritet kunne ikke bekreftes')
        if datetime.fromisoformat(r['at']).tzinfo is None:
            raise ReviewError('Tekstkorreksjon mangler tidssone')
        records.append(r)
    records.sort(key=lambda r:r['sequence'])
    if [r['sequence'] for r in records]!=list(range(1,len(records)+1)):
        raise ReviewError('Tekstkorreksjonsloggen har manglende eller duplisert sekvens')
    return records


def _project(work, records):
    if not records:
        return {}, {}
    from .qa_review_v021_a13 import _iter_events
    wanted=set()
    for r in records:
        seen=set()
        for t in r['targets']:
            if (not isinstance(t,dict) or set(t)!={'event_id','event_sha256','before','previous_correction'}
                    or not all(isinstance(v,str) for v in t.values())
                    or t['event_id'] in seen or len(t['before'])>MAX_COMMENT):
                raise ReviewError('Ugyldig mål i tekstkorreksjon')
            seen.add(t['event_id']);wanted.add(t['event_id'])
        if not r['group_id'] and len(seen)!=1:
            raise ReviewError('Individuell tekstkorreksjon må ha ett mål')
    events={e['event_id']:e for e in _iter_events(work) if e['event_id'] in wanted}
    history={}
    if set(events)!=wanted:
        raise ReviewError('Original vurderingshendelse mangler')
    for r in records:
        for t in r['targets']:
            key=t['event_id'];e=events[key]
            if (e['event_sha256']!=t['event_sha256'] or e['comment']!=t['before']
                    or (e.get('group_review') or {}).get('id','')!=r['group_id']
                    or (e.get('text_correction') or {}).get('id','')!=t['previous_correction']):
                raise ReviewError('Tekstkorreksjonens vurderingsbinding er endret')
            history.setdefault(key,[]).append(dict(id=r['id'],at=r['at'],author=r['author'],
                                                    before=t['before'],after=r['comment']))
            events[key]=dict(e,comment=r['comment'],text_correction={
                'id':r['id'],'sha256':r['sha256'],'at':r['at'],'author':r['author']})
    return events,history


def project_current(work, current):
    records=read_corrections(work)
    if not records:return current
    projected,_=_project(work,records)
    return {k:projected.get(e.get('event_id'),e) for k,e in current.items()}


def history_for(work, event_ids):
    _,history=_project(work,read_corrections(work))
    return {k:history[k] for k in event_ids if k in history}


def record_locked(work, events, *, comment, user, group_id=''):
    """Caller holds A13 writer and verified exact current membership/rows."""
    comment=str(comment or '').strip()
    if not comment or len(comment)>MAX_COMMENT:
        raise ReviewError('Merknad må være utfylt (maksimalt 5000 tegn)')
    if not events or len(events)>101 or (not group_id and len(events)!=1):
        raise ReviewError('Ugyldig omfang for tekstkorreksjon')
    if not getattr(user,'user_id',None) or not callable(getattr(user,'as_dict',None)):
        raise ReviewError('Registrert brukerprofil er nødvendig')
    author=user.as_dict()
    if not isinstance(author,dict) or not author.get('user_id'):
        raise ReviewError('Ugyldig redaktøridentitet')
    if all(e['comment']==comment for e in events.values()):
        return None
    if any((e.get('group_review') or {}).get('id','')!=group_id for e in events.values()):
        raise ReviewError('En gruppemerknad må rettes som samlet merknad')
    records=read_corrections(work)
    event=dict(model_id=MODEL,id=uuid4().hex,sequence=len(records)+1,
        at=datetime.now(timezone.utc).isoformat(),author=author,group_id=group_id,
        targets=[dict(event_id=e['event_id'],event_sha256=e['event_sha256'],
                      before=e['comment'],previous_correction=(e.get('text_correction') or {}).get('id',''))
                 for _,e in sorted(events.items())],comment=comment)
    event['sha256']=digest(event)
    # Validate the entire prospective chain against the immutable originals.
    _project(work,[*records,event])
    raw=json.dumps(event,ensure_ascii=False,indent=2)+'\n'
    if len(raw.encode('utf-8'))>MAX_BYTES:raise ReviewError('Tekstkorreksjonen er for stor')
    folder=_directory(work,create=True)
    fd,tmp=tempfile.mkstemp(prefix='.qa-text-',suffix='.tmp',dir=folder.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        publish_atomic(Path(tmp),folder/(event['id']+'.json'),replace_existing=False)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return event
