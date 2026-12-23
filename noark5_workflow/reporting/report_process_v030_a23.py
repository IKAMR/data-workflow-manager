"""Explicit frozen report preparation and recipient publication over A12/A32.

No new validation or approval registry. Prepared files are private drafts.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
import json
import re
import shutil
import tempfile

from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic
from . import professional_report_v027_a32 as professional
from . import qa_complete_report_v023_a13 as complete
from .report_cleanup_v032_a23 import dispose_private_tree

MODEL = 'dwm.report-process.v030-a23.v1'
REPORT_SCOPE = complete.REPORT_SCOPE
RECIPIENTS = {'ks': 'Arkiveier / arkivskaper', 'depot': 'Depot', 'internal': 'Komplett intern pakke'}
OWNER_VIEW = 'a23-owner-content-control'
OWNER_TYPES = {'question': 'Spørsmål til arkiveier', 'answer': 'Svar fra arkiveier',
               'confirmation': 'Bekreftelse fra arkiveier'}

def clean_text(value, label, *, required=False, limit=5000):
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError('Ugyldig eller manglende ' + label)
    return value.strip()

def system_description_key(profile):
    profile=clean_text(profile,'systemprofil',required=True,limit=250)
    return 'a6/system_description/'+sha256(profile.casefold().encode('utf-8')).hexdigest()


def system_profile_payload(description, name='', vendor=''):
    return {'description':clean_text(description,'systembeskrivelse',required=True),
            'name':clean_text(name,'systemnavn',limit=250),
            'vendor':clean_text(vendor,'leverandør',limit=250)}


def read_system_profile(value):
    if not isinstance(value,str):
        raise ValueError('Ugyldig lagret systemprofil')
    try:
        data=json.loads(value)
    except (ValueError,TypeError):
        data=None
    if isinstance(data,dict) and data.get('model')=='dwm.report-system-profile.v1':
        return system_profile_payload(data.get('description',''),data.get('name',''),data.get('vendor',''))
    # Existing a6 QSettings strings are not blindly migrated.
    return system_profile_payload(value)


def _json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')

def _file(root, rel):
    if not isinstance(rel, str):
        raise ValueError('Ugyldig rapportsti')
    p = PurePosixPath(rel)
    if p.is_absolute() or '\\' in rel or ':' in rel or any(x in ('..', '.') for x in rel.split('/')):
        raise ValueError('Utrygg rapportsti')
    candidate = root.joinpath(*p.parts)
    for x in (candidate, *candidate.parents):
        if x == root:
            break
        if x.is_symlink() or getattr(x,'is_junction',lambda:False)():
            raise ValueError('Lenker kan ikke inngå i rapportpakken')
    if not candidate.is_file() or not candidate.resolve().is_relative_to(root.resolve()):
        raise ValueError('Rapportfil mangler eller er utenfor pakken')
    return candidate

def _fingerprint(path):
    return {'sha256': complete._hash_file(path), 'bytes': path.stat().st_size}

def _inventory(root):
    return {p.relative_to(root).as_posix(): _fingerprint(_file(root,p.relative_to(root).as_posix()))
            for p in sorted(root.rglob('*')) if p.is_file() or p.is_symlink()}

def professional_context_files():
    from .report_context_v031_a25 import ANNEXES
    return ANNEXES.keys()

def _belongs(rel, scope):
    return rel in {scope+'-rapport-utkast.html',scope+'-rapport-utkast.pdf',scope+'-rapport-utkast.docx',scope+'-rapport-utkast.odt',scope+'-funn.csv',scope+'-funn.jsonl',
                   scope+'-faglige-vurderinger.html',scope+'-faglige-vurderinger.csv',scope+'-faglige-vurderinger.jsonl'} or bool(
                       re.fullmatch(scope+r'-(?:detaljer|faglige-sider)/side-[0-9]{6,}\.html',rel)) or (
                       rel in {n.replace('depot-',scope+'-',1) for n in professional_context_files()})

def _final_recipient_files(inventory, scope):
    return {rel: value for rel, value in inventory.items() if _belongs(rel, scope)}


def _verify_final_package(folder, recipient, inventory, manifest):
    """Validate the exact final membership, not only the outer manifest."""
    if manifest.get('published_files') != {k:v for k,v in inventory.items() if k!='evidensmanifest.json'}:
        raise ValueError('Endelig rapportmanifest samsvarer ikke med filene')
    from .report_assessment_text_v032_a31 import verify_manifest as verify_assessment_text
    verify_assessment_text(manifest)
    if recipient == REPORT_SCOPE:
        shared = {'index.html','rapportgrunnlag.json','evidensmanifest.json'}
        if any(rel not in shared and not _belongs(rel,REPORT_SCOPE) for rel in inventory):
            raise ValueError('Uventet fil i faglig rapportpakke')
        if REPORT_SCOPE+'-rapport-utkast.html' not in inventory:
            raise ValueError('Hovedrapport mangler')
        if 'report_letter_context' in manifest or 'report_letter_context_sha256' in manifest:
            from app.report_letter_v032_a29 import verify_manifest
            verify_manifest(manifest)
        if 'report_delivery_relations' in manifest or 'report_delivery_relations_sha256' in manifest:
            from app.report_delivery_relations_v032_a28 import verify_manifest
            verify_manifest(manifest)
        if 'report_text_resources' in manifest:
            from app.report_text_resources_v032_a25 import verify_frozen
            verify_frozen(manifest['report_text_resources'])
        if 'report_text_resolution' in manifest:
            from app.report_text_resolution_v032_a26 import verify_resolved
            verify_resolved(manifest['report_text_resolution'],manifest['report_text_resources'],manifest)
        if 'report_layout' in manifest:
            from app.report_layout_v032_a27 import verify_manifest
            verify_manifest(manifest)
        if 'report_front_page' in manifest and manifest['report_front_page'] not in ('standard','summary','letter'):
            raise ValueError('Ugyldig rapportforside.')
        # Additive metadata for newly generated reports; old exports remain readable.
        if 'report_annex_layout' in manifest:
            from .report_annex_layout_v032_a24 import annex_layout
            modules=manifest.get('report_modules',{})
            formats=[ext for ext in ('pdf','docx','odt') if REPORT_SCOPE+'-rapport-utkast.'+ext in inventory]
            expected=annex_layout(inventory,REPORT_SCOPE,formats,
                pdf_full_findings=modules.get('pdf_full_findings',False),
                editable_full_findings=modules.get('editable_full_findings',False))
            if expected != manifest['report_annex_layout'] or expected['complete_register'] not in inventory:
                raise ValueError('Vedleggsoversikt samsvarer ikke med rapportpakken')
            if 'report_profile' in manifest:
                selected=manifest['report_profile']['effective']['annexes']
                if set(selected) != set(expected['html']):
                    raise ValueError('Genererte vedlegg samsvarer ikke med valgt rapportprofil')
    elif recipient != 'internal':
        if any(not _belongs(rel,recipient) for rel in inventory if rel!='evidensmanifest.json'):
            raise ValueError('Rapportpakken inneholder filer utenfor valgt mottaker')
    else:
        internal_names={'index.html','rapportgrunnlag.json','evidensmanifest.json','ks-delingsoversikt.json','depot-delingsoversikt.json'}
        if any(rel not in internal_names and not any(_belongs(rel,s) for s in ('ks','depot')) for rel in inventory):
            raise ValueError('Uventet fil i intern rapportpakke')
        for scope in ('ks','depot'):
            guide=json.loads(_file(folder,scope+'-delingsoversikt.json').read_text(encoding='utf-8'))
            if (guide.get('recipient')!=scope or guide.get('automatic_disclosure') is not False
                    or guide.get('report_identity')!=manifest.get('report_identity')
                    or guide.get('recipient_files')!=_final_recipient_files(inventory,scope)):
                raise ValueError('Endelig delingsoversikt samsvarer ikke med mottakerfilene')


def _refresh_guides(folder, identity=None, *, required=True):
    inventory=_inventory(folder)
    for scope in ('ks','depot'):
        name=scope+'-delingsoversikt.json'
        if not required and not (folder/name).is_file():continue
        path=_file(folder,name)
        guide=json.loads(path.read_text(encoding='utf-8'))
        guide['recipient_files']=_final_recipient_files(inventory,scope)
        if identity is not None:guide['report_identity']=identity
        _json(path,guide)


def report_target_suggestion(work, joblist=None):
    """Suggest the canonical sibling or an existing parent; validate before staging."""
    from app.report_context_v032_a21 import repository_report_parent
    work=Path(work).resolve()
    canonical=repository_report_parent(work)
    if canonical is not None:
        return canonical
    if joblist:
        parent=Path(joblist).resolve().parent
        if parent.name.casefold()=='jobblister':
            parent=parent.parent
        reports=parent/'Reports'
        if reports.is_dir() and not reports.is_symlink():
            return reports
        if parent.is_dir():
            return parent
    reports=work.parent/'Reports'
    return reports if reports.is_dir() and not reports.is_symlink() else work.parent

def ensure_report_target_parent(work, target):
    """Create only the canonical sibling directory, after the existing guard.
    A custom directory must already exist. Do not create inside Work/Source.
    """
    from app.report_context_v032_a21 import repository_report_parent
    root=Path(work).resolve(strict=True)
    dest=Path(target)
    if not dest.is_absolute():
        raise ValueError('Velg en absolutt målmappe.')
    base=dest.parent
    if any(p.is_symlink() or getattr(p,'is_junction',lambda:False)() for p in (base,base.parent)):
        raise ValueError('Rapportmappen kan ikke være lenke.')
    # The Windows temporary directory (and a user-selected destination)
    # can use an 8.3 spelling while the Work root is already resolved.
    # Check raw link/junction paths above, then compare canonical names.
    base=base.resolve(strict=False)
    dest=base/dest.name
    if not base.exists():
        canonical=repository_report_parent(root)
        if canonical is None or base != canonical or not base.parent.is_dir():
            raise ValueError('Velg en eksisterende målmappe eller standard rapportmappe.')
        # Check the prospective directory itself before creating any bytes.
        complete._safe_destination(root,base)
        try:
            base.mkdir()
        except FileExistsError:
            if not base.is_dir() or base.is_symlink() or getattr(base,'is_junction',lambda:False)():
                raise ValueError('Rapportmappen ble endret under klargjøring.')
    return complete._safe_destination(root,dest)


def check_delivery_revision(work, digest):
    if not digest:return
    from app.report_context_v032_a21 import METADATA_REL
    if not isinstance(digest,str) or not re.fullmatch(r'[0-9a-f]{64}',digest):
        raise ValueError('Ugyldig leveransemetadataavtrykk.')
    path=professional._safe_file(work,METADATA_REL)
    if complete._hash_file(path)!=digest:
        raise ValueError('Leveransemetadata er endret. Åpne rapportprosessen på nytt.')


@dataclass
class PreparedReport:
    stage: Path
    folder: Path
    target: Path
    work: Path
    snapshot: dict
    index: dict
    selection: professional.Selection
    recipient: str
    files: dict
    entry: str
    published: bool = False
    cleanup_pending: bool = False
    _disposal_requested: bool = False

    def verify(self, cancelled=None):
        complete._check_cancel(cancelled)
        if self.published or _inventory(self.folder) != self.files:
            raise ValueError('Forhåndsvisningens filer er endret eller allerede eksportert')
        catalog=professional.load_catalog(self.work,self.snapshot,self.index,cancelled=cancelled)
        manifest=json.loads((self.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        _verify_final_package(self.folder,self.recipient,self.files,manifest)
        delivery=manifest.get('report_delivery_metadata_sha256','')
        if delivery:check_delivery_revision(self.work,delivery)
        if 'report_delivery_relations' in manifest:
            from app import report_delivery_relations_v032_a28 as relations
            if relations.load(self.work,self.index)!=manifest['report_delivery_relations']:
                raise ValueError('Leveransekonteksten er endret. Lag ny forhåndsvisning.')
        for rel,digest in manifest.get('report_statistics_sources',{}).items():
            complete._check_cancel(cancelled)
            if complete._hash_file(professional._safe_file(self.work,rel))!=digest:
                raise ValueError('Rapportens statistikkgrunnlag er endret. Lag ny forhåndsvisning.')
        if catalog.revision != self.selection.revision:
            raise ValueError('Faglig grunnlag er endret. Lag ny forhåndsvisning.')

    def publish(self, *, cancelled=None):
        """Move the exact preview directory, never re-render or overwrite."""
        def check_publication():
            self.verify(cancelled)
            complete._safe_destination(self.work,self.target)
            complete._check_cancel(cancelled)
        publish_atomic(self.folder, self.target, replace_existing=False,
                       before_attempt=check_publication)
        self.published=True
        # The verified folder has moved; only its former private container
        # can now be disposed. A locked residual cannot undo publication.
        self.close()
        return self.target

    def close(self):
        # Only the unique stage created by prepare_report is cleaned.
        if not self._disposal_requested:
            self._disposal_requested=True
            self.cleanup_pending=not dispose_private_tree(self.stage)
        return not self.cleanup_pending

def prepare_report(work,snapshot,index,target,*,selection,recipient=REPORT_SCOPE,
                   depot_name='',recipient_name='',header='medium',cancelled=None,progress=None,formats=(),pdf_full_findings=False,system_description='',local_system_history='',system_profile='',system_name='',system_vendor='',logo_path='',logo_data=b'',compact_logo_data=b'',presentation=None,editable_full_findings=False,archive_creator='',archive_owner='',reviewer='',system_version='',delivery_metadata_sha256='',text_resources=(),summary_front_page=False,text_decisions=(),report_created_at=None,report_layout=None,delivery_relations=None,letter_context=None,assessment_text=None,**options):
    from . import report_assessment_text_v032_a31 as assessment_options
    assessment_text=assessment_options.validate(assessment_text)
    unified = recipient == REPORT_SCOPE
    if recipient not in (*RECIPIENTS,REPORT_SCOPE):
        raise ValueError('Ukjent rapportmodus')
    if type(summary_front_page) is not bool or (not unified and (summary_front_page or text_resources or text_decisions or report_created_at is not None or report_layout is not None or delivery_relations is not None or letter_context is not None)):
        raise ValueError('Kort sammendrag og standardtekster krever faglig rapport.')
    if header not in ('small','medium','full'):
        raise ValueError('Ugyldig rapportheader')
    system_description=clean_text(system_description,'systembeskrivelse',limit=5000)
    local_system_history=clean_text(local_system_history,'lokal systemhistorikk',limit=5000)
    system_profile=clean_text(system_profile,'systemprofil',limit=250)
    system_name=clean_text(system_name,'systemnavn',limit=250)
    system_version=clean_text(system_version,'systemversjon',limit=250)
    system_vendor=clean_text(system_vendor,'systemleverandør',limit=250)
    depot_name=clean_text(depot_name,'depotnavn',limit=250)
    recipient_name=clean_text(recipient_name,'mottakernavn',limit=250)
    actors = {k: clean_text(v,k,limit=250) for k,v in
              (('archive_creator',archive_creator),('archive_owner',archive_owner),('depot',depot_name),('reviewer',reviewer))}
    formats = tuple(formats)
    if not set(formats) <= {'pdf','docx','odt'} or len(set(formats)) != len(formats):
        raise ValueError('Ugyldig rapportformat.')
    if 'odt' in formats:
        from .report_odt_v032_a8 import libreoffice_executable
        if not libreoffice_executable():
            raise ValueError('ODT krever LibreOffice. Fjern ODT-valget eller angi DWM_LIBREOFFICE.')
    if pdf_full_findings and 'pdf' not in formats or editable_full_findings and not set(formats)&{'docx','odt'}:
        raise ValueError('Vedlegg E krever valgt dokumentformat.')
    from .report_composition_v032_a8 import logo_png, normalize_logo, logo_html, identity_banner, report_counts, restpoint_html, MODULES, DETAIL_MODULES
    details=frozenset(options.get("detail_modules",DETAIL_MODULES))
    if not details <= DETAIL_MODULES.keys():raise ValueError("Ukjent rapportmodul")
    options["detail_modules"]=details
    if logo_path and logo_data:raise ValueError("Velg én logokilde.")
    logo=normalize_logo(logo_data) if logo_data else logo_png(logo_path)
    compact_logo=normalize_logo(compact_logo_data)
    if presentation is not None:
        from app.report_profiles_v032_a12 import validate_presentation
        presentation=validate_presentation(presentation,recipient)
        effective=presentation['effective']
        if (effective['header']!=header or set(effective['sections'])!=set(options.get('sections',complete.SECTION_IDS)) or
            set(effective['detail_modules'])!=set(details) or set(effective['formats'])!=set(formats) or
            effective['pdf_full_findings']!=bool(pdf_full_findings) or
            effective['editable_full_findings']!=bool(editable_full_findings and set(formats)&{'docx','odt'})):
            raise ValueError('Effektive rapportvalg samsvarer ikke med profilavtrykket.')
        if 'layout' in effective:
            if report_layout is not None and report_layout!=effective['layout']:
                raise ValueError('Rapportoppsett samsvarer ikke med profilavtrykket.')
            report_layout=effective['layout']
        options['annexes_selected']=effective['annexes']
        # Record actual logo hashes separately, including job overrides.
        presentation['effective_logo_sha256']=sha256(logo).hexdigest() if logo else ''
        presentation['effective_compact_logo_sha256']=sha256(compact_logo).hexdigest() if compact_logo else ''
        wide_hash,compact_hash=presentation['wide_sha256'],presentation['compact_sha256']
        style=effective['logo_style']
        expected_logo=(compact_hash or wide_hash) if style=='compact' else (wide_hash or compact_hash) if style=='wide' else ''
        expected_compact=compact_hash if style!='none' else ''
        if presentation['effective_logo_sha256']!=expected_logo or presentation['effective_compact_logo_sha256']!=expected_compact:
            presentation['modified']=True
    root,_=complete._check_binding(work,snapshot,index)
    check_delivery_revision(root,delivery_metadata_sha256)
    from app import report_delivery_relations_v032_a28 as relations
    if delivery_relations is not None:
        delivery_relations=relations.validate_record(delivery_relations,index)
        if delivery_relations!=relations.load(root,index):
            raise ValueError("Leveransekonteksten er endret eller ikke lagret i valgt Work.")
    target=ensure_report_target_parent(root,target)
    from app import report_text_resolution_v032_a26 as text_resolution
    created=(datetime.now().astimezone() if report_created_at is None
             else text_resolution.report_time(report_created_at))
    from app.report_text_resources_v032_a25 import validate_selection, needs_resolution, freeze
    selected_texts=validate_selection(text_resources)
    from app import report_layout_v032_a27 as layout_model
    front_template='summary' if summary_front_page else 'standard'
    if report_layout is not None:
        if not unified:raise ValueError('Rapportoppsett krever faglig rapport.')
        report_layout=layout_model.validate(report_layout)
        if report_layout['texts']!=layout_model.references(selected_texts):
            raise ValueError('Valgte tekstrevisjoner samsvarer ikke med rapportoppsett.')
        if summary_front_page and report_layout['template']=='standard':
            raise ValueError('Motstridende rapportmalvalg.')
        front_template=report_layout['template']
    from app import report_letter_v032_a29 as letter_model
    if front_template=='letter':
        letter_context=letter_model.validate(letter_model.defaults() if letter_context is None else letter_context)
    elif letter_context is not None:
        raise ValueError('Brevfelt krever faglig brevutkast.')
    if any(needs_resolution(row) for row in selected_texts):
        ctx=text_resolution.context(snapshot,index,actors=actors,system_name=system_name,
            system_vendor=system_vendor,system_version=system_version,target_name=target.name,
            generated_at=created.isoformat(),catalog_revision=selection.revision,
            delivery_metadata_sha256=delivery_metadata_sha256,delivery_relations=delivery_relations)
        frozen_texts,resolved_texts=text_resolution.resolve(selected_texts,ctx,text_decisions)
    else:
        if text_decisions:raise ValueError('Ingen dynamiske tekstforslag å bekrefte.')
        frozen_texts,resolved_texts=freeze(selected_texts),[]
    stage=Path(tempfile.mkdtemp(prefix='.dwm-a23-private-',dir=target.parent))
    try:
        full=stage/'complete'
        professional.export_professional_reports(root,snapshot,index,full,selection=selection,
            cancelled=cancelled,progress=progress,unified=unified,assessment_text=assessment_text,**options)
        manifest=json.loads((full/'evidensmanifest.json').read_text(encoding='utf-8'))
        actual=_inventory(full)
        overview=json.loads((full/'rapportgrunnlag.json').read_text(encoding='utf-8'))
        declared=manifest.get('published_files')
        if (not isinstance(declared,dict) or
            {k:v for k,v in actual.items() if k!='evidensmanifest.json'}!=declared or
            manifest.get('professional_supplement',{}).get('catalog_revision_sha256')!=selection.revision):
            raise ValueError('Rapportmanifest og generert Katalog samsvarer ikke')
        complete._check_cancel(cancelled)
        if unified:
            folder=full;entry=REPORT_SCOPE+'-rapport-utkast.html';scopes=(REPORT_SCOPE,)
        elif recipient=='internal':
            folder=full; entry='index.html'
            scopes=('ks','depot')
        else:
            folder=stage/'recipient';folder.mkdir()
            scopes=(recipient,)
            for rel in declared:
                if _belongs(rel,recipient):
                    complete._check_cancel(cancelled)
                    dest=folder/rel;dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(_file(full,rel),dest)
            entry=recipient+'-rapport-utkast.html'
            if not (folder/entry).is_file():
                raise ValueError('Mottakerrapport mangler')
            shutil.rmtree(full)
        # Labels are explicitly supplied; never infer depot identity from METS.
        from version import VERSION
        report_identity={'id':target.name,'generated_at':created.isoformat(),'dwm_version':VERSION,
                         'report_revision':VERSION.rsplit('-',1)[-1] if '-' in VERSION else VERSION,'status':'UTKAST_IKKE_GODKJENT'}
        fragment='<h2>Rapportmottaker og avsender</h2><p><b>Rapport-ID:</b> '+escape(target.name)+' · DWM '+escape(VERSION)+' · Rapportrevisjon '+escape(report_identity['report_revision'])+'</p><p>Depot: '+escape(depot_name or 'Ikke oppgitt')+'</p><p>Mottaker: '+escape(recipient_name or 'Ikke oppgitt')+'</p><p>Rapportdato: '+created.strftime('%d.%m.%Y %H:%M %z')+'</p>'
        if unified:
            fragment='<h2>Rapportidentitet og aktører</h2><p><b>Rapport-ID:</b> '+escape(target.name)+' · DWM '+escape(VERSION)+' · Rapportrevisjon '+escape(report_identity['report_revision'])+'</p>'
            fragment+='<p>Rapportdato: '+created.strftime('%d.%m.%Y %H:%M %z')+'</p>'
            for key,label in (('archive_creator','Arkivskaper'),('archive_owner','Arkiveier'),('depot','Arkivdepot'),('reviewer','Utførende elarkivar / rådgiver digitalt arkiv')):
                fragment+='<p><b>'+label+':</b> '+escape(actors[key] or 'Ikke oppgitt')+'</p>'
        elif header in ('medium','full'):
            ident=snapshot.get('reported_identity') or {}
            fragment+='<p>Arkiveier (kanonisk kilde, ikke bekreftet): '+escape(str(ident.get('archive_owner_from_canonical') or 'Ikke oppgitt'))+'</p>'
        from .report_presentation_v032_a7 import status_label
        fragment+='<p>Teknisk status (lagret): '+escape(status_label((snapshot.get('dwm_technical') or {}).get('status')) )+'</p>'
        system_fragment=''
        if header in ('medium','full'):
            ident=snapshot.get('reported_identity') or {}
            system_fragment+='<h3>System og leveranseidentitet</h3>'
            system_fragment+='<p>Noark-versjon (kanonisk kilde): '+escape(str(ident.get('noark_version_from_canonical') or 'Ikke oppgitt'))+'</p>'
            system_fragment+='<p>System (Arkade, ikke verifisert): '+escape(str(ident.get('system_from_arkade_not_verified') or 'Ikke oppgitt'))+'</p>'
            system_fragment+='<p>Periode (Arkade, ikke verifisert): '+escape(str(ident.get('period_from_arkade_not_verified') or 'Ikke oppgitt'))+'</p>'

        if system_profile:
            system_fragment+='<p>Systemprofil (oppgitt): '+escape(system_profile)+'</p>'
        if system_profile or system_name or system_vendor or header in ('medium','full'):
            system_fragment+='<p>Systemnavn (oppgitt): '+escape(system_name or 'Ikke oppgitt')+'</p>'
            system_fragment+='<p>Leverandør (oppgitt): '+escape(system_vendor or 'Ikke oppgitt')+'</p>'
            if system_profile and not (system_name and system_vendor):
                system_fragment+='<p class="notice">Systemprofilen er ufullstendig. Kontroller systemnavn og leverandør før ferdigstilling.</p>'
        if system_version:
            system_fragment+='<p>Systemversjon (leveransemetadata): '+escape(system_version)+'</p>'
        if system_description:
            system_fragment+='<h3>Systembeskrivelse (registrert for dette utkastet)</h3><p>'+escape(system_description).replace('\n','<br>')+'</p>'
        if local_system_history:
            system_fragment+='<h3>Lokal systemhistorikk for dette uttrekket</h3><p>'+escape(local_system_history).replace('\n','<br>')+'</p>'
        system_fragment=('<h2>Systembeskrivelse og lokal historikk</h2>'+system_fragment) if system_fragment and 'system' in details else ''
        system_fragment+='<p>Kontroller tekniske rådata, personopplysninger, journalføring og skjerming før deling. Dette er ikke en automatisk anonymisert pakke.</p>'
        if unified:system_fragment+=relations.html(delivery_relations)
        from .report_front_v032_a25 import resource_section
        if not (report_layout and report_layout['order']):
            system_fragment+=resource_section(frozen_texts,resolved_texts,selected_texts)
        scope_counts={}
        for scope in scopes:
            p=folder/(scope+'-rapport-utkast.html')
            html=p.read_text(encoding='utf-8')
            marker='<h2>Samlet faglig vurdering av uttrekket</h2>'
            if marker in html:
                html=html.replace(marker,fragment+marker,1)
                context_marker='<h2>Uttrekkets innhold og omfang</h2>'
                html=html.replace(context_marker,'<div class="dwm-toc-marker"></div>'+system_fragment+context_marker,1)
                if '<div class="dwm-toc-marker"></div>' not in html:
                    html=html.replace(marker,'<div class="dwm-toc-marker"></div>'+marker,1)
            else:
                html=professional._insert(html,fragment+system_fragment)
            counts=report_counts(folder,scope,cancelled)
            scope_counts[scope]={k:counts[k] for k in ('group_count','grouped_source_posts','whole_assessments','other_professional_records')}
            scope_counts[scope].update(restpoints=sum(counts['rest'].values()),non_review_information=counts['information'],verified_coordination_populations=len(counts['matches']))
            from lxml import html as lh
            import re
            group_anchors={}
            for row in lh.fromstring(html).xpath('//tr[starts-with(@id,"gruppe-")]'):
                refs=re.findall(r'G-[0-9a-f]{16}',row.text_content())
                if len(set(refs))==1:group_anchors[refs[0]]=row.get('id')
            rest=restpoint_html(counts,scope,options.get('page_rows',complete.DEFAULT_PAGE_ROWS),group_anchors)
            for marker in ('<h2>Komplett funnstatus</h2>','<h2>Alle funn og faglige vurderinger</h2>','<h2>Fullstendig funnregister</h2>','</body>'):
                if marker in html:
                    html=html.replace(marker,rest+marker,1);break
            if header=='full':
                integrity='<h3>Kontrollgrunnlag og leveransebinding</h3><p>Depotgrunnlag SHA-256: '+escape(str(index.get('depot_sha256') or 'Ikke dokumentert'))+'</p><p>Faglig katalogrevisjon SHA-256: '+escape(selection.revision)+'</p>'
                if 'sources' in options.get('sections',complete.SECTION_IDS):
                    marker='<h2>Kildebelegg og integritet</h2>'
                    html=html.replace(marker,marker+integrity,1)
            if unified and report_layout and report_layout['order']:
                from .report_layout_v032_a27 import reorder
                html=reorder(html,report_layout,frozen_texts,resolved_texts,selected_texts)
            if presentation is not None:
                from .report_top_v032_a12 import report_top
                html=report_top(html,scope,snapshot,index,overview,counts,presentation,depot_name,recipient_name,actors=actors if unified else None)
                footer=presentation['branding'].get('footer_text')
                if footer:html=html.replace('</body>','<p>'+escape(footer)+'</p></body>',1)
            html=html.replace('<body>','<body>'+logo_html(logo,depot_name),1)
            html=html.replace('<h2>Rapportmottaker og avsender</h2>','<h2>Rapportmottaker og avsender</h2><p>Rapporttype: '+escape('KS-rapport' if scope=='ks' else 'Depotrapport')+'</p>',1)
            if unified and front_template!='standard':
                from .report_front_v032_a25 import summary_front
                selected=lh.fromstring(html).xpath('//h2[text()="Samlet faglig vurdering av uttrekket"]/following-sibling::p[1]')
                selected=selected[0].text_content() if selected else 'Ingen valgt samlet vurdering'
                from .report_annex_layout_v032_a24 import selected_annexes
                annex_ids=[key for key,_,_ in selected_annexes({f.name for f in folder.iterdir() if f.is_file()},scope)]
                html=summary_front(html,snapshot,report_identity,actors,
                    status_label((snapshot.get('dwm_technical') or {}).get('status')),selected,template=front_template,
                    letter_context=letter_context,finding_count=overview['finding_count'],annex_ids=annex_ids,
                    archive_part_count=len(overview['archive_parts']) if overview.get('archive_parts') else None)
            from .report_presentation_v032_a7 import enhance_main
            html=enhance_main(html,scope,formats,internal=recipient=='internal')
            if unified:
                from .report_annex_layout_v032_a24 import annex_layout, html_note
                layout=annex_layout({f.name for f in folder.iterdir() if f.is_file()},scope,formats,
                    pdf_full_findings=pdf_full_findings,editable_full_findings=editable_full_findings)
                html=html.replace('</nav>','</nav>'+html_note(layout),1)
            p.write_text(html,encoding='utf-8')
            pages=[*folder.glob(scope+'-vedlegg-*.html'),folder/(scope+'-faglige-vurderinger.html'),
                   *folder.glob(scope+'-detaljer/*.html'),*folder.glob(scope+'-faglige-sider/*.html')]
            for page in sorted(pages):
                complete._check_cancel(cancelled)
                a=page.read_text(encoding='utf-8')
                a=a.replace('<body>','<body>'+logo_html(compact_logo,depot_name)+identity_banner(report_identity),1)
                page.write_text(a,encoding='utf-8')
        from .report_documents_v032_a4 import write_documents
        write_documents(folder,scopes,formats,cancelled,full_findings=pdf_full_findings,editable_full_findings=editable_full_findings,depot_name=depot_name,logo=logo,compact_logo=compact_logo)
        if recipient=='internal':
            from .report_presentation_v032_a7 import internal_index
            (folder/'index.html').write_text(internal_index(folder,report_identity,snapshot).replace('<body>','<body>'+logo_html(logo,depot_name),1),encoding='utf-8')
            _refresh_guides(folder,report_identity)
        statistics_sources=manifest.get('report_statistics_sources',{})
        if unified:
            manifest['published_files']={k:v for k,v in _inventory(folder).items() if k!='evidensmanifest.json'}
            manifest['report_actors']=actors
            manifest['report_annex_layout']=layout
            manifest['report_text_resources']=frozen_texts
            if resolved_texts:manifest['report_text_resolution']=resolved_texts
            manifest['report_front_page']=front_template
            if letter_context is not None:
                manifest['report_letter_context']=letter_context
                manifest['report_letter_context_sha256']=letter_model.digest(letter_context)
            if delivery_relations is not None:
                manifest['report_delivery_relations']=delivery_relations
                manifest['report_delivery_relations_sha256']=relations.digest(delivery_relations)
            if report_layout is not None:
                manifest['report_layout']=report_layout
                manifest['report_layout_sha256']=layout_model.digest(report_layout)
            if delivery_metadata_sha256:manifest['report_delivery_metadata_sha256']=delivery_metadata_sha256
            if system_version:manifest['report_system_version']=system_version
            manifest['a23_process']={'mode':'content','header':header,'pdf_full_findings':bool(pdf_full_findings and 'pdf' in formats)}
        elif recipient=='internal':
            manifest['published_files']={k:v for k,v in _inventory(folder).items() if k!='evidensmanifest.json'}
            manifest['a23_process']={'recipient':recipient,'depot_name':depot_name,'recipient_name':recipient_name,'header':header,'pdf_full_findings':bool(pdf_full_findings and 'pdf' in formats)}
        else:
            manifest={'model_id':MODEL,'recipient':recipient,'recipient_name':recipient_name,'depot_name':depot_name,'header':header,'pdf_full_findings':bool(pdf_full_findings and 'pdf' in formats),
                      'report_status':'UTKAST_IKKE_GODKJENT','automatic_approval':False,
                      'work_job_uid':index['job_uid'],'depot_report_sha256':index['depot_sha256'],
                      'catalog_revision_sha256':selection.revision,
                      'published_files':_inventory(folder),
                      'note':'Mottakeravgrenset utkast; ikke anonymisert. Ingen journalføring eller sending utført.'}
        manifest['report_scope_summary']={
            'finding_count':overview['finding_count'],
            'reviewed_count':overview['reviewed_count'],
            'unreviewed_count':overview['unreviewed_count'],
            'selected':{scope:{'reviewed_source_posts':overview['reviews_in_'+scope],
                               'professional_records':overview['professional_supplement']['scope_counts'][scope],**scope_counts[scope]} for scope in scopes}}
        manifest['report_modules']={'selected': sorted(set(options.get('sections',complete.SECTION_IDS)) & set(MODULES)),
                                    'detail_selected':sorted(details),
                                    'mandatory':['identity','draft_status','selected_professional_assessment','complete_findings','manifest'],
                                    'pdf_full_findings':bool(pdf_full_findings and 'pdf' in formats)}
        if logo:manifest['depot_logo']={'sha256':sha256(logo).hexdigest(),'format':'PNG','embedded':True}
        if compact_logo:manifest['depot_compact_logo']={'sha256':sha256(compact_logo).hexdigest(),'format':'PNG','embedded':True}
        if presentation is not None:manifest['report_profile']=presentation
        manifest['report_modules']['editable_full_findings']=bool(editable_full_findings and set(formats)&{'docx','odt'})
        manifest['report_assessment_text']=assessment_text
        manifest['report_assessment_text_sha256']=assessment_options.digest(assessment_text)
        manifest['report_formats']=['html',*sorted(set(formats))]
        manifest['report_identity']=report_identity
        manifest['report_statistics_sources']=statistics_sources
        _json(folder/'evidensmanifest.json',manifest)
        prepared=PreparedReport(stage,folder,target,root,snapshot,index,selection,recipient,_inventory(folder),entry)
        prepared.verify(cancelled)
        try:
            prepared.cleanup_pending=any(stage.glob('dwm-odt-*'))
        except OSError:
            prepared.cleanup_pending=True
        return prepared
    except BaseException:
        dispose_private_tree(stage)
        raise

def record_owner_exchange(work,snapshot,index,*,kind,text,party,journal_reference,user,
                          question_id='',document_date=''):
    """Record actual correspondence in the existing report-bound annotation ledger.

    The local operator documents a received reply, not an impersonated signer.
    """
    from noark5_workflow.analysis.depot_annotations import record_depot_annotation,load_depot_annotations
    if kind not in OWNER_TYPES:
        raise ValueError('Ugyldig type arkiveierregistrering')
    text=clean_text(text,'tekst',required=True)
    party=clean_text(party,'arkiveier/kontakt',required=True,limit=250)
    journal_reference=clean_text(journal_reference,'journalreferanse',required=True,limit=250)
    document_date=clean_text(document_date,'dokumentdato',required=True,limit=10)
    from datetime import date
    if date.fromisoformat(document_date).isoformat()!=document_date:
        raise ValueError('Dokumentdato må være ÅÅÅÅ-MM-DD')
    root,_=complete._check_binding(work,snapshot,index)
    report=professional._safe_file(root,index['depot_report_relative'])
    existing=load_depot_annotations(report)
    if kind=='question' and question_id:
        raise ValueError('Nytt spørsmål skal ikke ha svarreferanse')
    if kind!='question':
        matches=[a for a in existing['annotations'] if a.get('annotation_id')==question_id
                 and a.get('target',{}).get('view_id')==OWNER_VIEW
                 and a.get('assessment',{}).get('a23_owner',{}).get('kind')=='question']
        if len(matches)!=1:
            raise ValueError('Svar/bekreftelse må vise til et registrert spørsmål i samme rapport')
    info={'kind':kind,'party':party,'journal_reference':journal_reference,
          'document_date':document_date,'question_id':question_id}
    return record_depot_annotation(report,annotation_type='question' if kind=='question' else 'follow_up',
        text=text,user=user,view_id=OWNER_VIEW,target_type='view',target_id=question_id,
        target_label=OWNER_TYPES[kind],expected_report_sha256=index['depot_sha256'],
        assessment={'a23_owner':info})

def owner_questions(work,snapshot,index):
    from noark5_workflow.analysis.depot_annotations import load_depot_annotations
    root,_=complete._check_binding(work,snapshot,index)
    report=professional._safe_file(root,index['depot_report_relative'])
    return [a for a in load_depot_annotations(report)['annotations']
            if a.get('target',{}).get('view_id')==OWNER_VIEW and
            a.get('assessment',{}).get('a23_owner',{}).get('kind')=='question']
