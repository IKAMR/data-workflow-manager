"""Versioned read-only observation projection. No writes, reruns or approval."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
from uuid import UUID, uuid5

from app.context_log_v030_a18 import safe_path

CONFIG = Path(__file__).resolve().parents[1] / 'config' / 'noark5'
BASE = 'noark5_evidence/canonical-results.json'
EXTERNAL = 'noark5_evidence/canonical-external-analysis.json'
VERSIONS = ('5.0', '4.0', '3.1')
MAX_INPUT = 32 * 1024 * 1024
MAX_ROWS = 10000
NS = UUID('dd7553a7-9f2c-4d43-a2f6-82454dd032e6')
STATES = ('performed', 'not_performed', 'not_applicable', 'aborted', 'failed', 'unknown')


def _id(*items):
    return str(uuid5(NS, json.dumps(items, ensure_ascii=False, separators=(',', ':'))))


def _check(cancelled):
    if cancelled and cancelled():
        raise InterruptedError('Kontrolldekning avbrutt')


def _object(raw):
    def fail(value):
        raise ValueError('Ugyldig JSON-tall: '+value)
    obj = json.loads(raw.decode('utf-8-sig'), parse_constant=fail)
    if not isinstance(obj, dict):
        raise ValueError('Forventer JSON-objekt')
    return obj


def _read(path, cancelled=None):
    _check(cancelled)
    path = safe_path(path)
    if path is None:
        raise ValueError('Utrygg eller utilgjengelig fil')
    with path.open('rb') as stream:
        raw = stream.read(MAX_INPUT + 1)
    _check(cancelled)
    if len(raw) > MAX_INPUT:
        raise ValueError('Resultatfil over lesebegrensningen')
    return _object(raw), sha256(raw).hexdigest()


def _member(root, rel):
    if not isinstance(rel, str) or not rel or '\\' in rel or ':' in rel:
        raise ValueError('Ugyldig relativ evidenssti')
    name = PurePosixPath(rel)
    if name.is_absolute() or '..' in name.parts or PureWindowsPath(rel).is_absolute():
        raise ValueError('Evidens utenfor valgt Work')
    path = safe_path(root / name)
    if path is None or not path.resolve().is_relative_to(root):
        raise ValueError('Evidens mangler, er lenke eller ligger utenfor valgt Work')
    return path


def _verified(root, ref, cancelled=None):
    if not isinstance(ref, dict):
        raise ValueError('Ugyldig evidensreferanse')
    rel = ref.get('work_relative_path')
    obj, digest = _read(_member(root, rel), cancelled)
    if digest != ref.get('sha256'):
        raise ValueError('Evidens er endret eller mangler attest: '+str(rel))
    return obj


def _list(doc, key):
    items = doc.get(key)
    if not isinstance(items, list) or len(items) > MAX_ROWS or any(not isinstance(x, dict) for x in items):
        raise ValueError('Ugyldig/for stor liste: '+key)
    return items


def _unique(items, key):
    out = {}
    for item in items:
        k = item.get(key)
        if not isinstance(k, str) or not k or k in out:
            raise ValueError('Manglende eller duplisert ID: '+key)
        out[k] = item
    return out


def version_order(version):
    if version in ('', None):
        return ()
    if version not in VERSIONS:
        raise ValueError('Velg en eksakt Noark 5-versjon (3.1, 4.0, 5.0)')
    return VERSIONS[VERSIONS.index(version):]


def source_inventory(config=CONFIG):
    """The pinned upstream Git blobs and original archive hashes are distinct."""
    return _read(Path(config) / 'standards/source_provenance_v1.json')[0]


def field_reference(mid, version, inventory, registry):
    """No normative equivalence: XSD facets and DWM register are separate."""
    rows = []
    for v in version_order(version):
        xsd = inventory['xsd']['fields'].get(v, {}).get(mid)
        sets = registry.get('versions', {}).get(v, {}).get('value_sets', {})
        matching = [dict(value_set_id=k, **s) for k, s in sets.items()
                    if s.get('metadata_id') == mid]
        enum = [f['value'] for f in (xsd or {}).get('facets', []) if f['type']=='enumeration']
        rows.append({'version': v, 'current': v==version, 'xsd': xsd,
                     'dwm_registry': matching,
                     'enum_only_in_xsd': sorted(set(enum)-set(matching[0]['values'])) if enum and len(matching)==1 else None,
                     'enum_only_in_registry': sorted(set(matching[0]['values'])-set(enum)) if enum and len(matching)==1 else None,
                     'normative_text_verified': False})
    return rows


def _catalog(config, path, key):
    doc, digest = _read(Path(config)/path)
    return doc, digest, _unique(_list(doc, 'tests'), key)


def _state(status, available):
    status = str(status or '').lower()
    if status in ('aborted','cancelled','canceled','interrupted'):
        return 'aborted'
    if status in ('error','failed','failure'):
        return 'failed'
    if status in ('not_applicable','not_relevant'):
        return 'not_applicable'
    if status in ('not_run','source_missing','disabled_by_legacy_source','skipped','disabled'):
        return 'not_performed'
    if status == 'ok' and available:
        return 'performed'
    return 'unknown'


def _preview(value):
    # Keep the actual result file as primary evidence; bound derived GUI copies.
    encoded = json.dumps(value, ensure_ascii=False, allow_nan=False)
    if len(encoded) <= 20000:
        return value, False
    return None, True


def _metadata_ids(definition):
    ids = set()
    for v in definition.get('standard_value_checks', []):
        if isinstance(v, dict) and isinstance(v.get('value_set_id'),str):
            mid = v['value_set_id'].split('_',1)[0]
            if len(mid)==4 and mid[0]=='M' and mid[1:].isdigit():
                ids.add(mid)
    return sorted(ids)


def _row(uid, run, engine, tid, name, definition=None, *, source_status=None,
         execution='unknown', outcome=None, evidence=None, value=None,
         message='', expected=False, observation_id=None, metadata_ids=None):
    actual, truncated = _preview(value)
    return {'id': _id(uid,run,engine,tid), 'run':run,'engine':engine,'test_id':tid,
            'name':name if isinstance(name,str) else tid, 'metadata_ids':metadata_ids or [], 'definition':definition,
            'execution':execution, 'source_status':source_status if isinstance(source_status,str) else None, 'outcome':outcome,
            'expected_catalog_entry':expected, 'evidence':evidence, 'actual':actual,
            'actual_truncated':truncated,'message':message, 'observation_id':observation_id,
            'assessment':None, 'aggregatable':False}


def _selected_tests(doc, items):
    excluded = set(doc.get('execution_profiles', {}).get('normal', {}).get('exclude_lifecycle_roles', []))
    return {k:v for k,v in items.items() if v.get('lifecycle',{}).get('role') not in excluded}


def _standard_comparisons(values, order):
    if not isinstance(values,dict): return []
    checks=values.get('_standard_values')
    if not isinstance(checks,dict):return []
    rows=[]
    for key,entry in checks.items():
        if not isinstance(entry,dict):continue
        versions=entry.get('versions')
        if not isinstance(versions,dict):continue
        data=[dict(version=v,reference_comparison=versions.get(v)) for v in order]
        rows.append({'check_id':key,'metric_id':entry.get('metric_id'),'value_set_id':entry.get('value_set_id'),
                     'observation_count_is_not_summed_across_versions':True,'comparisons':data})
    return rows


def _master_rows(root, uid, source, observations, expected, catalog_id, order, cancelled):
    ref = source['reference']; run = ref['work_relative_path']
    doc = _verified(root, ref, cancelled)
    if doc.get('format_version') != 1 or doc.get('source', {}).get('execution_profile') != 'normal':
        raise ValueError('Ikke en ordinær individuell masterindeks')
    items = _unique(_list(doc,'tests'),'test_id')
    known_catalog = doc.get('source',{}).get('catalog_id') == catalog_id
    expected = expected if known_catalog else {}
    by_test = _unique([o for o in observations if o.get('source_kind')=='dwm_master'
                        and o.get('run_reference')==run], 'test_id')
    rows=[]
    for tid in sorted(set(items)|set(expected)):
        _check(cancelled)
        entry=items.get(tid)
        fallback=expected.get(tid,{})
        name=(entry or {}).get('name') or fallback.get('name') or tid
        observation=by_test.get(tid)
        if entry is None or observation is None:
            rows.append(_row(uid,run,'dwm_xpath',tid,name,expected=tid in expected,
                             message='Ikke dokumentert i valgt kjøring; ikke tolket som null.'))
            continue
        try:
            refs=_list(observation,'evidence')
            if len(refs)!=1:
                raise ValueError('Forventer én individuell evidensfil')
            evidence=refs[0]
            target=PurePosixPath(run).parent / str(entry.get('result_file') or '')
            if target.as_posix()!=evidence.get('work_relative_path') or not target.is_relative_to(PurePosixPath(run).parent):
                raise ValueError('Resultatfil samsvarer ikke med valgt masterkjøring')
            payload=_verified(root,evidence,cancelled)
            if payload.get('test_id')!=tid or payload.get('status')!=entry.get('status'):
                raise ValueError('Test-ID/status samsvarer ikke med masterindeks')
            definition=payload.get('definition')
            if not isinstance(definition,dict) or definition.get('test_id')!=tid:
                raise ValueError('Mangler eksakt lagret testdefinisjon')
            values=payload.get('values')
            status=payload.get('status')
            available=entry.get('availability')=='available' and entry.get('role')=='master' and isinstance(values,dict)
            state=_state(status,available)
            definition_info={'source_xml':payload.get('source_xml'), 'scope':definition.get('scope'),
                             'legacy_test_point':definition.get('legacy',{}).get('test_point'),
                             'execution':_preview(definition.get('execution'))[0],
                             'source_version':doc.get('source',{}).get('catalog_id'),
                             'standard_value_checks':definition.get('standard_value_checks',[])}
            rows.append(_row(uid,run,'dwm_xpath',tid,name,definition_info,
                             source_status=status,execution=state,
                             outcome='measurement' if state=='performed' else None,
                             evidence=evidence,value=values if state=='performed' else None,
                             message=str(payload.get('error') or payload.get('missing_sources') or ''),
                             expected=tid in expected, observation_id=observation['observation_id'],
                             metadata_ids=_metadata_ids(definition)))
            rows[-1]['stored_standard_value_comparisons']=_preview(_standard_comparisons(values,order))[0]
            rows[-1]['source_locators']={k:payload[k] for k in ('source_xml','xpath','line','system_id','document_reference') if k in payload}

        except (ValueError,KeyError,TypeError,OSError) as exc:
            if isinstance(exc,InterruptedError): raise
            rows.append(_row(uid,run,'dwm_xpath',tid,name,expected=tid in expected,
                             message='Sperret evidens: '+str(exc)))
    return rows, known_catalog


def _stream_arkade_tests(path, expected_sha, cancelled):
    """Bounded test summaries, not findings. Parse/hash the same byte stream."""
    try:
        import ijson
    except ImportError as exc:
        raise ValueError('Stor Arkade-resultatfil krever ijson (install.bat gui)') from exc
    from noark5_workflow.reporting.qa_control_coverage_v023_a18 import _HashingReader
    envelope={};top=set();arrays={};current=None;result=None;root_end=False
    before=path.stat()
    try:
        with path.open('rb') as raw:
            reader=_HashingReader(raw)
            for i,(prefix,event,value) in enumerate(ijson.parse(reader)):
                if i%2048==0:_check(cancelled)
                if isinstance(value,str) and len(value)>8*1024*1024:
                    raise ValueError('For stort enkeltfelt i Arkade-resultat')
                if prefix=='' and event=='map_key':
                    if value in top or len(top)>=4096:raise ValueError('Duplisert eller for mange rotfelt')
                    top.add(value)
                elif prefix=='' and event=='end_map':root_end=True
                elif prefix in ('format_version','source_system','evidence_type'):
                    if event not in ('number','string'):raise ValueError('Ugyldig Arkade-formatfelt')
                    envelope[prefix]=value
                elif prefix in ('tests','results') and event=='start_array':
                    arrays[prefix]={}
                elif prefix in ('tests.item','results.item'):
                    name=prefix.split('.')[0]
                    if event=='start_map':
                        current={'prefix':prefix,'fields':{},'seen':set(),'counts':Counter(),'list':False}
                    elif event=='end_map' and current is not None:
                        f=current['fields'];tid=f.get('test_id');n=f.get('number_of_errors')
                        if not isinstance(tid,str) or not tid or len(tid)>256 or tid in arrays[name]:
                            raise ValueError('Manglende eller duplisert test-ID')
                        if not current['list'] or (n is not None and (type(n) is not int or n<0)):
                            raise ValueError('Ugyldig Arkade-testresultat')
                        if len(arrays[name])>=MAX_ROWS:raise ValueError('For mange Arkade-testposter')
                        arrays[name][tid]=dict(f,result_counts=dict(current['counts']))
                        current=None
                    elif event=='map_key' and current is not None:
                        if value in current['seen'] or len(current['seen'])>=4096:
                            raise ValueError('Duplisert eller for mange testfelt')
                        current['seen'].add(value)
                    else:raise ValueError('Ugyldig Arkade-testpost')
                elif current is not None:
                    base=current['prefix']
                    if prefix in (base+'.'+k for k in ('test_id','test_name','source_status','number_of_errors')):
                        if event not in ('string','number','null') or isinstance(value,str) and len(value)>4096:
                            raise ValueError('Ugyldig Arkade-testfelt')
                        current['fields'][prefix.rsplit('.',1)[1]]=value
                    elif prefix==base+'.results':
                        if event=='start_array':current['list']=True
                        elif event!='end_array':raise ValueError('Ugyldig resultatliste')
                    elif prefix==base+'.results.item':
                        if event=='start_map':result={'type':'Other','seen':False}
                        elif event=='end_map' and result is not None:
                            counts=current['counts'];kind=result['type']
                            if kind not in counts and len(counts)>=256:raise ValueError('For mange resultattyper')
                            counts[kind]+=1;result=None
                        elif event!='map_key':raise ValueError('Ugyldig delresultat')
                    elif prefix==base+'.results.item.result_type':
                        if result is None or result['seen'] or event!='string' or len(value)>256:
                            raise ValueError('Ugyldig resultattypestatus')
                        result.update(type=value,seen=True)
            _check(cancelled)
            if reader.hasher.hexdigest()!=expected_sha or reader.bytes_read!=before.st_size:
                raise ValueError('Endret Arkade-evidens eller manglende attest')
        after=path.stat()
        if (after.st_size,after.st_mtime_ns)!=(before.st_size,before.st_mtime_ns):
            raise ValueError('Arkade-evidens endret under lesing')
    except (UnicodeError,ijson.JSONError) as exc:
        raise ValueError('Ugyldig strømmet Arkade JSON') from exc
    if (not root_end or current is not None or result is not None or not arrays or
            envelope.get('format_version')!=2 or envelope.get('source_system')!='Arkade 5' or
            envelope.get('evidence_type') not in ('external_validation_report','arkade5_normalized_results')):
        raise ValueError('Ukjent eller ufullstendig Arkade-format')
    return arrays['tests'] if 'tests' in arrays else arrays['results']


def _stream_external_selection(path,cancelled):
    """Read only selection identity and source references, not analysis previews."""
    try:
        import ijson
    except ImportError as exc:
        raise ValueError('Stor ekstern analyse krever ijson') from exc
    before=path.stat();doc={'sources':[],'canonical_reference':{}};source=None
    seen=set();source_fields=set();top=set();root_end=False;has_sources=False
    try:
        with path.open('rb') as stream:
            for i,(prefix,event,value) in enumerate(ijson.parse(stream)):
                if i%2048==0:_check(cancelled)
                if isinstance(value,str) and len(value)>8*1024*1024:
                    raise ValueError('For stort enkeltfelt i ekstern analyse')
                if prefix=='' and event=='map_key':
                    if value in top or len(top)>=4096:raise ValueError('Ugyldig ekstern analyse')
                    top.add(value)
                elif prefix=='' and event=='end_map':root_end=True
                elif prefix=='sources' and event=='start_array':has_sources=True
                elif prefix=='sources.item':
                    if event=='start_map':
                        source={'evidence':{},'analysis':{}};source_fields=set()
                    elif event=='end_map' and source is not None:
                        if len(doc['sources'])>=MAX_ROWS:raise ValueError('For mange eksterne kilder')
                        doc['sources'].append(source);source=None
                    elif event!='map_key':raise ValueError('Ugyldig kildepost')
                elif prefix in ('model_id','extraction_stable_id','canonical_reference.sha256'):
                    if prefix in seen or event!='string' or len(value)>4096:raise ValueError('Ugyldig kildeidentitet')
                    seen.add(prefix)
                    if prefix=='canonical_reference.sha256':doc['canonical_reference']['sha256']=value
                    else:doc[prefix]=value
                elif source is not None and prefix in (
                        'sources.item.evidence.work_relative_path','sources.item.evidence.sha256',
                        'sources.item.analysis.source_format','sources.item.analysis.interpretation'):
                    if prefix in source_fields or event!='string' or len(value)>4096:raise ValueError('Ugyldig ekstern kildeidentitet')
                    source_fields.add(prefix)
                    _,_,container,key=prefix.split('.')
                    source[container][key]=value
        _check(cancelled)
        after=path.stat()
        if not root_end or not has_sources or source is not None or (after.st_size,after.st_mtime_ns)!=(before.st_size,before.st_mtime_ns):
            raise ValueError('Ekstern analyse ufullstendig eller endret under lesing')
    except (UnicodeError,ijson.JSONError) as exc:
        raise ValueError('Ugyldig strømmet ekstern analyse') from exc
    return doc


def arkade_report_rows(root, uid, ref, arkade, cancelled=None, *, selected_only=False):
    """Read a selected, hash-bound normalized Arkade report (including large results)."""
    rel=ref['work_relative_path']
    rows=[]
    path=_member(root,rel)
    streamed=path.stat().st_size>MAX_INPUT
    if streamed:
        try:entries=_stream_arkade_tests(path,ref.get('sha256'),cancelled)
        except ValueError as exc:raise ValueError(rel+': '+str(exc)) from exc
    else:
        raw=_verified(root,ref,cancelled)
        if (raw.get('format_version')!=2 or raw.get('source_system')!='Arkade 5'
            or raw.get('evidence_type') not in ('external_validation_report','arkade5_normalized_results')):
            raise ValueError('Ukjent Arkade-format')
        entries=_unique(_list(raw,'tests' if isinstance(raw.get('tests'),list) else 'results'),'test_id')
    for tid in sorted(set(arkade) if selected_only else set(entries)|set(arkade)):
        entry=entries.get(tid); definition=arkade.get(tid,{})
        name=definition.get('name_nb') or (entry or {}).get('test_name') or tid
        if entry is None:
            rows.append(_row(uid,rel,'arkade5',tid,name,expected=True,
                             message='Ikke dokumentert i rapport; katalogreferanse 2.13.0, ikke kjørt-status.'))
            continue
        # A normalized result record is evidence of what Arkade reported,
        # not a certified run or normative pass. Don't infer denominator.
        results=[] if streamed else entry.get('results')
        if not isinstance(results,list):raise ValueError('Ugyldig Arkade-resultatliste')
        if any(not isinstance(r,dict) or not isinstance(r.get('result_type','Other'),str) for r in results):
            raise ValueError('Ugyldig Arkade-delresultat')
        errors=entry.get('number_of_errors')
        if errors is not None and (type(errors) is not int or errors<0):
            raise ValueError('Ugyldig Arkade-feilantall')
        counts=entry['result_counts'] if streamed else Counter(r.get('result_type','Other') for r in results)
        rows.append(_row(uid,rel,'arkade5',tid,name,source_status=entry.get('source_status'),
                         outcome='reported_results',evidence=ref,
                         value={'number_of_errors':entry.get('number_of_errors'),'result_counts':dict(counts),'results':entry.get('results')},
                         expected=tid in arkade,message='Ekstern rapportert status, ikke automatisk vurdert.'+
                         (' Strømmet opptelling; enkeltresultater finnes i kildeevidensen.' if streamed else '')))
        # Preserve bounded counters even when the detail preview is too large.
        rows[-1]['reported_summary'] = {
            'number_of_errors': errors,
            'result_counts': dict(counts) if len(counts)<=256 and
                all(len(k)<=256 for k in counts) else None}
        if streamed:rows[-1]['actual_truncated']=True
    return rows


def _external_rows(root, uid, canonical_sha, arkade, cancelled):
    """Read individually typed normalized Arkade results only if selection is bound.
    No interpretation of opaque Arkade source statuses or unverified coverage.
    """
    if not (root/EXTERNAL).exists():
        return [], []
    selection_path=_member(root,EXTERNAL)
    selection_streamed=selection_path.stat().st_size>MAX_INPUT
    selection = (_stream_external_selection(selection_path,cancelled) if selection_streamed
                 else _read(selection_path,cancelled)[0])
    if (selection.get('model_id') != 'noark5.external-analysis.v1'
        or selection.get('extraction_stable_id')!=uid
        or selection.get('canonical_reference',{}).get('sha256')!=canonical_sha):
        raise ValueError('Ekstern analyse har ikke gjeldende kanonisk binding')
    rows=[]; runs=[]
    seen=set()
    for item in _list(selection,'sources'):
        _check(cancelled)
        ref=item.get('evidence',{}); rel=ref.get('work_relative_path')
        kind=item.get('analysis',{}).get('source_format')
        if not isinstance(rel,str) or rel in seen:
            raise ValueError('Tvetydig ekstern kilde')
        seen.add(rel)
        if kind!='arkade_normalized_v2':
            # Other engine results are represented as source-level evidence,
            # without pretending that presence equals individual test results.
            try:
                path=_member(root,rel)
                h=sha256()
                with path.open('rb') as fp:
                    for block in iter(lambda:fp.read(1024*1024),b''):
                        _check(cancelled);h.update(block)
                if h.hexdigest()!=ref.get('sha256'):
                    raise ValueError('Endret ekstern kilde')
                rows.append(_row(uid,rel,kind or 'external_other','source',rel,
                                 evidence=ref,value=item.get('analysis'),message='Registrert kilde; kontrollutførelse ikke utledet.'))
                if selection_streamed:rows[-1]['actual_truncated']=True
            except (ValueError,OSError) as exc:
                if isinstance(exc,InterruptedError): raise
                rows.append(_row(uid,rel,kind or 'external_other','source',rel,message=str(exc)))
            runs.append({'id':rel,'engine':kind or 'external_other','catalog_basis':None,'source':ref})
            continue
        rows.extend(arkade_report_rows(root,uid,ref,arkade,cancelled))
        runs.append({'id':rel,'engine':'arkade5','catalog_basis':'reference_2.13.0_not_runtime_attestation','source':ref})
    return rows,runs


def summarize(rows):
    counts=Counter(r['execution'] for r in rows)
    expected=[r for r in rows if r['expected_catalog_entry']]
    return {'rows':len(rows),'execution':{s:counts[s] for s in STATES},
            'catalog_denominator':len(expected) if expected else None,
            'performed_catalog_entries':sum(r['execution']=='performed' for r in expected) if expected else None,
            'catalog_not_normative':True,'approval':None}


def build_projection(work, version=None, *, config=CONFIG, cancelled=None, progress=None):
    """Versioned derived contract. Only explicitly selected canonical sources.
    Source bytes and all existing Work files/ledgers remain untouched.
    """
    order=version_order(version)
    root=safe_path(Path(work).absolute(),directory=True)
    if root is None: raise ValueError('Utrygg Work-mappe')
    root=root.resolve()
    job,_=_read(_member(root,'job.json'),cancelled)
    if job.get('file_type')!='dwm-work-job' or job.get('format_version')!=1 or not isinstance(job.get('job'),dict):
        raise ValueError('Krever autoritativ Work-jobb')
    uid=str(UUID(job['job_uid']))
    catalog,catalog_sha,tests=_catalog(config,'tests/xpath_catalog_2026_05_26.json','test_id')
    arkade,arkade_sha,arkade_tests=_catalog(config,'external/arkade5_test_catalog.json','arkade_test_id')
    expected=_selected_tests(catalog,tests)
    inventory=source_inventory(config)
    registry,registry_sha=_read(Path(config)/'standards/noark5_standard_values.json')
    fields={m:field_reference(m,version,inventory,registry) for m in ('M051','M052','M053','M082','M300','M500','M502')}
    rows=[];runs=[];sources=[];issues=[];snapshot=None
    path=root/BASE
    if path.exists() or path.is_symlink():
        canonical,snapshot=_read(_member(root,BASE),cancelled)
        if (canonical.get('model_id')!='noark5.canonical-results.v1'
            or canonical.get('schema_version')!='1.0'
            or canonical.get('extraction',{}).get('stable_id')!=uid):
            raise ValueError('Kanonisk indeks tilhører ikke valgt Work')
        observations=_list(canonical,'observations')
        _unique(observations,'observation_id')
        seen=set()
        for source in _list(canonical,'sources'):
            _check(cancelled)
            ref=source.get('reference',{});run=ref.get('work_relative_path');kind=source.get('source_kind')
            if not isinstance(run,str) or run in seen: raise ValueError('Tvetydig valgt kilde')
            seen.add(run);sources.append({'kind':kind,'reference':ref})
            if progress: progress('Leser '+run)
            if kind=='dwm_master':
                try:
                    found,known=_master_rows(root,uid,source,observations,expected,catalog['catalog_id'],order,cancelled)
                    rows.extend(found);runs.append({'id':run,'engine':'dwm_xpath','catalog_basis':'current_catalog_reference' if known else None,'source':ref})
                except (ValueError,KeyError,TypeError,OSError) as exc:
                    if isinstance(exc,InterruptedError): raise
                    issues.append('Sperret kjøring: '+str(exc));runs.append({'id':run,'engine':'dwm_xpath','catalog_basis':None,'source':None})
                    rows.append(_row(uid,run,'dwm_xpath','source','Kjøring ikke verifisert',message=str(exc)))
                continue
            # Raw event ledger and external resource bank remain distinct from
            # individual control outcomes; only existing snapshot evidence is shown.
            try:
                if kind=='dwm_raw':
                    p=_member(root,run); h=sha256()
                    with p.open('rb') as fp:
                        for block in iter(lambda:fp.read(1024*1024),b''):
                            _check(cancelled);h.update(block)
                    if h.hexdigest()!=ref.get('sha256'):raise ValueError('Rålogg endret')
                else:
                    _verified(root,ref,cancelled)
                for o in observations:
                    if any(isinstance(e,dict) and e.get('work_relative_path')==run for e in o.get('evidence',[])):
                        rows.append(_row(uid,run,o.get('source_kind') or kind,o['observation_id'],
                                         o.get('test_id') or 'Ressurs',source_status=o.get('status'),
                                         evidence=ref,observation_id=o['observation_id'],
                                         message='Kilde-/kjøreobservasjon, ikke individuell kontrollutførelse.'))
                        rows[-1]['test_id']=o.get('test_id') or 'resource'
                runs.append({'id':run,'engine':kind,'catalog_basis':None,'source':ref})
            except (ValueError,OSError) as exc:
                if isinstance(exc,InterruptedError): raise
                issues.append('Sperret kilde: '+str(exc))
        try:
            e_rows,e_runs=_external_rows(root,uid,snapshot,arkade_tests,cancelled)
            rows.extend(e_rows);runs.extend(e_runs)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            if isinstance(exc,InterruptedError): raise
            issues.append('Ekstern analyse sperret: '+str(exc))
    else:
        issues.append('Ingen kanonisk indeks i valgt Work. Opprett indeks med eksplisitt kildevalg.')
    if not any(r['engine']=='dwm_xpath' for r in runs):
        run='reference:dwm_xpath'
        rows.extend(_row(uid,run,'dwm_xpath',tid,t['name'],expected=True,
                         message='Referansekatalog, ingen valgt kjøring.') for tid,t in sorted(expected.items()))
        runs.append({'id':run,'engine':'dwm_xpath','catalog_basis':'current_catalog_reference','source':None})
    if not any(r['engine']=='arkade5' for r in runs):
        run='reference:arkade5'
        rows.extend(_row(uid,run,'arkade5',tid,t['name_nb'],expected=True,
                         message='Referansekatalog 2.13.0, ikke kjørt-status.') for tid,t in sorted(arkade_tests.items()))
        runs.append({'id':run,'engine':'arkade5','catalog_basis':'reference_2.13.0_not_runtime_attestation','source':None})
    if len(rows)>MAX_ROWS:raise ValueError('For mange kontrollrader; avgrens valgte kilder')
    _check(cancelled)
    if snapshot and _read(_member(root,BASE),cancelled)[1]!=snapshot:
        raise ValueError('Kanonisk indeks endret under lesing')
    return {'schema_version':'1.0','model_id':'noark5.control-observation-projection.v1',
            'extraction':{'stable_id':uid,'job_id':job['job'].get('job_id'),'identity_scope':'work_job_not_verified_source_hash'},
            'canonical_sha256':snapshot,'sources':sources,'runs':runs,'observations':rows,
            'test_definitions':{'dwm_catalog':catalog['catalog_id'],'dwm_catalog_sha256':catalog_sha,
                                'arkade_catalog':arkade['catalog_id'],'arkade_catalog_sha256':arkade_sha},
            'evidence_contract':'work_relative_path_and_saved_sha256','assessments':[],
            'dimensions':{'selected_reference_version':version or None,'version_basis':'user_selected_not_detected','comparison_order':list(order)},
            'field_reference':fields,'registry_sha256':registry_sha,'issues':issues,
            'limitations':['Ingen normativ dekning eller depotgodkjenning','Ingen summering av flere kjøringer eller motorer',
                           'Ukjent anvendelighet og ukjent historisk kildeversjon','Faglige beslutninger beholdes i eksisterende Work-ledger']}
