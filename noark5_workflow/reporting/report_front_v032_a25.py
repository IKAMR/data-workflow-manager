"""Optional concise first page and explicit, literal resource text rendering."""
from html import escape


def _short(value,limit=145):
    text=' '.join(str(value or 'Ikke oppgitt').split())
    return escape(text if len(text)<=limit else text[:limit-1]+'…')


def summary_front(html,snapshot,identity,actors,technical,selected,*,template='summary',letter_context=None,finding_count=None,annex_ids=(),archive_part_count=None):
    """No inferred approval or replacement of the selected full assessment."""
    job=snapshot.get('work_identity') or {}
    start=html.find('<h1>');position=html.find('</h1>')
    if start<0 or position<start:raise ValueError('Rapporthode mangler.')
    letter=template=='letter'
    letter_fields=''
    scope=''
    if letter:
        from app.report_letter_v032_a29 import FIELDS, defaults
        for key,label in FIELDS.items():
            value=(letter_context or defaults())[key]
            if value:
                letter_fields+='<p><b>'+escape(label)+':</b> '+escape(value)+'</p>'
        part_text=('<b>Arkivdeler (rapportgrunnlag):</b> '+str(archive_part_count)+' · ' if archive_part_count is not None else '')
        scope=('<p><b>Omfang og vedlegg</b></p><p>'+part_text+'<b>Tekniske kildeposter:</b> '+escape(str(finding_count))+
               ' · <b>Vedlegg A–D:</b> '+escape(', '.join(annex_ids) or 'Ingen valgt')+
               '. Komplett funnregister følger rapportpakken.</p>')
    # Take only the already recipient-filtered text; move it, do not copy.
    import re
    assessment = []
    for name in ('dwm-assessment-ingress','dwm-assessment-main-top','dwm-assessment-conflict'):
        pattern = r'<div class="'+name+r'">(.*?)</div>'
        match = re.search(pattern,html,re.S)
        if match:
            assessment.append(match.group(1))
            html=html[:match.start()]+html[match.end():]
    front=('<div class="dwm-summary-front">'+
           ('<p><b>Emne:</b> Faglig kontroll og vurdering av arkivuttrekk</p>' if letter else '')+
           '<p><b>Leveranse:</b> '+_short(job.get('job_id'),60)+' · '+_short(job.get('job_name') or job.get('extraction_label'))+'</p>'
           '<p><b>Arkivskaper:</b> '+_short(actors['archive_creator'])+'</p>'
           '<p><b>Arkiveier:</b> '+_short(actors['archive_owner'])+'</p>'
           '<p><b>Arkivdepot:</b> '+_short(actors['depot'])+'</p>'
           '<p><b>Utførende:</b> '+_short(actors['reviewer'])+'</p>'
           '<p><b>Rapportdato:</b> '+_short(identity['generated_at'][:10])+'</p>'+
           letter_fields+
           ('<p><b>Faglig vurdering</b></p>' if letter else '')+
           '<p><b>Teknisk status (lagret):</b> '+_short(technical)+'</p>'
           '<p><b>Valgt samlet vurdering:</b> '+_short(selected,200)+'</p>'+''.join(assessment)+
           '<p>Rapporten er et utkast. Eksport er ikke et nytt depotvedtak. '
           'Fullstendige valgte felt og kontrollgrunnlag følger '
           'etter sammendraget og i valgte vedlegg.</p>'+scope+'</div>'+
           '<div class="dwm-page-break"></div><h2>Faglig kontroll- og vurderingsgrunnlag</h2>')
    style='<style>.dwm-summary-front{max-width:900px;padding:12px 0}.dwm-summary-front p{margin:10px 0}.dwm-page-break{border-top:1px solid #cad9e5;margin:22px 0}@media print{.dwm-page-break{break-after:page;border:none;margin:0}}</style>'
    title='Faglig brevutkast – UTKAST' if letter else 'Kort faglig sammendrag – UTKAST'
    html=html[:start]+'<h1>'+title+'</h1>'+front+html[position+5:]
    return html.replace('</head>',style+'</head>',1)


def resource_section(frozen,resolved=(),selected=()):
    static={item['resource']['data']['resource_id']:(item['resource'],item['resource']['data']['body'],'')
            for item in frozen}
    dynamic={}
    for item in resolved:
        if 'omitted' in item:continue
        proposal=item['proposal'];row=proposal['resource']
        label=('Bekreftet tekstforslag' if item['decision']['text']==proposal['suggested_text']
               else 'Faglig redigert og bekreftet tekstforslag')
        dynamic[row['data']['resource_id']]=(row,item['decision']['text'],label)
    included={**static,**dynamic}
    order=[row['data']['resource_id'] for row in selected] if selected else list(included)
    if not included:return ''
    out=['<h2>Valgte standardtekster</h2>']
    for rid in order:
        if rid not in included:continue
        row,body,label=included[rid];data=row['data']
        out.append('<h3>'+escape(row['name'])+'</h3><p class="small">'+escape(
            data['module']+' · '+data['owner']+' · '+data['language']+' · revisjon '+str(data['revision'])+
            (' · '+label if label else ''))+'</p>')
        out.extend('<p>'+escape(line)+'</p>' for line in body.splitlines() if line.strip())
    return ''.join(out)
