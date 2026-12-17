"""Add provenance and legible column widths to the chart's generated worksheet."""
import sys, io, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
def replace(data, name, make):
    out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out,'w') as dst:
        assert name in src.namelist()
        for k in src.infolist():
            raw=src.read(k)
            dst.writestr(k,make(raw) if k.filename==name else raw)
    return out.getvalue()
def sheet(data):
    ns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ET.register_namespace("x",ns)
    def q(k):return '{'+ns+'}'+k
    root=ET.fromstring(data)
    rows=root.find(q('sheetData'))
    cols=ET.Element(q('cols'))
    for i,w in enumerate([24,58],1):
        ET.SubElement(cols,q("col"),min=str(i),max=str(i),width=str(w),customWidth='1')
    root.insert(list(root).index(rows),cols)
    for i,values in [(1,['Contact rule']),(7,['Source','CS440 report, Tables 4 and 6. Six walks, equal weights.']),
                     (8,['Reduction','1 minus rolling / fixed mean, rounded to 0.1 pp.'])]:
        row=rows[0] if i==1 else ET.SubElement(rows,q('row'),r=str(i))
        for j,val in enumerate(values):
            cell=ET.Element(q('c'),r='AB'[j]+str(i),t='inlineStr')
            ET.SubElement(ET.SubElement(cell,q('is')),q('t')).text=val
            row.insert(j,cell)
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)
if __name__=='__main__':
    f=Path(sys.argv[1])
    f.write_bytes(replace(f.read_bytes(),'ppt/slides/charts/embeddings/package.xlsx',
                 lambda b:replace(replace(b,'xl/worksheets/sheet1.xml',sheet),'xl/styles.xml',
                 lambda s:s.replace(b'<x:font />',b'<x:font><x:sz val="11"/><x:name val="Arial"/></x:font>').replace(
                     b'<x:xf ',b'<x:xf fontId="0" '))))
