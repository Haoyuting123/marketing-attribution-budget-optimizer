#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""纯标准库构造 docx（绕开 tencent-docx 的不稳定），含封面/评分表/正文/表格/图片。
作者：202364008 郝昱婷
"""
import os, sys, zipfile, html, base64, struct

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_content import CONTENT

OUT = os.path.join(BASE, "04_报告", "202364008_郝昱婷_D_分析报告.docx")
IMGDIR = os.path.join(BASE, "04_报告")

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'

def esc(t):
    return html.escape(t, quote=False)

def p(text, kind="body", img=None):
    """生成一个段落 XML。"""
    align = ""
    if kind == "title":
        align = '<w:jc w:val="center"/>'
        rpr = '<w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="36"/></w:rPr>'
    elif kind == "h1":
        rpr = '<w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="28"/></w:rPr>'
    elif kind == "h2":
        rpr = '<w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="24"/></w:rPr>'
    elif kind == "cap":
        rpr = '<w:rPr><w:rFonts w:eastAsia="宋体"/><w:sz w:val="21"/></w:rPr>'
        align = '<w:jc w:val="center"/>'
    else:
        rpr = '<w:rPr><w:rFonts w:eastAsia="宋体"/><w:sz w:val="24"/></w:rPr>'
    ind = '<w:ind w:firstLine="480"/>' if kind == "body" else ""
    ppr = f'<w:pPr>{align}{ind}<w:spacing w:line="360" w:lineRule="auto"/></w:pPr>'
    if img:
        # 图片段落
        rid, cx, cy = img
        run = (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
               f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="1" name="Picture"/>'
               f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
               f'<pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="chart"/><pic:cNvPicPr/></pic:nvPicPr>'
               f'<pic:blipFill><a:blip r:embed="{rid}"/>'
               f'<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
               f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
               f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
               f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
        return f'<w:p>{ppr}<w:jc w:val="center"/>{run}</w:p>'
    return f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{esc(text)}</w:t></w:r></w:p>'

def table(header, rows):
    out = ['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="0" w:type="auto"/>'
           '<w:tblBorders><w:top w:val="single" w:sz="4"/><w:left w:val="single" w:sz="4"/>'
           '<w:bottom w:val="single" w:sz="4"/><w:right w:val="single" w:sz="4"/>'
           '<w:insideH w:val="single" w:sz="4"/><w:insideV w:val="single" w:sz="4"/></w:tblBorders></w:tblPr>']
    for ri, row in enumerate([header]+rows):
        cells = []
        for cell in row:
            bold = '<w:b/>' if ri == 0 else ''
            cells.append(f'<w:tc><w:tcPr><w:tcW w:w="1800" w:type="dxa"/></w:tcPr>'
                         f'<w:p><w:r><w:rPr>{bold}<w:sz w:val="18"/></w:rPr>'
                         f'<w:t xml:space="preserve">{esc(str(cell))}</w:t></w:r></w:p></w:tc>')
        out.append('<w:tr>'+''.join(cells)+'</w:tr>')
    out.append('</w:tbl>')
    return ''.join(out)

# ---- 构建文档体 ----
body = []
body.append(p("2026— 2027学年（1）学期", "title"))
body.append(p("《人工智能工具应用实践》期末大作业", "title"))
body.append(p(""))
for line in ["大作业名称：题目D 全渠道营销投放归因与预算优化助手",
             "姓    名：郝昱婷", "年    级：23级",
             "专业班级：23级大数据（商务大数据分析方向）班",
             "学    号：202364008", "指导教师：孙智广"]:
    body.append(p(line, "cover"))
body.append(p(""))
body.append(table(["评分标准","各项标准满分","学生得分","总分"],
                  [["数据/文档预处理","15","",""],["规则/口径设计","15","",""],
                   ["应用实现与调优","25","",""],["评测与分析","20","",""],
                   ["报告结构与表达","15","",""],["创新性与业务价值","10","",""],
                   ["备注","如有大段抄袭或雷同文章均为不合格","",""]]))
body.append(p("注：评分标准和各项标准满分仅供教师参考。", "cap"))
body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

# 图片映射
img_map = {
 "图1 不同归因模型下的渠道贡献对比。": "图1_不同归因模型下的渠道贡献对比.png",
 "图2 三组弹性假设下的预计增量收入。": "图2_三组弹性假设下的预计增量收入.png",
 "图3 投放月度趋势与活动期标注。": "图3_投放月度趋势与活动期标注.png",
 "代码1 读取与清洗。": "代码1_读取与清洗.png",
 "代码2 四模型归因。": "代码2_四模型归因.png",
 "代码3 饱和曲线预算。": "代码3_饱和曲线预算.png",
}

# 按图片实际宽高比计算显示尺寸（统一显示宽度约 15.2cm）
def img_size(fn):
    import struct
    path = os.path.join(IMGDIR, fn)
    with open(path, "rb") as f:
        f.read(16)
        w, h = struct.unpack(">II", f.read(8))
    cx = 5486400  # 15.24cm
    cy = int(cx * h / w)
    return cx, cy
TABLES = {
 "四模型": (["模型","搜索广告","信息流","社交种草","邮件营销"],
   [["last-click","359,037.90 / 65.28%","63,634.81 / 11.57%","112,035.36 / 20.37%","15,319.14 / 2.79%"],
    ["线性","262,554.06 / 47.74%","78,028.84 / 14.19%","187,778.17 / 34.14%","21,666.14 / 3.94%"],
    ["位置加权","267,112.23 / 48.56%","73,783.35 / 13.41%","188,470.67 / 34.27%","20,660.97 / 3.76%"],
    ["自设45/35","263,150.40 / 47.84%","73,943.95 / 13.44%","191,971.24 / 34.90%","20,961.62 / 3.81%"]]),
 "预算": (["渠道","基准(元)","建议(元)","变化","占比","约束区间"],
   [["搜索广告","587,310.95","969,090.97","+65.0%","44.93%","20%—45%"],
    ["信息流","1,011,182.18","540,967.24","-46.5%","25.08%","25%—50%"],
    ["社交种草","499,197.91","591,946.73","+18.58%","27.44%","15%—35%"],
    ["邮件营销","59,258.22","54,944.32","-7.28%","2.55%","2%—10%"]]),
 "弹性": (["情景","α","预计增量收入(元)","增量率"],
   [["保守","0.55","79,940.88","14.53%"],["基准","0.65","98,027.00","17.82%"],["激进","0.75","117,303.98","21.33%"]]),
 "异常": (["异常类型","条数","处理方式"],
   [["完全重复(date,channel)","12","保留首条，删后736行"],["零消耗日期","9","保留标记，不算CPC/CPA"],
    ["缺失收入","19","不按0填补，汇总单列"]]),
}
img_rids = {}
for text, kind in CONTENT:
    body.append(p(text, kind))
    for prefix, fn in img_map.items():
        if text.startswith(prefix):
            rid = f"rIdImg{len(img_rids)+10}"
            img_rids[rid] = fn
            cx, cy = img_size(fn)
            body.append(p("", "cap", img=(rid, cx, cy)))
            break
    if text.startswith("四模型归因结果："):
        body.append(p("表1 四种归因模型的渠道收入与占比", "h2"))
        body.append(table(*TABLES["四模型"]))
    if text.startswith("响应曲线采用边际递减"):
        body.append(p("表2 基准情景预算方案（总预算守恒）", "h2"))
        body.append(table(*TABLES["预算"]))
        body.append(p("表3 三组弹性情景汇总", "h2"))
        body.append(table(*TABLES["弹性"]))
    if text.startswith("2. 异常盘点与处理"):
        body.append(p("表4 投放日报异常清单", "h2"))
        body.append(table(*TABLES["异常"]))

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
document_xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>' + ''.join(body) + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1200" w:right="1100" w:bottom="1200" w:left="1100"/></w:sectPr></w:body></w:document>'

# relationships + content types
rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
for rid, fn in img_rids.items():
    rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{fn}"/>')
rels.append('<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>')
rels.append('</Relationships>')

ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
      '<Default Extension="xml" ContentType="application/xml"/>',
      '<Default Extension="png" ContentType="image/png"/>',
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>',
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>',
      '</Types>']
styles = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:rFonts w:eastAsia="宋体"/><w:sz w:val="24"/></w:rPr></w:style><w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/></w:style></w:styles>'

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", ''.join(ct))
    z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    z.writestr("word/document.xml", document_xml)
    z.writestr("word/_rels/document.xml.rels", ''.join(rels))
    z.writestr("word/styles.xml", styles)
    for rid, fn in img_rids.items():
        z.write(os.path.join(IMGDIR, fn), f"word/media/{fn}")
print("docx生成:", OUT, os.path.getsize(OUT))
