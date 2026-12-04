"""Version-bound schema references over the existing A47 observation index.

A field reference is an exact namespace + owner kind + element path, not a
local-name guess. XSD declarations, registered standard values, delivery
conditions, observed counts and saved test outcomes are distinct layers.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import json
import re

from . import individual_analysis_v027_a46 as a46

ROOT = a46.ROOT
STANDARDS = Path('config/noark5/standards')
SCHEMA = STANDARDS / 'noark5_xsd_metadata_reference.json'
VERSIONS = ('3.1', '4.0', '5.0')
MODEL = 'dwm.noark5.xsd-metadata-reference.v1'
NS = 'http://www.arkivverket.no/standarder/noark5/arkivstruktur'
KINDS = a46.LEVEL_CODES[:-1]
STATES = {'mapped': 'XSD-koblet', 'unmapped': 'Ikke kartlagt i valgt XSD',
          'ambiguous': 'Flertydig kobling', 'structure': 'Struktur / attributt',
          'foreign': 'Annet namespace / utvidelse', 'unknown_version': 'Noark-versjon ukjent eller ikke støttet',
          'unavailable': 'Kataloggrunnlag utilgjengelig'}


@dataclass(frozen=True)
class MetadataReference:
    """Generic stable identity; different archive profiles may use other keys."""
    profile: str
    version: str
    identifier: str
    field_name: str
    owner: str
    path: tuple[str, ...]
    namespace: str
    source: str


@dataclass(frozen=True)
class Declaration:
    owner_type: str
    declared_in: str
    type_name: str
    path: tuple[str, ...]
    min_occurs: str
    max_occurs: str
    choice_in_context: bool


@dataclass(frozen=True)
class Lookup:
    state: str
    reference: MetadataReference | None = None
    declarations: tuple[Declaration, ...] = ()

    @property
    def identifier(self):
        return self.reference.identifier if self.reference else ''


def _read(root, relative):
    value, _ = a46._read(Path(root) / relative, limit=8*1024*1024)
    return value


def _qualify(path):
    return json.dumps([['element', '{'+NS+'}'+p] for p in path], ensure_ascii=False, separators=(',', ':'))


def _path(raw):
    """Decode the stored A47 path, retaining exact namespace and node kind."""
    try:
        parts = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(parts, (tuple, list)) or not parts:
            return 'unmapped', ()
        names = []
        for item in parts:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                return 'unmapped', ()
            kind, tag = item
            if not isinstance(tag, str):
                return 'unmapped', ()
            if kind != 'element':
                return 'structure', ()
            if not tag.startswith('{'+NS+'}'):
                return 'foreign', ()
            names.append(tag.split('}',1)[1])
        return 'mapped', tuple(names)
    except (ValueError, TypeError):
        return 'unmapped', ()


class SchemaReference:
    def __init__(self, version, document):
        if document.get('model') != MODEL or document.get('namespace') != NS:
            raise ValueError('Ukjent XSD-referansemodell')
        self.version = version
        self.source_repo = document['source_repository']
        self.commit = document['source_commit']
        item = document['versions'][version]
        if item['version'] != version:
            raise ValueError('XSD-versjon stemmer ikke')
        self.sources = item['sources']
        self.types = item['types']
        self.structures = item['structure']
        self.by_path = defaultdict(list)
        self.structural_paths = set()
        self._build()

    def _build(self):
        def lineage(typ):
            result = []
            while typ:
                if typ in result or typ not in self.structures:
                    raise ValueError('Ugyldig XSD-typearv')
                result.append(typ)
                typ = self.structures[typ][0]
            return result

        def walk(kind, concrete, typ, prefix, visited, choice):
            if typ in visited:
                return
            for declaring in lineage(typ):
                _, elements, own_choice = self.structures[declaring]
                for name, target, low, high in elements:
                    path = prefix + (name,)
                    possible_choice = bool(choice or own_choice)
                    if target.startswith('n5mdk:'):
                        meta_type = target.split(':',1)[1]
                        if meta_type not in self.types:
                            raise ValueError('Ukjent metadatatype: '+meta_type)
                        record = Declaration(concrete, declaring, meta_type, path, low, high, possible_choice)
                        if record not in self.by_path[(kind,path)]:
                            self.by_path[(kind,path)].append(record)
                    else:
                        self.structural_paths.add((kind,path))
                        # Child archival units are separate A47 owners, not
                        # metadata paths of the parent unit. anyType is opaque.
                        if target in self.structures and target not in KINDS:
                            walk(kind, concrete, target, path, (*visited,typ), possible_choice)
        for kind in KINDS:
            for concrete in self.structures:
                if kind in lineage(concrete):
                    walk(kind,concrete,concrete,(),(),False)

    def lookup(self, kind, raw):
        state, path = _path(raw)
        if state != 'mapped':
            return Lookup(state)
        declarations = tuple(self.by_path.get((kind,path),()))
        if not declarations:
            return Lookup('structure' if (kind,path) in self.structural_paths else 'unmapped')
        ids = {self.types[d.type_name][0] for d in declarations}
        if len(ids) != 1:
            return Lookup('ambiguous', declarations=declarations)
        mid = next(iter(ids))
        return Lookup('mapped', MetadataReference('noark5',self.version,mid,path[-1],kind,path,NS,
                      self.sources['metadatakatalog']['path']), declarations)

    def search_paths(self, kind, needle):
        needle = needle.casefold()
        if not needle:
            return ()
        # Only exact qualified paths can be searched by M-ID; foreign names
        # and unrelated fields with identical local names never match.
        return tuple(_qualify(path) for (owner,path), ds in self.by_path.items()
                     if owner == kind and len({self.types[d.type_name][0] for d in ds}) == 1
                     and needle in self.types[ds[0].type_name][0].casefold())

    def type_rows(self):
        return tuple(sorted(((v[0],k,v[1],tuple(tuple(f) for f in v[2])) for k,v in self.types.items()),
                            key=lambda x:(x[0],x[1])))

    def paths_for_type(self, type_name):
        return tuple(sorted((owner,'/'.join(path)) for (owner,path), ds in self.by_path.items()
                            if any(d.type_name==type_name for d in ds)))


@lru_cache(maxsize=8)
def schema_reference(version, root=ROOT):
    if version not in VERSIONS:
        return None
    return SchemaReference(version, _read(root,SCHEMA))


def _exact_standard(values, state, value, complete=True):
    if not values:
        return 'Ikke registrert'
    if state != 'value':
        return 'Ikke tekstverdi'
    if not complete:
        return 'Forkortet – ikke sammenlignet'
    return 'I listen' if value in values else 'Ikke i listen'


class ReferenceContext:
    """Join existing reference registers without rewriting their authority."""
    def __init__(self, version, *, root=ROOT, report=None, report_ref='', report_sha='', evidence_note=''):
        self.version = version
        self.schema = schema_reference(version, root)
        self.warnings = []
        self.report_ref, self.report_sha = report_ref, report_sha
        self.evidence_note = evidence_note
        self.standard = {}; self.metadata = {}; self.requirements = (); self.delivery = {}; self.delivery_source = {}
        self.links = defaultdict(list); self.candidates = defaultdict(set); self.saved = {}
        if not self.schema:
            return
        def optional(relative):
            try:
                return _read(root,relative)
            except (OSError, ValueError) as exc:
                self.warnings.append(str(relative)+': '+str(exc))
                return {}
        std = optional(STANDARDS/'noark5_standard_values.json').get('versions',{}).get(version,{})
        self.standard_source = std.get('source',{})
        self.standard = std.get('value_sets',{})
        m = optional(STANDARDS/'metadata'/f'{version}.json')
        if m.get('noark_version') == version:
            self.metadata = { (x.get('metadata_id'),x.get('name')):x for x in m.get('metadata',[]) if isinstance(x,dict)}
        req = optional(STANDARDS/'requirements'/f'{version}.json')
        if req.get('noark_version') == version:
            self.requirements = tuple(x for x in req.get('requirements',[]) if isinstance(x,dict) and x.get('noark_version')==version)
        delivery = optional(STANDARDS/'delivery_value_conditions_v023_a10.json').get('versions',{}).get(version,{})
        self.delivery_source = delivery.get('source',{})
        self.delivery = {(x.get('metadata_id'),x.get('xml_field')):x for x in delivery.get('rules',[]) if isinstance(x,dict)}
        catalog = optional(Path('config/noark5/tests/xpath_catalog_2026_05_26.json'))
        tests = catalog.get('tests',[])
        # Explicit standard-value checks are stronger than a text candidate,
        # but neither proves the underlying normative obligation implemented.
        names = set(self.schema.types)
        for test in tests:
            tid = test.get('test_id')
            if not tid or version not in test.get('noark_versions',[]) or test.get('status')!='active':
                continue
            for check in test.get('standard_value_checks',[]):
                if version not in check.get('versions',[]):
                    continue
                key = check.get('value_set_id','')
                if key in self.standard:
                    self.links[key].append((tid,check.get('metric_id',''),check.get('id','')))
            if test.get('source_xml') == 'arkivstruktur.xml':
                # Conservative word-boundary tokens in execution expressions;
                # explicitly presented only as candidates, not context coverage.
                text = json.dumps(test.get('execution',{}),ensure_ascii=False)
                for name in names & set(re.findall(r'[A-Za-z_][A-Za-z0-9_]*',text)):
                    self.candidates[name].add(tid)
        if report is not None:
            for row in (report.get('technical_validation') or {}).get('tests',[]):
                if isinstance(row,dict) and row.get('test_id'):
                    self.saved.setdefault(row['test_id'],[]).append(str(row.get('status') or 'ukjent'))

    def lookup(self, kind, raw):
        return self.schema.lookup(kind,raw) if self.schema else Lookup('unknown_version')

    def search_paths(self, kind, needle):
        return self.schema.search_paths(kind,needle) if self.schema else ()

    def value_set(self, mid, name):
        # Exact ID + type name, never a fallback to another version.
        key = mid+'_'+name
        row = self.standard.get(key,{})
        if row.get('metadata_id') != mid:
            return {}
        return row

    def relations(self, lookup, state, value, complete=True):
        if not lookup.reference:
            return 'Ikke koblet', 'Ikke koblet'
        mid,name = lookup.reference.identifier,lookup.reference.field_name
        # A field whose XSD type name differs from its element name, e.g.
        # presedensStatus v3.1, must use the type identity of the declaration.
        types = {d.type_name for d in lookup.declarations}
        if len(types)!=1:
            return 'Flertydig type', 'Flertydig type'
        name = next(iter(types))
        std = self.value_set(mid,name).get('values',[])
        rules = self.delivery.get((mid,lookup.reference.field_name),{})
        return _exact_standard(std,state,value,complete), _exact_standard(rules.get('delivery_values',[]),state,value,complete)

    def _test_status(self, test_id):
        values = self.saved.get(test_id,[])
        if len(values) == 1:
            return 'Lagret A250-status: '+values[0]
        if len(values) > 1:
            return 'Flere statusrader i A250 – ikke entydig'
        return 'Ingen entydig lagret status'

    def type_detail(self, mid, name):
        if not self.schema or name not in self.schema.types or self.schema.types[name][0] != mid:
            return 'Ingen entydig referanse.'
        _, base, facets = self.schema.types[name]
        lines = [f'{mid} – {name} | Noark 5 {self.version}', 'XSD-datatype: '+base,
                 'XSD-fasetter (direkte deklarert): '+('; '.join(f'{k}={v}' for k,v in facets) or 'Ingen i denne projeksjonen')]
        if base in self.schema.types:
            lines.append('Basetype '+base+': '+'; '.join(f'{k}={v}' for k,v in self.schema.types[base][2]))
        source = self.schema.sources['metadatakatalog']
        lines += ['Kilde: '+self.schema.source_repo+'/'+source['path'], 'Commit: '+self.schema.commit,
                  'Git-blob: '+source['git_blob']]
        registry = self.metadata.get((mid,name),{})
        if registry:
            lines += ['', 'Eksisterende katalogregister (separat fra XSD):', str(registry.get('source_location') or registry.get('source_id') or ''),
                      'Verifikasjonsstatus: '+str(registry.get('verification_status') or 'ukjent')]
            for k,v in (registry.get('normative_properties') or {}).items():
                lines.append(k+': '+(', '.join(map(str,v)) if isinstance(v,list) else str(v)))
        std = self.value_set(mid,name)
        if std:
            lines += ['', 'Registrerte standardverdier ('+str(std.get('value_set_role') or 'rolle ukjent')+'):',
                      *map(str,std.get('values',[])), 'Kilde: '+str(self.standard_source.get('title') or 'standardverdiregister')]
            xsd_values = [v for k,v in facets if k=='enumeration']
            if xsd_values and set(xsd_values)!=set(std.get('values',[])):
                lines.append('QA: XSD-enumerasjon og registrert standardverdiliste er forskjellige. Ingen harmonisering foretatt.')
        else:
            lines += ['', 'Standardverdiliste: ikke registrert i valgt versjon.']
        rules = [x for (i,_),x in self.delivery.items() if i==mid]
        for rule in rules:
            lines += ['', 'Registrert avleveringsbetingelse (ikke ny kontroll):', *map(str,rule.get('delivery_values',[])),
                      str(rule.get('applies_to') or ''), 'Kilde: '+str(self.delivery_source.get('file') or '')+' side '+str(rule.get('page') or ''),
                      'Kilde-SHA-256: '+str(self.delivery_source.get('sha256') or ''),
                      'Kildestatus: '+str(self.delivery_source.get('source_status') or 'ukjent')]
        key=mid+'_'+name
        lines += ['', 'Katalogens eksplisitte standardverdikoblinger:']
        lines += [f'{t} / {metric} / {cid} – {self._test_status(t)}' for t,metric,cid in self.links.get(key,[])] or ['Ingen registrert']
        lines += ['Feltkandidater (ikke verifisert kravdekning): '+(', '.join(sorted(self.candidates.get(name,()))) or 'Ingen'),
                  'Observerte verdier eller OK teststatus er ikke i seg selv normativ samsvarsvurdering.']
        if self.warnings:
            lines += ['','Utilgjengelige registre:',*self.warnings]
        return '\n'.join(lines)

    def field_detail(self, lookup):
        if not lookup.reference:
            return STATES.get(lookup.state,lookup.state)+' – ingen M-ID utledet.'
        ref = lookup.reference
        lines = [f'{ref.identifier} | {ref.owner} / '+ '/'.join(ref.path),
                 'Mulig XSD-kontekst (ikke bevis for at alle eiere tilhører spesialiseringen):']
        for d in lookup.declarations:
            lines.append(f'{d.owner_type}, deklarert i {d.declared_in}: {d.min_occurs}..{d.max_occurs} lokalt'+
                         ('; valgstruktur i konteksten' if d.choice_in_context else ''))
        lines += ['Lokale min/max-verdier gjelder deklarasjonen, ikke alle eiere eller hele foreldrekjeden.',
                  'Strukturkilde: '+self.schema.sources['arkivstruktur']['path'],
                  'Git-blob: '+self.schema.sources['arkivstruktur']['git_blob'],'']
        for typ in sorted({d.type_name for d in lookup.declarations}):
            lines.append(self.type_detail(ref.identifier,typ))
        return '\n'.join(lines)

    def requirement_rows(self):
        rows=[]
        for r in self.requirements:
            testable=(r.get('extract_validation') or {}).get('directly_testable_from_extract')
            implemented=(r.get('extract_validation') or {}).get('implemented_as_dwm_control')
            status = ('Ikke direkte testbart fra uttrekk' if testable is False else
                      'Ikke implementert ifølge register' if implemented is False else
                      'Implementert ifølge register – resultat ikke verifisert her' if implemented is True else
                      'Kravkobling ikke dokumentert')
            rows.append((str(r.get('requirement_id') or ''),str(r.get('related_metadata_id') or ''),str(r.get('subject') or ''),status,r))
        return rows


def for_index(index, *, cancelled=None):
    """Read exact A250 snapshot only; no recomputation, no latest-run substitution."""
    from . import metadata_distribution_v027_a47 as a47
    binding=index.binding
    report=None; note=''
    try:
        a47.cancel_check(cancelled)
        path=a46.work_file(binding.work,binding.report_rel)
        if path.stat().st_size>a46.MAX_JSON_BYTES:
            from noark5_workflow.reporting.qa_depot_stream_v023_a17 import project_depot_report
            report,digest=project_depot_report(path)
            if digest!=binding.report_sha:
                raise ValueError('Depotrapporten er endret')
        else:
            report,_=a46._read(path,expected=binding.report_sha,cancelled=cancelled)
        a47.cancel_check(cancelled)
        validation=report.get('delivery_validation') or {}
        if (validation.get('complete') is not True or validation.get('source_sha256')!=binding.source_sha
                or str(validation.get('version') or '')!=binding.version):
            raise ValueError('Lagret kildeattest stemmer ikke med metadataindeksen')
    except (OSError, ValueError, ImportError) as exc:
        a47.cancel_check(cancelled)
        report=None; note='Lagret teststatus utilgjengelig: '+str(exc)
    return ReferenceContext(binding.version,report=report,report_ref=binding.report_rel,report_sha=binding.report_sha,evidence_note=note)
