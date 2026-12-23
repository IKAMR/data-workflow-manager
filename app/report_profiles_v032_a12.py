"""Depot-owned report variants; presentation only, never a decision or Work write."""
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
import base64
import json

from app import reusable_profiles_v032_a11 as legacy
from noark5_workflow.reporting.report_composition_v032_a8 import MODULES, DETAIL_MODULES, normalize_logo

REPORT_SCOPE = 'faglig'
LEGACY_SCOPES = ('ks', 'depot', 'internal')
SCOPES = (*LEGACY_SCOPES, REPORT_SCOPE)
LEVELS = ('short', 'medium', 'full')
ANNEXES = {'A':'Uttrekk og årsvolum','B':'Arkivdeler','C':'Avvik og kontrollgrunnlag','D':'Perioder og vurderinger'}
LEVEL_LABELS = dict(short='Enkel', medium='Medium', full='Full')
TOP = {'job':'Jobb og leveranse', 'sender':'Aktører og ansvar', 'formats':'Formatprofil',
       'counts':'Funn og faglig oppfølging', 'decision':'Valgt samlet vurdering',
       'responsibility':'Ansvarsavgrensning'}
LOGOS = ('wide','compact','none')
TERMS = {'verification':'Valideringsresultat', 'approval':'Godkjennings-/valideringsgrunnlag',
         'assessment':'Faglig kontrollresultat'}
DEFAULT_ID = 'default-report-depot'
MAX_TEXT = 1500


def bounded_text(value):
    if not isinstance(value,str) or len(value)>MAX_TEXT or any(ord(c)<32 and c not in '\n\t' for c in value):
        raise ValueError('Ugyldig eller for lang rapporttekst.')
    return value.strip()


def validate_variant(row):
    required=('header','sections','detail_modules','formats','pdf_full_findings',
              'editable_full_findings','top','logo_style','term','intro','annexes')
    legacy.keys(row,(*required,'layout') if isinstance(row,dict) and 'layout' in row else required)
    if row['header'] not in ('small','medium','full') or row['logo_style'] not in LOGOS or row['term'] not in TERMS:
        raise ValueError('Ugyldig header, logo eller terminologi.')
    formats=legacy.choices(row['formats'],legacy.FORMATS)
    for field,needed in (('pdf_full_findings',('pdf',)),('editable_full_findings',('docx','odt'))):
        if type(row[field]) is not bool or row[field] and not set(needed)&set(formats):
            raise ValueError('Vedlegg E krever valgt dokumentformat.')
    # Top is an ordered sequence. Mandatory status and identity cannot be disabled.
    top=row['top']
    if not isinstance(top,list) or any(not isinstance(x,str) or x not in TOP for x in top) or len(set(top))!=len(top):
        raise ValueError('Ugyldige ingressmoduler.')
    result=dict(header=row['header'],sections=legacy.choices(row['sections'],MODULES),
                detail_modules=legacy.choices(row['detail_modules'],DETAIL_MODULES),formats=formats,
                pdf_full_findings=row['pdf_full_findings'],editable_full_findings=row['editable_full_findings'],
                annexes=legacy.choices(row['annexes'],ANNEXES),top=list(top),logo_style=row['logo_style'],term=row['term'],intro=bounded_text(row['intro']))
    if 'layout' in row:
        from app.report_layout_v032_a27 import validate
        result['layout']=validate(row['layout'])
    return result


def defaults(level):
    data=legacy.standards()['standard:'+level][1]
    data.pop('depot_name');data.pop('logo')
    if level=='short':
        data['sections']=['summary','findings','tests','sources']
    # Medium and Full differ in actual annex detail, not just header.
    data.update(annexes=['C'] if level=='short' else list(ANNEXES),top=list(TOP), logo_style='wide',term='verification',intro='',editable_full_findings=False)
    if level=='short':data['logo_style']='compact'
    return validate_variant(data)


def variant_key(scope,level):
    if scope not in SCOPES or level not in LEVELS:raise ValueError('Ukjent rapportvariant.')
    return scope+':'+level


def validate_variants(rows):
    if not isinstance(rows,dict) or len(rows)>12:raise ValueError('Ugyldige rapportvarianter.')
    return {variant_key(*k.split(':')):validate_variant(v) for k,v in rows.items()
            } if all(isinstance(k,str) and k.count(':')==1 for k in rows) else _invalid()


def _invalid():
    raise ValueError('Ugyldig rapportvariant-ID.')


def variant(profile,scope,level):
    key=variant_key(scope,level)
    if profile is None:
        return defaults(level)
    if key in profile.report_variants:
        return validate_variant(deepcopy(profile.report_variants[key]))
    if scope == REPORT_SCOPE:
        candidates = legacy_variants(profile, level)
        # Unique/identical settings can be reused without inferring an audience.
        if candidates and all(v == next(iter(candidates.values())) for v in candidates.values()):
            return validate_variant(deepcopy(next(iter(candidates.values()))))
    return defaults(level)


def legacy_variants(profile, level):
    if profile is None:
        return {}
    return {scope: validate_variant(deepcopy(profile.report_variants[variant_key(scope,level)]))
            for scope in LEGACY_SCOPES if variant_key(scope,level) in profile.report_variants}


def legacy_conflict(profile, level):
    if profile is None or variant_key(REPORT_SCOPE,level) in profile.report_variants:
        return False
    values = list(legacy_variants(profile,level).values())
    return bool(values and any(v != values[0] for v in values[1:]))


def from_a11(row, *, base=None):
    row = legacy.report_payload(row)
    if 'variant' in row:return validate_variant(row['variant'])
    data = deepcopy(base if base is not None else defaults('medium'))
    for k in ('header','sections','detail_modules','formats','pdf_full_findings'):
        data[k] = row[k]
    sections, details = row['sections'], row['detail_modules']
    data['annexes'] = [x for x,include in [('A','summary' in sections),('B','parts' in sections),
        ('C','findings' in sections or 'tests' in sections),('D','parts' in sections and 'period' in details)] if include]
    data['editable_full_findings'] = False
    return validate_variant(data)


def default_logo():
    return normalize_logo((Path(__file__).parent/'assets'/'dwm-default-report-logo.png').read_bytes())


def logos(profile, *, path=None):
    from app.depot_profiles_v022_a1 import resolve_logo
    if profile is None:return default_logo(),b''
    def read(p):
        return normalize_logo(p.read_bytes()) if p else b''
    return read(resolve_logo(profile,path=path)),read(resolve_logo(profile,path=path,compact=True))


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def presentation(profile, scope, level, effective, *, path=None):
    saved=variant(profile,scope,level)
    effective=validate_variant(effective)
    wide,compact=logos(profile,path=path)
    profile_id=profile.profile_id if profile else DEFAULT_ID
    # Full profile hash records identity and all saved presentation settings,
    # not actual recipient or personal/job content.
    profile_record=asdict(profile) if profile else {'id':DEFAULT_ID,'revision':1,'variants':{l:defaults(l) for l in LEVELS},'logo':sha256(wide).hexdigest()}
    return dict(profile_id=profile_id,profile_name=profile.profile_name if profile else 'Default',
                profile_revision=profile.profile_revision if profile else 1,profile_sha256=digest(profile_record),
                variant=level,scope=scope,variant_sha256=digest(saved),effective=effective,
                modified=effective!=saved,branding={k:getattr(profile,k) for k in ('organization_number','department','sender_name','address','postal_code','city','telephone','email','website','footer_text')} if profile else {},
                wide_sha256=sha256(wide).hexdigest() if wide else '',
                compact_sha256=sha256(compact).hexdigest() if compact else '')


def select_logo(style,wide,compact):
    return (compact or wide) if style=='compact' else (wide or compact) if style=='wide' else b''


def portable(profile,*,path=None):
    from app.depot_profiles_v022_a1 import validate_profile
    validate_profile(profile)
    if profile.is_template:raise ValueError('Kopier standarden før eksport som depotprofil.')
    wide,compact=logos(profile,path=path)
    data=asdict(profile);data.pop('logo_ref');data.pop('compact_logo_ref')
    return {'profile':data,'wide':base64.b64encode(wide).decode(),'compact':base64.b64encode(compact).decode()}


def validate_portable(row):
    from app.depot_profiles_v022_a1 import DepotProfile,validate_profile
    legacy.keys(row,('profile','wide','compact'))
    if not isinstance(row['profile'],dict) or set(row['profile']) & {'logo_ref','compact_logo_ref'}:
        raise ValueError('Profilfil kan ikke angi lokale logostier.')
    try:profile=validate_profile(DepotProfile(**row['profile']))
    except TypeError as exc:raise ValueError('Ugyldig depotprofil.') from exc
    if profile.is_template:raise ValueError('Låst depotprofil.')
    data=asdict(profile);data.pop('logo_ref');data.pop('compact_logo_ref')
    return dict(profile=data,wide=base64.b64encode(legacy.logo_bytes(row['wide'])).decode(),
                compact=base64.b64encode(legacy.logo_bytes(row['compact'])).decode())


def import_portable(row,*,path=None):
    from app.depot_profiles_v022_a1 import DepotProfile,store_logo_bytes,validate_profile
    data=validate_portable(row)
    profile=DepotProfile(**data['profile'])
    return validate_profile(replace(profile,
        logo_ref=store_logo_bytes(legacy.logo_bytes(data['wide']),path=path),
        compact_logo_ref=store_logo_bytes(legacy.logo_bytes(data['compact']),path=path)))


def migrate_legacy(profile,row,scope,level,*,path=None):
    """Explicit copy into a selected depot + variant; keep original a11 files."""
    from app.depot_profiles_v022_a1 import store_logo_bytes
    row=legacy.report_payload(row)
    # Keep compatible header/branding options, not the previous variant's
    # E selection: an imported a11 profile never specified editable E.
    data=from_a11(row,base=variant(profile,scope,level))
    variants=dict(profile.report_variants);variants[variant_key(scope,level)]=validate_variant(data)
    updates={'report_variants':variants}
    if row['logo']:updates['logo_ref']=store_logo_bytes(legacy.logo_bytes(row['logo']),path=path)
    if row['depot_name']:updates['organization_name']=row['depot_name']
    return replace(profile,**updates)


def validate_presentation(value,scope):
    """Validate a frozen, allowlisted presentation snapshot, not job/decision data."""
    legacy.keys(value,('profile_id','profile_name','profile_revision','profile_sha256','variant','scope',
                       'variant_sha256','effective','modified','branding','wide_sha256','compact_sha256'))
    variant_key(scope,value['variant'])
    if value['scope']!=scope or type(value['modified']) is not bool or type(value['profile_revision']) is not int or value['profile_revision']<1:
        raise ValueError('Ugyldig profilbinding.')
    legacy.name(value['profile_name']);legacy.name(value['profile_id'])
    for k in ('profile_sha256','variant_sha256','wide_sha256','compact_sha256'):
        v=value[k]
        if not isinstance(v,str) or (v or k in ('profile_sha256','variant_sha256')) and (len(v)!=64 or any(c not in '0123456789abcdef' for c in v)):
            raise ValueError('Ugyldig profilavtrykk.')
    branding=value['branding']
    if not isinstance(branding,dict) or set(branding)-{'organization_number','department','sender_name','address','postal_code','city','telephone','email','website','footer_text'}:
        raise ValueError('Ugyldige headerfelt.')
    return {**value,'branding':{k:bounded_text(v) for k,v in branding.items()},'effective':validate_variant(value['effective'])}

def a11_presentation(key, title, saved_row, effective):
    saved=from_a11(saved_row)
    effective=validate_variant(effective)
    logo=legacy.logo_bytes(saved_row['logo'])
    return dict(profile_id=key,profile_name=title,profile_revision=1,
                profile_sha256=digest(saved_row),variant='medium',scope=REPORT_SCOPE,
                variant_sha256=digest(saved),effective=effective,modified=effective!=saved,
                branding={},wide_sha256=sha256(logo).hexdigest() if logo else '',compact_sha256='')
