"""Read-only navigation of exact stored finding evidence; never invent hits."""
import re
from app import validation_workspace_v030_a1 as validation
from app.ks_xml_evidence_v023_a19 import documented_anchors
from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index, _checked_review_row
from contextlib import closing
import sqlite3

MID=re.compile(r'^M[0-9]{3}$')
VERSION=re.compile(r'^v?(3\.1|4\.0|5\.0)$')


def standard_checks(report):
    """Same nested population counted by depot_report_builder, not new tests.

    A comparison can be per reference version, not a unique field/occurrence.
    Preserve stored payload and parent check identity; don't infer missing IDs.
    """
    def walk(node,path,identity,version):
        if isinstance(node,dict):
            identity={**identity,**{k:node[k] for k in ('value_set_id','metric_id','metadata_id','check_id') if isinstance(node.get(k),str)}}
            candidate=node.get('version') or node.get('noark_version')
            if isinstance(candidate,str) and VERSION.fullmatch(candidate):version=VERSION.fullmatch(candidate)[1]
            if node.get('status')=='additional_observed_values':
                mid=identity.get('metadata_id','') or identity.get('value_set_id','').split('_',1)[0]
                yield dict(path=' / '.join(path),version=version,metadata_id=mid if MID.fullmatch(mid) else '',
                           identity=identity,payload=node)
            for k,v in node.items():
                match=VERSION.fullmatch(str(k))
                yield from walk(v,[*path,str(k)],identity,match[1] if match else version)
        elif isinstance(node,list):
            for i,v in enumerate(node):yield from walk(v,[*path,str(i)],identity,version)
    for test in (report.get('standard_values') or {}).get('tests',[]):
        if not isinstance(test,dict):continue
        for row in walk(test.get('checks',{}),[],{},''):
            yield dict(row,test_id=str(test.get('test_id') or ''),test_point=str(test.get('test_point') or ''))


def external_controls(report, category):
    """Only the recorded unique control IDs and recorded import mappings."""
    key={'arkade5_external_errors':'arkade_errors','arkade5_fills_dwm_gaps':'covered_by_arkade',
         'arkade5_external_warnings':'arkade_warnings'}.get(category)
    if not key:return []
    block=(report.get('external_validation') or {}).get('arkade5') or {}
    ids=(block.get('unique_control_ids') or {}).get(key) or []
    result=[]
    for ident in ids:
        if not isinstance(ident,str) or not re.fullmatch(r'arkade:N5\.[0-9]+',ident):continue
        matches=[]
        for imp in block.get('imports') or []:
            if not isinstance(imp,dict):continue
            for area in (imp.get('coverage') or {}).get('arkade_control_areas') or []:
                if area.get('control_id')==ident and area.get('arkade_test_id')==ident.split(':',1)[1]:
                    matches.append(dict(import_id=imp.get('import_id'),control=area))
        result.append(dict(test_id=ident.split(':',1)[1],control_id=ident,basis=key,imports=matches))
    return result


def test_rows(session, source, test_id, page=0, cancelled=None):
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import review_page,load_review_events
    from app.validation_findings_v031_a4 import context
    from app.validation_presentation_v030_a2 import scope_binding
    validation.check_revision(session,cancelled)
    _open_index(session.snapshot.work,session.qa_index,digest=True)
    reviews=load_review_events(session.snapshot.work,session.qa_index)
    result=review_page(session.snapshot.work,session.qa_index,source=source,test_id=test_id,page=page,
                       page_size=50,reviews=reviews)
    for row in result['rows']:
        row['_a4_context']=context(row,session.version,session.mapping)
        row['_validation_part_id'],row['_validation_scope_kind']=scope_binding(row,set(dict(session.choices)))
    return result


def evidence(session,row,cancelled=None):
    validation.check_revision(session,cancelled)
    root,db=_open_index(session.snapshot.work,session.qa_index,digest=True)
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
        _,raw=_checked_review_row(conn,session.qa_snapshot,session.qa_index,row)
    if cancelled and cancelled():raise InterruptedError('Avbrutt')
    ctx=row.get('_a4_context') or {}
    mid=str(raw.get('metadata_id') or ctx.get('field_metadata_id') or '')
    levels=tuple(n for n in ctx.get('levels',[]) if type(n) is int and 1<=n<=8)
    reference=str(raw.get('source_ref') or '')
    refs={x['path']:x['sha256'] for x in session.qa_index.get('source_files',[]) if x.get('path') and x.get('sha256')}
    refs[session.report_rel]=session.report_sha
    # Only the exact tracked source-ref; no arbitrary file opening.
    sha=refs.get(reference,'')
    puid=''
    tid=str(raw.get('test_id') or '')
    if raw.get('source')=='DWM – valgt formatprofil' and tid.startswith('FORMAT:'):
        parts=tid.split(':')
        if len(parts)==3 and re.fullmatch(r'[a-f0-9]{64}',parts[1]) and re.fullmatch(r'(?:(?:x-)?fmt/[0-9]+|UNKNOWN)',parts[2]):puid=parts[2]
    checks=list(standard_checks(session.snapshot.report)) if tid=='additional_observed_values' and raw.get('source')=='DWM depotvalidering' else []
    controls=external_controls(session.snapshot.report,tid) if raw.get('source')=='DWM depotvalidering' else []
    return dict(raw=raw,mid=mid if MID.fullmatch(mid) else '',levels=levels,
                part=row.get('_validation_part_id') or '',anchors=documented_anchors(raw),
                reference=reference,sha=sha,puid=puid,checks=checks,controls=controls)
