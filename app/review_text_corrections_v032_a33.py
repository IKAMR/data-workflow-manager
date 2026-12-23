"""Verified editorial actions on the current guided KS index."""
from app import validation_workspace_v030_a1 as validation
from app import review_group_revision_v032_a32 as groups
from noark5_workflow.reporting.qa_paged_review_v023_a12 import (
    _open_index, _checked_review_row, load_review_events)
from noark5_workflow.reporting.qa_review_v021_a13 import review_writer
from noark5_workflow.reporting.qa_text_corrections_v032_a33 import record_locked,history_for
from contextlib import closing
import sqlite3


def individual_preview(session,row,cancelled=None):
    validation.check_revision(session,cancelled)
    root,db=_open_index(session.snapshot.work,session.qa_index,digest=True)
    # Compare the original source row with selected payload; session snapshot
    # can be absent in isolated legacy tests; index is the source authority.
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
        snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
                  'work_identity':{'job_uid':session.qa_index['job_uid']},
                  'evidence_manifest':[{'kind':'dwm_depot','path':session.report_rel,'sha256':session.report_sha}]}
        _,raw=_checked_review_row(conn,snapshot,session.qa_index,row)
    key=raw['finding_key']
    e=load_review_events(root,session.qa_index).get(key)
    if not e or e.get('group_review'):
        raise ValueError('Velg individuelt vurdert funn; en gruppemerknad rettes samlet.')
    if row.get('review_event_id') and row['review_event_id']!=e['event_id']:
        raise ValueError('Gjeldende vurdering er endret. Oppdater visningen.')
    return dict(event=e,history=history_for(root,[e['event_id']]))


def save_individual(session,row,plan,*,comment,user,cancelled=None):
    with review_writer(session.snapshot.work):
        if individual_preview(session,row,cancelled)!=plan:
            raise ValueError('Vurderingen eller tekstversjonen er endret. Ingen lagring.')
        validation.check_revision(session,cancelled)
        return record_locked(session.snapshot.work,{row['finding_key']:plan['event']},comment=comment,user=user)


def group_history(session,plan):
    return history_for(session.snapshot.work,plan['events'].values())


def save_group(session,plan,*,group,part,level,comment,user,cancelled=None):
    with review_writer(session.snapshot.work):
        fresh=groups.preview(session,plan['batch']['id'],group=group,part=part,level=level,cancelled=cancelled)
        if fresh!=plan:raise ValueError('Vurdering, medlemskap eller tekstversjon er endret. Ingen lagring.')
        events=load_review_events(session.snapshot.work,session.qa_index)
        chosen={k:events[k] for k in plan['events']}
        validation.check_revision(session,cancelled)
        return record_locked(session.snapshot.work,chosen,comment=comment,user=user,group_id=plan['batch']['id'])
