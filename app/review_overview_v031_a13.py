"""Read-only selection of existing report-bound measurements for the structure route."""
from app.validation_workspace_v030_a1 import LEVELS

# Group prefixes refer to the existing presentation, not new tests or Noark rules.
FOCUS = {
    0: ('Leveranseidentitet','Dokumentregister (A29)','Dokumentavstemming (A29)','Dokumentreferanser (A29)','Siegfried – A210','Arkade – dokumentkontroller'),
    1: ('Leveranseidentitet', 'Arkiv i arkivstrukturen'),
    2: ('Arkivdel', 'Arkivdeler'),
    3: ('Klassifikasjonssystem', 'Antall klassifikasjonssystemer'),
    4: ('Klasser', 'Mapper pr. klasse', 'Registreringer pr. klasse'),
    5: ('Mapper pr. type', 'Mapper pr. status', 'Mapper uten', 'Mapper pr. år'),
    6: ('Registreringer pr. type', 'Journalposter og dokumenttilknytning', 'Antall registreringer år',
        'Registreringer uten dokumentbeskrivelse', 'Journalposter pr. status'),
    7: ('Dokumentbeskrivelser', 'Journalposter og dokumenttilknytning', 'Registreringer uten dokumentbeskrivelse'),
    8: ('Dokumentobjekt', 'Dokumentbeskrivelser uten dokumentobjekt', 'Konverterte dokumenter',
        'Utførte slettinger utenom kassasjon', 'Dokumentreferanser (A29)', 'Dokumentregister (A29)', 'Dokumentavstemming (A29)', 'Siegfried – A210', 'Arkade – dokumentkontroller'),
    9: ('Dokumentregister (A29)', 'Dokumentavstemming (A29)', 'Siegfried – lagret dokumentindeks',
        'Siegfried – A210', 'Dokumentreferanser (A29)', 'Siegfried – PUID-fordeling', 'Arkade – dokumentkontroller'),
}

def overview_rows(rows, level):
    """Keep original row objects and evidence; don't infer missing values/counts."""
    if not 0 <= level < len(LEVELS):
        return []
    headline = [r for r in rows if r.group == 'Hovedtall']
    focus = [r for r in rows if r.group != 'Hovedtall' and
             any(r.group.startswith(prefix) for prefix in FOCUS[level])]
    # Large detailed lists and distributions remain available in Måleverdier.
    return headline + focus

def adjacent_level(level, direction):
    return max(0, min(len(LEVELS)-1, level + direction))

def analysis_part_index(snapshot, part_id):
    """Resolve by unique system-ID, not title or table ordering."""
    if not part_id:
        return None
    matches = [i for i, p in enumerate(snapshot.parts)
               if (p.get('archive_part') or {}).get('system_id') == part_id]
    if len(matches) != 1:
        raise ValueError('Valgt arkivdel er ikke entydig i Analyse.')
    return matches[0]
