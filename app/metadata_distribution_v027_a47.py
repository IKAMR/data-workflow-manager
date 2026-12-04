"""Observed XML metadata distributions over the selected job's attested Source.

Supplement the existing A37 object projection (which deliberately retains only
first direct values). This is a derived read index, not a test, master result,
new assessment ledger, or a replacement for the A130/A140 evidence.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from uuid import uuid4

from . import individual_analysis_v027_a46 as a46

MODEL = 'dwm.noark5.metadata-observation-index.v1'
INDEX_DIR = 'noark5_evidence/metadata_observations'
KINDS = a46.LEVEL_CODES[:-1]
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
XSI_TYPE = '{' + XSI + '}type'
XSI_NIL = '{' + XSI + '}nil'
PAGE_SIZE = 100
MAX_DEPTH = 128
# Observed paths of interest, not a normative schema, value list or cardinality.
# Include them even when no occurrence is observed in any owner of the level.
SEEDS = {
    'arkiv': ('arkivstatus', 'arkivskaper/arkivskaperID', 'arkivskaper/arkivskaperNavn', 'dokumentmedium'),
    'arkivdel': ('arkivdelstatus', 'arkivperiodeStartDato', 'arkivperiodeSluttDato', 'dokumentmedium', 'skjerming', 'kassasjon'),
    'klassifikasjonssystem': ('klassifikasjonstype', 'tittel', 'beskrivelse'),
    'klasse': ('klasseID', 'tittel', 'beskrivelse', 'skjerming', 'kryssreferanse'),
    'mappe': ('mappeID', 'saksstatus', 'saksdato', 'saksaar', 'sakssekvensnummer', 'dokumentmedium', 'sakspart', 'part', 'skjerming'),
    'registrering': ('registreringsID', 'journalstatus', 'journalposttype', 'journaldato', 'dokumentetsDato', 'arkivertDato', 'avskrivning/avskrivningsmaate', 'avskrivning/avskrivningsdato', 'korrespondansepart/korrespondanseparttype', 'part', 'sakspart', 'dokumentflyt', 'skjerming'),
    'dokumentbeskrivelse': ('dokumentstatus', 'dokumenttype', 'dokumentmedium', 'tilknyttetRegistreringSom', 'dokumentnummer', 'part', 'skjerming'),
    'dokumentobjekt': ('versjonsnummer', 'variantformat', 'format', 'formatDetaljer', 'referanseDokumentfil', 'sjekksum', 'sjekksumAlgoritme', 'filstoerrelse', 'konvertering'),
}
COMMON = ('systemID', 'opprettetDato', 'avsluttetDato')
LABELS = {
    'systemID': 'System-ID', 'arkivstatus': 'Arkivstatus', 'arkivdelstatus': 'Arkivdelstatus',
    'arkivskaperID': 'Arkivskaper-ID', 'arkivskaperNavn': 'Arkivskaper',
    'dokumentmedium': 'Dokumentmedium', 'arkivperiodeStartDato': 'Arkivperiodens start',
    'arkivperiodeSluttDato': 'Arkivperiodens slutt', 'klassifikasjonstype': 'Klassifikasjonstype',
    'klasseID': 'Klasse-ID', 'mappeID': 'Mappe-ID', 'saksstatus': 'Saksstatus',
    'saksdato': 'Saksdato', 'saksaar': 'Saksår', 'sakssekvensnummer': 'Sakssekvensnummer',
    'registreringsID': 'Registrerings-ID', 'journalstatus': 'Journalstatus', 'journalposttype': 'Journalposttype',
    'journaldato': 'Journaldato', 'dokumentetsDato': 'Dokumentets dato', 'arkivertDato': 'Arkiveringsdato',
    'avskrivningsmaate': 'Avskrivningsmåte', 'avskrivningsdato': 'Avskrivningsdato',
    'korrespondanseparttype': 'Korrespondanseparttype', 'dokumentstatus': 'Dokumentstatus',
    'dokumenttype': 'Dokumenttype', 'tilknyttetRegistreringSom': 'Tilknyttet registrering som',
    'dokumentnummer': 'Dokumentnummer', 'versjonsnummer': 'Versjonsnummer', 'variantformat': 'Variantformat',
    'format': 'Oppgitt format', 'formatDetaljer': 'Formatdetaljer', 'referanseDokumentfil': 'Dokumentfilreferanse',
    'sjekksum': 'Sjekksum', 'sjekksumAlgoritme': 'Sjekksumalgoritme', 'filstoerrelse': 'Oppgitt filstørrelse',
    'opprettetDato': 'Opprettet dato', 'avsluttetDato': 'Avsluttet dato', 'tittel': 'Tittel',
    'beskrivelse': 'Beskrivelse', 'avskrivning': 'Avskrivning', 'korrespondansepart': 'Korrespondansepart',
    'virksomhetsspesifikkeMetadata': 'Virksomhetsspesifikke metadata',
    'referanseTilJournalpost': 'Referanse til journalpost',
}
METRIC_LABELS = {
    'archive_count': 'Antall arkiv', 'archive_creator_count': 'Antall arkivskapere',
    'archive_part_count': 'Antall arkivdeler', 'archive_records': 'Arkivopplysninger',
    'archive_creator_records': 'Arkivskapere', 'archive_status_counts': 'Arkivstatus – fordeling',
    'archive_part_records': 'Arkivdelopplysninger', 'archive_part_status_counts': 'Arkivdelstatus – fordeling',
    'classification_system_count': 'Antall klassifikasjonssystemer', 'class_count': 'Antall klasser',
    'folder_count': 'Antall mapper', 'registration_count': 'Antall registreringer',
    'journalpost_count': 'Antall journalposter', 'document_description_count': 'Antall dokumentbeskrivelser',
    'document_object_count': 'Antall dokumentobjekter', 'files_total': 'Antall dokumentfiler',
    'puid_groups_total': 'Antall PUID-grupper', 'puid_preview': 'PUID-fordeling',
    'registration_without_document_description': 'Registreringer uten dokumentbeskrivelse',
    'without_object_count': 'Dokumentbeskrivelser uten dokumentobjekt',
    'without_object_with_system_id': 'Uten dokumentobjekt, med system-ID',
    'folder_without_content': 'Mapper uten undermapper eller registreringer',
    'without_subfolder_or_registration': 'Uten undermapper eller registreringer',
    'empty_class_count': 'Tomme klasser', 'folder_type_counts': 'Mappetyper – fordeling',
    'folder_status_counts': 'Saksstatus – fordeling', 'journal_status_counts': 'Journalstatus – fordeling',
    'journalpost_type_counts': 'Journalposttyper – fordeling', 'document_status_counts': 'Dokumentstatus – fordeling',
    'document_type_counts': 'Dokumenttyper – fordeling', 'document_medium_counts': 'Dokumentmedium – fordeling',
    'variant_format_counts': 'Variantformat – fordeling', 'format_counts': 'Oppgitte formater – fordeling',
    'format_details_counts': 'Formatdetaljer – fordeling', 'version_number_counts': 'Versjonsnumre – fordeling',
    'document_number_counts': 'Dokumentnumre – fordeling', 'relation_type_counts': 'Tilknytning – fordeling',
    'file_size_stats': 'Oppgitt filstørrelse – statistikk', 'file_size_buckets': 'Oppgitt filstørrelse – intervaller',
    'created_per_year': 'Opprettet – per år', 'journal_date_per_year': 'Journaldato – per år',
    'journalpost_journal_date_per_year': 'Journalposter – per journalår',
    'created_date_range': 'Opprettelsesdato – ytterdatoer', 'archived_date_range': 'Arkiveringsdato – ytterdatoer',
    'journal_date_range': 'Journaldato – ytterdatoer', 'change_date_range': 'Endringsdato – ytterdatoer',
    'change_count': 'Antall endringer', 'changes_per_year': 'Endringer per år',
    'correspondence_party_count': 'Antall korrespondanseparter', 'correspondence_party_type_counts': 'Korrespondanseparttyper – fordeling',
    'method_counts': 'Avskrivningsmåter – fordeling', 'writeoff_method_count': 'Antall avskrivningsmåter',
    'journalpost_with_method': 'Journalposter med avskrivningsmåte', 'reference_to_other_journalpost': 'Referanser til annen journalpost',
    'screening_count': 'Antall skjerminger', 'disposal_decision_count': 'Antall kassasjonsvedtak',
    'performed_disposal_count': 'Antall utførte kassasjoner', 'deletion_count': 'Antall slettinger',
    'conversion_count': 'Antall konverteringer', 'conversion_tool_counts': 'Konverteringsverktøy – fordeling',
    'converted_from_format_counts': 'Konvertert fra – fordeling', 'converted_to_format_counts': 'Konvertert til – fordeling',
    'journal_registration_count': 'Antall journalregistreringer', 'screened_journal_registration_count': 'Antall skjermede journalregistreringer',
    'main_document_count': 'Med hoveddokument', 'non_main_document_count': 'Uten hoveddokument',
    'status_counts': 'Statusfordeling', 'type_counts': 'Typefordeling', 'without_specialization': 'Uten spesialisering',
    'per_year': 'Fordeling per år', 'count': 'Antall', 'classes': 'Klasseposter', 'registrations': 'Registreringsposter',
    'empty_journalstatus': 'Tom journalstatus', 'deletion_type_counts': 'Slettingstyper – fordeling',
}

STATE_LABELS = {'value': 'Verdi', 'empty': 'Tom tekst', 'whitespace': 'Bare blanktegn',
                'nil': 'xsi:nil oppgitt', 'container': 'Understruktur', 'relation': 'Underobjekt',
                'missing': 'Ingen forekomst'}


class MetadataError(ValueError):
    pass


class MetadataCancelled(MetadataError):
    pass


def cancel_check(cancelled):
    if cancelled and cancelled():
        raise MetadataCancelled('Innlasting avbrutt')


def metric_label(test_id, metric):
    """Presentation only. The exact test and metric IDs remain available."""
    if metric == 'status_counts':
        return {'kdrs.c13': 'Saksstatus – fordeling', 'kdrs.c13_01': 'Saksstatus – fordeling',
                'kdrs.c23': 'Dokumentstatus – fordeling'}.get(test_id, 'Statusfordeling')
    if metric == 'type_counts':
        return {'kdrs.c13': 'Mappetyper – fordeling', 'kdrs.c14': 'Registreringstyper – fordeling'}.get(test_id, 'Typefordeling')
    return METRIC_LABELS.get(metric, LABELS.get(metric, metric))


def local(name):
    return name.rsplit('}', 1)[-1]


def namespace(name):
    return name[1:].split('}', 1)[0] if name.startswith('{') else ''


def qname(ns, name):
    return '{' + ns + '}' + name if ns else name


def encode_path(path):
    return json.dumps(path, ensure_ascii=False, separators=(',', ':'))


def path_labels(path, root_ns=None):
    if not path:
        return '', ''
    parts = []
    for typ, name in path:
        key = local(name)
        if typ == 'attribute':
            key = '@' + ('xsi:' if namespace(name) == XSI else '') + key
        elif typ == 'relation':
            key = '→ ' + key
        if root_ns is not None and namespace(name) not in ('', root_ns, XSI):
            key += ' [' + namespace(name) + ']'
        elif typ == 'element' and root_ns and not namespace(name):
            key += ' [uten namespace]'
        parts.append(key)
    typ, name = path[-1]
    label = LABELS.get(local(name), local(name)) if root_ns is None or namespace(name) == root_ns else local(name) + ' (utvidelse)' if typ == 'element' else local(name)
    if typ == 'attribute':
        label = 'Type / spesialisering' if name == XSI_TYPE else 'Attributt ' + parts[-1]
    elif typ == 'relation':
        label = 'Underobjekt: ' + local(name)
    elif len(path) > 1:
        label += ' (' + ' / '.join(parts[:-1]) + ')'
    return label, ' / '.join(parts)


@dataclass(frozen=True)
class Binding:
    work: Path
    uid: str
    job_id: str
    report_rel: str
    report_sha: str
    source_sha: str
    version: str
    job_sha: str
    manifest_rel: str
    manifest_sha: str
    parts: tuple


@dataclass(frozen=True)
class Index:
    binding: Binding
    relative: str
    sha: str
    signature: tuple
    owners: int
    facts: int
    fields: int
    ignored: int


def bind(snapshot, *, cancelled=None):
    """Exact A250 and Work owner; short/long Windows paths normalize at root.

    No A130 master is loaded: metadata observation is independent of the test
    catalogue. A complete A250 delivery-validation source hash is mandatory.
    """
    work = Path(snapshot.work)
    if a46._linked(work) or not work.is_dir():
        raise MetadataError('Valgt Work er utilgjengelig eller en lenke')
    work = work.resolve(strict=True)
    report = Path(snapshot.report_path).absolute()
    try:
        prefix = report.parents[3]
        rel = report.relative_to(prefix).as_posix()
        if ('..' in report.parts or a46._linked(prefix) or prefix.resolve(strict=True) != work):
            raise MetadataError('Valgt depotrapport ligger utenfor Work')
    except (IndexError, OSError, RuntimeError) as exc:
        raise MetadataError('Valgt depotrapport ligger utenfor Work') from exc
    bits = rel.split('/')
    job_id = str(getattr(snapshot, 'job_id', '') or '')
    if (len(bits) != 4 or bits[:2] != ['noark5_reports','depot_validation']
            or bits[-1] != 'depot_validation_report.json' or not job_id
            or not bits[2].startswith(job_id + '__') or not a46.SAFE_LEAF.fullmatch(bits[2])):
        raise MetadataError('Velg original depotrapport fra riktig jobb')
    job, job_hash = a46._read(a46.work_file(work, 'job.json'), cancelled=cancelled)
    props = job.get('job') or {}
    uid = job.get('job_uid')
    if (not isinstance(uid, str) or not uid or not isinstance(props, dict)
            or job.get('file_type') != 'dwm-work-job' or props.get('job_id') != job_id
            or props.get('job_uid', uid) != uid or getattr(snapshot, 'job_uid', '') not in ('', None, uid)):
        raise MetadataError('Valgt jobb og Work har forskjellig identitet')
    manifest_rel = '/'.join(bits[:-1]) + '/artifact_manifest.json'
    manifest, manifest_hash = a46._read(a46.work_file(work, manifest_rel), cancelled=cancelled)
    token = a46._source_token(manifest.get('source_extraction'))
    sources = {a46._source_token(props.get(k)) for k in ('source_extraction','source_root','source_unzipped')} - {''}
    if (manifest.get('schema_version') != 2 or manifest.get('job_uid') != uid
            or manifest.get('job_id') != job_id or manifest.get('operation_id') != 'build_noark5_depot_report'
            or manifest.get('run_id') != bits[2].split('__',1)[1] or not token or token not in sources):
        raise MetadataError('Depotrapportens jobb-/Source-/kjøringsidentitet samsvarer ikke')
    report_file = a46.work_file(work, rel)
    if report_file.stat().st_size > a46.MAX_JSON_BYTES:
        # Reuse the existing large-report projection rather than load a full
        # per-finding report into memory. It parses to EOF and hashes the bytes.
        from noark5_workflow.reporting.qa_depot_stream_v023_a17 import project_depot_report
        cancel_check(cancelled)
        document, report_hash = project_depot_report(report_file)
        cancel_check(cancelled)
    else:
        document, report_hash = a46._read(report_file, cancelled=cancelled)
    validation = document.get('delivery_validation') or {}
    expected = validation.get('source_sha256') if isinstance(validation, dict) else None
    if (document.get('report_type') != 'noark5_depot_validation' or not isinstance(validation, dict)
            or validation.get('complete') is not True or not a46.HEX.fullmatch(str(expected or ''))):
        raise MetadataError('Depotrapporten mangler fullført kildeattest for arkivstruktur.xml')
    parts = tuple((p.get('system_id'), p.get('title')) for p in a46.part_identities(document))
    return Binding(work, uid, job_id, rel, report_hash, expected, str(validation.get('version') or ''),
                   job_hash, manifest_rel, manifest_hash, parts)


def signature(path):
    s = path.stat()
    return s.st_size, s.st_mtime_ns, s.st_dev, s.st_ino


def _check_binding(binding, cancelled=None):
    for rel, digest in (('job.json', binding.job_sha), (binding.report_rel, binding.report_sha),
                        (binding.manifest_rel, binding.manifest_sha)):
        cancel_check(cancelled)
        if a46._digest(a46.work_file(binding.work, rel), cancelled) != digest:
            raise MetadataError('Jobb- eller rapportgrunnlaget ble endret under innlasting')


def _safe_folder(work):
    base = work
    for name in INDEX_DIR.split('/'):
        base = base / name
        if a46._linked(base) or (base.exists() and not base.is_dir()):
            raise MetadataError('Utrygg indeksmappe i Work')
        base.mkdir(exist_ok=True)
    return base


def _state(text, nil=False):
    if nil:
        return 'nil'
    if not text:
        return 'empty'
    return 'whitespace' if not text.strip() else 'value'


class _Reader:
    def __init__(self, source, cancelled):
        self.source, self.cancelled = source, cancelled
        self.digest, self.bytes = sha256(), 0

    def read(self, size=-1):
        cancel_check(self.cancelled)
        data = self.source.read(size)
        self.digest.update(data)
        self.bytes += len(data)
        return data


def project_xml(source, destination, expected, *, cancelled=None, progress=None, structure=None):
    """Streaming exact XML values; keep repeated fields and their owning object.

    All counts are observed, not requirements. Exclude mixed text of complex
    containers from scalar distributions, record the container occurrence.
    QNames stay exact (foreign extension namespaces never collapse together).
    Caller supplies a fresh staging database; no publication on failure.
    """
    from lxml import etree
    if structure is None:
        from .noark_object_browser_v027_a5 import EXPANDED_TAGS, EXPANDED_PARENTS
        structure = EXPANDED_TAGS, EXPANDED_PARENTS
    tags, parents = structure
    before = signature(source)
    stack, field_ids = [], {}
    owner_count = fact_count = ignored = 0
    root_ns = None
    with closing(sqlite3.connect(destination)) as conn:
        conn.executescript('''
            PRAGMA journal_mode=DELETE;
            CREATE TABLE owners(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, part INTEGER NOT NULL,
                native_id TEXT NOT NULL, line INTEGER NOT NULL, xml_tag TEXT NOT NULL, xsi_type TEXT NOT NULL);
            CREATE TABLE fields(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, path TEXT NOT NULL,
                label TEXT NOT NULL, display_path TEXT NOT NULL, search TEXT NOT NULL, UNIQUE(kind,path));
            CREATE TABLE facts(id INTEGER PRIMARY KEY, field INTEGER NOT NULL, owner INTEGER NOT NULL,
                state TEXT NOT NULL, value TEXT NOT NULL, line INTEGER NOT NULL);
        ''')

        def field(kind, path):
            key = kind, encode_path(path)
            ident = field_ids.get(key)
            if ident is None:
                label, display = path_labels(path, root_ns)
                ident = conn.execute('INSERT INTO fields(kind,path,label,display_path,search) VALUES (?,?,?,?,?)',
                                     (kind,key[1],label,display,(label+' '+display+' '+key[1]).casefold())).lastrowid
                field_ids[key] = ident
            return ident

        def fact(owner, path, state, value, line):
            nonlocal fact_count
            conn.execute('INSERT INTO facts(field,owner,state,value,line) VALUES (?,?,?,?,?)',
                         (field(owner['kind'], path),owner['id'],state,value,line))
            fact_count += 1

        with source.open('rb') as f:
            reader = _Reader(f, cancelled)
            try:
                for n, (event, elem) in enumerate(etree.iterparse(reader, events=('start','end'),
                        resolve_entities=False, load_dtd=False, no_network=True, huge_tree=False), 1):
                    if n % 4096 == 0:
                        cancel_check(cancelled)
                        if progress:
                            progress(owner_count, fact_count)
                    tag = elem.tag
                    if not isinstance(tag, str):
                        continue
                    if event == 'start':
                        if len(stack) >= MAX_DEPTH:
                            raise MetadataError('XML-hierarkiet overskrider sikker dybde')
                        if not stack:
                            if local(tag) != 'arkiv' or elem.getroottree().docinfo.doctype:
                                raise MetadataError('Forventer arkivstruktur.xml med <arkiv> uten DTD')
                            root_ns = namespace(tag)
                            # Include absent common and selected fields for each owner kind.
                            for kind, paths in SEEDS.items():
                                for p in (*COMMON, *paths):
                                    field(kind, tuple(('element',qname(root_ns,x)) for x in p.split('/')))
                                field(kind, (('attribute', XSI_TYPE),))
                            for child, allowed in parents.items():
                                for parent in allowed:
                                    if parent in KINDS:
                                        field(parent, (('relation', qname(root_ns,child)),))
                        parent_frame = stack[-1] if stack else None
                        if parent_frame:
                            parent_frame['children'] = True
                        owner = parent_frame['owner'] if parent_frame else None
                        kind = tags.get(local(tag)) if namespace(tag) == root_ns else None
                        direct_parent = parent_frame['self_owner'] if parent_frame else None
                        admissible = kind is not None and (direct_parent['kind'] if direct_parent else None) in parents.get(kind, ()) and (not stack or direct_parent is not None)
                        self_owner = None
                        if admissible:
                            owner_count += 1
                            if direct_parent:
                                fact(direct_parent, (('relation', tag),), 'relation', '', int(elem.sourceline or 0))
                            self_owner = {'id':owner_count,'kind':kind,
                                          'part':owner_count if kind=='arkivdel' else direct_parent['part'] if direct_parent else 0,
                                          'native_id':'','ids':0,'line':int(elem.sourceline or 0),
                                          'tag':tag,'type':str(elem.get(XSI_TYPE) or '')}
                            owner, path = self_owner, ()
                        else:
                            if kind:
                                ignored += 1
                            path = (*parent_frame['path'], ('element', tag)) if parent_frame else (('element',tag),)
                        frame = {'owner':owner,'self_owner':self_owner,'path':path,'tag':tag,
                                 'children':False,'line':int(elem.sourceline or 0)}
                        stack.append(frame)
                        if owner:
                            for attr, value in elem.attrib.items():
                                fact(owner, (*path, ('attribute',attr)), _state(value),value,frame['line'])
                    else:
                        frame = stack.pop()
                        if frame['tag'] != tag:
                            raise MetadataError('Uventet XML-avslutning')
                        owner = frame['owner']
                        if frame['self_owner']:
                            o = frame['self_owner']
                            conn.execute('INSERT INTO owners VALUES (?,?,?,?,?,?,?)',
                                         (o['id'],o['kind'],o['part'],o['native_id'] if o['ids']==1 else '',o['line'],o['tag'],o['type']))
                        elif owner:
                            if frame['children']:
                                fact(owner,frame['path'],'container','',frame['line'])
                            else:
                                # The XML parser returns character values, not original
                                # byte spelling of CDATA/entities/line endings.
                                text = str(elem.xpath('string(.)'))
                                fact(owner,frame['path'],_state(text, elem.get(XSI_NIL) in ('true','1')),text,frame['line'])
                                if frame['path'] == (('element',qname(root_ns,'systemID')),):
                                    owner['ids'] += 1
                                    owner['native_id'] = text.strip()
                        elem.clear()
                        parent_elem = elem.getparent()
                        if parent_elem is not None:
                            while elem.getprevious() is not None:
                                del parent_elem[0]
                    if n % 100000 == 0:
                        conn.commit()
                for _ in iter(lambda: reader.read(1024*1024), b''):
                    pass
            except etree.XMLSyntaxError as exc:
                raise MetadataError('Uleselig eller ufullstendig arkivstruktur.xml: ' + str(exc)) from exc
        if stack or root_ns is None or not owner_count or reader.bytes != before[0] or signature(source) != before:
            raise MetadataError('Source endret seg eller var ufullstendig under lesing')
        if reader.digest.hexdigest() != expected:
            raise MetadataError('Source SHA-256 samsvarer ikke med lagret A250-kildeattest')
        cancel_check(cancelled)
        conn.set_progress_handler(lambda: int(bool(cancelled and cancelled())), 10000)
        conn.executescript('''
            CREATE INDEX owner_kind_part ON owners(kind,part,id);
            CREATE INDEX owner_native ON owners(kind,native_id);
            CREATE INDEX facts_by_field_owner ON facts(field,owner);
            CREATE INDEX facts_by_owner_field ON facts(owner,field);
            CREATE INDEX fields_by_kind ON fields(kind,id);
        ''')
        conn.commit()
    return {'owners':owner_count,'facts':fact_count,'fields':len(field_ids),'ignored':ignored}


def _index_from_manifest(binding, path, *, cancelled=None):
    if a46._linked(path) or not path.is_file() or not re.fullmatch(r'[a-f0-9]{32}\.json',path.name):
        raise MetadataError('Ugyldig metadataindeksmanifest')
    relative = INDEX_DIR + '/' + path.with_suffix('.sqlite').name
    manifest, _ = a46._read(path,limit=128000,cancelled=cancelled)
    if (manifest.get('model_id') != MODEL or manifest.get('complete') is not True
            or manifest.get('job_uid') != binding.uid or manifest.get('source_sha256') != binding.source_sha
            or manifest.get('index') != relative):
        return None
    database = a46.work_file(binding.work, relative)
    sig = signature(database)
    digest = manifest.get('index_sha256')
    if not a46.HEX.fullmatch(str(digest or '')) or a46._digest(database,cancelled) != digest or signature(database) != sig:
        raise MetadataError('Lagret metadataindeks har endret SHA-256')
    counts = [manifest.get(k) for k in ('owners','facts','fields','ignored')]
    if any(type(n) is not int or n < 0 for n in counts):
        raise MetadataError('Ugyldige metadataindekstall')
    return Index(binding,relative,digest,sig,*counts)


def prepare_index(snapshot, *, cancelled=None, progress=None, resolver=None, structure=None):
    """Use a verified same-Source cache, or build on explicit workspace opening.

    Reusable only for the same job UID and attested XML bytes. No source read
    when using an existing cache, including when Source is disconnected.
    """
    binding = bind(snapshot, cancelled=cancelled)
    folder = _safe_folder(binding.work)
    for path in sorted(folder.glob('*.json')):
        cancel_check(cancelled)
        # Wrong job/source cache is not a candidate. An unreadable or damaged
        # matching cache is an explicit error, not silent historical fallback.
        index = _index_from_manifest(binding,path,cancelled=cancelled)
        if index:
            _check_binding(binding,cancelled)
            return index
    if resolver is None:
        from .ks_xml_evidence_v023_a19 import resolve_source_xml
        resolver = resolve_source_xml
    source = resolver(binding.work,'arkivstruktur.xml')
    if source is None or a46._linked(Path(source)) or not Path(source).is_file():
        raise MetadataError('Kilde mangler. Ingen verifisert metadataindeks for valgt rapport.')
    source = Path(source).resolve(strict=True)
    if source.is_relative_to(binding.work):
        raise MetadataError('Original XML skal ligge i registrert Source, ikke Work')
    fd, tmp = tempfile.mkstemp(prefix='.metadata-',suffix='.sqlite',dir=folder)
    os.close(fd)
    stage = Path(tmp)
    dest = folder / (uuid4().hex + '.sqlite')
    manifest = dest.with_suffix('.json')
    temporary_manifest = None
    try:
        stats = project_xml(source,stage,binding.source_sha,cancelled=cancelled,progress=progress,structure=structure)
        cancel_check(cancelled)
        digest = a46._digest(stage,cancelled)
        _check_binding(binding,cancelled)
        relative = INDEX_DIR + '/' + dest.name
        document = dict(model_id=MODEL,complete=True,job_uid=binding.uid,source_sha256=binding.source_sha,
                        original_report=binding.report_rel,original_report_sha256=binding.report_sha,
                        index=relative,index_sha256=digest,**stats)
        fd, raw = tempfile.mkstemp(prefix='.metadata-manifest-',suffix='.tmp',dir=folder)
        temporary_manifest = Path(raw)
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as stream:
            json.dump(document,stream,ensure_ascii=False,indent=2)
            stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        cancel_check(cancelled)
        os.replace(stage,dest)
        os.replace(temporary_manifest,manifest)
        return Index(binding,relative,digest,signature(dest),**stats)
    finally:
        stage.unlink(missing_ok=True)
        if temporary_manifest is not None:
            temporary_manifest.unlink(missing_ok=True)
        if dest.exists() and not manifest.exists():
            dest.unlink()


@contextmanager
def connection(index, cancelled=None):
    """Read-only, verify opened cache identity; no writes to evidence tables."""
    cancel_check(cancelled)
    database = a46.work_file(index.binding.work,index.relative)
    if signature(database) != index.signature:
        raise MetadataError('Metadataindeksen ble endret. Lukk og åpne på nytt.')
    with closing(sqlite3.connect(database.as_uri() + '?mode=ro',uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        conn.execute('PRAGMA temp_store=FILE')
        conn.set_progress_handler(lambda: int(bool(cancelled and cancelled())),10000)
        try:
            yield conn
        except sqlite3.OperationalError:
            cancel_check(cancelled)
            raise
    cancel_check(cancelled)
    if signature(database) != index.signature:
        raise MetadataError('Metadataindeksen ble endret under lesing')


def _part(conn, binding, part_id):
    if not part_id:
        return None
    if sum(ident == part_id for ident,_ in binding.parts) != 1:
        raise MetadataError('Arkivdel mangler entydig systemID i valgt depotrapport')
    matches = conn.execute('SELECT id FROM owners WHERE kind=? AND native_id=?',('arkivdel',part_id)).fetchall()
    if len(matches) != 1:
        raise MetadataError('Arkivdel mangler entydig systemID i kildeindeksen')
    return matches[0][0]


def _scope(conn,index,kind,part_id):
    if kind not in KINDS:
        raise MetadataError('Velg et av de åtte XML-objektnivåene')
    part = _part(conn,index.binding,part_id)
    return ('o.kind=?' + (' AND o.part=?' if part is not None else ''),
            (kind,part) if part is not None else (kind,))


def _page(page):
    if type(page) is not int or page < 0:
        raise MetadataError('Ugyldig side')
    return page * PAGE_SIZE


def field_page(index,kind,part_id='',*,search='',page=0,cancelled=None,reference=None):
    """All observed or seeded paths, no fallback to whole-extraction counts."""
    offset = _page(page)
    with connection(index,cancelled) as conn:
        scope,args = _scope(conn,index,kind,part_id)
        owners = conn.execute('SELECT count(*) FROM owners o WHERE '+scope,args).fetchone()[0]
        needle = search.casefold()
        where = 'kind=? AND instr(search,?)>0' if needle else 'kind=?'
        query_args = (kind,needle) if needle else (kind,)
        if needle and reference is not None and reference.version == index.binding.version:
            paths = reference.search_paths(kind,needle)
            if re.fullmatch(r'm[0-9]{1,3}', needle):
                # An M-ID query means the catalogue identity, not an
                # extension whose literal name happens to contain M053.
                where = ('kind=? AND path IN (' + ','.join('?' for _ in paths) + ')'
                         if paths else 'kind=? AND 0')
                query_args = (kind,*paths)
            elif paths:
                where = 'kind=? AND (instr(search,?)>0 OR path IN (' + ','.join('?' for _ in paths) + '))'
                query_args += paths
        count = conn.execute('SELECT count(*) FROM fields WHERE '+where,query_args).fetchone()[0]
        rows = conn.execute('SELECT id,label,display_path,path FROM fields WHERE '+where+
                            ' ORDER BY label COLLATE NOCASE,path LIMIT ? OFFSET ?',(*query_args,PAGE_SIZE,offset)).fetchall()
        results = []
        for ident,label,path,raw in rows:
            cancel_check(cancelled)
            occurrences,present,empty,whitespace,nil = conn.execute(
                'SELECT count(*),count(distinct f.owner),'
                "coalesce(sum(f.state='empty'),0),coalesce(sum(f.state='whitespace'),0),coalesce(sum(f.state='nil'),0) "
                'FROM facts f JOIN owners o ON o.id=f.owner WHERE f.field=? AND '+scope,(ident,*args)).fetchone()
            item = dict(id=ident,label=label,path=path,qualified_path=raw,occurrences=occurrences,
                        present=present,missing=owners-present,empty=empty,whitespace=whitespace,nil=nil)
            if reference is not None and reference.version == index.binding.version:
                lookup = reference.lookup(kind,raw)
                item.update(metadata_id=lookup.identifier,reference_state=lookup.state)
            results.append(item)
        return dict(total=count,owners=owners,page=page,rows=results)


def group_page(index,kind,field_id,part_id='',*,page=0,cancelled=None):
    """Exact grouped values, independently count occurrences and unique owners."""
    offset = _page(page)
    with connection(index,cancelled) as conn:
        scope,args = _scope(conn,index,kind,part_id)
        field = conn.execute('SELECT label,display_path,path FROM fields WHERE id=? AND kind=?',(field_id,kind)).fetchone()
        if field is None:
            raise MetadataError('Valgt egenskap tilhører ikke nivået')
        owners = conn.execute('SELECT count(*) FROM owners o WHERE '+scope,args).fetchone()[0]
        condition = ' FROM facts f JOIN owners o ON o.id=f.owner WHERE f.field=? AND '+scope
        params = (field_id,*args)
        occurrences,present = conn.execute('SELECT count(*),count(distinct f.owner)'+condition,params).fetchone()
        grouped = 'SELECT f.state,f.value,count(*) AS n,count(distinct f.owner) AS owners,min(f.id) AS sample'+condition+' GROUP BY f.state,f.value'
        count = conn.execute('SELECT count(*) FROM ('+grouped+')',params).fetchone()[0]
        rows = conn.execute('SELECT state,substr(value,1,8000),n,owners,sample,length(value) FROM ('+grouped+')'
                            +' ORDER BY n DESC,state,value LIMIT ? OFFSET ?',(*params,PAGE_SIZE,offset)).fetchall()
        return dict(label=field[0],path=field[1],qualified_path=field[2],owners=owners,occurrences=occurrences,
                    present=present,missing=owners-present,total=count,page=page,
                    rows=[dict(state=s,value=v,occurrences=n,owners=o,sample=sample,value_length=length)
                          for s,v,n,o,sample,length in rows])


def occurrence_page(index,kind,field_id,part_id='',*,state=None,value='',sample=None,page=0,cancelled=None):
    """Exact matching saved metadata occurrences or owners without the path."""
    offset = _page(page)
    with connection(index,cancelled) as conn:
        scope,args = _scope(conn,index,kind,part_id)
        if not conn.execute('SELECT 1 FROM fields WHERE id=? AND kind=?',(field_id,kind)).fetchone():
            raise MetadataError('Valgt egenskap tilhører ikke nivået')
        if state == 'missing':
            condition = ' FROM owners o WHERE '+scope+' AND NOT EXISTS (SELECT 1 FROM facts f WHERE f.owner=o.id AND f.field=?)'
            params = (*args,field_id)
            select = 'SELECT o.id,o.native_id,o.line,o.xsi_type,0,o.line,\'missing\',\'\''
            order = ' ORDER BY o.id'
        else:
            condition = ' FROM facts f JOIN owners o ON o.id=f.owner WHERE f.field=? AND '+scope
            params = (field_id,*args)
            if state is not None:
                if state not in STATE_LABELS or state == 'missing':
                    raise MetadataError('Ukjent verdigruppe')
                if sample is None:
                    condition += ' AND f.state=? AND f.value=?'
                    params += (state,value)
                else:
                    if type(sample) is not int or sample < 1:
                        raise MetadataError('Ugyldig verdiidentitet')
                    # Resolve exact full value within the same field and scope;
                    # do not group long values by their truncated previews.
                    if not conn.execute('SELECT 1'+condition+' AND f.id=? AND f.state=?',(*params,sample,state)).fetchone():
                        raise MetadataError('Valgt verdigruppe tilhører ikke omfanget')
                    condition += ' AND f.state=? AND f.value=(SELECT value FROM facts WHERE id=?)'
                    params += (state,sample)
            select = 'SELECT o.id,o.native_id,o.line,o.xsi_type,f.id,f.line,f.state,substr(f.value,1,8000)'
            order = ' ORDER BY o.id,f.id'
        count = conn.execute('SELECT count(*)'+condition,params).fetchone()[0]
        rows = conn.execute(select+condition+order+' LIMIT ? OFFSET ?',(*params,PAGE_SIZE,offset)).fetchall()
        keys = ('owner','system_id','owner_line','xsi_type','occurrence','line','state','value')
        return dict(total=count,page=page,rows=[dict(zip(keys,r)) for r in rows])
