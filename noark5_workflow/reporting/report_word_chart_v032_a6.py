"""Native editable Word charts with a self-contained data workbook."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
from .report_package_a16 import _METRIC_LABELS, _COLORS

C = 'http://schemas.openxmlformats.org/drawingml/2006/chart'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
S = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
P = 'http://schemas.openxmlformats.org/package/2006/relationships'


def workbook(years, labels, volume):
    def inline(cell, value):
        return f'<c r="{cell}" t="inlineStr"><is><t>{escape(value)}</t></is></c>'
    rows = ['<row r="1">'+inline('A1','År')+''.join(inline(chr(66+i)+'1',v) for i,v in enumerate(labels))+'</row>']
    for n,y in enumerate(years,2):
        rows.append(f'<row r="{n}">'+inline('A'+str(n),y)+''.join(
            f'<c r="{chr(66+i)}{n}"><v>{int(v)}</v></c>' for i,v in enumerate(volume[y]))+'</row>')
    out=BytesIO()
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels',f'<Relationships xmlns="{P}"><Relationship Id="rId1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml',f'<workbook xmlns="{S}" xmlns:r="{R}"><sheets><sheet name="Data" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels',f'<Relationships xmlns="{P}"><Relationship Id="rId1" Type="{R}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml',f'<worksheet xmlns="{S}"><sheetData>'+''.join(rows)+'</sheetData></worksheet>')
    return out.getvalue()


def add_chart(doc, volume):
    if not volume:
        return
    from docx.opc.part import Part
    from docx.opc.packuri import PackURI
    from docx.oxml import parse_xml
    years=sorted(volume,key=int)
    n=len(volume[years[0]])
    if n not in (4,5) or any(len(volume[y])!=n for y in years):
        raise ValueError('Ugyldig årsseriedata')
    labels=[label for _,label in _METRIC_LABELS]+(['Registr.'] if n==5 else [])
    pkg=doc.part.package
    chart_uri=pkg.next_partname('/word/charts/chart%d.xml')
    book_uri=pkg.next_partname('/word/embeddings/dwm-chart%d.xlsx')
    xlsx=Part(book_uri,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',workbook(years,labels,volume),pkg)
    chart=Part(chart_uri,'application/vnd.openxmlformats-officedocument.drawingml.chart+xml',b'',pkg)
    book_rel=chart.relate_to(xlsx,R+'/package')
    def cache(values, numeric=False):
        return ('<c:formatCode>General</c:formatCode>' if numeric else '')+f'<c:ptCount val="{len(values)}"/>'+''.join(f'<c:pt idx="{i}"><c:v>{escape(str(v))}</c:v></c:pt>' for i,v in enumerate(values))
    series=[]
    for i,label in enumerate(labels):
        col=chr(66+i)
        series.append(f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx><c:strRef><c:f>Data!${col}$1</c:f><c:strCache>{cache([label])}</c:strCache></c:strRef></c:tx><c:spPr><a:solidFill><a:srgbClr val="{_COLORS[i][1:]}"/></a:solidFill></c:spPr><c:cat><c:strRef><c:f>Data!$A$2:$A${len(years)+1}</c:f><c:strCache>{cache(years)}</c:strCache></c:strRef></c:cat><c:val><c:numRef><c:f>Data!${col}$2:${col}${len(years)+1}</c:f><c:numCache>{cache([volume[y][i] for y in years],True)}</c:numCache></c:numRef></c:val></c:ser>')
    chart._blob=(f'<c:chartSpace xmlns:c="{C}" xmlns:a="{A}" xmlns:r="{R}"><c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/><c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>'+''.join(series)+'<c:gapWidth val="60"/><c:axId val="1"/><c:axId val="2"/></c:barChart><c:catAx><c:axId val="1"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:axPos val="b"/><c:crossAx val="2"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/></c:catAx><c:valAx><c:axId val="2"/><c:scaling><c:orientation val="minMax"/><c:min val="0"/></c:scaling><c:axPos val="l"/><c:majorGridlines/><c:crossAx val="1"/><c:crosses val="autoZero"/><c:crossBetween val="between"/></c:valAx></c:plotArea><c:legend><c:legendPos val="b"/><c:layout/></c:legend><c:plotVisOnly val="1"/></c:chart><c:externalData r:id="'+book_rel+'"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>').encode()
    rel=doc.part.relate_to(chart,R+'/chart')
    ident=doc.part.next_id
    doc.add_paragraph().add_run()._r.append(parse_xml(f'<w:drawing xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="{A}" xmlns:c="{C}" xmlns:r="{R}"><wp:inline><wp:extent cx="8500000" cy="1850000"/><wp:docPr id="{ident}" name="Årsvolum {ident}"/><a:graphic><a:graphicData uri="{C}"><c:chart r:id="{rel}"/></a:graphicData></a:graphic></wp:inline></w:drawing>'))
