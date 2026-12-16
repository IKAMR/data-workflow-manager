"""Read-only projections for MP-07 and annual counts. No new registers."""
from app.review_context_v031_a15 import SERIES
from app.validation_workspace_v030_a1 import selected_part

METRICS = ('folder', 'registration', 'journal', 'document_description', 'document_object')


def annual_projection(period_rows):
    series = {}
    for key, (_, label, _) in zip(METRICS, SERIES[:5]):
        matches = [r.raw_preview for r in period_rows if r.label == label
                   and r.category != 'missing' and isinstance(r.raw_preview, dict)]
        series[key] = matches[0] if len(matches) == 1 else {}
    years = sorted(set().union(*(set(s) for s in series.values())))
    rows = tuple(dict(year=y, **{k: s.get(y) for k, s in series.items()}) for y in years)
    totals = {k: sum(s.values()) if s else None for k, s in series.items()}
    return rows, totals


def scope_part(bucket):
    """None is deliberately not the whole-extract empty-string identity."""
    if not bucket or not bucket.get('identity_verified'):
        return None
    scope = bucket.get('scope_id')
    if scope == 'extract':
        return ''
    native = bucket.get('native_id')
    return native if native and scope == 'part:' + native else None


def exact_scope_row(scope_ids, desired):
    """Never retarget a pending scoped action when a filter hides its row."""
    matches = [i for i, key in enumerate(scope_ids) if key == desired]
    return matches[0] if len(matches) == 1 else -1


def restpoints(bucket):
    """Independent units, not a sum of findings or an approval calculation."""
    points = []
    for caption, key, route in (
        ('KS-funn uten direkte vurdering', 'direct_unreviewed_count', 'new'),
        ('Direkte KS krever avklaring', 'clarification_count', 'clarification'),
        ('Sperrede faglige registreringer', 'blocked_record_count', 'records'),
    ):
        n = bucket.get(key)
        points.append((caption, 'Ukjent' if n is None else str(n),
                       'Ikke dokumentert' if n is None else 'Oppfølging' if n else 'Ingen registrert', route))
    # Structure counts are current recorded targets, not reviewed KS findings.
    structure = bucket.get('structure_assessments')
    if structure is not None:
        for caption, key, route in (
            ('Nivåvurderinger', 'level', 'structure-level'),
            ('Måleradvurderinger', 'measurement', 'structure-measurement'),
            ('Objekt-/egenskapsvurderinger', 'object', 'structure-object'),
            ('Struktur: krever avklaring / oppfølging', 'open', 'structure-open'),
            ('Struktur: sperrede vurderinger', 'blocked', 'structure-blocked'),
        ):
            n=structure[key]
            points.append((caption,str(n),'Registrerte mål – ikke KS eller dekning',route))
    total, done = bucket.get('checklist_total'), bucket.get('checklist_direct_control_count')
    points.append(('Direkte sjekklistepunkter',
                   ('Ukjent' if done is None else str(done)) + (' / ' + str(total) if total is not None else ''),
                   'Dekning, ikke godkjenning', 'checklist'))
    for caption, key, route in (('Periodevurdering','period_assessment','period'),
                                ('Depotvurdering','depot_assessment','decision')):
        val = bucket.get(key)
        points.append((caption, 'Ikke verifisert' if val and val.get('blocked') else
                       val.get('status','Ikke dokumentert') if val else 'Ikke registrert',
                       'Eksakt omfang – ingen arv', route))
    points.extend((('Krav og kontrollgrunnlag','Se dekning','Ikke normativ konklusjon','structure'),
                   ('Dokumentobjekt og filreferanser','Se grunnlag','Objekt-/inventaravstemming','references'),
                   ('Dokumenter og filformater','Se grunnlag','Objekter og filer holdes adskilt','formats'),
                   ('Bevaring og skjerming','Se grunnlag','Lagrede måleverdier','preservation')))
    return points

def preservation_counts(report, part_id):
    """Same reported fields as thematic Analyse; unknown never rolled up as zero."""
    if part_id:
        rows = [selected_part(report,part_id)]
    else:
        rows = report.get('archive_parts') or []
    result = []
    for label,key in (('Skjerming','screening_count'),('Kassasjonsvedtak','disposal_decision_count'),
                      ('Utført kassasjon','performed_disposal_count'),('Sletting','deletion_count')):
        values = [r.get(key) for r in rows if isinstance(r,dict)]
        total = sum(values) if rows and len(values)==len(rows) and all(type(n) is int and n>=0 for n in values) else None
        result.append((label,total))
    return result


# Nine themes in masterplan order. Restpoints remains the default comprehensive
# view; other themes present the same existing measures with contextual routes.
THEMES = (
    ('Leveranse og dokumentasjon', ('checklist','structure')),
    ('Arkivstruktur og innhold', ('structure-level','structure-measurement','structure-object','structure')),
    ('Perioder og sammenheng', ('period',)),
    ('Dokumenter og filformater', ('references','formats')),
    ('Bevaring og skjerming', ('preservation',)),
    ('Kvalitetssikring og avvik', ('new','clarification','findings','records','checklist')),
    ('Uavklarte forhold', None),
    ('Samlet faglig konklusjon', ('decision',)),
    ('Rapporter og beslutningsgrunnlag', ('report','checklist','decision')),
)


def theme_points(bucket, theme):
    points=restpoints(bucket)
    if theme == 6:
        return points
    if not 0 <= theme < len(THEMES):
        raise ValueError('Ukjent tema')
    routes=THEMES[theme][1]
    if theme == 5:
        count=bucket.get('finding_count')
        points.append(('Alle KS-funn','Ukjent' if count is None else str(count),'Åpne eksisterende KS-arbeidsflate','findings'))
    if theme == 8:
        points.append(('KS-/depotrapport','Hele uttrekket',
                       'Eksplisitt rapportvalg, forhåndsvisning og eksport','report'))
    return [p for p in points if p[3] in routes]


def can_follow(bucket, route):
    if bucket and bucket.get('partial'):
        return scope_part(bucket) is not None and route in ('decision','period','structure','references','formats','preservation','records')
    if scope_part(bucket) is not None:
        return route != 'report' or scope_part(bucket) == ''
    return bool(bucket and bucket.get('scope_id') == 'unassigned'
                and route in ('new','clarification','findings','records','structure-blocked'))
