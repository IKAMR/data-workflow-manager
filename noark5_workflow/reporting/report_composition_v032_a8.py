"""Shared report blocks, frozen branding and recipient-safe restpoint projection."""
from collections import Counter
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path
import base64
import json
import re

MODULES = {
    'summary': ('Uttrekk og inventar', 'A'),
    'parts': ('Arkivdeler og perioder', 'B, D'),
    'findings': ('Avvik og kontrollgrunnlag', 'C'),
    'tests': ('Teknisk valideringsstatus', 'C'),
    'sources': ('Kildebelegg og integritet', ''),
}

DETAIL_MODULES = {'system':'Systembeskrivelse og lokal historikk','inventory':'Fysisk dokumentinventar','annual':'Årsvolum','period':'Periodegrunnlag','formats':'Filformat og PRONOM'}

def logo_png(path):
    """Read a bounded, explicitly chosen local raster image; strip metadata."""
    if not path:
        return b''
    path = Path(path)
    if not path.is_file() or path.stat().st_size > 5 * 1024 * 1024:
        raise ValueError('Velg en lokal PNG/JPEG/WebP-logo på høyst 5 MB.')
    with path.open('rb') as stream:
        data = stream.read(5 * 1024 * 1024 + 1)
    return normalize_logo(data)

def normalize_logo(data):
    """Same bounds and metadata stripping for file and portable profile."""
    if not data:return b''
    if not isinstance(data,bytes) or len(data)>5*1024*1024:
        raise ValueError('Logo er for stor eller ugyldig.')
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError('Logo krever eksisterende Pillow-avhengighet fra install.bat.') from exc
    try:
        with Image.open(BytesIO(data)) as im:
            if im.format not in ('PNG','JPEG','WEBP') or im.width*im.height > 16_000_000:
                raise ValueError('Logo må være PNG/JPEG/WebP med høyst 16 millioner piksler.')
            im = im.convert('RGBA')
            im.thumbnail((1000,400))
            out=BytesIO()
            im.save(out,format='PNG')
            return out.getvalue()
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Logo kunne ikke leses som PNG/JPEG/WebP.') from exc

def logo_html(data, depot_name):
    if not data:return ''
    from PIL import Image
    with Image.open(BytesIO(data)) as im:
        w,h=im.size
    factor=min(200/w,75/h)
    return '<p class="dwm-screen-only"><img alt="'+escape(depot_name or 'Depotlogo',quote=True)+'" src="data:image/png;base64,'+base64.b64encode(data).decode('ascii')+'" width="'+str(max(1,round(w*factor)))+'" height="'+str(max(1,round(h*factor)))+'"></p>'

def profile_matches(query, profiles):
    """Only labeled profiles are searchable; legacy hash-only keys need exact ID."""
    words=query.casefold().split()
    def rank(item):
        key,data=item
        return (0 if key.casefold()==query.strip().casefold() else 1,key.casefold())
    return [key for key,data in sorted(profiles.items(),key=rank)
            if all(w in ' '.join((key,data.get('name',''),data.get('vendor',''))).casefold() for w in words)]

def identity_banner(identity):
    return '<p class="dwm-screen-only"><b>UTKAST – ikke godkjent som rapport</b> · Rapport-ID: '+escape(identity['id'])+' · DWM '+escape(identity['dwm_version'])+' · '+escape(identity['generated_at'])+'</p>'

def report_counts(folder, scope, cancelled=None):
    """Stream the already recipient-filtered register. No new Work writes."""
    from .qa_complete_report_v023_a13 import _check_cancel
    from .report_layout_v032_a6 import note_reference
    from app.professional_review_themes_v032_a1 import arkade_status, DWM, STATUS
    from .report_context_v031_a25 import _short_control
    groups=set(); grouped=0; rest=Counter(); first={}; candidates={}; information=0
    # Bounded matched status populations only, not the whole register.
    dwm={}; n=0
    with (folder/(scope+'-funn.jsonl')).open(encoding='utf-8-sig') as stream:
        for line in stream:
            _check_cancel(cancelled)
            if not line.strip():continue
            n+=1; r=json.loads(line)
            if r.get('review_group_id'):
                groups.add(note_reference(r['review_group_id'],r.get('professional_status'),r.get('review_comment'),r.get('reviewed_by')))
                grouped+=1
            if r.get('professional_status')=='Ikke vurdert':
                if r.get('requires_review') is False:
                    information+=1
                else:
                    k=(r.get('source',''),_short_control(r.get('test_id','')))
                    rest[k]+=1;first.setdefault(k,n)
            parsed=arkade_status(r)
            if parsed and parsed[2]<=10000:
                k=parsed[:2]
                if len(candidates)<1000 or k in candidates:
                    candidates[k]=None if k in candidates else (r,n,parsed[2])
    # Second pass covers only candidate themes, with an explicit overall
    # memory bound. Above the bound, retain complete rest counts but omit
    # advisory matching rather than guess at partial populations.
    tracked=0
    with (folder/(scope+'-funn.jsonl')).open(encoding='utf-8-sig') as stream:
        for line in stream:
            _check_cancel(cancelled)
            if not line.strip():continue
            r=json.loads(line)
            mid=r.get('metadata_id')
            if r.get('source')==DWM and mid in STATUS and r.get('test_id')=='DWM-AVLEVERING-'+mid and r.get('delivery_value') is False and r.get('severity')=='ERROR':
                k=(mid,r.get('value'))
                if not candidates.get(k):continue
                bucket=dwm.setdefault(k,[])
                if len(bucket)<=candidates[k][2]:
                    tracked+=1
                    if tracked>20000:
                        dwm.clear();break
                    ref=note_reference(r.get('review_group_id'),r.get('professional_status'),r.get('review_comment'),r.get('reviewed_by'))
                    bucket.append((r.get('file'),r.get('lines'),ref,r.get('review_selected_for_report'),r.get('noark_version'),r.get('professional_status')))
    suggestions=[]; matches=[]
    for k,entry in candidates.items():
        if not entry:continue
        ark,ordinal,count=entry
        members=dwm.get(k,[])
        lines=ark.get('lines') or []
        if len(members)!=count or len(lines)!=count or not all(type(v) is int and v>0 for v in lines) or len(set(lines))!=count:continue
        if ark.get('file')!='arkivstruktur.xml' or any(m[0]!=ark['file'] or not isinstance(m[1],list) or len(m[1])!=1 or type(m[1][0]) is not int for m in members):continue
        if {m[1][0] for m in members}!=set(lines):continue
        identities={m[2] for m in members};versions={m[4] for m in members}
        if len(versions)!=1 or not next(iter(versions)):continue
        ref=next(iter(identities)) if len(identities)==1 and all(m[3] is True for m in members) else ''
        state='Vurdert i begge kilder' if ref and ark.get('review_selected_for_report') is True else (
            'Mulig videreføring' if ref and ark.get('professional_status')=='Ikke vurdert' else
            'Til samlet vurdering' if ark.get('professional_status')=='Ikke vurdert' and all(m[5]=='Ikke vurdert' for m in members) else 'Kontroller faglig status')
        matches.append((ark['test_id'],k[0],k[1],count,state,ref,ordinal))
        if state=='Mulig videreføring':
            suggestions.append((ark['test_id'],k[0],count,ref,ordinal))
    records=0; decisions=0
    with (folder/(scope+'-faglige-vurderinger.jsonl')).open(encoding='utf-8-sig') as stream:
        for line in stream:
            _check_cancel(cancelled)
            if not line.strip():continue
            r=json.loads(line);records+=1
            decisions+=int(r.get('family')=='Depotvurdering')
    return dict(group_count=len(groups),grouped_source_posts=grouped,whole_assessments=decisions,
                other_professional_records=records-decisions,rest=rest,first=first,suggestions=suggestions,matches=matches,information=information)

def restpoint_html(data, scope, page_rows, group_anchors=None):
    from .report_context_v031_a25 import table
    def link(ordinal, label):
        page=(ordinal-1)//page_rows+1
        return '<a href="'+scope+'-detaljer/side-'+f'{page:06d}'+'.html#funn-'+str(ordinal)+'">'+escape(label)+'</a>'
    n=sum(data['rest'].values()); info=data.get('information',0)
    result='<h2>Faglige restpunkter</h2><p>'+str(n+info)+' kildeposter uten direkte vurdering: '+str(n)+' krever vurdering; '+str(info)+' informasjons-/øvrige kildeposter krever ikke vurdering. Oppfølgingspunkter er ikke unike objekter. Kildeposter med vurdering som ikke er valgt, regnes ikke som uvurderte.</p>'
    if data['rest']:
        result+='<table><thead><tr><th>Kilde</th><th>Kontroll</th><th>Uten vurdering</th></tr></thead><tbody>'
        for key,n in sorted(data['rest'].items(),key=lambda p:(-p[1],p[0])):
            result+='<tr><td>'+escape(key[0])+'</td><td>'+link(data['first'][key],key[1])+'</td><td>'+str(n)+'</td></tr>'
        result+='</tbody></table>'
    def ref_link(ref):
        anchor=(group_anchors or {}).get(ref)
        return '<a href="#'+escape(anchor,quote=True)+'">'+escape(ref)+'</a>' if anchor else escape(ref or '–')
    if data.get('matches'):
        result+='<h3>Verifisert samordningsgrunnlag</h3><p>Eksakt XML-linjesamsvar, fil, kontrolltema, verdi og antall. Kildeposter beholdes separat. Ingen automatisk vurdering.</p><table><thead><tr><th>Arkade / DWM</th><th>Verdi</th><th>Forekomster</th><th>Oppfølging</th></tr></thead><tbody>'
        for test,mid,value,n,state,ref,ordinal in data['matches']:
            result+='<tr><td>'+link(ordinal,test)+' / '+escape(mid)+'</td><td>'+escape(str(value))+'</td><td>'+str(n)+'</td><td>'+escape(state)+' · '+ref_link(ref)+'</td></tr>'
        result+='</tbody></table>'
    if data['suggestions']:
        result+='<h3>Mulig videreføring av samlevurdering</h3><p>Lik fil, kontrolltema, verdi, antall og eksakte XML-linjer. Arkade-sammendraget er fortsatt uvurdert. Åpne Funn og vurderinger og bekreft eventuell videreføring av eksisterende merknad. Ingen automatisk statusendring eller ny objektidentitet.</p>'
    return result
