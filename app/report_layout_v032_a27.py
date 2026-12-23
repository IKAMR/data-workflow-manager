"""Presentation settings for the existing report variants. No decision semantics."""
from copy import deepcopy
from hashlib import sha256
import json
import re

from app import report_text_resources_v032_a25 as texts

# Existing native chapters have shared headings: do not split evidence tables
# or invent data for R08/R09. These two groups can contain selected text only.
GROUPS = {
    'R04':'Oppfølging og restpunkter (R01–04: tilhørende tekster)',
    'R05':'System og lokal historikk (R05–06)',
    'R08':'Migrering og uttrekksmetode (R08: tekst)',
    'R09':'Relaterte uttrekk (R09: tekst)',
    'R10':'Omfang, arkivdeler, periode, årsvolum, filer og sjekkliste (R07, R10–16, R20)',
    'R18':'Funn, samlevurderinger og komplett register (R18)',
    'R19':'Faglige merknader (R19)',
    'R17':'Teknisk kontrollstatus (R17)',
    'R21':'Kildebelegg og vedleggstekster (R21–22)',
}
TEMPLATES={'standard':'Standard rapport','summary':'Kort faglig sammendrag',
           'letter':'Faglig brevutkast'}
MODULE_GROUP={f'R{i:02d}':key for key,nums in {
    'R04':(1,2,3,4),'R05':(5,6),'R08':(8,),'R09':(9,),
    'R10':(7,10,11,12,13,14,15,16,20),'R17':(17,),
    'R18':(18,),'R19':(19,),'R21':(21,22)}.items() for i in nums}


def defaults():
    return {'order':[], 'texts':[], 'template':'standard'}


def reference(row):
    row=texts.validate_selection([row])[0]
    return {'resource_id':row['data']['resource_id'],'revision':row['data']['revision'],
            'sha256':texts.digest(row)}


def references(rows):
    return [reference(row) for row in texts.validate_selection(rows)]


def validate(data):
    if not isinstance(data,dict) or set(data)!=set(defaults()):
        raise ValueError('Ugyldig rapportoppsett.')
    order=data['order']; refs=data['texts']; template=data['template']
    if (not isinstance(order,list) or any(not isinstance(k,str) for k in order)
            or order and (len(order)!=len(GROUPS) or set(order)!=set(GROUPS))):
        raise ValueError('Modulrekkefølge må inneholde hver kapittelgruppe én gang.')
    if not isinstance(template,str) or template not in TEMPLATES or not isinstance(refs,list) or len(refs)>texts.MAX_SELECTED:
        raise ValueError('Ugyldig mal eller tekstvalg.')
    seen=set()
    for row in refs:
        if (not isinstance(row,dict) or set(row)!={'resource_id','revision','sha256'} or
            not isinstance(row['resource_id'],str) or not re.fullmatch('[0-9a-f]{32}',row['resource_id']) or
            type(row['revision']) is not int or not 1<=row['revision']<=999999 or
            not isinstance(row['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',row['sha256'])):
            raise ValueError('Ugyldig tekstrevisjonsbinding.')
        if row['resource_id'] in seen:raise ValueError('Velg bare én revisjon per tekstressurs.')
        seen.add(row['resource_id'])
    return deepcopy(data)


def load_references(refs,store=None):
    """No latest-revision fallback. Return exact rows and unresolved references."""
    refs=validate(dict(defaults(),texts=refs))['texts']
    if not refs:return [],[]
    rows,_errors=(store or texts.TextResources()).list()
    found=[];missing=[]
    for ref in refs:
        key=ref['resource_id']+'-r'+f"{ref['revision']:06d}"
        row=rows.get(key)
        if row is None or reference(row)!=ref:missing.append(ref)
        else:found.append(row)
    return found,missing


def digest(data):
    return sha256(json.dumps(validate(data),sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def verify_manifest(manifest):
    data=validate(manifest['report_layout'])
    if manifest.get('report_layout_sha256')!=digest(data):raise ValueError('Rapportoppsettets avtrykk samsvarer ikke.')
    actual={}
    for item in manifest.get('report_text_resources',[]):
        ref=reference(item['resource']);actual[ref['resource_id']]=ref
    for item in manifest.get('report_text_resolution',[]):
        if 'omitted' in item:
            p=item['omitted'];ref={'resource_id':p['resource_id'],'revision':p['revision'],'sha256':p['resource_sha256']}
        else:ref=reference(item['proposal']['resource'])
        if ref['resource_id'] in actual:raise ValueError('Duplikat i rapportens tekstvalg.')
        actual[ref['resource_id']]=ref
    if actual!={r['resource_id']:r for r in data['texts']}:
        raise ValueError('Rapportoppsett og frosne tekstrevisjoner samsvarer ikke.')
    if manifest.get('report_front_page')!=data['template']:
        raise ValueError('Rapportmal samsvarer ikke med rapportoppsett.')
    effective=manifest.get('report_profile',{}).get('effective',{})
    if 'layout' in effective and effective['layout']!=data:
        raise ValueError('Rapportoppsett samsvarer ikke med effektiv rapportprofil.')
