"""Describe real report annex placement, not a second content/profile model."""
from html import escape
from .report_context_v031_a25 import ANNEXES

DOCUMENTS = {'pdf': 'PDF', 'docx': 'Word', 'odt': 'LibreOffice (ODT)'}


def selected_annexes(file_names, scope):
    """Use the generated files and the existing canonical annex definitions."""
    return [(chr(ord('A') + i), name.replace('depot-', scope+'-', 1), title)
            for i, (name, title) in enumerate(ANNEXES.items())
            if name.replace('depot-', scope+'-', 1) in file_names]


def annex_layout(file_names, scope, formats, *, pdf_full_findings=False,
                 editable_full_findings=False):
    entries = selected_annexes(file_names, scope)
    ids = [key for key, _, _ in entries]
    return {
        'html': {key: name for key, name, _ in entries},
        'complete_register': scope+'-detaljer/side-000001.html',
        'documents': {
            fmt: ids + (['E'] if (pdf_full_findings if fmt == 'pdf'
                                  else editable_full_findings) else [])
            for fmt in DOCUMENTS if fmt in formats
        },
    }


def document_note(ids):
    if ids:
        return ('Vedlegg i dette dokumentet: '+', '.join(ids)+
                '. Vedleggene følger etter hovedrapporten på liggende sider; '
                'bruk innholdsfortegnelsen.')
    return 'Ingen integrerte vedlegg er valgt. Komplett funnregister følger separat i rapportpakken.'


def html_note(layout):
    if not layout['documents']:
        return ''
    parts = [DOCUMENTS[fmt]+': '+(', '.join(ids) if ids else 'ingen integrerte vedlegg')
             for fmt, ids in layout['documents'].items()]
    return ('<p class="dwm-screen-only dwm-annex-placement"><b>Vedlegg i dokumentformatene:</b> '
            + escape(' · '.join(parts)) +
            '. Valgte vedlegg er integrert etter hovedrapporten, ikke separate dokumentfiler.</p>')


def preview_label(name, layout):
    """Friendly display label; keep the exact relative filename as itemData."""
    for key, path in layout['html'].items():
        if name == path:
            return next(title for letter, _, title in selected_annexes({name}, 'faglig') if letter == key) + ' (HTML)'
    for fmt, ids in layout['documents'].items():
        if name == 'faglig-rapport-utkast.'+fmt:
            return DOCUMENTS[fmt]+' – hovedrapport'+(' med vedlegg '+', '.join(ids) if ids else '')
    if name == 'faglig-rapport-utkast.html':
        return 'Hovedrapport (HTML)'
    return name
