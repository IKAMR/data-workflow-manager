"""Versioned portable, local configuration profiles; never Work/job state.

Envelope is reusable for other profile kinds only after explicit registration of
a validator. Unknown kinds/versions/fields are rejected, not executed.
"""
from pathlib import Path
import base64
import binascii
import hashlib
import json
import os
import tempfile

from app.user_profile import user_data_dir
from noark5_workflow.reporting.report_composition_v032_a8 import MODULES, DETAIL_MODULES, normalize_logo
from noark5_workflow.reporting.report_process_v030_a23 import system_profile_payload

MODEL = 'dwm.portable-profile'
VERSION = 1
MAX_BYTES = 4 * 1024 * 1024
FORMATS = ('pdf', 'docx', 'odt')


def name(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 250 or any(ord(c) < 32 for c in value):
        raise ValueError('Profilnavn må være 1–250 tegn uten kontrolltegn.')
    return value.strip()


def keys(value, allowed):
    if not isinstance(value, dict) or set(value) != set(allowed):
        raise ValueError('Ukjente eller manglende profilfelt.')


def choices(value, allowed):
    if not isinstance(value, list) or any(not isinstance(x, str) or x not in allowed for x in value) or len(set(value)) != len(value):
        raise ValueError('Ugyldige eller dupliserte modul-/formatvalg.')
    return [x for x in allowed if x in value]


def logo_bytes(value):
    if not isinstance(value, str) or len(value) > MAX_BYTES:
        raise ValueError('Ugyldig innebygget logo.')
    if not value:
        return b''
    try:
        data = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError('Ugyldig innebygget logo.') from exc
    return normalize_logo(data)


def report_payload(data):
    required=('header','sections','detail_modules','formats','pdf_full_findings','depot_name','logo')
    keys(data,(*required,'variant') if isinstance(data,dict) and 'variant' in data else required)
    if data['header'] not in ('small','medium','full'):
        raise ValueError('Ugyldig rapportheader.')
    formats = choices(data['formats'], FORMATS)
    if type(data['pdf_full_findings']) is not bool or (data['pdf_full_findings'] and 'pdf' not in formats):
        raise ValueError('Vedlegg E krever PDF.')
    depot = data['depot_name']
    if not isinstance(depot,str) or len(depot)>250:
        raise ValueError('Ugyldig depotnavn.')
    result=dict(header=data['header'], sections=choices(data['sections'],MODULES),
                detail_modules=choices(data['detail_modules'],DETAIL_MODULES), formats=formats,
                pdf_full_findings=data['pdf_full_findings'], depot_name=depot.strip(),
                logo=base64.b64encode(logo_bytes(data['logo'])).decode('ascii'))
    if 'variant' in data:
        from app.report_profiles_v032_a12 import validate_variant
        variant=validate_variant(data['variant'])
        if any(variant[k]!=result[k] for k in ('header','sections','detail_modules','formats','pdf_full_findings')):
            raise ValueError('Rapportprofilens eldre og nye valg samsvarer ikke.')
        result['variant']=variant
    return result


def system_payload(data):
    keys(data, ('description','name','vendor'))
    return system_profile_payload(data['description'],data['name'],data['vendor'])


def depot_payload(data):
    from app.report_profiles_v032_a12 import validate_portable
    return validate_portable(data)


def report_text_payload(data):
    from app.report_text_resources_v032_a25 import payload
    return payload(data)


VALIDATORS = {'report':report_payload, 'system':system_payload,'depot':depot_payload,'report-text':report_text_payload}


def envelope(kind, label, data):
    if kind not in VALIDATORS:
        raise ValueError('Ukjent profiltype.')
    return dict(model=MODEL,version=VERSION,kind=kind,name=name(label),data=VALIDATORS[kind](data))


def validate(value, kind):
    keys(value, ('model','version','kind','name','data'))
    if value['model'] != MODEL or type(value['version']) is not int or value['version'] != VERSION or value['kind'] != kind:
        raise ValueError('Profiltype eller profilversjon støttes ikke.')
    return envelope(kind,value['name'],value['data'])


def read(path, kind):
    with Path(path).open('rb') as stream:
        raw=stream.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError('Profilfil er for stor.')
    try:
        return validate(json.loads(raw.decode('utf-8-sig')),kind)
    except (UnicodeError, RecursionError, TypeError) as exc:
        raise ValueError('Ugyldig profilfil.') from exc


def write(path, value, kind):
    value=validate(value,kind)
    raw=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    if len(raw)>MAX_BYTES:raise ValueError('Profilfil er for stor.')
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.dwm-profile-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def standards():
    def build(header, sections, details, formats, full=False):
        return report_payload(dict(header=header,sections=list(sections),detail_modules=list(details),
                    formats=list(formats),pdf_full_findings=full,depot_name='',logo=''))
    return {
        'standard:short': ('Kort – standard', build('small',('summary','findings'),('system',),('pdf',))),
        'standard:medium': ('Middels – standard', build('medium',MODULES,DETAIL_MODULES,FORMATS)),
        'standard:full': ('Full – standard', build('full',MODULES,DETAIL_MODULES,FORMATS,True)),
    }


class ReportProfiles:
    def __init__(self, directory=None):
        self.directory=Path(directory) if directory is not None else user_data_dir()/'report-profiles'

    @staticmethod
    def key(label):
        return 'custom:'+hashlib.sha256(name(label).casefold().encode('utf-8')).hexdigest()

    def path(self,key):
        if not isinstance(key,str) or not key.startswith('custom:') or len(key)!=71 or any(c not in '0123456789abcdef' for c in key[7:]):
            raise ValueError('Ugyldig lokal profil-ID.')
        return self.directory/(key[7:]+'.json')

    def list(self):
        rows=standards();errors=[]
        for p in sorted(self.directory.glob('*.json')):
            try:
                row=read(p,'report');key=self.key(row['name'])
                if self.path(key)!=p:raise ValueError('Profil-ID samsvarer ikke.')
                rows[key]=(row['name'],row['data'])
            except (ValueError,OSError,RuntimeError) as exc:
                errors.append(p.name+': '+str(exc))
        return rows,errors

    def save(self, label, data, *, replace=False):
        value=envelope('report',label,data)
        if value['name'].casefold() in {n.casefold() for n,_ in standards().values()}:raise ValueError('Standardprofil kan ikke erstattes.')
        key=self.key(value['name']);p=self.path(key)
        if p.exists() and not replace:raise FileExistsError('Profilnavnet finnes allerede.')
        write(p,value,'report')
        return key

    def delete(self,key):
        self.path(key).unlink()
