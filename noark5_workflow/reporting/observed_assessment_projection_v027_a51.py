"""A51: exact saved A50 assessment evidence in the existing A32/A33 pipeline.

No new report engine, ledger or rule. A50's selector is reconstructed using
its own read-only query model and the EXACT recorded index, never a newer
cache or a source search. Source need not be mounted for historical reporting.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace

from app import metadata_distribution_v027_a47 as md
from app import observed_assessments_v027_a50 as observed
from app import individual_analysis_v027_a46 as a46

MODEL = 'dwm.noark5.observed-assessment-report.v1'
GROUP = 'Samlingsvurdering (verdier)'
OWNER = 'Objektvurdering (metadata)'
FAMILIES = (GROUP, OWNER)
SHA = re.compile(r'[a-f0-9]{64}')
INDEX = re.compile(re.escape(md.INDEX_DIR) + r'/[a-f0-9]{32}\.sqlite')


class ProjectionError(ValueError):
    pass


def is_observed(record):
    """Never downgrade a damaged A50 record to an ordinary free-text note."""
    target = record.get('target') or {}
    value = target.get('target_id') if isinstance(target, dict) else None
    if 'assessment' in record:
        return True
    if not isinstance(value, str) or not value.startswith('analysis-a4:'):
        return False
    import json
    try:
        parsed = json.loads(value[len('analysis-a4:'):])
        return (isinstance(parsed, list) and len(parsed) == 6
                and isinstance(parsed[3], str) and parsed[3].startswith('observed:'))
    except (TypeError, ValueError):
        return False


def _known_parts(conn, binding):
    counts = Counter(sid for sid, _ in binding.parts if isinstance(sid, str) and sid)
    candidates = conn.execute("SELECT id,native_id FROM owners WHERE kind='arkivdel'").fetchall()
    observed_counts = Counter(sid for _, sid in candidates if sid)
    return {ordinal: sid for ordinal, sid in candidates
            if sid and counts[sid] == 1 and observed_counts[sid] == 1}


def _membership(conn, index, target):
    """Use the same exact SQL selector as the A50 GUI, not displayed text."""
    actual = observed._fresh(conn, index, target)
    if observed.digest(actual) != observed.digest(target):
        raise ProjectionError('Vurderingsmål har endret datatype eller identitet.')
    known = _known_parts(conn, index.binding)
    if actual['mode'] == 'owner':
        rows = conn.execute('SELECT part,1,1 FROM owners WHERE id=?', (actual['owner'],)).fetchall()
        unit = 'eierobjekter'
    else:
        _, sql, args, _, member, owner = observed._group_query(conn, index, actual['kind'],
            actual['field_id'], actual['part_id'], actual['state'], actual['sample'])
        rows = conn.execute(f'SELECT o.part,count({member}),count(distinct {owner})'+sql+' GROUP BY o.part',args).fetchall()
        unit = 'eiere uten felt' if actual['state'] == 'missing' else 'forekomster'
    member_counts, owner_counts = {}, {}
    unresolved_members = unresolved_owners = 0
    for part, members, owners in rows:
        sid = known.get(part)
        if sid:
            member_counts[sid] = members
            owner_counts[sid] = owners
        else:
            unresolved_members += members
            unresolved_owners += owners
    if (sum(member_counts.values()) + unresolved_members != actual['member_count']
            or sum(owner_counts.values()) + unresolved_owners != actual['owner_count']):
        raise ProjectionError('Forekomst- og eierantall kan ikke avstemmes.')
    if actual['part_id'] and (set(member_counts) != {actual['part_id']} or unresolved_members):
        raise ProjectionError('Utvalget kan ikke avgrenses til lagret arkivdel.')
    return dict(member_count=actual['member_count'],owner_count=actual['owner_count'],member_unit=unit,
                part_counts=dict(sorted(member_counts.items())),part_owner_counts=dict(sorted(owner_counts.items())),
                unassigned_members=unresolved_members,unassigned_owners=unresolved_owners)


class Evidence:
    """One verification cache per A32 catalogue, with all inputs fingerprinted."""
    def __init__(self, root, report, index, sources):
        self.root, self.report, self.index, self.sources = Path(root), Path(report), index, sources
        self.binding = None
        self.indexes = {}
        self.memberships = {}

    def _binding(self):
        if self.binding is None:
            job = self.sources.read('job.json')
            props = job.get('job') or {}
            shot = SimpleNamespace(work=self.root, report_path=self.report,
                                   job_id=props.get('job_id'), job_uid=self.index['job_uid'])
            binding = md.bind(shot, cancelled=self.sources.cancelled)
            if (binding.uid != self.index['job_uid'] or binding.report_rel != self.index['depot_report_relative']
                    or binding.report_sha != self.index['depot_sha256']):
                raise ProjectionError('Metadata og KS gjelder ikke samme rapport og jobb.')
            for rel, wanted in (('job.json',binding.job_sha),(binding.report_rel,binding.report_sha),
                                (binding.manifest_rel,binding.manifest_sha)):
                if self.sources.fingerprint(rel) != wanted:
                    raise ProjectionError('Jobb- eller rapportgrunnlaget ble endret.')
            self.binding = binding
        return self.binding

    def _index(self, target):
        binding = self._binding()
        saved = target.get('binding')
        if not isinstance(saved, dict):
            raise ProjectionError('Lagret vurdering mangler indeksbinding.')
        rel, digest = saved.get('index'), saved.get('index_sha256')
        if not isinstance(rel, str) or not INDEX.fullmatch(rel) or not isinstance(digest, str) or not SHA.fullmatch(digest):
            raise ProjectionError('Ugyldig referanse til metadataindeks.')
        if (saved.get('job_uid'),saved.get('report_sha256'),saved.get('source_sha256')) != (binding.uid,binding.report_sha,binding.source_sha):
            raise ProjectionError('Vurderingen gjelder annet jobb-, rapport- eller XML-grunnlag.')
        key = rel, digest
        if key not in self.indexes:
            manifest_rel = rel[:-7] + '.json'
            manifest = self.sources.read(manifest_rel)
            if (manifest.get('model_id') != md.MODEL or manifest.get('complete') is not True
                    or manifest.get('job_uid') != binding.uid or manifest.get('source_sha256') != binding.source_sha
                    or manifest.get('index') != rel or manifest.get('index_sha256') != digest):
                raise ProjectionError('Indeksmanifestet stemmer ikke med lagret vurdering.')
            counts = tuple(manifest.get(k) for k in ('owners','facts','fields','ignored'))
            if any(type(n) is not int or n < 0 for n in counts):
                raise ProjectionError('Ugyldige indekstall.')
            db = a46.work_file(self.root,rel)
            before = md.signature(db)
            if self.sources.fingerprint(rel) != digest or md.signature(db) != before:
                raise ProjectionError('Lagret metadataindeks har endret SHA-256.')
            self.indexes[key] = md.Index(binding,rel,digest,before,*counts)
        result = self.indexes[key]
        if saved != observed.binding(result):
            raise ProjectionError('Ugyldig lagret indeksbinding.')
        return result

    def verify(self, record):
        a = record.get('assessment')
        if not isinstance(a, dict) or a.get('model') != observed.MODEL or record.get('collection') is not None:
            raise ProjectionError('Ukjent eller motstridende vurderingsgrunnlag.')
        t, review = a.get('target'), a.get('review')
        if (not isinstance(t, dict) or t.get('model') != observed.MODEL or t.get('mode') not in ('group','owner')
                or not isinstance(review,str) or review not in observed.TYPES
                or a.get('target_digest') != observed.digest(t)):
            raise ProjectionError('Ugyldig lagret vurderingsidentitet.')
        target = record.get('target') or {}
        if (target.get('view_id') != 'analysis' or target.get('target_id') != observed.target_id(t)
                or target.get('target_type') != ('analysis_group' if t['mode']=='group' else 'analysis_item')
                or record.get('annotation_type') != observed.TYPES[review][1]
                or record.get('status') not in ('active','resolved','closed')):
            raise ProjectionError('Vurderingstype og lagret m\u00e5l samsvarer ikke.')
        provenance = a.get('dakm_sources')
        if (not isinstance(provenance,list) or any(not isinstance(s,str) or not s.startswith('DAKM: ')
                or s not in record['text'] for s in provenance)):
            raise ProjectionError('Lagret DAKM-proveniens stemmer ikke med vurderingsteksten.')
        i = self._index(t)
        key = a['target_digest']
        if key not in self.memberships:
            with md.connection(i,self.sources.cancelled) as conn:
                self.memberships[key] = _membership(conn,i,t)
        # Recheck even if multiple historic registrations share a selector.
        if md.signature(a46.work_file(self.root,i.relative)) != i.signature:
            raise ProjectionError('Metadataindeksen ble endret under rapportlesing.')
        details = dict(self.memberships[key])
        details.update(model=MODEL, target=t, target_digest=key, review=review,
                       index_manifest=i.relative[:-7]+'.json',
                       index_manifest_sha256=self.sources.hashes[i.relative[:-7]+'.json'],
                       report_manifest=i.binding.manifest_rel,report_manifest_sha256=i.binding.manifest_sha,
                       job_sha256=i.binding.job_sha, noark_version=i.binding.version,
                       source_attestation='saved_sha256_bound_index', automatic_approval=False)
        return details, list(provenance)


def project_rows(rows, records, evidence, *, cancelled=None):
    """Keep original row identity, actor, text and recipients; enrich A50 only."""
    by_id = { 'annotation:'+r['annotation_id']:r for r in records if isinstance(r,dict)
              and isinstance(r.get('annotation_id'),str) and r.get('status')!='closed' and is_observed(r)}
    enriched = {}
    latest = {}
    # Ledger order, not potentially equal/local timestamps, matches A50 history.
    for ident, record in by_id.items():
        md.cancel_check(cancelled)
        try:
            detail, provenance = evidence.verify(record)
            enriched[ident] = (detail, provenance, '')
            latest[detail['target_digest']] = ident
        except (OSError,ValueError,RuntimeError,KeyError,TypeError,AttributeError,sqlite3.Error) as exc:
            md.cancel_check(cancelled)
            enriched[ident] = (None, [], str(exc) or 'Vurderingsgrunnlaget kan ikke verifiseres.')
    output = []
    for original in rows:
        ident = original['id']
        if ident not in enriched:
            output.append(original)
            continue
        detail, provenance, blocked = enriched[ident]
        row = {**original, 'evidence': dict(original.get('evidence') or {})}
        if blocked:
            row.update(family='Sperret observert vurdering',scope='Ikke verifisert omfang',scope_id='unresolved-observed',
                       blocked=blocked,member_count=None,status_code='',status='Grunnlag ikke verifisert')
            row['evidence'].update(binding='unverified_observed',note='Historisk tekst beholdes; antall og omfang er ikke verifisert.')
        else:
            t = detail['target']; review = detail['review']; current = latest[detail['target_digest']]==ident
            detail = {**detail,'latest_for_target':current}
            sid = t['part_id']
            # An owner without a unique archive-part ID is not an extraction-wide decision.
            scope = 'part:'+sid if sid else ('extract' if t['mode']=='group' or t['kind']=='arkiv' else 'unresolved-observed')
            name = ('Arkivdel '+sid if sid else ('Hele uttrekket' if scope=='extract' else 'Uten sikker arkivdel'))
            human = observed.label(t)
            row.update(family=GROUP if t['mode']=='group' else OWNER,target=human,scope=name,scope_id=scope,
                       status=observed.TYPES[review][0]+('' if current else ' (historikk)'),status_code=review,
                       member_count=detail['member_count'],blocked='')
            row['evidence'].update(binding='verified_observed_assessment',observed_assessment=detail,
                    dakm_sources=provenance,note='Verifisert mot eksakt lagret metadataindeks; ikke ny kildekontroll, KS-funnvurdering eller vedtak.')
        output.append(row)
    # Do not silently lose an active A50 record if an older reader stops projecting it.
    if set(enriched) - {r['id'] for r in output}:
        raise ProjectionError('En lagret observert vurdering mangler i rapportregisteret.')
    return output


def linked_parts(row, known):
    detail = (row.get('evidence') or {}).get('observed_assessment') or {}
    if (row.get('blocked') or detail.get('model') != MODEL or row.get('family') != GROUP):
        return ()
    return tuple(sorted('part:'+sid for sid,n in detail.get('part_counts',{}).items()
                        if sid in known and type(n) is int and n > 0))


def summary(records, scope='extract'):
    """Registration counts, not sums of members and not KS completion."""
    selected=[]; seen=set()
    for row in records:
        if row.get('id') in seen:
            continue
        ev=(row.get('evidence') or {})
        if ev.get('binding') not in ('verified_observed_assessment','unverified_observed'):
            continue
        if scope!='extract' and scope!=row.get('direct_scope',row.get('scope_id')) and scope not in row.get('linked_parts',()):
            continue
        seen.add(row['id']); selected.append(row)
    valid=[r for r in selected if not r.get('blocked')]
    current=[r for r in valid if r['evidence']['observed_assessment'].get('latest_for_target')]
    return dict(records=len(valid),blocked=len(selected)-len(valid),groups=sum(r['family']==GROUP for r in valid),
                objects=sum(r['family']==OWNER for r in valid),history=len(valid)-len(current),
                current=len(current),clarify=sum(r['status_code']=='clarify' for r in current),
                automatic_approval=False)


def _report_paths(root, report, index):
    """Normalize the existing Work prefix, not an untrusted report suffix.

    Windows TemporaryDirectory and configured paths can use an 8.3 alias
    for the same Work that A32 has already resolved to its long path. Keep
    the exact A12-relative report selection and the existing link checks.
    """
    work = Path(root).absolute()
    selected = Path(report).absolute()
    if ('..' in work.parts or '..' in selected.parts or a46._linked(work)
            or not work.is_dir()):
        raise ProjectionError('Utrygg Work- eller depotrapportsti.')
    work = work.resolve(strict=True)
    expected = a46.work_file(work, index['depot_report_relative'])
    suffix = expected.relative_to(work)
    try:
        prefix = selected.parents[len(suffix.parts) - 1]
        same_work = (selected.relative_to(prefix) == suffix
                     and not a46._linked(prefix)
                     and prefix.resolve(strict=True) == work)
    except (IndexError, OSError, RuntimeError, ValueError) as exc:
        raise ProjectionError('Valgt depotrapport samsvarer ikke med Work og KS-indeks.') from exc
    if not same_work:
        raise ProjectionError('Valgt depotrapport samsvarer ikke med Work og KS-indeks.')
    return work, expected


def install_projection(report_module=None,status_module=None):
    """Explicit idempotent extension at DWM's GUI report boundary.

    Keep the A32 catalogue/selection/preview/export implementation and A33
    reconciliation untouched. Both use these shared projection functions.
    Headless callers may explicitly install before using those existing APIs.
    """
    from .qa_complete_report_v023_a13 import REPORT_SCOPE
    if report_module is None:
        from . import professional_report_v027_a32 as report_module
    if status_module is None:
        from . import professional_status_v027_a33 as status_module
    if not getattr(report_module,'_a51_observed_projection',False):
        base=report_module._annotation_rows
        def annotation_rows(root,report,model,index,sources):
            root,report=_report_paths(root,report,index)
            rows=base(root,report,model,index,sources)
            rel=report.with_name('depot_annotations.json').relative_to(root).as_posix()
            store=sources.read(rel,required=False)
            if store is None:
                return rows
            return project_rows(rows,store['annotations'],Evidence(root,report,index,sources),cancelled=sources.cancelled)
        report_module._annotation_rows=annotation_rows
        # A32 includes every returned relative path in its published-files
        # manifest and publishes the full stage atomically after rechecking.
        write=report_module._write_supplement
        def write_supplement(folder,scope,rows,language):
            paths=write(folder,scope,rows,language)
            if scope == REPORT_SCOPE:
                return paths
            return [*paths,write_recipient_guide(folder,scope,rows,language)]
        report_module._write_supplement=write_supplement
        report_module._a51_observed_projection=True
    if not getattr(status_module,'_a51_observed_projection',False):
        base_linked=status_module._linked_parts
        def all_linked(row,known):
            return tuple(sorted(set(base_linked(row,known))|set(linked_parts(row,known))))
        status_module._linked_parts=all_linked
        status_module._a51_observed_projection=True


def write_recipient_guide(folder, scope, rows, language):
    """Local, manifest-tracked handoff inventory, NOT automatic disclosure.

    Only the existing recipient-specific report outputs are enumerated. The
    combined package, shared manifest and other recipient stay internal.
    Files must still be reviewed by the operator before any external delivery.
    """
    import json
    from hashlib import sha256
    if scope not in ('ks','depot') or language not in ('nb-NO','nn-NO'):
        raise ProjectionError('Ugyldig rapportmottaker eller m\u00e5lform.')
    folder=Path(folder)
    names=[scope+'-rapport-utkast.html',scope+'-funn.csv',scope+'-funn.jsonl']
    names += [scope+'-faglige-vurderinger'+ext for ext in ('.html','.csv','.jsonl')]
    details=folder/(scope+'-detaljer')
    if a46._linked(details) or not details.is_dir():
        raise ProjectionError('Mottakerens rapportdetaljer mangler.')
    pages=sorted(details.iterdir())
    if any(not re.fullmatch(r'side-\d{6,}\.html',p.name) or not p.is_file() or a46._linked(p) for p in pages):
        raise ProjectionError('Uventet rapportfil i mottakerens detaljmappe.')
    names += [p.relative_to(folder).as_posix() for p in pages]
    files={}
    for rel in names:
        p=a46.work_file(folder.resolve(strict=True),rel)
        before=md.signature(p)
        h=sha256()
        with p.open('rb') as stream:
            for chunk in iter(lambda:stream.read(4*1024*1024),b''):
                h.update(chunk)
        if md.signature(p)!=before:
            raise ProjectionError('Rapportfil ble endret under inventarlesing.')
        files[rel]={'sha256':h.hexdigest(),'bytes':before[0]}
    name=scope+'-delingsoversikt.json'
    payload=dict(model_id='dwm.noark5.recipient-handoff.v1',recipient=scope,language=language,
                 draft=True,automatic_approval=False,automatic_disclosure=False,
                 selected_professional_records=len(rows),observed_records=summary(rows),
                 recipient_files=files,
                 note='Lokal delingsoversikt. Kontroller innhold og autorisasjon f\u00f8r utlevering. '
                      'Ikke send komplett lokal rapportpakke til arkivskaper. '
                      'Felles evidensmanifest, andre mottakerfiler og tekniske originalkilder inng\u00e5r ikke i denne listen. '
                      'Rapporten kan ha henvisninger til internt grunnlag. Oversikten er ikke et ferdig bevaringsutvalg eller vedtak.')
    with (folder/name).open('x',encoding='utf-8',newline='\n') as out:
        json.dump(payload,out,ensure_ascii=False,indent=2,allow_nan=False); out.write('\n')
    return name
