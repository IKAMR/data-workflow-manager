"""Recipient-bound printable/editable reports from frozen HTML and evidence.

Main conclusion and each professional registration are rendered once. The
complete machine-readable register always accompanies the documents; an
optional compact PDF annex prints every technical source post.
"""
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from html import escape
import json

from .report_context_v031_a25 import ANNEXES, _short_control
from .report_annex_layout_v032_a24 import selected_annexes, document_note
from .report_layout_v032_a6 import column_weights, note_reference
from .report_presentation_v032_a7 import status_label


def _document_html(folder, scope, cancelled=None, *, full_findings=False):
    from lxml import html as lh
    from .qa_complete_report_v023_a13 import _check_cancel
    folder = Path(folder)
    main_name = scope + '-rapport-utkast.html'
    main = lh.document_fromstring((folder/main_name).read_text(encoding='utf-8'))
    body=main.find('body')
    # Replace the bounded HTML preview by the complete selected register,
    # omitting the whole-extraction decision already in the main report.
    other_tables = []
    register = folder/(scope+'-faglige-vurderinger.html')
    pages = sorted((folder/(scope+'-faglige-sider')).glob('side-*.html'))
    for path in pages or ([register] if register.is_file() else []):
        _check_cancel(cancelled)
        soup = lh.document_fromstring(path.read_text(encoding='utf-8'))
        for table in soup.iter('table'):
            for tr in table.xpath('./tbody/tr'):
                first = tr.find('td/b')
                if first is not None and first.text_content().strip() == 'Depotvurdering':
                    tr.getparent().remove(tr)
            if table.xpath('./tbody/tr'):
                other_tables.append(lh.tostring(table,encoding='unicode'))
    preview=main.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," dwm-professional-preview ")]')
    if preview:
        preview[0].clear()
        target=preview[0]
    else:target=body
    if other_tables:
        for node in lh.fragments_fromstring('<h2>Øvrige faglige merknader og vurderinger</h2>'+''.join(other_tables)):
            target.append(node)

    # Wide main tables are divided, retaining the identifying first column.
    # The annex keeps the complete original table on landscape pages.
    for tab in main.xpath('//table[thead/tr/th[9]]'):
        headers=tab.xpath('./thead/tr/th')
        if headers[0].text_content()!='Arkivdel':continue
        from copy import deepcopy
        parent=tab.getparent()
        for columns in ((0,1,2,3,4),(0,5,6,7,8)):
            clone=deepcopy(tab)
            for tr in clone.xpath('.//tr'):
                for i,cell in reversed(list(enumerate(tr))):
                    if i not in columns:tr.remove(cell)
            parent.insert(parent.index(tab),clone)
        parent.remove(tab)

    def clean(soup):
        for element in soup.xpath('//nav|//details|//*[contains(concat(" ",normalize-space(@class)," ")," dwm-screen-only ") or contains(concat(" ",normalize-space(@class)," ")," dwm-register-links ")]'):
            element.drop_tree()
        # Links to companion files are not promised to work in a detached
        # PDF/Word. Preserve the exact filename as a readable reference.
        for a in soup.iter('a'):
            href = a.get('href','')
            if href and not href.startswith('#'):
                a.text=a.text_content()+' ('+href+')'
                for child in list(a):a.remove(child)
                a.drop_tag()
            else:
                a.drop_tag()
        return ''.join(lh.tostring(node,encoding='unicode') for node in soup.find('body'))

    sections = [clean(main)]
    companions=[scope+'-funn.csv',scope+'-funn.jsonl',scope+'-detaljer/side-000001.html',
                scope+'-faglige-vurderinger.html']
    # In an internal package the shared manifest is not a recipient file.
    if scope=='faglig' or not (folder/'index.html').is_file():companions.append('evidensmanifest.json')
    companion_html='<p class="dwm-companions"><b>Filer som følger rapporten:</b> '+ ' · '.join('<a class="dwm-companion" href="'+name+'">'+name+'</a>' for name in companions)+'</p>'
    # Put the reference with report metadata instead of orphaning it on
    # a final portrait page just before the landscape annexes.
    marker='<div class="dwm-toc-marker"></div>'
    available = selected_annexes({p.name for p in folder.iterdir() if p.is_file()}, scope)
    if scope == 'faglig':
        ids = [key for key, _, _ in available] + (['E'] if full_findings else [])
        companion_html = '<p class="dwm-annex-placement">'+escape(document_note(ids))+'</p>'+companion_html
    if marker in sections[0]:sections[0]=sections[0].replace(marker,companion_html+marker,1)
    else:sections.append(companion_html)
    for _, name, _ in available:
        _check_cancel(cancelled)
        soup = lh.document_fromstring((folder/name).read_text(encoding='utf-8'))
        sections.append(clean(soup))
    if full_findings:
        sections.append('<h1>Vedlegg E – Komplett teknisk funnregister</h1>'
                        '<p>Alle kildeposter, med faglige vurderinger valgt til rapporten. '
                        'Fellesmerknader vises én gang i hovedrapporten; G-referanser viser til disse. Full kildekontekst, XPath og identifikatorer finnes i de medfølgende registerfilene.</p>')
        with (folder/(scope+'-funn.jsonl')).open(encoding='utf-8-sig') as stream:
            batch = []
            total_bytes=0
            def table(rows):
                header = '<table><thead><tr><th>Nr. / kilde / test</th><th>Kildestatus / melding</th><th>Fil / linjer</th><th>Faglig vurdering / merknad</th></tr></thead><tbody>'
                return header+''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in r)+'</tr>' for r in rows)+'</tbody></table>'
            for n,line in enumerate(stream,1):
                _check_cancel(cancelled)
                if not line.strip():continue
                total_bytes+=len(line.encode('utf-8'))
                if n>10000 or total_bytes>32*1024*1024:
                    raise ValueError('Vedlegg E er for stort for ett dokumentutkast. Fjern E-valget; alle kildeposter følger fortsatt HTML/CSV/JSONL.')
                r=json.loads(line)
                batch.append((f"{n} · {r.get('source','')} · {_short_control(r.get('test_id',''))}",
                              f"{status_label(r.get('severity'))} · {r.get('message','')}",
                              f"{r.get('file','')} · {r.get('lines',[])}",
                              _finding_note(r)))
                if len(batch)==100:
                    sections.append(table(batch));batch=[]
            if batch:sections.append(table(batch))
    identity=next((p.text_content().split('·')[0].strip() for p in main.xpath('//p[b[text()="Rapport-ID:"]]')),'DWM – rapportutkast')
    return '<html><head><meta name="dwm-report-scope" content="'+escape(scope,quote=True)+'"><meta name="dwm-report-id" content="'+escape(identity,quote=True)+'"><title>'+escape(main.findtext('head/title') or 'DWM – rapportutkast')+'</title></head><body>'+''.join(sections)+'</body></html>'


def _finding_note(row):
    from .qa_complete_report_v023_a13 import STATUSES
    status = row.get('professional_status','')
    comment = row.get('review_comment','')
    ref = note_reference(row.get('review_group_id'), status, comment, row.get('reviewed_by'))
    return ' · '.join(filter(None, (STATUSES.get(status,status),
                      ('Se merknad '+ref) if ref else comment)))


def _word_bytes(html, *, depot_name='', logo=b'', compact_logo=b''):
    from lxml import html as lh
    from docx import Document
    from docx.enum.section import WD_ORIENT, WD_SECTION
    from docx.shared import Mm, Pt
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.shared import RGBColor
    doc=Document()
    sec=doc.sections[0];sec.orientation=WD_ORIENT.PORTRAIT
    sec.page_width=Mm(210);sec.page_height=Mm(297)
    sec.left_margin=sec.right_margin=Mm(15)
    sec.top_margin=sec.bottom_margin=Mm(15)
    doc.styles['Normal'].font.size=Pt(10)
    doc.styles['Normal'].paragraph_format.space_after=Pt(3)
    doc.styles['Normal'].paragraph_format.line_spacing=1.0
    footer=sec.footer.paragraphs[0]
    footer.text='DWM – rapportutkast · Side '
    def field(paragraph, instruction, cached=()):
        node=OxmlElement('w:fldSimple');node.set(qn('w:instr'),instruction)
        for i,line in enumerate(cached):
            run=OxmlElement('w:r')
            if i:run.append(OxmlElement('w:br'))
            t=OxmlElement('w:t');t.text=line;run.append(t);node.append(run)
        paragraph._p.append(node)
    field(footer,'PAGE')
    soup=lh.document_fromstring(html)
    report_id=soup.xpath('//meta[@name="dwm-report-id"]/@content')
    if report_id:
        footer.runs[0].text=report_id[0]+' · UTKAST · Side '
    footer.add_run(' av ')
    field(footer,'NUMPAGES')
    if compact_logo:
        from PIL import Image
        with Image.open(BytesIO(compact_logo)) as im:w,h=im.size
        ratio=min(18/w,6/h)
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        header=sec.header.paragraphs[0];header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
        header.add_run().add_picture(BytesIO(compact_logo),width=Mm(w*ratio),height=Mm(h*ratio))
        sec.header_distance=Mm(4)
    if logo:
        logo_par=doc.add_paragraph()
        from PIL import Image
        with Image.open(BytesIO(logo)) as im:
            w,h=im.size
        ratio=min(42/w,18/h)
        logo_par.add_run().add_picture(BytesIO(logo), width=Mm(w*ratio), height=Mm(h*ratio))
        logo_par.paragraph_format.keep_with_next=True
    doc.core_properties.title=soup.findtext('head/title') or 'DWM – rapportutkast'
    doc.core_properties.author=depot_name or 'Data Workflow Manager'
    doc.core_properties.subject='Faglig rapportutkast'
    doc.core_properties.comments='Generert av DWM; ikke et nytt vedtak.'
    doc.core_properties.created=doc.core_properties.modified=datetime.now(timezone.utc)
    # Word refreshes its native contents field on opening.
    update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true')
    doc.settings.element.append(update)
    contents=[]
    annex=False
    for e in soup.xpath('//body//h1|//body//h2')[1:]:
        if any(a.tag=='table' for a in e.iterancestors()):continue
        if e.tag=='h1':annex=True
        if e.tag=='h1' or (not annex and e.text_content().strip() not in ('Rapportmottaker og avsender','Rapportidentitet og aktører')):
            contents.append(e.text_content().strip())
    first=True
    annex=False
    for e in soup.find('body').iterdescendants():
        name=e.tag
        if not isinstance(name,str) or any(a.tag=='table' for a in e.iterancestors()):continue
        if name in ('h1','h2','h3','h4'):
            continuing_annex=annex and name=='h1' and not first
            if name=='h1' and not first:
                if not annex:
                    sec=doc.add_section(WD_SECTION.NEW_PAGE)
                    sec.orientation=WD_ORIENT.LANDSCAPE
                    sec.page_width=Mm(297);sec.page_height=Mm(210)
                else:pass  # page_break_before on the heading avoids a trailing blank paragraph
                annex=True
            level=0 if first else (1 if name=='h1' or (name=='h2' and not annex) else 2)
            heading=doc.add_heading(' '.join(t.strip() for t in e.itertext() if t.strip()),level=level)
            heading.paragraph_format.keep_with_next=True
            if continuing_annex:
                heading.paragraph_format.page_break_before=True
            if first:
                first=False
                if not soup.xpath('//*[@class="dwm-toc-marker"]'):
                    doc.add_paragraph('Innholdsfortegnelse',style='Subtitle')
                    field(doc.add_paragraph(),r'TOC \o "1-1" \h \z \u',contents)
        elif name=='div' and e.get('class')=='dwm-page-break':
            doc.add_page_break()
        elif name=='div' and e.get('class')=='dwm-toc-marker':
            doc.add_paragraph('Innholdsfortegnelse',style='Subtitle')
            field(doc.add_paragraph(),r'TOC \o "1-1" \h \z \u',contents)
            doc.add_paragraph('Oppdater innholdsfortegnelsen i Word (F9) for faktiske sidetall etter redigering.')
            doc.add_page_break()
        elif name=='div' and 'year-chart' in (e.get('class') or ''):
            from .report_word_chart_v032_a6 import add_chart
            add_chart(doc, json.loads(e.get('data-yearly') or '{}'))
        elif name in ('p','li'):
            # Only the fixed companion filenames above can become document
            # hyperlinks; arbitrary source or review text is plain text.
            links=e.xpath('./a[@class="dwm-companion"]')
            if links:
                par=doc.add_paragraph()
                for text in e.xpath('./b/text()'):par.add_run(text+' ').bold=True
                for i,link in enumerate(links):
                    if i:par.add_run(' · ')
                    rel=par.part.relate_to(link.get('href'), RT.HYPERLINK, is_external=True)
                    node=OxmlElement('w:hyperlink');node.set(qn('r:id'),rel)
                    run=par.add_run(link.text_content());run.font.color.rgb=RGBColor(31,80,140);run.underline=True
                    node.append(run._r);par._p.append(node)
            elif e.get('class')=='dwm-assessment-main-later' or any(a.get('class') in ('dwm-summary-front','dwm-assessment-ingress','dwm-assessment-main-top') for a in e.iterancestors()):
                par=doc.add_paragraph()
                if e.text:par.add_run(e.text)
                for child in e:
                    if child.tag=='br':par.add_run().add_break()
                    else:par.add_run(child.text_content()).bold=child.tag=='b'
                    if child.tail:par.add_run(child.tail)
            else:doc.add_paragraph(' '.join(t.strip() for t in e.itertext() if t.strip()))
        elif name=='table':
            data=[[' '.join(t.strip() for t in td.itertext() if t.strip()) for td in tr if td.tag in ('td','th')] for tr in e.iter('tr')]
            data=[r for r in data if r]
            if not data:continue
            tab=doc.add_table(rows=0,cols=max(map(len,data)));tab.style='Table Grid'
            tab.autofit=False
            weights=column_weights(data[0]) if len(data[0])==len(tab.columns) else [1]*len(tab.columns)
            widths=[int((sec.page_width-sec.left_margin-sec.right_margin)*w/sum(weights)) for w in weights]
            for col,width in zip(tab.columns,widths):col.width=width
            for i,values in enumerate(data):
                row=tab.add_row()
                if max(map(len,values),default=0)<1200:
                    row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
                for cell,width in zip(row.cells,widths):cell.width=width
                if i==0 and e.find('thead') is not None:
                    prop=row._tr.get_or_add_trPr();prop.append(OxmlElement('w:tblHeader'))
                for cell,value in zip(row.cells,values):
                    par=cell.paragraphs[0]
                    par.paragraph_format.keep_with_next=(i==0 and len(data)>1 and len(data)<100)
                    par.paragraph_format.space_after=Pt(2)
                    run=par.add_run(value);run.bold=i==0;run.font.size=Pt(9)
                    if i==0:
                        shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E9EFF5');cell._tc.get_or_add_tcPr().append(shade)
    out=BytesIO();doc.save(out);return out.getvalue()


def write_documents(folder, scopes, formats, cancelled=None, *, full_findings=False, editable_full_findings=False, depot_name='', logo=b'',compact_logo=b''):
    from .qa_complete_report_v023_a13 import _check_cancel
    from .report_package_a16 import _pdf_bytes
    formats=frozenset(formats)
    if not formats <= {'pdf','docx','odt'}:raise ValueError('Ukjent rapportformat')
    if not formats:return
    for scope in scopes:
        editable=None
        for fmt in sorted(formats):
            _check_cancel(cancelled)
            try:
                html=_document_html(Path(folder),scope,cancelled,full_findings=full_findings if fmt=='pdf' else editable_full_findings)
                if fmt=='pdf':
                    content=_pdf_bytes(html,consolidated=True,author=depot_name,logo=logo,compact_logo=compact_logo)
                else:
                    if editable is None:editable=_word_bytes(html,depot_name=depot_name,logo=logo,compact_logo=compact_logo)
                    if fmt=='odt':
                        from .report_odt_v032_a8 import odt_bytes
                        content=odt_bytes(editable,cancelled=cancelled,private_parent=Path(folder).parent)
                    else:content=editable
            except ImportError as exc:
                raise RuntimeError('PDF/Word/ODT krever install.bat (reportlab, python-docx).') from exc
            (Path(folder)/(scope+'-rapport-utkast.'+fmt)).write_bytes(content)
