#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docx → HTML（保留段落/表格/图片），供 Edge 打印 PDF。纯标准库。"""
import os, zipfile, xml.etree.ElementTree as ET, html, re, base64

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCX = os.path.join(BASE, "04_报告", "202364008_郝昱婷_D_分析报告.docx")
OUT = os.path.join(BASE, "04_报告", "_report_html.html")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

with zipfile.ZipFile(DOCX) as z:
    xml = z.read("word/document.xml")
    rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
    media = {n: z.read(n) for n in z.namelist() if n.startswith("word/media/")}
relmap = dict(re.findall(r'Id="(rId[^"]+)"[^>]*Target="(media/[^"]+)"', rels))
root = ET.fromstring(xml)

def para_html(para):
    txt = "".join(t.text or "" for t in para.iter(W+"t"))
    imgs = []
    for b in list(para.iter(A+"blip")) + list(para.iter(W+"blip")):
        rid = b.get(R+"embed")
        if rid in relmap:
            data = media.get("word/"+relmap[rid], b"")
            imgs.append("data:image/png;base64,"+base64.b64encode(data).decode())
    style = ""
    for r in para.iter(W+"r"):
        rpr = r.find(W+"rPr")
        if rpr is not None:
            sz = rpr.find(W+"sz"); b = rpr.find(W+"b"); fonts = rpr.find(W+"rFonts")
            fn = fonts.get(W+"eastAsia","") if fonts is not None else ""
            if fn == "黑体":
                style = "h1" if (sz is not None and int(sz.get(W+"val","24"))>=28) else "h2"
            elif sz is not None and int(sz.get(W+"val","24"))>=34:
                style = "title"
    out = []
    if imgs:
        for im in imgs:
            out.append(f'<p class="c"><img src="{im}" style="width:600px"></p>')
    elif txt.strip():
        if "cover" in txt[:20] or "大作业名称" in txt or "姓    名" in txt or "年    级" in txt or "专业班级" in txt or "学    号" in txt or "指导教师" in txt:
            style = "cover"
        if "注：" in txt[:4] or "2026—" in txt:
            style = "small"
        tag = {"title":"h1","h1":"h2","h2":"h3"}.get(style,"p")
        cls = ' class="c"' if style == "cap" else (' class="cover"' if style == "cover" else (' class="small"' if style=="small" else ""))
        out.append(f'<{tag}{cls}>{html.escape(txt)}</{tag}>')
    return out

body = []
for child in root.find(W+"body"):
    if child.tag == W+"p":
        body.extend(para_html(child))
    elif child.tag == W+"tbl":
        rows = []
        for tr in child.findall(W+"tr"):
            cells = []
            for tc in tr.findall(W+"tc"):
                ct = "".join(t.text or "" for t in tc.iter(W+"t"))
                cells.append(html.escape(ct))
            rows.append("<tr>"+"".join(f"<td>{c}</td>" for c in cells)+"</tr>")
        body.append('<table class="t">'+"".join(rows)+"</table>")

CSS = """
@page{size:A4;margin:2cm}
body{font-family:"SimSun","宋体",serif;font-size:12pt;line-height:1.55;color:#000}
h1{font-family:"SimHei","黑体";font-size:18pt;text-align:center;margin:14pt 0}
h2{font-family:"SimHei","黑体";font-size:14pt;margin:16pt 0 8pt}
h3{font-family:"SimHei","黑体";font-size:12pt;margin:12pt 0 6pt}
p{margin:4pt 0;text-indent:2em}
p.c{text-indent:0;text-align:center}
p.cover{text-indent:0;font-size:14pt;margin:8pt 0 8pt 40pt}
p.small{text-indent:0;font-size:10pt;color:#555}
table.t{border-collapse:collapse;width:100%;font-size:9pt;margin:8pt 0}
table.t td{border:1px solid #666;padding:3pt 4pt}
"""
open(OUT,"w",encoding="utf-8").write("<html><head><meta charset='utf-8'><style>"+CSS+"</style></head><body>"+"\n".join(body)+"</body></html>")
print("HTML生成:", OUT, "块数:", len(body))
