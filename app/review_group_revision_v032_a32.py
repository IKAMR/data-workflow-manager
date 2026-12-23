"""Revise one existing collective KS assessment without editing its old events."""
from contextlib import closing
import json
import sqlite3

from app import validation_workspace_v030_a1 as validation
from app.validation_findings_v031_a4 import levels
from app.validation_presentation_v030_a2 import scope_binding
from noark5_workflow.reporting.qa_paged_review_v023_a12 import (
    _open_index, load_review_events, _save_group_batch_locked, finding_key, MAX_PAGE,
)
from noark5_workflow.reporting.qa_review_v021_a13 import review_writer


def preview(session, batch_id, *, group, part='', level=0, cancelled=None):
    validation.check_revision(session,cancelled)
    meta=session.qa_index
    if not meta:raise ValueError('KS-grunnlag utilgjengelig.')
    root,db=_open_index(session.snapshot.work,meta,digest=True)
    events=load_review_events(root,meta)
    chosen={k:e for k,e in events.items() if (e.get('group_review') or {}).get('id')==batch_id}
    if not chosen or len(chosen)>MAX_PAGE:raise ValueError('Ingen avgrenset, gjeldende samlet vurdering.')
    first=next(iter(chosen.values())); batch=first['group_review']
    if batch['group_key']!=group or any(e['group_review']!=batch for e in chosen.values()):
        raise ValueError('Samlet vurdering er ikke entydig knyttet til valgt funngruppe.')
    rows=[]
    known=set(dict(session.choices))
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
        for key,event in sorted(chosen.items()):
            if cancelled and cancelled():raise InterruptedError('Avbrutt')
            found=conn.execute('SELECT payload FROM findings WHERE finding_key=?',(key,)).fetchone()
            if found is None:raise ValueError('Medlem mangler i lagret KS-indeks.')
            row=json.loads(found[0])
            if finding_key(row)!=key or row.get('finding_key')!=key:raise ValueError('Funnidentitet er endret.')
            target=levels(row,session.mapping,session.version)
            if (part and scope_binding(row,known)[0]!=part) or (level and (target!=(0,) if level==-1 else level not in target)):
                raise ValueError('Vurderingen omfatter flere områder. Velg hele uttrekket / alle hovedområder før redigering.')
            rows.append(dict(row,review_status=event['status'],review_comment=event['comment'],
                include_in_ks=event.get('include_in_ks',True),include_in_depot=event.get('include_in_depot',True)))
    return dict(rows=rows,batch=batch,events={k:e['event_id'] for k,e in chosen.items()},
                report_sha=session.report_sha,index_sha=meta['index_sha256'],fingerprint=meta['snapshot_fingerprint'],
                text_revisions={k:(e.get('text_correction') or {}).get('id','') for k,e in chosen.items()})


def save(session, plan, *, group, part, level, values, cancelled=None, progress=None):
    """Same A13 writer, original membership only; stale edits never overwrite."""
    with review_writer(session.snapshot.work):
        fresh=preview(session,plan['batch']['id'],group=group,part=part,level=level,cancelled=cancelled)
        if fresh!=plan:raise ValueError('Vurderingsgrunnlag er endret siden åpning. Ingen lagring.')
        meta=session.qa_index
        snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
                  'work_identity':{'job_uid':meta['job_uid']},
                  'evidence_manifest':[{'kind':'dwm_depot','path':session.report_rel,'sha256':session.report_sha}]}
        return _save_group_batch_locked(session.snapshot.work,snapshot,meta,plan['rows'],
            values=values,group_review=plan['batch'],revision_events=plan['events'],
            cancelled=cancelled,progress=progress,verify_revision=lambda:validation.check_revision(session))
