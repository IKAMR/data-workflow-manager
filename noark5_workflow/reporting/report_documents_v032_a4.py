"""Printable and editable derivatives of the exact recipient HTML packet.

The complete technical register stays in the HTML/CSV/JSONL packet.
No other recipient's content is read. Derivatives are produced in staging,
before A23 inventories and freezes the bytes.
"""
from io import BytesIO
from pathlib import Path
from .report_context_v031_a25 import ANNEXES

def _document_html(folder, scope, cancelled=None):
    from bs4 import BeautifulSoup
    from .qa_complete_report_v023_a13 import _check_cancel
    names=[scope+'-rapport-utkast.html']
    if scope=='depot':
        names += [n for n in ANNEXES if (folder/n).is_file()]
    # Full selected A32 register, including paged rows. Individual technical
    # findings remain in the separate complete evidence files.
    register=scope+'-faglige-vurderinger.html'
    if (folder/register).is_file():
        names.append(register)
    names.extend(p.relative_to(folder).as_posix() for p in sorted((folder/(scope+'-faglige-sider')).glob('side-*.html')))
    sections=[]
    for name in names:
        _check_cancel(cancelled)
        soup=BeautifulSoup((folder/name).read_text(encoding='utf-8'),'html.parser')
        for nav in soup.body.find_all(['nav','details']):
            nav.decompose()
        for a in soup.body.find_all('a'):
            a.unwrap()
        sections.append(soup.body.decode_contents())
    return '<html><body>'+ '<div class="dwm-page-break"></div>'.join(sections)+ '</body></html>'

def _word_bytes(html):
    from bs4 import BeautifulSoup
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.shared import Mm, Pt
    doc=Document()
    sec=doc.sections[0];sec.orientation=WD_ORIENT.LANDSCAPE
    sec.page_width=Mm(297);sec.page_height=Mm(210)
    sec.left_margin=sec.right_margin=Mm(15)
    sec.top_margin=sec.bottom_margin=Mm(15)
    doc.styles['Normal'].font.size=Pt(10)
    sec.footer.paragraphs[0].text='DWM – rapportutkast'
    soup=BeautifulSoup(html,'html.parser')
    for e in soup.body.descendants:
        name=getattr(e,'name',None)
        if not name or e.find_parent('table'):continue
        if name=='div' and 'dwm-page-break' in (e.get('class') or []):
            doc.add_page_break()
        elif name in ('h1','h2','h3','h4'):
            doc.add_heading(e.get_text(' ',strip=True),level=min(3,int(name[1])-1))
        elif name in ('p','li'):
            doc.add_paragraph(e.get_text(' ',strip=True))
        elif name=='table':
            data=[[td.get_text(' ',strip=True) for td in tr.find_all(['td','th'],recursive=False)] for tr in e.find_all('tr')]
            data=[r for r in data if r]
            if not data:continue
            tab=doc.add_table(rows=0,cols=max(map(len,data)));tab.style='Table Grid'
            for i,values in enumerate(data):
                cells=tab.add_row().cells
                for cell,value in zip(cells,values):
                    run=cell.paragraphs[0].add_run(value);run.bold=i==0
    out=BytesIO();doc.save(out);return out.getvalue()

def write_documents(folder, scopes, formats, cancelled=None):
    from .qa_complete_report_v023_a13 import _check_cancel
    from .report_package_a16 import _pdf_bytes
    formats=frozenset(formats)
    if not formats <= {'pdf','docx'}:raise ValueError('Ukjent rapportformat')
    if not formats:return
    for scope in scopes:
        _check_cancel(cancelled)
        html=_document_html(Path(folder),scope,cancelled)
        for fmt in sorted(formats):
            _check_cancel(cancelled)
            try:
                content=_pdf_bytes(html,consolidated=True) if fmt=='pdf' else _word_bytes(html)
            except ImportError as exc:
                raise RuntimeError('PDF/Word krever install.bat (reportlab, beautifulsoup4, python-docx).') from exc
            (Path(folder)/(scope+'-rapport-utkast.'+fmt)).write_bytes(content)
