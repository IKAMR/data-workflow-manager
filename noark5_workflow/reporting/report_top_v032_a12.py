"""Recipient-safe report head and ingress from the frozen report projection."""
from html import escape
from .report_presentation_v032_a7 import status_label

RESPONSIBILITY = ('Rapporten dokumenterer kontrollgrunnlaget og registrerte faglige vurderinger. '
                  'Rapporteksport er ikke i seg selv et nytt depotvedtak. '
                  'Arkivskapers ansvar for innhold, bevaring, kassasjon og leveranse må avklares uavhengig av kontrollresultatet.')


def report_top(html,scope,snapshot,index,overview,counts,presentation,depot,recipient,*,actors=None):
    from app.report_profiles_v032_a12 import TERMS
    from lxml import html as lh
    effective=presentation['effective']; branding=presentation['branding']
    h=lambda value:escape(str(value or 'Ikke oppgitt'))
    scope_label='Faglig rapport' if actors is not None else 'KS-rapport' if scope=='ks' else 'Depotrapport'
    tree=lh.fromstring(html)
    # Selected and already recipient-filtered conclusion, never query Work or
    # copy unselected assessment text into the KS report.
    selected=tree.xpath('//h2[text()="Samlet faglig vurdering av uttrekket"]/following-sibling::p[1]')
    decision=selected[0].text_content() if selected else 'Ingen valgt samlet vurdering'
    identity=snapshot.get('work_identity') or {}
    technical=status_label((snapshot.get('dwm_technical') or {}).get('status'))
    rows={
        'job':('Jobb og leveranse', ' · '.join(str(identity.get(k) or 'Ikke oppgitt') for k in ('job_id','job_name'))),
        'sender':('Aktører og ansvar' if actors is not None else 'Avsender / mottaker',(' · '.join(str(actors[k] or 'Ikke oppgitt') for k in ('archive_creator','archive_owner','depot','reviewer')) if actors is not None else str(depot or 'Ikke oppgitt')+' / '+str(recipient or 'Ikke oppgitt'))),
        'formats':('Valgt formatprofil',str((index.get('format_assessment') or {}).get('label') or 'Ikke dokumentert') + (' – verifisert PRONOM-grunnlag' if (index.get('format_assessment') or {}).get('available') else ' – PRONOM-grunnlag ikke verifisert')),
        'counts':('Funn og oppfølging',f"{overview['finding_count']} tekniske kildeposter · {overview['reviews_in_'+scope]} vurderte kildeposter valgt til rapporten · {counts['group_count']} samlevurderinger · {sum(counts['rest'].values())} kildeposter til oppfølging"),
        'decision':('Valgt samlet vurdering',decision),
        'responsibility':('Ansvarsavgrensning',RESPONSIBILITY),
    }
    top='<div class="dwm-ingress" style="border:1px solid #c3d3dd;padding:10px;margin:10px 0;background:#eef4f8"><p><b>'+h(TERMS[effective['term']])+'</b> – '+h(scope_label)+'</p>'
    top+='<p><b>Teknisk status (lagret):</b> '+h(technical)+' · <b>Rapportstatus:</b> UTKAST – ikke godkjent som rapport</p>'
    if branding:
        keys=['organization_number','department','sender_name'] if effective['header']!='small' else []
        if effective['header']=='full':keys+=['address','postal_code','city','telephone','email','website']
        brand=' · '.join(h(branding[k]) for k in keys if branding.get(k))
        if brand:top+='<p>'+brand+'</p>'
    if effective['intro']:top+='<p>'+h(effective['intro']).replace('\n','<br>')+'</p>'
    for k in effective['top']:
        label,text=rows[k];top+='<p><b>'+h(label)+':</b> '+h(text)+'</p>'
    # The selected conclusion remains in the main document; the ingress
    # is only an optional condensation.
    top+='</div>'
    point=html.find('</h1>')
    if point<0:raise ValueError('Rapporthode mangler.')
    return html[:point+5]+top+html[point+5:]
