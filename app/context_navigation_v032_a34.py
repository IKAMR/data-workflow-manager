"""Presentation routes for saved measurements and standard-value comparisons.

No control is evaluated here. The current catalogue can suggest an exact
field path for inspection, but is not evidence of a historical XPath run.
"""
from dataclasses import dataclass
import re

from app.validation_workspace_v030_a1 import COUNT_FIELDS, CODES
from app.finding_navigation_v032_a32 import MID


@dataclass(frozen=True)
class Route:
    kind: str
    level: int
    native_id: str = ''


def measurement_route(row, choices=()):
    # Use the stored semantic row identity, never the current tree index or
    # an arbitrary measurement's target (e.g. a distribution or error count).
    labels = {level: label for _, label, level in COUNT_FIELDS}
    labels[9] = 'Fysiske dokumentfiler'
    if labels.get(row.target) == row.label:
        return Route('files' if row.target == 9 else 'objects', row.target)
    if row.group == 'Arkivdeler' and row.target == 2 and row.status == 'Rapportert identitet':
        if row.value not in dict(choices):
            raise ValueError('Arkivdelen har ikke entydig system-ID i valgt rapport.')
        return Route('objects', 2, row.value)
    return None


def standard_name(check):
    mid = check.get('metadata_id', '')
    key = (check.get('identity') or {}).get('value_set_id', '')
    if mid and isinstance(key, str) and key.startswith(mid + '_'):
        return key[len(mid)+1:]
    return ''


def standard_groups(checks, declared):
    """Group only by metadata ID; never sum counts across reference versions."""
    groups = {}
    for i, check in enumerate(checks):
        mid = check.get('metadata_id') or ''
        key = mid if MID.fullmatch(mid) else ('unknown', i)
        group = groups.setdefault(key, {'mid': mid, 'checks': [], 'names': set()})
        group['checks'].append(check)
        name = standard_name(check)
        if name:
            group['names'].add(name)
    for group in groups.values():
        group['name'] = ' / '.join(sorted(group.pop('names')))
        group['checks'].sort(key=lambda c: (c['version'] != declared, c['test_id'], c['version'], c['path']))
    return list(groups.values())


def standard_values_text(check, registry=None):
    values = check['payload'].get('standard_values')
    if isinstance(values, (list, tuple, dict)):
        return 'Lagret: ' + (' · '.join(map(str, values)) if values else '(tom liste)')
    if values is not None:
        return 'Lagret: ' + str(values)
    # Some historical reports retain only the extras. Show the exact
    # versioned CURRENT reference, distinctly labelled and never as saved proof.
    row = ((registry or {}).get('versions', {}).get(check['version'], {})
           .get('value_sets', {}).get(check['identity'].get('value_set_id'), {}))
    if row.get('metadata_id') == check['metadata_id'] and isinstance(row.get('values'), list) and row['values']:
        return 'Gjeldende register (ikke lagret): ' + ' · '.join(map(str, row['values']))
    return 'Ikke oppgitt i sammenligningen'


def candidate_paths(check, declared, schema, catalogue):
    """Suggest owner/path only for an exact catalogue test, check and metric.

    Supported selectors are simple descendant/child paths. Unknown,
    complicated or mismatching selectors get no automatic owner suggestion.
    The declared-version schema is used, not the comparison version.
    """
    if not schema or schema.version != declared or not standard_name(check):
        return ()
    ident = check['identity']
    tests = [t for t in catalogue.get('tests', ()) if t.get('test_id') == check['test_id']]
    if len(tests) != 1:
        return ()
    t = tests[0]
    if t.get('source_xml') != 'arkivstruktur.xml' or declared not in t.get('noark_versions', ()):
        return ()
    checks = [c for c in t.get('standard_value_checks', ())
              if c.get('value_set_id') == ident.get('value_set_id')
              and c.get('metric_id') == ident.get('metric_id')
              and check['version'] in c.get('versions', ())]
    if len(checks) != 1:
        return ()
    metrics = [m for m in t.get('execution', {}).get('metrics', ())
               if m.get('id') == ident.get('metric_id') and m.get('type') == 'group_text']
    if len(metrics) != 1:
        return ()
    selector = metrics[0].get('select', '')
    if not isinstance(selector, str) or not re.fullmatch(r'//[A-Za-z][A-Za-z0-9]*(?:(?://|/)[A-Za-z][A-Za-z0-9]*)+', selector):
        return ()
    # The last descendant segment anchors the measured value. Ancestor
    # constraints in the saved test are not asserted by this inspection.
    tail = tuple(selector.rsplit('//', 1)[-1].split('/'))
    from app.metadata_reference_v027_a49 import _qualify
    result = []
    for (kind, path), _ in schema.by_path.items():
        if kind not in CODES[:8]:
            continue
        if tail != (kind, *path) and tail != path:
            continue
        qualified = _qualify(path)
        if schema.lookup(kind, qualified).identifier == check['metadata_id']:
            result.append((CODES.index(kind)+1, qualified, '/'.join(path)))
    return tuple(sorted(set(result)))
