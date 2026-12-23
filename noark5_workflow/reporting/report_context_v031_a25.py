"""Recipient-bound archive/period presentation from the already verified A32 model.

No new reading of Source/Work and no reassessment. Reuses the existing annual
renderer and period candidate projection. All new pages are part of the A32
manifest and the exact A23 frozen bytes.
"""
from collections import Counter
from html import escape
import json

from . import qa_complete_report_v023_a13 as complete
from .period_assessment_a16 import review_candidate, part_review_candidate, period_record_label

DATE_LABELS={'folder_created':'Mappe – opprettetDato','registration_created':'Registrering – opprettetDato',
             'journal_date_archive_structure':'Journalpost – journaldato',
             'document_description_created':'Dokumentbeskrivelse – opprettetDato',
             'document_object_parent_created':'Dokumentobjekt – overordnet opprettetDato'}
from .report_package_a16 import _yearly_section
from .yearly_volume_a16 import METRICS

ANNEXES = {
    'depot-vedlegg-a-uttrekk.html': 'Vedlegg A – Uttrekk og årsvolum',
    'depot-vedlegg-b-arkivdeler.html': 'Vedlegg B – Arkivdeler',
    'depot-vedlegg-c-avvik.html': 'Vedlegg C – Avvik og kontrollgrunnlag',
    'depot-vedlegg-d-perioder.html': 'Vedlegg D – Perioder og vurderinger',
}
COUNTS = (
    ('archive_count', 'Arkiv'), ('archive_part_count', 'Arkivdeler'),
    ('classification_system_count','Klassifikasjonssystemer'), ('class_count','Klasser'),
    ('folder_count', 'Mapper'), ('registration_count', 'Registreringer'),
    ('journalpost_count', 'Journalposter'), ('document_description_count', 'Dokumentbeskrivelser'),
    ('document_object_count', 'Dokumentobjekter'),
)


def h(value):
    return escape(str(value if value is not None and value != '' else 'Ikke dokumentert'), quote=True)


def count(value):
    return value if type(value) is int and value >= 0 else None


def table(headers, rows):
    return ('<table><thead><tr>' + ''.join('<th>'+h(v)+'</th>' for v in headers) +
            '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+h(v)+'</td>' for v in row)+'</tr>'
                                            for row in rows) + '</tbody></table>')


def parts(model):
    return [p for p in (model.get('archive_parts') or ()) if isinstance(p, dict)]


def years(value):
    return ' – '.join(map(str, value)) if isinstance(value, (tuple, list)) and len(value) == 2 else 'Ikke dokumentert'


def _identity(part):
    value = part.get('archive_part')
    return value if isinstance(value, dict) else {}


def _annual(model, *, compact=False):
    # The established chart normalizes missing series to zero. Only invoke it
    # if every selected archive part has the four required series documented.
    # Registration remains independently optional in the existing renderer.
    entries = parts(model)
    if not entries or any(not isinstance(p.get('yearly_volume'), dict) or
        any(not isinstance(p['yearly_volume'].get(k), dict) or not p['yearly_volume'][k] or
            any(not str(y).isdigit() or not 1000 <= int(y) <= 9999 or count(n) is None
                for y, n in p['yearly_volume'][k].items()) for k in METRICS) for p in entries):
        return '<p>Komplett lagret årsserie mangler i dette omfanget. Ikke tolket som null.</p>'
    return ('<p>Lagret årsvolum fra arkivdelene; separate datofelt og overlappende kategorier. '
            'Antall er ikke en faglig beslutning.</p>' + _yearly_section(None, model, compact=compact))


def _status(catalog, selected, family, scope):
    matches = [r for r in catalog.rows if r['family'] == family and r['scope_id'] == scope]
    if not matches:
        return 'Ingen registrert vurdering i rapportgrunnlaget'
    if len(matches) != 1 or matches[0]['blocked']:
        return 'Uverifiserbar eller uentydig vurdering'
    if matches[0]['id'] not in selected:
        return 'Registrert, ikke valgt til denne rapporten'
    return matches[0]['status']


def _period_status(catalog, selected, scope):
    matches = [r for r in catalog.rows if r['family'] == 'Periodevurdering' and r['scope_id'] == scope]
    if len(matches) == 1 and not matches[0]['blocked'] and matches[0]['id'] in selected:
        return period_record_label(matches[0])
    return _status(catalog, selected, 'Periodevurdering', scope)



def _short_control(value):
    # Full profile hash remains in the exact machine-readable source register.
    if isinstance(value,str) and value.startswith('FORMAT:') and value.count(':')==2:
        return 'FORMAT: '+value.rsplit(':',1)[1]
    return value


def _period_html(model, stats):
    stats=stats or {}
    declared=(model.get('period_reconciliation') or {}).get('declared_period') or {}
    period=review_candidate(model)
    identity=stats.get('identity') or {}
    active=[_identity(p).get('title') for p in parts(model)
            if str(_identity(p).get('status') or '').casefold()=='aktiv periode']
    state=('Vurdering kreves etter lagret periodegrunnlag' if period['needs_review'] is True else
           'Ingen forskjell på sammenlignede ytterår' if period['needs_review'] is False else 'Ikke dokumentert')
    return ('<h3>Periodegrunnlag – må avstemmes faglig</h3>'+table(
        ('Kilde / betydning','Registrert opplysning'),[
        ('Jobbnavn (registrert, ikke periodebevis)', stats.get('job_name')),
        ('Arkade (rapportert, ikke verifisert)',identity.get('period_from_arkade_not_verified')),
        ('Oppgitt periode i depotgrunnlaget',h(declared.get('start_date'))+' – '+h(declared.get('end_date'))),
        ('DWM observerte ytterår',years(period.get('observed_years'))),
        ('Avstemming i lagret periodegrunnlag',state),
        ('Arkivdeler med registrert aktiv periode',', '.join(str(v) for v in active if v) if active else 'Ingen påvist i lagret grunnlag'),
        ])+'<p>Ulike perioder og aktive arkivdeler må avstemmes mot arkivskaperens periodisering. '
        'Valgt faglig beslutning og eventuell begrunnelse vises separat; ingen automatisk korrigering.</p>')


def _inventory_html(stats, summary):
    stats=stats or {}
    inv=stats.get('inventory')
    rows=stats.get('format_rows') or []
    body='<h3>Fysisk dokumentinventar</h3>'
    if not inv:
        body+='<p>Fysiske dokumentfiler: Ikke dokumentert med verifisert lagret A210-inventar. Dokumentobjekter og PRONOM-observasjoner er ikke fysiske filantall.</p>'
    body+=table(('Måling','Lagret antall','Kilde og omfang'),[
        ('Dokumentbeskrivelser',count(summary.get('document_description_count')),'Lagret depotgrunnlag'),
        ('Dokumentobjekter',count(summary.get('document_object_count')),'Lagret depotgrunnlag'),
        ('Fysiske dokumentfiler',inv['files'] if inv else 'Ikke dokumentert','A210 / '+str(inv['scope']) if inv else 'Verifisert A210 mangler'),
        ('PRONOM-observasjoner',sum(r[2] for r in rows) if rows else 'Ikke dokumentert','Valgt PRONOM-statistikk; annet omfang enn fysisk inventar')])
    if inv:
        body+='<p>Lagret Siegfried-kjøring: '+h(inv['run_id'])+' · SHA-256: '+h(inv['sha'])+'. Ingen ny filskanning. Differanser er ikke i seg selv avvik.</p>'
    return body


def _format_summary(stats):
    rows=(stats or {}).get('format_rows') or []
    if not rows:
        return '<h3>Filformatstatus</h3><p>Komplett profilvurdering ikke dokumentert. Se vedlegg C.</p>'
    totals=Counter()
    groups=Counter()
    for puid,name,n,status in rows:
        totals[status]+=n
        groups[status]+=1
    return ('<h3>Filformatstatus</h3><p>'+str(len(rows))+' PUID-grupper · '+str(sum(totals.values()))+' observasjoner. Identifikasjon og profilstatus, ikke filvalidering eller depotgodkjenning.</p>'+
            table(('Profilstatus','PUID-grupper','Observasjoner'),[(status,groups[status],totals[status]) for status in sorted(totals)])+
            '<p>Se vedlegg C for komplett formatoversikt og kildebelegg.</p>')


def _formats_html(stats):
    stats=stats or {}
    rows=stats.get('format_rows') or []
    if rows:
        ev=stats['format_source']
        return ('<h2>Komplett PRONOM-oversikt – valgt formatprofil</h2><p>'+h(stats['profile'])+
                ' · '+str(len(rows))+' PUID-grupper · '+str(sum(r[2] for r in rows))+
                ' observasjoner. Ikke fysisk filantall. Kilde: '+h(ev['path'])+' · SHA-256: '+h(ev['sha256'])+'</p>'+
                table(('PUID','Filtype / formatversjon','Observasjoner','Profilstatus'),rows))
    inv=stats.get('inventory')
    if inv:
        return ('<h2>Komplett lagret Siegfried-formatoversikt</h2><p>Ikke ny vurdering etter formatprofil.</p>'+
                table(('PUID','Filtype','Formatversjon','Antall'),[(g.get('puid'),g.get('format'),g.get('version'),g.get('count')) for g in inv['groups']]))
    return '<h2>Komplett PRONOM-oversikt</h2><p>Verifisert komplett statistikk ikke tilgjengelig i valgt grunnlag.</p>'


def summary_html(catalog, rows, *, sections, scope='depot', compact=False, statistics=None, detail_modules=None):
    from .report_composition_v032_a8 import DETAIL_MODULES
    details=set(DETAIL_MODULES if detail_modules is None else detail_modules)
    selected = {r['id'] for r in rows}
    model = catalog.report_model
    summary = model.get('summary') or {}
    out = ['<h2>Uttrekkets innhold og omfang</h2>',
           '<p>Lagrede vurderinger og tekniske observasjoner vises separat. '
           'Rapportutkastet registrerer ikke et nytt vedtak.</p>',
           '<p><b>Uttrekksvurdering:</b> ' + h(_status(catalog, selected, 'Depotvurdering', 'extract')) + '</p>',
           '<p><b>Periodevurdering:</b> ' + h(_period_status(catalog, selected, 'extract')) + '</p>']
    if 'summary' in sections:
        period = review_candidate(model)
        declared=(model.get('period_reconciliation') or {}).get('declared_period') or {}
        if 'period' in details:out += ['<p>Oppgitt periode: '+h(declared.get('start_date'))+' – '+h(declared.get('end_date'))+
                ' · Observerte ytterår: '+h(years(period.get('observed_years')))+
                '. Jobbnavn og periodetekster er ikke i seg selv verifisering av uttrekkets innhold.</p>']
        out += [table(('Objekttype', 'Lagret antall'), [(label, count(summary.get(k))) for k,label in COUNTS]),
                _inventory_html(statistics, summary) if 'inventory' in details else '', _format_summary(statistics) if 'formats' in details else '', _period_html(model, statistics) if 'period' in details else '', '<h3>Årsvolum</h3>' if 'annual' in details else '', ('<p>Se vedlegg A for årsfordeling.</p>' if compact else _annual(model, compact=True)) if 'annual' in details else '']
    if 'parts' in sections:
        entries = parts(model)
        ids = Counter(str(_identity(p).get('system_id') or '') for p in entries)
        data = []
        for part in entries:
            ident = _identity(part); sid = str(ident.get('system_id') or '')
            valid = bool(sid and ids[sid] == 1)
            candidate = part_review_candidate(model, sid) if valid else {}
            data.append((ident.get('title'), ident.get('archive_period_start_date'),
                         ident.get('archive_period_end_date'), ident.get('created_date'), ident.get('closed_date'), ident.get('status'), years(candidate.get('dwm_observed_years')),
                         _status(catalog, selected, 'Arkivdelvurdering', 'part:'+sid) if valid else 'Uentydig arkivdel',
                         _period_status(catalog, selected, 'part:'+sid) if valid else 'Uentydig arkivdel'))
        metrics=('folder_count','journalpost_count','document_description_count','document_object_count')
        volume_rows=[(_identity(part).get('title'),*(count(part.get(k)) for k in metrics)) for part in entries]
        totals=[sum(row[i] for row in volume_rows) if volume_rows and all(row[i] is not None for row in volume_rows) else None for i in range(1,5)]
        check=[('Ikke sammenlignbart' if n is None or count(summary.get(k)) is None else 'Samsvar' if n==summary[k] else 'Avvik') for k,n in zip(metrics,totals)]
        out += ['<h3>Arkivdeler – volum</h3>', table(('Arkivdel','Mapper','Journalposter','Dok.beskr.','Dok.obj.'),
            volume_rows+[('Totalt – arkivdeler',*totals),('Uttrekkets hovedtall',*(count(summary.get(k)) for k in metrics)),('Avstemming',*check)]),
                '<h3>Arkivdeler og perioder</h3>' if 'period' in details else '', table(('Arkivdel', 'Deklarert start', 'Deklarert slutt', 'OpprettetDato', 'AvsluttetDato', 'Arkivdelstatus', 'Observerte år',
                       'Depotvurdering', 'Periodevurdering'), data) if data and 'period' in details else '<p>Arkivdelgrunnlag mangler.</p>' if 'period' in details else '']
    if scope == 'ks':
        return ''.join(out)
    excluded = Counter(r['family'] for r in catalog.rows if not r['blocked'] and r['id'] not in selected)
    blocked = Counter(r['family'] for r in catalog.rows if r['blocked'])
    from .qa_checklist_v021_a15 import POINTS
    controls = {p['id'] for p in POINTS if p['kind']=='control'}
    answered = {r['evidence'].get('point_id') for r in catalog.rows
                if r['family']=='Depotets sjekkliste' and r['scope_id']=='extract'
                and not r['blocked'] and r['evidence'].get('kind')=='control'} & controls
    out += ['<h3>Sjekklistestatus (hele uttrekket)</h3>',
            '<p>'+str(len(answered))+' av '+str(len(controls))+' kontrollpunkter med registrert svar. '
            'Status er ikke en godkjenningsgrad. Inkludering følger eksplisitte innholdsvalg.</p>',
            '<h3>Rapportavgrensning</h3>',
            table(('Familie', 'Valgt', 'Ikke valgt', 'Sperret'),
                  [(family, sum(r['family']==family for r in rows), excluded[family], blocked[family])
                   for family in sorted({r['family'] for r in catalog.rows})]),
            '<p>Sjekklisten gjelder en bredere depotprosess. Valgte sjekklistesvar er ikke dokumentasjon '
            'på fullført sjekkliste eller et krav om 100 % for å vurdere uttrekket. '
            'Sperrede registreringer er ikke gjengitt som vurderinger.</p>']
    reasons = Counter((r['family'], r['blocked']) for r in catalog.rows if r['blocked'])
    if reasons:
        out += ['<h3>Sperrede fagposter – årsak</h3>',
                table(('Familie','Sperreårsak','Antall'),
                      [(family,reason,n) for (family,reason),n in sorted(reasons.items())])]
    return ''.join(out)



def _group_links(groups, scope):
    from .report_layout_v032_a6 import note_reference
    if not groups:return ''
    result='<h2>Samlede avviksvurderinger</h2><p>Begrunnelser finnes i hovedrapporten:</p><ul>'
    for anchor,(event,n) in sorted(groups.items()):
        ref=note_reference(event['group_review']['id'],event['status'],event['comment'],(event.get('author') or {}).get('display_name'))
        result+='<li><a href="'+scope+'-rapport-utkast.html#'+h(anchor)+'">'+h(ref)+'</a> – '+str(n)+' kildeposter</li>'
    return result+'</ul>'

def write_depot_context(folder, catalog, rows, language, *, sections, section_renderer, cancelled=None, groups=None, scope='depot', statistics=None, detail_modules=None, annexes_selected=None):
    """Add recipient-bound pages; no unselected comments or recipient data."""
    from .report_composition_v032_a8 import DETAIL_MODULES
    details=set(DETAIL_MODULES if detail_modules is None else detail_modules)
    model = catalog.report_model
    chosen = {r['id'] for r in rows}
    period = review_candidate(model)
    declared = (model.get('period_reconciliation') or {}).get('declared_period') or {}
    entries = parts(model)
    ids = Counter(str(_identity(p).get('system_id') or '') for p in entries)
    annexes = {name.replace("depot-", scope+"-", 1): label for name,label in ANNEXES.items()}
    names = list(annexes)
    available = [names[0]] if 'summary' in sections else []
    if 'parts' in sections:
        available.append(names[1])
        if 'period' in details:available.append(names[3])
    if 'findings' in sections or 'tests' in sections:
        available.append(names[2])
    if annexes_selected is not None:
        from app.report_profiles_v032_a12 import ANNEXES as BLOCKS
        if not set(annexes_selected)<=set(BLOCKS):raise ValueError('Ukjent vedlegg.')
        available=[name for key,name in zip(BLOCKS,names) if key in annexes_selected]
    available = [name for name in names if name in available]
    links = ' · '.join('<a target="_blank" rel="noopener" href="'+name+'">'+h(annexes[name])+'</a>' for name in available)
    navigation = '<nav><a href="'+scope+'-rapport-utkast.html">Hovedrapport</a>'+(' · '+ ' · '.join(
        '<a href="'+n+'">'+h(annexes[n])+'</a>' for n in available) if available else '')+'</nav>'
    from .professional_report_v027_a32 import _insert
    overview = folder/(scope+'-rapport-utkast.html')
    # Use the existing selected A32 row, never a separate decision or an
    # unselected comment. Present the actual professional conclusion first.
    main = '<h2>Samlet faglig vurdering av uttrekket</h2>'
    later = ''
    decisions = [r for r in rows if r['family']=='Depotvurdering' and r['scope_id']=='extract']
    if len(decisions)==1:
        r=decisions[0];ev=r['evidence'];formal=ev.get('formal_decision') or {}
        main += '<p><b>'+('Registrert formell beslutning: ' if formal else 'Registrert faglig konklusjon: ')+h(r['status'])+'</b></p>'
        if ev.get('ingress'):
            main += '<div class="dwm-assessment-ingress"><p><b>Ingress</b></p><p>'+h(ev['ingress']).replace('\n','<br>')+'</p></div>'
        position = ev.get('main_text_position','top')
        if position == 'top':
            main += '<div class="dwm-assessment-main-top"><p><b>Faglig begrunnelse (hovedtekst)</b></p><p>'+h(r['text']).replace('\n','<br>')+'</p></div>'
        elif position == 'later':
            later = '<h2>Faglig begrunnelse – hovedtekst</h2><p class="dwm-assessment-main-later">'+h(r['text']).replace('\n','<br>')+'</p>'
        else:
            main += '<p>Hovedtekst ikke valgt til denne rapporten.</p>'
        if formal:
            main += '<h3>Vilkår og beslutningsgrunnlag</h3>'+table(('Myndighet / fullmakt','Journalreferanse','Vilkår / restavvik'),
                          [(formal.get('authority'),formal.get('journal_reference'),formal.get('conditions'))])
        from .professional_report_v027_a32 import decision_text_warning
        if ev.get('decision_text_conflict') or decision_text_warning(r):
            main += '<div class="dwm-assessment-conflict"><p class="notice"><b>Kontroller beslutning og begrunnelse:</b> Teksten omtaler aksept, mens registrert status krever avklaring eller nytt uttrekk. Vurderingen er ikke endret.</p></div>'
        main += '<p>'+h(r['author'])+' · '+h(r['recorded_at'])+'</p><p class="small">'+h('Tidligere faglig vurdering. Rapporteksport er ikke et nytt vedtak.' if formal else ev.get('note'))+'</p>'
    else:
        main += '<p>'+h(_status(catalog,chosen,'Depotvurdering','extract'))+'</p>'
    nav = '<nav><b>Vedlegg:</b> '+(links+' · ' if links else '')
    html = overview.read_text(encoding='utf-8')
    # Move the generated group overview ahead of technical details while
    # retaining its original IDs (detail links still resolve).
    original_group_html=complete._group_summary_html(groups or {})
    group_html=complete._group_summary_html(groups or {}, {str(_identity(p).get('system_id')): _identity(p).get('title') for p in entries if ids[str(_identity(p).get('system_id') or '')]==1 and _identity(p).get('title')})
    if original_group_html and original_group_html in html:html=html.replace(original_group_html,'',1)
    # Remove duplicated generated assessment heading/section from the
    # existing supplement preview; retain its register links and other rows.
    old_section=section_renderer(sorted(rows,key=lambda r:{'Depotvurdering':0,'Arkivdelvurdering':1,'Periodevurdering':2}.get(r['family'],3)),language,preview=True)
    other=[r for r in rows if r not in decisions]
    if old_section in html:
        html=html.replace(old_section,section_renderer(other,language,preview=True) if other else '',1)
    context=summary_html(catalog, rows, sections=sections, scope=scope, compact=names[0] in available, statistics=statistics, detail_modules=details)
    if names[2] not in available:
        context=context.replace(' Se vedlegg C.','').replace('Se vedlegg C for komplett formatoversikt og kildebelegg.','Detaljert formatvedlegg er ikke valgt.')
    grouped=groups or {}
    context += '<h3>Faglige registreringer i denne rapporten</h3>'+table(('Registreringstype','Antall'),[
        ('Samlevurderinger av tekniske kildeposter',len(grouped)),
        ('Kildeposter i valgte samlevurderinger',sum(n for _,n in grouped.values())),
        ('Samlet uttrekksvurdering',len(decisions)),
        ('Øvrige valgte faglige registreringer',len(other))])+'<p>Samlevurderinger, kildeposter og arkivobjekter er ulike måleenheter. Se komplett funnstatus for alle direkte vurderte kildeposter; medlemstall skal ikke tolkes som unike objekter.</p>'
    # Main is the reader-facing summary; technical IDs and detailed years
    # remain in annexes. The base A13 section is redundant here.
    if 'parts' in sections:
        import re
        html=re.sub(r'<h2>Arkivdeler og perioder \(lagret kildegrunnlag\)</h2><table>.*?</table>', '', html, count=1, flags=re.S)
    # Move remaining selected notes before technical figures, not after them.
    other_section=section_renderer(other,language,preview=True) if other else ''
    if other_section and other_section in html:
        html=html.replace(other_section,'',1)
    nav += '<a target="_blank" rel="noopener" href="'+scope+'-faglige-vurderinger.html">Faglig register</a> · <a target="_blank" rel="noopener" href="'+scope+'-detaljer/side-000001.html">Komplett funnregister</a></nav>'

    where=html.find('<h2>')  # generated first technical heading
    if where<0:where=html.index('</body>')
    html=html[:where]+nav+main+context+later+group_html+('<div class="dwm-professional-preview">'+other_section+'</div>' if other_section else '')+html[where:]
    overview.write_text(html,encoding='utf-8')
    for name in available:
        complete._check_cancel(cancelled)
        if name == names[0]:
            content = (table(('Objekttype','Lagret antall'),
                             [(label,count((model.get('summary') or {}).get(k))) for k,label in COUNTS]) +
                       (_inventory_html(statistics, model.get('summary') or {}) if 'inventory' in details else '')+('<h2>Årsvolum</h2>'+_annual(model) if 'annual' in details else ''))
        elif name == names[1]:
            out = []
            for part in entries:
                complete._check_cancel(cancelled)
                ident = _identity(part); sid = str(ident.get('system_id') or '')
                valid = bool(sid and ids[sid]==1)
                out += ['<h2>'+h(ident.get('title'))+'</h2><p class="small">System-ID: '+h(sid)+'</p>',
                        table(('Objekttype','Lagret antall'), [(label,count(part.get(k))) for k,label in COUNTS[2:]]),
                        table(('Deklarert start','Deklarert slutt','OpprettetDato','AvsluttetDato','Arkivdelstatus','Periodevurdering'),
                              [(ident.get('archive_period_start_date'),ident.get('archive_period_end_date'),
                                ident.get('created_date'),ident.get('closed_date'),ident.get('status'),
                                _period_status(catalog,chosen,'part:'+sid) if valid else 'Uentydig arkivdel')]) if 'period' in details else '',
                        '<p>Depotvurdering: '+h(_status(catalog,chosen,'Arkivdelvurdering','part:'+sid)
                                               if valid else 'Uentydig arkivdel')+'</p>',
                        _annual({'archive_parts':[part]}) if 'annual' in details else '']
                if valid:
                    out.append('<div class="dwm-screen-only">'+section_renderer([r for r in rows if r['family']=='Arkivdelvurdering'
                                                  and r['scope_id']=='part:'+sid],language)+'</div>')
                    out.append('<div class="dwm-screen-only">'+_group_links({k:v for k,v in (groups or {}).items() if v[0]['group_review'].get('part')==sid},scope)+'</div>')
            content = ''.join(out) or '<p>Arkivdelgrunnlag mangler.</p>'
        elif name == names[2]:
            from .report_presentation_v032_a7 import status_label
            technical = Counter(); open_counts=Counter(); info_counts=Counter(); selected_counts=Counter(); format_rows=Counter()
            direct_count=0; direct_preview=[]
            with (folder/(scope+'-funn.jsonl')).open(encoding='utf-8-sig') as stream:
                for line in stream:
                    complete._check_cancel(cancelled)
                    if line.strip():
                        record=json.loads(line)
                        key=(record.get('source',''),_short_control(record.get('test_id','')),record.get('severity',''))
                        technical[key]+=1
                        if record.get('professional_status')=='Ikke vurdert':
                            if record.get('requires_review') is False:info_counts[key]+=1
                            else:open_counts[key]+=1
                        if record.get('review_selected_for_report') is True:
                            selected_counts[key]+=1
                            if not record.get('review_group_id'):
                                direct_count+=1
                                if len(direct_preview)<100:
                                    direct_preview.append((key[0],key[1],record.get('message'),
                                        complete.STATUSES.get(record.get('professional_status'),record.get('professional_status')),
                                        record.get('review_comment'),record.get('reviewed_by'),record.get('reviewed_at')))
                        if key[0]=='DWM – valgt formatprofil':
                            format_rows[record.get('message','')]+=1
            content = '<div class="dwm-screen-only">'+_group_links(groups or {},scope)+'</div>' + '<h2>Tekniske kildeposter per kontroll</h2>' + table(
                ('Kilde','Kontroll','Kildestatus','Kildeposter','Krever vurdering (uvurdert)','Informasjon (uvurdert)','Vurdering valgt'),[(key[0],key[1],status_label(key[2]),n,open_counts[key],info_counts[key],selected_counts[key]) for key,n in sorted(technical.items())]) + ('<p>Tekniske avvik og vurderte enkeltfunn holdes adskilt.</p>'
                       '<p class="dwm-screen-only"><a href="'+scope+'-detaljer/side-000001.html">Fullt funnregister med valgte vurderinger</a> · '
                       '<a href="'+scope+'-funn.csv">CSV</a> · <a href="'+scope+'-funn.jsonl">JSONL</a></p>'+
                       '<p class="dwm-screen-only"><a href="'+scope+'-faglige-vurderinger.html">Valgte øvrige faglige vurderinger</a></p>')
            if direct_count:
                content += '<h2>Individuelle faglige funnvurderinger</h2><p>Viser '+str(len(direct_preview))+' av '+str(direct_count)+' valgte individuelle vurderinger. Hele registeret følger rapportpakken; vedlegg E kan velges for komplett PDF-register.</p>'+table(
                    ('Kilde','Kontroll','Melding','Faglig status','Merknad','Registrert av','Tidspunkt'),direct_preview)
            if 'formats' in details:content += _formats_html(statistics)
            if format_rows and 'formats' in details:
                content += '<h2>Filformat – rapporterte merknader og observasjoner</h2>'+table(('Melding fra valgt formatprofil','Kildeposter'),sorted(format_rows.items()))
        else:
            content = (_period_html(model, statistics)+table(('Oppgitt start','Oppgitt slutt','Observerte ytterår'),
                             [(declared.get('start_date'),declared.get('end_date'),years(period.get('observed_years')))])+
                       table(('Datofelt','Observerte år'),[(DATE_LABELS.get(k,k),years(v)) for k,v in period['source_years'].items()])+
                       table(('Arkivdel','Deklarert start','Deklarert slutt','OpprettetDato','AvsluttetDato','Arkivdelstatus','Observerte år','Periodevurdering'),
                             [(_identity(p).get('title'),
                               _identity(p).get('archive_period_start_date'),_identity(p).get('archive_period_end_date'),
                               _identity(p).get('created_date'),_identity(p).get('closed_date'),_identity(p).get('status'),
                               years(part_review_candidate(model,str(_identity(p).get('system_id')))['dwm_observed_years'])
                               if _identity(p).get('system_id') and ids[str(_identity(p)['system_id'])]==1 else 'Uentydig',
                               _period_status(catalog,chosen,'part:'+str(_identity(p)['system_id']))
                               if _identity(p).get('system_id') and ids[str(_identity(p)['system_id'])]==1 else 'Uentydig')
                              for p in entries])+
                       '<p>Valgte vurderte år og begrunnelser er ikke erstatning for oppgitt eller observert periode.</p>'+
                       '<div class="dwm-screen-only">'+section_renderer([r for r in rows if r['family']=='Periodevurdering'],language,preview=True)+'</div>'+
                       '<p class="dwm-screen-only"><a href="'+scope+'-faglige-vurderinger.html">Fullstendig valgt fagregister</a></p>')
        html=complete._html_start(annexes[name])+navigation+'<h1>'+h(annexes[name])+'</h1>'+content+'</body></html>\n'
        (folder/name).write_text(html,encoding='utf-8')
    return [overview.name, *available]
