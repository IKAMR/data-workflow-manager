"""Editorial amendment of current depot text, distinct from formal assessment.

Raw history entries are not modified. Current is the validated projection of
the last assessment plus the separately logged editorial corrections.
"""
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
from functools import wraps
from hashlib import sha256
import json
import os
from uuid import uuid4
from noark5_workflow.core.identity import UserIdentity


def _digest(value):
    return sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest()


@contextmanager
def decision_writer(report):
    path=Path(report).resolve(strict=True).with_name('.depot_decision_writer.lock')
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError('Utrygg låsefil for depotvurdering')
    with path.open('a+b') as f:
        if f.tell()==0:f.write(b'\0');f.flush()
        f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError('En annen depotvurdering lagres nå.') from exc
        try:yield
        finally:
            f.seek(0)
            if os.name=='nt':msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f.fileno(),fcntl.LOCK_UN)


def locked_decision(fn):
    @wraps(fn)
    def call(report_path,*args,**kw):
        with decision_writer(report_path):
            return fn(report_path,*args,**kw)
    return call


def validate_projection(container,*,allow_ingress=True):
    """Require the displayed current to be an exact audited projection."""
    history=container.get('history',[])
    current=container.get('current')
    corrections=container.get('text_corrections',[])
    if not isinstance(history,list) or not isinstance(corrections,list) or not isinstance(current,dict):
        raise ValueError('Ugyldig depotvurderingshistorikk')
    if not corrections:
        if history and current!=history[-1]:raise ValueError('Ugyldig gjeldende depotvurdering')
        return current
    if not history:raise ValueError('Tekstkorreksjon mangler original vurdering')
    ids={e.get('assessment_id'):dict(e) for e in history if isinstance(e,dict) and e.get('assessment_id')}
    seen=set()
    for r in corrections:
        if (not isinstance(r,dict) or set(r)!={'id','assessment_id','at','author','before','after','previous_correction','sha256'}
                or not isinstance(r['id'],str) or r['id'] in seen
                or not isinstance(r['author'],dict) or not r['author'].get('user_id')
                or not isinstance(r['before'],dict) or not isinstance(r['after'],dict)
                or set(r['before'])!=set(r['after'])
                or not set(r['after'])<=({'reason','ingress'} if allow_ingress else {'reason'})
                or not r['after'] or _digest({k:v for k,v in r.items() if k!='sha256'})!=r['sha256']):
            raise ValueError('Ugyldig tekstkorreksjon for depotvurdering')
        seen.add(r['id'])
        e=ids.get(r['assessment_id'])
        if not e or e.get('text_correction_id','')!=r['previous_correction']:
            raise ValueError('Tekstkorreksjonen har feil vurderingsbinding')
        if datetime.fromisoformat(r['at']).tzinfo is None:
            raise ValueError('Tekstkorreksjonen mangler tidssone')
        for k,value in r['after'].items():
            if (not isinstance(value,str) or e.get(k,'')!=r['before'][k]
                    or (k=='reason' and not value.strip()) or (k=='ingress' and len(value)>5000)):
                raise ValueError('Ugyldig tekst eller tidligere tekstversjon')
            e[k]=value
        e['text_correction_id']=r['id']
    if ids.get(history[-1].get('assessment_id'))!=current:
        raise ValueError('Gjeldende depottekst avviker fra dokumentert korreksjon')
    return current


def correct(container, *, expected_current, reason, user, ingress=None, allow_ingress=True):
    current=validate_projection(container,allow_ingress=allow_ingress)
    if current!=expected_current or not current.get('assessment_id') or not container.get('history'):
        raise ValueError('Gjeldende vurdering er endret eller mangler stabil vurderings-ID.')
    if not isinstance(user,UserIdentity) or not user.user_id:
        raise ValueError('Tekstkorreksjon krever registrert brukeridentitet')
    if not isinstance(reason,str) or not reason.strip():
        raise ValueError('Hovedtekst må være utfylt')
    new={'reason':reason.strip()}
    if ingress is not None:
        if not allow_ingress:raise ValueError('Ingress gjelder bare hele uttrekket')
        from .depot_assessment import validate_ingress
        new['ingress']=validate_ingress(ingress)
    changes={k:v for k,v in new.items() if current.get(k,'')!=v}
    if not changes:return None
    entry=dict(id=uuid4().hex,assessment_id=current['assessment_id'],
        at=datetime.now(timezone.utc).isoformat(),author=user.as_dict(),
        before={k:current.get(k,'') for k in changes},after=changes,
        previous_correction=current.get('text_correction_id',''))
    entry['sha256']=_digest(entry)
    container.setdefault('text_corrections',[]).append(entry)
    container['current']=dict(current,**changes,text_correction_id=entry['id'])
    validate_projection(container,allow_ingress=allow_ingress)
    return entry
