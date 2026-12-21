"""Recipient-bound archive/period presentation from the already verified A32 model.

No new reading of Source/Work and no reassessment. Reuses the existing annual
renderer and period candidate projection. All new pages are part of the A32
manifest and the exact A23 frozen bytes.
"""
from collections import Counter
from html import escape

from . import qa_complete_report_v023_a13 as complete
from .period_assessment_a16 import review_candidate, part_review_candidate, period_record_label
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


def summary_html(catalog, rows, *, sections):
    selected = {r['id'] for r in rows}
    model = catalog.report_model
    summary = model.get('summary') or {}
    out = ['<h2>Depotets aktuelle rapportgrunnlag</h2>',
           '<p>Lagrede vurderinger og tekniske observasjoner vises separat. '
           'Rapportutkastet registrerer ikke et nytt vedtak.</p>',
           '<p><b>Uttrekksvurdering:</b> ' + h(_status(catalog, selected, 'Depotvurdering', 'extract')) + '</p>',
           '<p><b>Periodevurdering:</b> ' + h(_period_status(catalog, selected, 'extract')) + '</p>']
    if 'summary' in sections:
        out += [table(('Objekttype', 'Lagret antall'), [(label, count(summary.get(k))) for k,label in COUNTS]),
                '<h3>Årsvolum</h3>', _annual(model, compact=True)]
    if 'parts' in sections:
        entries = parts(model)
        ids = Counter(str(_identity(p).get('system_id') or '') for p in entries)
        data = []
        for part in entries:
            ident = _identity(part); sid = str(ident.get('system_id') or '')
            valid = bool(sid and ids[sid] == 1)
            candidate = part_review_candidate(model, sid) if valid else {}
            data.append((ident.get('title'), sid, ident.get('archive_period_start_date'),
                         ident.get('archive_period_end_date'), ident.get('created_date'), ident.get('closed_date'), ident.get('status'), years(candidate.get('dwm_observed_years')),
                         _status(catalog, selected, 'Arkivdelvurdering', 'part:'+sid) if valid else 'Uentydig arkivdel',
                         _period_status(catalog, selected, 'part:'+sid) if valid else 'Uentydig arkivdel'))
        out += [table(('Arkivdel', 'systemID', 'Deklarert start', 'Deklarert slutt', 'OpprettetDato', 'AvsluttetDato', 'Arkivdelstatus', 'Observerte år',
                       'Depotvurdering', 'Periodevurdering'), data) if data else '<p>Arkivdelgrunnlag mangler.</p>']
    excluded = Counter(r['family'] for r in catalog.rows if not r['blocked'] and r['id'] not in selected)
    blocked = Counter(r['family'] for r in catalog.rows if r['blocked'])
    from .qa_checklist_v021_a15 import POINTS
    controls = {p['id'] for p in POINTS if p['kind']=='control'}
    answered = {r['evidence'].get('point_id') for r in catalog.rows
                if r['family']=='Depotets sjekkliste' and r['scope_id']=='extract'
                and not r['blocked'] and r['evidence'].get('kind')=='control'} & controls
    out += ['<h3>Sjekklistestatus (hele uttrekket)</h3>',
            '<p>'+str(len(answered))+' av '+str(len(controls))+' kontrollpunkter med registrert svar. '
            'Status er ikke en godkjenningsgrad. Inkludering følger eksplisitte mottakervalg.</p>',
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


def write_depot_context(folder, catalog, rows, language, *, sections, section_renderer, cancelled=None):
    """Add depot-only pages; no unselected comment or hidden recipient data."""
    model = catalog.report_model
    chosen = {r['id'] for r in rows}
    period = review_candidate(model)
    declared = (model.get('period_reconciliation') or {}).get('declared_period') or {}
    entries = parts(model)
    ids = Counter(str(_identity(p).get('system_id') or '') for p in entries)
    names = list(ANNEXES)
    available = [names[0]] if 'summary' in sections else []
    if 'parts' in sections:
        available.extend((names[1], names[3]))
    if 'findings' in sections or 'tests' in sections:
        available.append(names[2])
    available = [name for name in names if name in available]
    links = ''.join('<li><a href="'+name+'">'+h(ANNEXES[name])+'</a></li>' for name in available)
    navigation = '<nav><a href="depot-rapport-utkast.html">Depotrapport</a>'+(' · '+ ' · '.join(
        '<a href="'+n+'">'+h(ANNEXES[n])+'</a>' for n in available) if available else '')+'</nav>'
    from .professional_report_v027_a32 import _insert
    overview = folder/'depot-rapport-utkast.html'
    overview.write_text(_insert(overview.read_text(encoding='utf-8'),
        summary_html(catalog, rows, sections=sections) + ('<h2>Vedlegg A–D</h2><ul>'+links+'</ul>' if links else '')),
        encoding='utf-8')
    for name in available:
        complete._check_cancel(cancelled)
        if name == names[0]:
            content = (table(('Objekttype','Lagret antall'),
                             [(label,count((model.get('summary') or {}).get(k))) for k,label in COUNTS]) +
                       '<h2>Årsvolum</h2>'+_annual(model)+section_renderer(
                           [r for r in rows if r['family']=='Depotvurdering'], language))
        elif name == names[1]:
            out = []
            for part in entries:
                complete._check_cancel(cancelled)
                ident = _identity(part); sid = str(ident.get('system_id') or '')
                valid = bool(sid and ids[sid]==1)
                out += ['<h2>'+h(ident.get('title'))+' · '+h(sid)+'</h2>',
                        table(('Objekttype','Lagret antall'), [(label,count(part.get(k))) for k,label in COUNTS[2:]]),
                        table(('Deklarert start','Deklarert slutt','OpprettetDato','AvsluttetDato','Arkivdelstatus','Periodevurdering'),
                              [(ident.get('archive_period_start_date'),ident.get('archive_period_end_date'),
                                ident.get('created_date'),ident.get('closed_date'),ident.get('status'),
                                _period_status(catalog,chosen,'part:'+sid) if valid else 'Uentydig arkivdel')]),
                        '<p>Depotvurdering: '+h(_status(catalog,chosen,'Arkivdelvurdering','part:'+sid)
                                               if valid else 'Uentydig arkivdel')+'</p>',
                        _annual({'archive_parts':[part]})]
                if valid:
                    out.append(section_renderer([r for r in rows if r['family']=='Arkivdelvurdering'
                                                  and r['scope_id']=='part:'+sid],language))
            content = ''.join(out) or '<p>Arkivdelgrunnlag mangler.</p>'
        elif name == names[2]:
            content = ('<p>Tekniske avvik og vurderte enkeltfunn holdes adskilt.</p>'
                       '<p><a href="depot-detaljer/side-000001.html">Fullt funnregister med valgte vurderinger</a> · '
                       '<a href="depot-funn.csv">CSV</a> · <a href="depot-funn.jsonl">JSONL</a></p>'+
                       '<p><a href="depot-faglige-vurderinger.html">Valgte øvrige faglige vurderinger</a></p>')
        else:
            content = (table(('Oppgitt start','Oppgitt slutt','Observerte ytterår'),
                             [(declared.get('start_date'),declared.get('end_date'),years(period.get('observed_years')))])+
                       table(('Datofelt','Observerte år'),[(k,years(v)) for k,v in period['source_years'].items()])+
                       table(('Arkivdel','Deklarert start','Deklarert slutt','OpprettetDato','AvsluttetDato','Arkivdelstatus','Observerte år','Periodevurdering'),
                             [(str(_identity(p).get('title') or '')+' · '+str(_identity(p).get('system_id') or ''),
                               _identity(p).get('archive_period_start_date'),_identity(p).get('archive_period_end_date'),
                               _identity(p).get('created_date'),_identity(p).get('closed_date'),_identity(p).get('status'),
                               years(part_review_candidate(model,str(_identity(p).get('system_id')))['dwm_observed_years'])
                               if _identity(p).get('system_id') and ids[str(_identity(p)['system_id'])]==1 else 'Uentydig',
                               _period_status(catalog,chosen,'part:'+str(_identity(p)['system_id']))
                               if _identity(p).get('system_id') and ids[str(_identity(p)['system_id'])]==1 else 'Uentydig')
                              for p in entries])+
                       '<p>Valgte vurderte år og begrunnelser er ikke erstatning for oppgitt eller observert periode.</p>'+
                       section_renderer([r for r in rows if r['family']=='Periodevurdering'],language,preview=True)+
                       '<p><a href="depot-faglige-vurderinger.html">Fullstendig valgt fagregister</a></p>')
        html=complete._html_start(ANNEXES[name])+navigation+'<h1>'+h(ANNEXES[name])+'</h1>'+content+'</body></html>\n'
        (folder/name).write_text(html,encoding='utf-8')
    return [overview.name, *available]
