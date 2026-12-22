"""A13: complete source-bound KS and depot report package from the A12 index.

All findings are streamed to independent recipient-specific HTML, JSONL and
CSV. Only professional comments explicitly selected for a recipient are shown
in that recipient's report. Neither technical outcomes nor Source are changed.
The whole package is atomically published after final source/review rechecks.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing
import csv
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from typing import Callable, Iterable

from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic

from .qa_review_v021_a13 import group_report_key, STATUSES

from .qa_paged_review_v023_a12 import (
    MODEL as PAGED_MODEL, PagedReviewError, _identity, _open_index,
    finding_key, load_review_events,
)

MODEL = 'dwm.noark5.ks-depot-complete-report.a13.v1'
MAX_PAGE_ROWS = 1000
DEFAULT_PAGE_ROWS = 500
SECTION_IDS = frozenset(('summary', 'findings', 'parts', 'tests', 'sources'))
RECOMMENDATIONS = frozenset(('pending', 'clarify', 'accept', 'conditional', 'followup', 'reject'))
RECOMMENDATION_NAMES = {
    'pending': 'Ingen faglig innstilling registrert',
    'clarify': 'Krever videre avklaring',
    'accept': 'Foreslås godkjent (ikke vedtak)',
    'conditional': 'Foreslås godkjent med merknader (ikke vedtak)',
    'followup': 'Krever oppfølging eller korrigert uttrekk',
    'reject': 'Foreslås ikke godkjent (ikke vedtak)',
}
CSV_FIELDS = ('finding_uid', 'finding_key', 'source', 'test_id', 'severity',
              'message', 'context', 'file', 'lines', 'source_ref', 'metadata_id',
              'xpath', 'object_id', 'archive_part_id', 'technical_status',
              'professional_status', 'review_comment', 'reviewed_by',
              'reviewed_at', 'review_selected_for_report', 'review_group_id', 'review_group_planned_count')
STYLE = '''<style>
body{font:14px/1.55 'Segoe UI',Arial,sans-serif;max-width:1350px;margin:24px auto;padding:0 22px;color:#1a2c3b;background:#fff}
h1{font-size:27px}h2{margin-top:27px;font-size:19px}a{color:#15608f}
.notice{border-left:4px solid #ae7924;background:#fff4d7;padding:12px 16px}
table{width:100%;border-collapse:collapse;margin:12px 0 18px;table-layout:fixed}
th,td{border:1px solid #d7dfe6;text-align:left;padding:7px;vertical-align:top;overflow-wrap:anywhere}
th{background:#eef2f6}.small{font-size:12px;color:#536273}
nav{display:flex;gap:18px;flex-wrap:wrap;margin:18px 0}.muted{color:#536273}
.year-chart{max-width:100%;margin:12px 0 20px}.year-chart svg{display:block;width:100%;height:auto}
@media print{body{max-width:none;margin:12mm;font-size:11pt}tr{break-inside:avoid}}
</style>'''


class CompleteReportError(ValueError):
    """Incomplete, changed or foreign sources must never produce an approved report."""


def _hash_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as fp:
        for block in iter(lambda: fp.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def _h(value) -> str:
    return escape(str(value if value is not None else ''), quote=True)


def _csv_cell(value) -> str:
    if isinstance(value, (list, tuple, dict)):
        text = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    else:
        text = '' if value is None else str(value)
    # Prevent formula execution when opened in spreadsheet applications.
    trimmed = text.lstrip()
    if (trimmed.startswith(('=', '+', '-', '@'))
            or text.startswith(('\t', '\n', '\r'))):
        return "'" + text
    return text


def _event_revision(reviews: dict[str, dict]) -> str:
    """Snapshot the existing append-only review events, never write a second ledger."""
    h = sha256()
    for key, event in sorted(reviews.items()):
        h.update(key.encode('ascii'))
        h.update(json.dumps(event, ensure_ascii=False, sort_keys=True,
                            separators=(',', ':')).encode('utf-8'))
        h.update(b'\n')
    return h.hexdigest()


def _check_cancel(cancelled: Callable[[], bool] | None) -> None:
    if cancelled is not None and cancelled():
        raise CompleteReportError('Rapporteksport avbrutt – ingen ufullstendig rapport publisert')


def _check_binding(work: str | Path, snapshot: dict, index: dict) -> tuple[Path, Path]:
    if (not isinstance(index, dict) or index.get('model_id') != PAGED_MODEL
            or index.get('complete') is not True):
        raise CompleteReportError('Komplett A12-indeks mangler')
    root, db = _open_index(work, index, digest=True)
    uid, depot_rel, depot_sha, _ = _identity(root, snapshot)
    if (uid != index.get('job_uid') or depot_rel != index.get('depot_report_relative')
            or depot_sha != index.get('depot_sha256')):
        raise CompleteReportError('Rapportindeks og valgt Work-jobb har ulik identitet')
    arkade = snapshot.get('a8_paged_index') or (snapshot.get('arkade') or {}).get('a8_paged_index')
    if arkade and (index.get('arkade_index_sha256') != arkade.get('index_sha256')
                   or index.get('arkade_source_sha256') != arkade.get('source_sha256')):
        raise CompleteReportError('Rapportindeks og valgt Arkade-revisjon samsvarer ikke')
    if (snapshot.get("format_assessment") or {}) != (index.get("format_assessment") or {}):
        raise CompleteReportError("Rapportindeks og valgt formatprofil samsvarer ikke")
    return root, db


def _safe_destination(work: Path, destination: str | Path) -> Path:
    from .qa_decision_v021_a13 import _safe_destination as protect
    target = Path(destination).resolve(strict=False)
    job_file = work / 'job.json'
    if job_file.is_symlink() or job_file.stat().st_size > 2 * 1024 * 1024:
        raise CompleteReportError('Utrygg Work-jobbdefinisjon')
    job = json.loads(job_file.read_text(encoding='utf-8-sig'))
    protect(target, work, job, ())
    return target


REPORT_SCOPE = 'faglig'


def review_selected(event, scope):
    if not event:
        return False
    if scope == REPORT_SCOPE:
        # Historical flags are preserved in Work. Either affirmative flag
        # means selected as content; both false remains explicitly excluded.
        return any(event.get('include_in_'+key) is True for key in ('ks','depot'))
    return event.get('include_in_'+scope) is True


def _review_fields(original: dict, event: dict | None, scope: str) -> dict:
    """Show technical evidence in both, but private review text in selected report only."""
    row = dict(original)
    for stale in ('review_status', 'review_comment', 'professional_status',
                  'reviewed_by', 'reviewed_at', 'include_in_ks', 'include_in_depot',
                  'review_selected_for_report', 'review_group_id', 'review_group_planned_count'):
        row.pop(stale, None)
    selected = review_selected(event, scope)
    if not event:
        status = 'Ikke vurdert'
    elif not selected:
        status = 'Faglig vurdering finnes, men er ikke valgt til denne rapporten'
    else:
        status = str(event.get('status') or '')
    row.update(technical_status=str(original.get('severity') or ''),
               professional_status=status,
               review_comment=str(event.get('comment') or '') if selected else '',
               reviewed_by=str((event.get('author') or {}).get('display_name') or '') if selected else '',
               reviewed_at=str(event.get('created_utc') or '') if selected else '',
               review_selected_for_report=selected)
    if selected and event.get('group_review'):
        row.update(review_group_id=event['group_review']['id'],
                   review_group_planned_count=event['group_review']['planned_count'])
    return row


def _group_anchor(event):
    return 'gruppe-' + sha256(json.dumps(group_report_key(event),ensure_ascii=False).encode('utf-8')).hexdigest()


def selected_group_reviews(reviews, scope):
    """Current membership only, independently filtered for the report recipient."""
    groups = {}
    for event in reviews.values():
        if event.get('group_review') and review_selected(event, scope):
            anchor = _group_anchor(event)
            if anchor not in groups:
                groups[anchor] = [dict(event, _group_sources=set(), _group_counts=Counter()), 0]
            elif (event.get('recorded_ns', 0), event.get('event_id', '')) < (groups[anchor][0].get('recorded_ns', 0), groups[anchor][0].get('event_id', '')):
                groups[anchor][0] = dict(event, _group_sources=groups[anchor][0]['_group_sources'], _group_counts=groups[anchor][0]['_group_counts'])
            groups[anchor][0]['_group_sources'].add((event.get('finding_source') or '',event.get('test_id') or ''))
            groups[anchor][0]['_group_counts'][event.get('finding_source') or ''] += 1
            groups[anchor][1] += 1
    for event,_ in groups.values():event['_group_sources']=sorted(event['_group_sources'])
    return groups


def _group_summary_html(groups, part_names=None):
    if not groups:
        return ''
    html = ['<h2>Samlede avviksvurderinger</h2><p>Hver begrunnelse vises én gang per bekreftet pulje. '
            'Antallet gjelder gjeldende medlemmer valgt til denne rapporten; historikk og enkeltfunn beholdes. '
            'En faglig vurdering er ikke et depotvedtak.</p>',
            '<table><thead><tr><th>Kilde / test</th><th>Faglig status</th><th>Kildeposter</th><th>Merknad / registrert</th></tr></thead><tbody>']
    for anchor, (event, count) in sorted(groups.items()):
        planned = event['group_review']['planned_count']
        coordination=event['group_review'].get('coordination')
        topic=('<b>'+_h(coordination['title'])+'</b><p class="small">'+_h(coordination['basis'])+'</p>') if coordination else ''
        source_counts=event.get('_group_counts',{})
        breakdown = ''
        if source_counts.get('DWM avleveringskontroll'):
            breakdown = '<p>'+str(source_counts['DWM avleveringskontroll'])+' DWM-forekomster'
            if source_counts.get('Arkade 5'):
                breakdown += ' + '+str(source_counts['Arkade 5'])+' Arkade-sammendrag (ikke ekstra objekter)'
            breakdown += '</p>'
        part=event['group_review']['part']
        actor = (event.get('author') or {}).get('display_name') or (event.get('author') or {}).get('user_id')
        from .report_layout_v032_a6 import note_reference
        ref = note_reference(event['group_review']['id'], event['status'], event['comment'], (event.get('author') or {}).get('display_name'))
        html.append('<tr id="' + anchor + '"><td>' + topic + _h(' / '.join(source+' | '+test for source,test in sorted(event['_group_sources'])))
                    + '</td><td>' + _h(STATUSES[event['status']]) + '</td><td>' + (str(count) + ' av ' + str(planned) + ' valgte i puljen' if count<=planned else str(count)+' valgte kildeposter (opprinnelig pulje: '+str(planned)+')')
                    + breakdown + '<p class="small">Merknadsreferanse: '+ref+'</p><p class="small">' + _h((part_names or {}).get(part,part) or 'Hele uttrekket') + '</p></td><td>' + _h(event['comment']) + '<p class="small">'
                    + _h(actor) + ' · ' + _h(event['created_utc']) + '</p></td></tr>')
    html.append('</tbody></table>')
    return ''.join(html)


def _html_start(title: str) -> str:
    return ('<!doctype html><html lang="no"><head><meta charset="utf-8"><title>'
            + _h(title) + '</title>' + STYLE + '</head><body>')


def _nav(scope: str, n: int, pages: int) -> str:
    nav = ['<nav><a href="../' + scope + '-rapport-utkast.html">Rapportoversikt</a>']
    if n > 1:
        nav.append('<a href="side-' + f'{n-1:06d}' + '.html">Forrige side</a>')
    if n < pages:
        nav.append('<a href="side-' + f'{n+1:06d}' + '.html">Neste side</a>')
    return ' · '.join(nav) + '</nav>'


class _ScopeWriter:
    """One independent, recipient-filtered output; O(page_size) HTML memory."""
    def __init__(self, root: Path, scope: str, total: int, page_rows: int, part_titles=None):
        self.scope, self.total, self.page_rows = scope, total, page_rows
        self.root = root
        self.part_titles = part_titles or {}
        self.pages = max(1, (total + page_rows - 1) // page_rows)
        self.folder = root / (scope + '-detaljer')
        self.folder.mkdir()
        self.json_fp = (root / (scope + '-funn.jsonl')).open('x', encoding='utf-8', newline='\n')
        self.csv_fp = (root / (scope + '-funn.csv')).open('x', encoding='utf-8-sig', newline='')
        self.csv_writer = csv.DictWriter(self.csv_fp, CSV_FIELDS, delimiter=';',
                                         lineterminator='\r\n', extrasaction='ignore')
        self.csv_writer.writeheader()
        self.page_fp = None
        self.page_number = 0
        self.count = 0
        self.selected_reviews = 0

    def _start_page(self, number: int) -> None:
        self._close_page()
        self.page_number = number
        path = self.folder / f'side-{number:06d}.html'
        self.page_fp = path.open('x', encoding='utf-8', newline='\n')
        self.page_fp.write(_html_start(self.scope.upper() + ' – funn side ' + str(number)))
        self.page_fp.write('<h1>Komplett ' + self.scope.upper() + '-funnregister – side '
                           + str(number) + ' av ' + str(self.pages) + '</h1>'
                           '<p class="notice">UTKAST – ingen formell depotgodkjenning. '
                           'Teknisk status er bevart uendret.</p>'
                           + _nav(self.scope, number, self.pages) +
                           '<table><thead><tr><th>Nr.</th><th>Kontroll og kilde</th>'
                           '<th>Nivå</th><th>Funn og XML-spor</th><th>Faglig vurdering valgt til rapporten</th>'
                           '</tr></thead><tbody>')

    def _close_page(self) -> None:
        if self.page_fp is not None:
            if self.count == 0:
                self.page_fp.write('<tr><td colspan="5">Ingen registrerte funn</td></tr>')
            self.page_fp.write('</tbody></table>' + _nav(self.scope, self.page_number, self.pages)
                               + '</body></html>\n')
            self.page_fp.close()
            self.page_fp = None

    def add(self, original: dict, event: dict | None) -> None:
        ordinal = self.count + 1
        page = (ordinal - 1) // self.page_rows + 1
        if page != self.page_number:
            self._start_page(page)
        row = _review_fields(original, event, self.scope)
        self.json_fp.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')
        self.csv_writer.writerow({k: _csv_cell(row.get(k)) for k in CSV_FIELDS})
        self.selected_reviews += int(row['review_selected_for_report'])
        sid = row.get('archive_part_id')
        part_title = self.part_titles.get(sid) if isinstance(sid,str) else None
        part_name = (part_title + ' · ' + sid) if part_title else (sid or 'Ikke entydig registrert')
        xml_trace = ('<b>XML:</b> ' + _h(row.get('file')) + ' · linje ' + _h(row.get('lines'))
                     + '<p><b>XPath:</b> ' + _h(row.get('xpath'))
                     + '</p><p><b>Objekt:</b> ' + _h(row.get('object_id'))
                     + ' · <b>Arkivdel:</b> ' + _h(part_name)
                     + '</p><p class="small"><b>Work:</b> ' + _h(row.get('source_ref'))
                     + ' · SHA/UID: ' + _h(row.get('finding_uid') or row.get('finding_key')) + '</p>')
        status_labels = {'accepted':'Faglig akseptert (ikke vedtak)',
                         'accepted_with_deviation':'Akseptert med avvik (ikke vedtak)',
                         'requires_clarification':'Krever avklaring','new_extraction_required':'Nytt uttrekk kreves',
                         'rejected':'Avvist', 'reviewed':'Vurdert', 'pending':'Ikke vurdert',
                         'context_documented':'Kontekst dokumentert','acceptable_deviation':'Akseptabelt avvik (ikke vedtak)',
                         'not_relevant':'Ikke relevant – begrunnet'}
        severity_labels = {'ERROR':'Feil','WARNING':'Advarsel','REVIEW':'Må vurderes','NOTE':'Merknad','INFORMATION':'Informasjon'}
        comment = '<b>' + _h(status_labels.get(row['professional_status'],row['professional_status'])) + '</b>'
        if row.get('review_group_id'):
            from .report_layout_v032_a6 import note_reference
            ref=note_reference(row['review_group_id'],row['professional_status'],row['review_comment'],row['reviewed_by'])
            comment += '<p><a href="../' + self.scope + '-rapport-utkast.html#' + _group_anchor(event) + '">Samlet vurdering – se felles merknad '+ref+'</a></p>'
        elif row['review_comment']:
            comment += '<p>' + _h(row['review_comment']) + '</p><p class="small">' + _h(row['reviewed_by']) + ' · ' + _h(row['reviewed_at']) + '</p>'
        self.page_fp.write('<tr id="funn-'+str(ordinal)+'"><td>' + str(ordinal) + '</td><td><b>'
                           + _h(row.get('test_id')) + '</b><p>' + _h(row.get('source'))
                           + '</p></td><td>' + _h(severity_labels.get(row.get('severity'),row.get('severity'))) + '</td><td>'
                           + _h(row.get('message')) + '<p>' + _h(row.get('context'))
                           + '</p>' + xml_trace + '</td><td>' + comment + '</td></tr>\n')
        self.count += 1

    def finish(self) -> None:
        if self.page_fp is None:
            self._start_page(1)
        self._close_page()
        self.json_fp.close()
        self.csv_fp.close()
        if self.count != self.total:
            raise CompleteReportError('Antall eksporterte funn stemmer ikke med komplett A12-indeks')

    def abort(self) -> None:
        for fp in (self.page_fp, self.json_fp, self.csv_fp):
            if fp is not None and not fp.closed:
                fp.close()


def _summary_table(rows: Iterable[tuple[str, object]]) -> str:
    return ('<table><tbody>' + ''.join('<tr><th>' + _h(a) + '</th><td>' + _h(b) + '</td></tr>'
                                      for a, b in rows) + '</tbody></table>')


def _section_for_parts(snapshot: dict) -> str:
    parts = snapshot.get('archive_parts') or []
    if not parts:
        return '<p>Ingen arkivdelsopplysninger tilgjengelige i rapportgrunnlaget.</p>'
    rows = ['<table><tr><th>systemID</th><th>Arkivdel</th><th>Arkivdelstatus</th><th>Deklarert start</th><th>Deklarert slutt</th><th>OpprettetDato</th><th>AvsluttetDato</th></tr>']
    for part in parts:
        if not isinstance(part, dict):
            continue
        rows.append('<tr><td>' + _h(part.get('system_id') or part.get('id'))
                    + '</td><td>' + _h(part.get('title')) + '</td><td>' + _h(part.get('status'))
                    + '</td><td>' + _h(part.get('period_start') or part.get('archive_period_start_date'))
                    + '</td><td>' + _h(part.get('period_end') or part.get('archive_period_end_date'))
                    + '</td><td>' + _h(part.get('created_date'))
                    + '</td><td>' + _h(part.get('closed_date')) + '</td></tr>')
    return ''.join(rows) + '</table>'


def _overview_page(scope: str, snapshot: dict, index: dict, *, stats: dict,
                   reviews_in_scope: int, total_reviews: int,
                   sections: frozenset[str], recommendation: str,
                   note: str, page_rows: int, preview_only: bool = False, group_reviews=None) -> str:
    total = index['finding_count']
    pages = max(1, (total + page_rows - 1) // page_rows)
    ident = snapshot.get('work_identity') or {}
    title = ('Faglig kontroll- og vurderingsrapport' if scope == REPORT_SCOPE else 'KS-rapport til arkivskaper' if scope == 'ks' else 'Depotets validerings- og ferdigstillingsrapport')
    html = [_html_start(title + ' – UTKAST'), '<h1>' + _h(title) + ' – UTKAST</h1>',
            '<p><b>Jobb:</b> ' + _h(ident.get('job_id')) + ' · ' + _h(ident.get('job_name')) + '</p>',
            '<p class="notice"><strong>RAPPORTUTKAST – IKKE GODKJENT som rapport.</strong> Dette er et kildesporbart rapportutkast. '
            'Ingen automatisk arkivskaperaksept eller formelt depotvedtak. '
            'Faglige vurderinger endrer ikke teknisk teststatus.</p>']
    profile=index.get('format_assessment') or {}
    if profile:
        html += ['<p><b>Valgt formatprofil:</b> ' + _h(profile.get('label')) +
                 (' – verifisert PRONOM-statistikk' if profile.get('available') else ' – PRONOM-grunnlag ikke verifisert') +
                 '. Historiske RAF-observasjoner er ikke gjeldende formatvurdering med Nasjonalarkivet valgt.</p>']
        if profile.get('available'):
            html += ['<p>Lagrede PRONOM-observasjoner: '+_h(profile.get('observations'))+' · Ulike PUID-grupper: '+_h(profile.get('distinct_puids'))+'. Observasjoner er ikke en ny opptelling av fysiske filer.</p>']
    if 'summary' in sections:
        html += ['<h2>Komplett funnstatus</h2>', _summary_table((
            ('Alle funn (kildeposter, ingen avkorting)', total),
            ('Faglig vurderte kildeposter totalt', total_reviews),
            ('Vurderte kildeposter valgt til denne rapporten', reviews_in_scope),
            ('Gjenstående uten faglig vurdering', total - total_reviews),
            ('Vurdert – krever avklaring', stats.get('clarification',0)),
            ('Teknisk FEIL (ERROR)', stats['severity'].get('ERROR', 0)),
            ('Teknisk ADVARSEL (WARNING)', stats['severity'].get('WARNING', 0)),
            ('KREVER VURDERING (REVIEW)', stats['severity'].get('REVIEW', 0)),
            ('INFORMASJON (INFORMATION)', stats['severity'].get('INFORMATION', 0)),
            ('MERKNAD (NOTE)', stats['severity'].get('NOTE', 0)),
            ('Øvrige kildestatuskoder', sum(n for k,n in stats['severity'].items() if k not in ('ERROR','WARNING','REVIEW','INFORMATION','NOTE'))),
            *((('KS-innstilling (ikke depotvedtak)', RECOMMENDATION_NAMES[recommendation]),
               ('Begrunnelse for KS-innstilling', note or 'Ikke registrert')) if scope=='ks' or recommendation!='pending' or note else ())))]
    if 'summary' in sections:
        html += ['<h2>Funn fordelt på kildefamilie</h2>',
                 '<table><thead><tr><th>Kilde</th><th>Funn</th></tr></thead><tbody>'
                 + ''.join('<tr><td>' + _h(source) + '</td><td>' + str(count)
                           + '</td></tr>' for source, count in
                           sorted((stats.get('source') or index.get('source_counts') or {}).items()))
                 + '</tbody></table>',
                 '<p class="small">Arkade 5 er ekstern, kilderapportert evidens. '
                 'DWM-kontroller, historiske sammenligninger og faglige vurderinger '
                 'har ulike roller og skal ikke likestilles med formell godkjenning.</p>']
    if preview_only:
        html += ['<h2>Forhåndsvisning av komplett opptelling</h2>',
                 '<p>Dette er bare en verifisert oppsummering. ' 
                 'Funnregisteret og alle valgte faglige kommentarer blir tilgjengelige ' 
                 'i HTML/JSONL/CSV når rapportpakken eksporteres. ' 
                 'Ingen enkeltfunn vises eller forkortes som en full rapport her.</p>']
    elif 'findings' in sections:
        html += ['<h2>Alle funn og faglige vurderinger</h2>',
                 '<p><b>Ingen funn er utelatt fra det tekniske registeret.</b> '
                 'Bare kommentarer valgt til denne rapporten vises.</p>',
                 '<p><a href="' + scope + '-detaljer/side-000001.html">'
                 'Åpne sidevis, fullstendig HTML-register (' + str(pages) + (' side' if pages==1 else ' sider') + ')</a></p>',
                 '<p><a href="' + scope + '-funn.csv">Alle funn i CSV</a> · '
                 '<a href="' + scope + '-funn.jsonl">Alle funn i JSONL</a></p>',
                 '<details><summary>Vis lenker til alle HTML-sider</summary><p>'
                 + ' · '.join('<a href="' + scope + '-detaljer/side-' + f'{n:06d}' + '.html">'
                            + str(n) + '</a>' for n in range(1, pages+1)) + '</p></details>']
    elif not preview_only:
        html += ['<h2>Fullstendig funnregister</h2>',
                 '<p>Presentasjonsseksjonen «Funn» er skjult, men alle funn er likevel eksportert.</p>',
                 '<p><a href="' + scope + '-funn.csv">CSV – alle funn</a> · '
                 '<a href="' + scope + '-funn.jsonl">JSONL – alle funn</a> · '
                 '<a href="' + scope + '-detaljer/side-000001.html">HTML – alle funn</a></p>']
    if group_reviews:
        html.append(_group_summary_html(group_reviews))
    if 'parts' in sections:
        html += ['<h2>Arkivdeler og perioder (lagret kildegrunnlag)</h2>', _section_for_parts(snapshot)]
    if 'tests' in sections:
        technical = snapshot.get('dwm_technical') or {}
        html += ['<h2>Teknisk valideringsstatus</h2>',
                 '<p>Teknisk status er rapportert uendret fra den valgte DWM-depotrapporten.</p>',
                 _summary_table((('Status', {'error':'FEIL','warning':'ADVARSEL','ok':'OK','success':'OK','passed':'OK'}.get(str(technical.get('status')).casefold(),technical.get('status') or 'Ikke dokumentert')),
                                 ('Kilde', index['depot_report_relative']),
                                 ('SHA-256', index['depot_sha256'])))]
    if 'tests' in sections and (snapshot.get('control_coverage') or {}).get('model_id') == 'dwm.noark5.qa-control-coverage.v023-a18.v1':
        coverage = snapshot['control_coverage']
        html += ['<h2>Kontrollstatus per kilde – A18</h2>',
                 '<p>Observerte testposter fra samme valgte Work-kjøring. DWM XPath og Arkade Noark er ulike testmotorer; tallene skal ikke summeres til en PASS-prosent. PRONOM er formatidentifikasjon, ikke selvstendige Noark-tester.</p>',
                 '<table><thead><tr><th>Kilde</th><th>Testposter</th><th>Utført OK</th><th>Feil</th><th>Advarsler</th><th>Ikke kjørt</th><th>Avbrutt</th><th>Hoppet over</th><th>Ikke relevant</th><th>Ukjent</th></tr></thead><tbody>']
        for name, key, total_field in (('DWM XPath', 'dwm_xpath', 'observed_master_tests'),
                                       ('Arkade 5 Noark', 'arkade_noark', 'observed_test_rows')):
            entry = coverage.get(key) or {}
            states = entry.get('by_state')
            if states is None:
                numbers = ['Ikke dokumentert'] * 9
            else:
                numbers = [entry.get(total_field), states.get('executed_ok', 0),
                           states.get('reported_error', 0), states.get('reported_warning', 0),
                           states.get('not_run', 0), states.get('interrupted', 0),
                           states.get('skipped', 0), states.get('not_relevant', 0),
                           states.get('unknown', 0)]
            html.append('<tr><th>' + _h(name) + '</th>'
                        + ''.join('<td>' + _h(n) + '</td>' for n in numbers) + '</tr>')
        html.append('</tbody></table>')
        if coverage.get('control_issues'):
            html += ['<h3>Uavklarte avstemmingspunkter</h3>', '<ul>']
            html += ['<li>' + _h(issue) + '</li>' for issue in coverage['control_issues']]
            html.append('</ul>')
        html += ['<h3>Hovedtall mot arkivdeler</h3>',
                 '<table><thead><tr><th>Måling</th><th>Depotrapport</th><th>Arkivdelsum</th><th>Samsvar</th></tr></thead><tbody>']
        for key, entry in (coverage.get('archive_part_reconciliation') or {}).items():
            status = entry.get('matches')
            result = 'Ja' if status is True else 'Nei' if status is False else 'Ikke sammenlignbart'
            html += ['<tr><th>' + _h(key) + '</th><td>' + _h(entry.get('depot_report_total') if entry.get('depot_report_total') is not None else 'Ikke dokumentert')
                     + '</td><td>' + _h(entry.get('sum_of_archive_parts') if entry.get('sum_of_archive_parts') is not None else 'Ikke dokumentert')
                     + '</td><td>' + _h(result) + '</td></tr>']
        html.append('</tbody></table>')
        html.append('<p class="small">Antall planlagte kontroller for hele valgt regelprofil er ikke verifisert her. Ingen faglig godkjenning følger av disse tallene.</p>')
    if 'sources' in sections:
        html += ['<h2>Kildebelegg og integritet</h2>',
                 _summary_table((('A12-indeks', index['index_relative_path']),
                                 ('Indeks-SHA-256', index['index_sha256']),
                                 ('Depotrapport-SHA-256', index['depot_sha256']),
                                 ('Vurderingshistorikk', 'Eksisterende, integritetskontrollert append-only-register'))),
                 '<p><a href="evidensmanifest.json">Fullt evidensmanifest med SHA-256</a></p>']
    html += ['<p class="small">Rapportpakken inneholder alle tekniske funn. '
             'Ingen formell beslutning eller AIP er produsert av denne funksjonen.</p>',
             '</body></html>\n']
    return ''.join(html)


def preview_complete_summary(work: str | Path, snapshot: dict, index: dict, *,
                             sections: Iterable[str] = SECTION_IDS,
                             recommendation: str = 'pending',
                             recommendation_note: str = '') -> str:
    """Bounded preview of VERIFIED full-register totals; never pretend to preview all rows."""
    root, _ = _check_binding(work, snapshot, index)
    reviews = load_review_events(root, index)
    options = frozenset(sections) & SECTION_IDS
    if not options or recommendation not in RECOMMENDATIONS:
        raise CompleteReportError('Ugyldig rapportutvalg')
    stats = {'severity': dict(index.get('severity_counts') or {}),
             'clarification':sum(e.get('status')=='requires_clarification' for e in reviews.values())}
    return _overview_page('ks', snapshot, index, stats=stats,
                          reviews_in_scope=sum(bool(e.get('include_in_ks')) for e in reviews.values()),
                          total_reviews=len(reviews), sections=options,
                          recommendation=recommendation,
                          note=recommendation_note, page_rows=DEFAULT_PAGE_ROWS,
                          preview_only=True, group_reviews=selected_group_reviews(reviews, 'ks'))


def export_complete_reports(work: str | Path, snapshot: dict, index: dict,
                            destination: str | Path, *,
                            sections: Iterable[str] = SECTION_IDS,
                            recommendation: str = 'pending',
                            recommendation_note: str = '',
                            page_rows: int = DEFAULT_PAGE_ROWS,
                            cancelled: Callable[[], bool] | None = None,
                            progress: Callable[[int], None] | None = None,
                            unified: bool = False) -> dict:
    """Atomic complete KS/depot reports, source-bound to one Work job/revision.

    Every row is exported to both recipient-specific registers and HTML pages.
    The original review ledger remains authoritative. Before publication, both
    original source hashes and the current review revision are rechecked.
    """
    if (type(page_rows) is not int or not 1 <= page_rows <= MAX_PAGE_ROWS):
        raise CompleteReportError('Ugyldig HTML-sidestørrelse')
    options = frozenset(sections) & SECTION_IDS
    if (not options and not unified) or recommendation not in RECOMMENDATIONS:
        raise CompleteReportError('Ugyldig rapportutvalg eller faglig innstilling')
    if not isinstance(recommendation_note, str) or len(recommendation_note) > 5000:
        raise CompleteReportError('Faglig begrunnelse er for lang')
    _check_cancel(cancelled)
    root, db = _check_binding(work, snapshot, index)
    target = _safe_destination(root, destination)
    reviews = load_review_events(root, index)
    before_revision = _event_revision(reviews)
    total = index['finding_count']
    if type(total) is not int or total < 0:
        raise CompleteReportError('A12 mangler verifisert funntotal')
    # Only create a private, disposable staging area AFTER all destination
    # protections have passed. There is no direct writing into the target.
    stage = Path(tempfile.mkdtemp(prefix='.dwm-a13-', dir=target.parent))
    writers = []
    committed = False
    try:
        parts = [p for p in (snapshot.get('archive_parts') or []) if isinstance(p,dict)]
        ids = Counter(p.get('system_id') for p in parts if isinstance(p.get('system_id'),str) and p.get('system_id'))
        titles = {p['system_id']:p['title'] for p in parts if isinstance(p.get('system_id'),str)
                  and ids[p['system_id']]==1 and isinstance(p.get('title'),str) and p['title']}
        scopes = (REPORT_SCOPE,) if unified else ('ks','depot')
        for scope in scopes:
            writers.append(_ScopeWriter(stage, scope, total, page_rows, titles))
        counts = Counter()
        by_source = Counter()
        n = 0
        with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as conn:
            conn.execute('PRAGMA query_only=ON')
            for (payload,) in conn.execute('SELECT payload FROM findings ORDER BY priority, ordinal'):
                _check_cancel(cancelled)
                original = json.loads(payload)
                if (not isinstance(original, dict) or original.get('finding_key') != finding_key(original)
                        or not original.get('source') or not original.get('test_id')
                        or not original.get('message') or not original.get('severity')):
                    raise CompleteReportError('Indeksfunn har ugyldig kilde- eller vurderingsidentitet')
                event = reviews.get(original['finding_key'])
                for writer in writers:
                    writer.add(original, event)
                counts[str(original['severity']).upper()] += 1
                by_source[str(original['source'])] += 1
                n += 1
                if n % 1000 == 0 and progress:
                    progress(n)
        if n != total:
            raise CompleteReportError(f'A12 oppgir {total} funn, men komplett eksport leste {n}')
        for writer in writers:
            writer.finish()
        _check_cancel(cancelled)
        # Recheck BOTH original evidence and append-only professional reviews.
        _check_binding(root, snapshot, index)
        after_reviews = load_review_events(root, index)
        if _event_revision(after_reviews) != before_revision:
            raise CompleteReportError('Faglige vurderinger endret seg under rapporteksport')
        if progress:
            progress(n)
        stats = {'severity': dict(sorted(counts.items())), 'source': dict(sorted(by_source.items())),
                 'clarification':sum(e.get('status')=='requires_clarification' for e in reviews.values())}
        for scope, writer in zip(scopes,writers):
            overview = _overview_page(scope, snapshot, index, stats=stats,
                                      reviews_in_scope=writer.selected_reviews,
                                      total_reviews=len(reviews), sections=options,
                                      recommendation=recommendation,
                                      note=recommendation_note, page_rows=page_rows,
                                      group_reviews=selected_group_reviews(reviews, scope))
            (stage / (scope + '-rapport-utkast.html')).write_text(overview, encoding='utf-8')
        generated = datetime.now(timezone.utc).isoformat(timespec='seconds')
        overview_json = {'model_id': MODEL, 'complete': True,
                         'report_status': 'UTKAST_IKKE_GODKJENT', 'automatic_approval': False,
                         'job_uid': index['job_uid'], 'depot_report_sha256': index['depot_sha256'],
                         'finding_count': n, 'reviewed_count': len(reviews),
                         'unreviewed_count': n-len(reviews),
                         **{'reviews_in_'+scope:writer.selected_reviews for scope,writer in zip(scopes,writers)},
                         'severity_counts': stats['severity'], 'source_counts': stats['source'],
                         'sections': sorted(options), 'recommendation_not_decision': recommendation,
                         'recommendation_note': recommendation_note,
                         'technical_status_unchanged': (snapshot.get('dwm_technical') or {}).get('status'),
                         'control_coverage': snapshot.get('control_coverage'),
                         'format_assessment': index.get('format_assessment'),
                         'archive_parts': snapshot.get('archive_parts') or [],
                         'created_utc': generated}
        (stage / 'rapportgrunnlag.json').write_text(
            json.dumps(overview_json, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        if unified:
            (stage / 'index.html').write_text(
                _html_start('Faglig rapport – UTKAST') +
                '<h1>Faglig rapport – UTKAST</h1><nav><a href="faglig-rapport-utkast.html">Hovedrapport</a> · '
                '<a href="rapportgrunnlag.json">Oppsummering JSON</a> · '
                '<a href="evidensmanifest.json">Evidensmanifest</a></nav></body></html>',encoding='utf-8')
        else:
            (stage / 'index.html').write_text(
                _html_start('KS og depot – komplett rapportpakke UTKAST')
                + '<h1>Samlet KS-/depotrapport – UTKAST</h1>'
                + '<p class="notice"><b>IKKE GODKJENT.</b> ' + str(n)
                + ' kildebundne funn, alle med i komplette registre. '
                'Menneskelige vurderinger endrer ikke teknisk status.</p>'
                + '<nav><a href="ks-rapport-utkast.html">KS-rapport til arkivskaper</a> · '
                '<a href="depot-rapport-utkast.html">Depotets rapportutkast</a> · '
                '<a href="rapportgrunnlag.json">Oppsummering JSON</a> · '
                '<a href="evidensmanifest.json">SHA-256-evidensmanifest</a></nav>'
                '<p>Kommentarer er inkludert bare når de er valgt for det aktuelle rapportutkastet.</p>'
                '</body></html>\n', encoding='utf-8')
        # Count and fingerprint every file, including each complete HTML page.
        published = {}
        for f in sorted(stage.rglob('*')):
            if f.is_file():
                relative = f.relative_to(stage).as_posix()
                published[relative] = {'sha256': _hash_file(f), 'bytes': f.stat().st_size}
        manifest = {'model_id': MODEL, 'complete': True, 'automatic_approval': False,
                    'report_status': 'UTKAST_IKKE_GODKJENT',
                    'work_job_uid': index['job_uid'], 'depot_report_relative': index['depot_report_relative'],
                    'depot_report_sha256': index['depot_sha256'],
                    'a12_index_relative': index['index_relative_path'],
                    'a12_index_sha256': index['index_sha256'],
                    'a12_source_files': index.get('source_files') or [],
                    'format_assessment': index.get('format_assessment'),
                    'review_revision_sha256': before_revision,
                    'reviewed_finding_count': len(reviews),
                    'finding_count': n, 'html_pages_per_report': writers[0].pages,
                    'published_files': published, 'generated_utc': generated,
                    'limitations': ['Utkast; ingen formell godkjenning',
                                    'Faglige vurderinger endrer ikke teknisk teststatus',
                                    'Alle historiske vurderingshendelser i Work verifiseres ved eksport; tidsbruk avhenger av filsystem og antall hendelser']}
        (stage / 'evidensmanifest.json').write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        def check_publication():
            # Revalidate after every retry wait, not just the first attempt.
            _check_cancel(cancelled)
            _check_binding(root, snapshot, index)
            if _event_revision(load_review_events(root, index)) != before_revision:
                raise CompleteReportError('Vurderingsregisteret ble endret før publisering')
        publish_atomic(stage, target, replace_existing=False,
                       before_attempt=check_publication)
        committed = True
        return {'directory': target, 'index': target / 'index.html',
                **{scope+'_html':target/(scope+'-rapport-utkast.html') for scope in scopes},
                'manifest': target / 'evidensmanifest.json',
                'finding_count': n, 'reviewed_count': len(reviews),
                **{'reviews_in_'+scope:writer.selected_reviews for scope,writer in zip(scopes,writers)},
                'status': 'UTKAST_IKKE_GODKJENT'}
    except (OSError, ValueError, TypeError, sqlite3.Error, UnicodeError) as exc:
        if isinstance(exc, CompleteReportError):
            raise
        raise CompleteReportError('Komplett rapporteksport feilet: ' + str(exc)) from exc
    finally:
        for writer in writers:
            writer.abort()
        if not committed:
            shutil.rmtree(stage, ignore_errors=True)
