"""Reorder existing generated chapters (not source selection or evidence)."""
from lxml import html as lh
from app.report_layout_v032_a27 import MODULE_GROUP, GROUPS, validate
from .report_front_v032_a25 import resource_section

# Match only fixed, generated headings, never user text.
HEADINGS={
    'Faglige restpunkter':'R04',
    'Systembeskrivelse og lokal historikk':'R05',
    'Migrering og uttrekksmetode':'R08',
    'Relaterte uttrekk':'R09',
    'Dokumentversjoner – leveransekontekst':'R10',
    'Uttrekkets innhold og omfang':'R10',
    'Arkivdeler og perioder (lagret kildegrunnlag)':'R10',
    'Samlede avviksvurderinger':'R18',
    'Komplett funnstatus':'R18',
    'Funn fordelt på kildefamilie':'R18',
    'Alle funn og faglige vurderinger':'R18',
    'Fullstendig funnregister':'R18',
    'Faglige merknader og vurderinger':'R19',
    'Faglege merknader og vurderingar':'R19',
    'Teknisk valideringsstatus':'R17',
    'Kontrollstatus per kilde – A18':'R17',
    'Kildebelegg og integritet':'R21',
}


def _groups(frozen,resolved,selected):
    result={}
    for key in GROUPS:
        rows=[r for r in selected if MODULE_GROUP[r['data']['module']]==key]
        if not rows:continue
        ids={r['data']['resource_id'] for r in rows}
        static=[r for r in frozen if r['resource']['data']['resource_id'] in ids]
        dynamic=[r for r in resolved if 'proposal' in r and
                 r['proposal']['resource']['data']['resource_id'] in ids]
        fragment=resource_section(static,dynamic,rows)
        if fragment:
            result[key]=fragment.replace('<h2>Valgte standardtekster</h2>',
                    '<h2>Valgte standardtekster – '+key+'</h2>',1)
    return result


def reorder(html,layout,frozen,resolved,selected):
    """Keep preamble, assessment, unclassified chapters and trailer intact.

    Only direct generated chapter boundaries and the existing professional
    preview wrapper are movable. Never split tables or nested headings.
    """
    data=validate(layout)
    if not data['order']:return html
    doc=lh.document_fromstring(html);body=doc.find('body')
    if body is None:raise ValueError('Rapportens hoveddel mangler.')
    nodes=list(body);prefix=[];suffix=[];chunks={k:[] for k in GROUPS}
    active=None;started=False
    for node in nodes:
        group=HEADINGS.get(node.text_content()) if node.tag=='h2' else None
        if node.tag=='div' and node.get('class')=='dwm-professional-preview':group='R19'
        trailer=(node.tag=='p' and (node.get('class')=='dwm-register-links'
                 or node.text_content().startswith('Rapportpakken inneholder alle tekniske funn.')))
        if trailer:active=None;started=True;suffix.append(node);continue
        if group:
            active=group;started=True
        elif node.tag=='h2':
            active=None
        if active:chunks[active].append(node)
        elif started:suffix.append(node)
        else:prefix.append(node)
        # The professional preview is its own complete wrapper.
        if node.tag=='div' and node.get('class')=='dwm-professional-preview':active=None
    # Each original node is moved exactly once; unknown nodes retained in
    # original relative order in the fixed prefix/suffix.
    assert sum(map(len,chunks.values()))+len(prefix)+len(suffix)==len(nodes)
    added=_groups(frozen,resolved,selected)
    for node in nodes:body.remove(node)
    for node in prefix:body.append(node)
    for key in data['order']:
        for node in chunks[key]:body.append(node)
        if key in added:
            for node in lh.fragments_fromstring(added[key]):body.append(node)
    for node in suffix:body.append(node)
    return lh.tostring(doc,encoding='unicode',method='html',doctype='<!doctype html>')
