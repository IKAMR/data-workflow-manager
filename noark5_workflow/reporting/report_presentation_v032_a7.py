"""Final HTML presentation of the existing frozen A23 package (no Work writes)."""
from html import escape
import json
import re


def status_label(value):
    if not value:return 'Ikke dokumentert'
    return {'error':'FEIL','warning':'ADVARSEL','ok':'OK','success':'OK','passed':'OK',
            'review':'KREVER VURDERING','information':'INFORMASJON','not_run':'Ikke kjørt',
            'skipped':'Hoppet over','unknown':'Ukjent','interrupted':'Avbrutt'}.get(str(value).casefold(),str(value))


def enhance_main(html, scope, formats, *, internal=False):
    # Generated markup only. Preserve all previously generated stable anchors.
    html=html.replace('</head>', '<style>nav{padding:12px;background:#eef4f8;border:1px solid #cad9e5;border-radius:5px;line-height:2} .dwm-report-nav{margin:12px 0;padding:10px;border:1px solid #cad9e5} .dwm-report-nav a{margin-right:12px}</style></head>',1)
    links=[]
    n=major=minor=0
    def heading(m):
        nonlocal n,major,minor
        n+=1
        anchor='dwm-section-'+str(n)
        level=m.group(1)
        title=m.group(2)
        if title not in ('Rapportmottaker og avsender','Rapportidentitet og aktører'):
            if level=='h2':
                major+=1;minor=0
                title=str(major)+'. '+title
            else:
                minor+=1
                title=str(major)+'.'+str(minor)+' '+title
        links.append((level,'<a href="#'+anchor+'">'+title+'</a>'))
        return '<'+level+' id="'+anchor+'">'+title+'</'+level+'>'
    html=re.sub(r'<(h[23])>([^<]+)</\1>',heading,html)
    # The print render uses a native TOC. The HTML links stay on screen.
    links_fmt=['<a href="'+scope+'-rapport-utkast.'+fmt+'">'+label+'</a>'
               for fmt,label in (('pdf','Åpne PDF'),('docx','Åpne Word'),('odt','Åpne LibreOffice (ODT)')) if fmt in formats]
    nav='<div class="dwm-report-nav dwm-screen-only">'+('<b>Rapportformater:</b> '+' · '.join(links_fmt)+'<br>' if links_fmt else '')
    if not internal:
        nav+='<br><b>Datagrunnlag:</b> <a href="'+scope+'-funn.csv">CSV</a> · <a href="'+scope+'-funn.jsonl">JSONL</a> · <a href="evidensmanifest.json">Manifest</a>'
    nav+='</div>'
    marker='<div class="dwm-toc-marker"></div>'
    html=html.replace(marker,nav+marker,1)
    # For screen reading show the assessment before the full index. Keep a
    # compact paragraph per chapter, with the same stable subsection links.
    chunks=[];current=[]
    for level,link in links:
        if level=='h2' and current:chunks.append(' · '.join(current));current=[]
        current.append(link)
    if current:chunks.append(' · '.join(current))
    contents='<div class="dwm-report-nav dwm-screen-only"><b>Innhold:</b><p>'+'</p><p>'.join(chunks)+'</p></div>'
    next_chapter=re.search(r'<h2 id="dwm-section-\d+">2\. ',html)
    if next_chapter:html=html[:next_chapter.start()]+contents+html[next_chapter.start():]
    else:html=html.replace(marker,contents+marker,1)
    if internal:
        html=html.replace('<a href="evidensmanifest.json">Fullt evidensmanifest med SHA-256</a>',
                          'Felles evidensmanifest finnes i den interne pakken; ikke del dette automatisk.')
    return html


def internal_index(folder, identity, snapshot):
    data=json.loads((folder/'rapportgrunnlag.json').read_text(encoding='utf-8'))
    from .report_context_v031_a25 import ANNEXES
    def link(name,label):
        return '<a href="'+escape(name,quote=True)+'">'+escape(label)+'</a>'
    job=snapshot.get('work_identity') or {}
    txt=['<!doctype html><html lang="nb"><head><meta charset="utf-8"><title>Intern rapportpakke</title><style>body{font:16px system-ui,sans-serif;max-width:1050px;margin:32px auto;padding:0 20px;color:#172e40} section{border:1px solid #ccdbe5;padding:16px;margin:16px 0;border-radius:6px} .notice{background:#fff3d4;padding:12px} a{color:#245b8b} h2{margin-top:0}</style></head><body>',
         '<h1>Komplett intern rapportpakke – UTKAST</h1>',
         '<p>'+escape(str(job.get('job_id','')))+' · '+escape(str(job.get('job_name','')) )+'</p>',
         '<p>Rapport-ID: '+escape(identity['id'])+' · DWM '+escape(identity['dwm_version'])+' · '+escape(identity['generated_at'])+'</p>',
         '<p class="notice">Rapportutkast – ikke godkjent som rapport. Intern pakke: skal ikke oversendes arkivskaper i sin helhet.</p>',
         '<p><b>Teknisk status:</b> '+escape(status_label(data.get('technical_status_unchanged')))+' · <b>Kildeposter:</b> '+str(data['finding_count'])+' · <b>Vurdert:</b> '+str(data['reviewed_count'])+' · <b>Uten vurdering:</b> '+str(data['unreviewed_count'])+'</p>']
    for scope,title in (('ks','KS-rapport til arkivskaper'),('depot','Depotets valideringsrapport')):
        decision='Ingen valgt samlet uttrekksvurdering'
        with (folder/(scope+'-faglige-vurderinger.jsonl')).open(encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line)
                if row.get('family')=='Depotvurdering':
                    decision=str(row.get('status') or 'Ikke dokumentert')
                    break
        txt.append('<section><h2>'+title+'</h2><p>Vurderte kildeposter valgt: '+str(data['reviews_in_'+scope])+'</p><p>Valgt samlet uttrekksvurdering: '+escape(decision)+'</p><p>')
        txt.append(' · '.join(link(scope+'-rapport-utkast.'+ext,label) for ext,label in (('html','HTML'),('pdf','PDF'),('docx','Word'),('odt','LibreOffice (ODT)')) if (folder/(scope+'-rapport-utkast.'+ext)).is_file()))
        txt.append('</p><p>'+' · '.join(link(n.replace('depot-',scope+'-',1),label) for n,label in ANNEXES.items() if (folder/n.replace('depot-',scope+'-',1)).is_file())+'</p>')
        txt.append('<p>'+' · '.join(link(scope+suffix,label) for suffix,label in (('-faglige-vurderinger.html','Faglig register'),('-detaljer/side-000001.html','Funnregister'),('-delingsoversikt.json','Delingsoversikt (lokal)')))+'</p></section>')
    return ''.join(txt)+'<section><h2>Kontrollgrunnlag</h2><p>'+link('rapportgrunnlag.json','Rapportgrunnlag')+' · '+link('evidensmanifest.json','SHA-256-evidensmanifest')+'</p></section></body></html>'
