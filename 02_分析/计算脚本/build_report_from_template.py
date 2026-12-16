#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""以原作业模板 docx 为基底生成报告：100%保留封面/评分表/目录/页面设置，
仅替换封面占位信息，并把报告正文（含6张图）注入到示例正文位置。作者：202364008 郝昱婷"""
import os, sys, zipfile, html, struct, re, shutil
import xml.etree.ElementTree as ET

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_content import CONTENT

TEMPLATE = r"C:\Users\liuuu\Desktop\期末大作业交付包_23级大数据（商务大数据分析方向）班_混合格式_修订版_20261207\期末大作业交付包_23级大数据（商务大数据分析方向）班\23级大数据（商务大数据分析方向）班\《人工智能工具应用实践》期末大作业-23级大数据（商务大数据分析方向）班.docx"
OUT = os.path.join(BASE, "04_报告", "202364008_郝昱婷_D_分析报告.docx")
IMGDIR = os.path.join(BASE, "04_报告")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
ET.register_namespace("w", W[1:-1])
ET.register_namespace("r", R[1:-1])
ET.register_namespace("a", "http://schemas.openxmlformats.org/drawingml/2006/main")
ET.register_namespace("wp", "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing")
ET.register_namespace("pic", "http://schemas.openxmlformats.org/drawingml/2006/picture")
ET.register_namespace("w14", "http://schemas.microsoft.com/office/word/2010/wordml")
ET.register_namespace("mc", "http://schemas.openxmlformats.org/markup-compatibility/2006")

def esc(t):
    return html.escape(t, quote=False)

def img_size(fn):
    with open(os.path.join(IMGDIR, fn), "rb") as f:
        f.read(16); w, h = struct.unpack(">II", f.read(8))
    cx = 5486400  # 15.24cm
    return cx, int(cx * h / w)

# ---- 段落/表格 XML 生成（与模板字体规范一致）----
def p(text, kind="body", img=None):
    align = ""
    if kind == "title":
        align = '<w:jc w:val="center"/>'
        rpr = '<w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="32"/></w:rPr>'  # 三号
    elif kind == "h1":
        rpr = '<w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="28"/></w:rPr>'  # 四号
    elif kind == "h2":
        rpr = '<w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="24"/></w:rPr>'
    elif kind == "cap":
        rpr = '<w:rPr><w:rFonts w:eastAsia="宋体"/><w:sz w:val="21"/></w:rPr>'
        align = '<w:jc w:val="center"/>'
    else:
        rpr = '<w:rPr><w:rFonts w:eastAsia="宋体"/><w:sz w:val="24"/></w:rPr>'  # 小四
    ind = '<w:ind w:firstLine="480"/>' if kind == "body" else ""
    ppr = f'<w:pPr>{align}{ind}<w:spacing w:line="360" w:lineRule="auto"/></w:pPr>'
    if img:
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
    out = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/>'
           '<w:tblBorders><w:top w:val="single" w:sz="4"/><w:left w:val="single" w:sz="4"/>'
           '<w:bottom w:val="single" w:sz="4"/><w:right w:val="single" w:sz="4"/>'
           '<w:insideH w:val="single" w:sz="4"/><w:insideV w:val="single" w:sz="4"/></w:tblBorders></w:tblPr>']
    for ri, row in enumerate([header] + rows):
        cells = []
        for cell in row:
            bold = '<w:b/>' if ri == 0 else ''
            cells.append(f'<w:tc><w:tcPr><w:tcW w:w="1800" w:type="dxa"/></w:tcPr>'
                         f'<w:p><w:r><w:rPr>{bold}<w:sz w:val="18"/></w:rPr>'
                         f'<w:t xml:space="preserve">{esc(str(cell))}</w:t></w:r></w:p></w:tc>')
        out.append('<w:tr>' + ''.join(cells) + '</w:tr>')
    out.append('</w:tbl>')
    return ''.join(out)

# ---- 读取模板 ----
with zipfile.ZipFile(TEMPLATE) as z:
    doc_bytes = z.read("word/document.xml")
    rels_bytes = z.read("word/_rels/document.xml.rels").decode("utf-8")
    parts = {n: z.read(n) for n in z.namelist()}

# 用 ElementTree 解析并保留 0-30（封面+目录+前置空段落）+ sectPr
root = ET.fromstring(doc_bytes)
body = root.find(W + "body")
children = list(body)
KEEP = 31  # 0..30 保留，31 起为示例正文
for ch in children[KEEP:]:
    if ch.tag != W + "sectPr":
        body.remove(ch)

# ---- 替换封面占位信息（在保留的段落里）----
def set_para_text(para, text):
    """清空段落所有 w:t，把文本写入第一个 run，保留段落/首个run格式。"""
    ts = list(para.iter(W + "t"))
    if not ts:
        return False
    ts[0].text = text
    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in ts[1:]:
        t.text = ""
    return True

for ch in children[:KEEP]:
    if ch.tag != W + "p":
        continue
    txt = "".join(t.text or "" for t in ch.iter(W + "t"))
    compact = txt.replace(" ", "").replace("\u3000", "")
    if "大作业名称" in txt:
        set_para_text(ch, "大作业名称：题目D 全渠道营销投放归因与预算优化助手")
    elif compact.startswith("姓名：") or compact.startswith("姓名:"):
        set_para_text(ch, "姓    名：郝昱婷")
    elif compact.startswith("学号：") or compact.startswith("学号:"):
        set_para_text(ch, "学    号：202364008")
    elif "指导教师" in txt:
        set_para_text(ch, "指导教师：孙智广")

# ---- 构建报告正文（注入到 sectPr 之前）----
img_map = {
    "图1 不同归因模型下的渠道贡献对比。": "图1_不同归因模型下的渠道贡献对比.png",
    "图2 三组弹性假设下的预计增量收入。": "图2_三组弹性假设下的预计增量收入.png",
    "图3 投放月度趋势与活动期标注。": "图3_投放月度趋势与活动期标注.png",
    "代码1 读取与清洗。": "代码1_读取与清洗.png",
    "代码2 四模型归因。": "代码2_四模型归因.png",
    "代码3 饱和曲线预算。": "代码3_饱和曲线预算.png",
}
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

body_xml_parts = ['<w:p><w:r><w:br w:type="page"/></w:r></w:p>']  # 正文前分页
img_rids = {}
for text, kind in CONTENT:
    body_xml_parts.append(p(text, kind))
    for prefix, fn in img_map.items():
        if text.startswith(prefix):
            rid = f"rIdImg{len(img_rids)+10}"
            img_rids[rid] = fn
            cx, cy = img_size(fn)
            body_xml_parts.append(p("", "cap", img=(rid, cx, cy)))
            break
    if text.startswith("四模型归因结果："):
        body_xml_parts.append(p("表1 四种归因模型的渠道收入与占比", "h2"))
        body_xml_parts.append(table(*TABLES["四模型"]))
    if text.startswith("响应曲线采用边际递减"):
        body_xml_parts.append(p("表2 基准情景预算方案（总预算守恒）", "h2"))
        body_xml_parts.append(table(*TABLES["预算"]))
        body_xml_parts.append(p("表3 三组弹性情景汇总", "h2"))
        body_xml_parts.append(table(*TABLES["弹性"]))
    if text.startswith("2. 异常盘点与处理"):
        body_xml_parts.append(p("表4 投放日报异常清单", "h2"))
        body_xml_parts.append(table(*TABLES["异常"]))

# 把正文 XML 片段插入 body（sectPr 之前）
sectPr = body.find(W + "sectPr")
ins_idx = list(body).index(sectPr) if sectPr is not None else len(body)
NS_DECL = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
           'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
           'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
           'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
for frag in body_xml_parts:
    wrapped = frag.replace('<w:p>', f'<w:p {NS_DECL}>', 1).replace('<w:tbl>', f'<w:tbl {NS_DECL}>', 1)
    node = ET.fromstring(wrapped)
    body.insert(ins_idx, node)
    ins_idx += 1

# 序列化 document.xml
new_doc = ET.tostring(root, encoding="utf-8", xml_declaration=True)

# 兜底修复：ElementTree 不会为 mc:Ignorable 属性值里的前缀（如 w14）生成 xmlns 声明，
# 导致 Word 判定文档命名空间错误而拒绝渲染图片。这里检测并补声明。
_NSMAP = {
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "w15": "http://schemas.microsoft.com/office/word/2012/wordml",
    "wp14": "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing",
}
def fix_ignorable(xml_bytes):
    s = xml_bytes.decode("utf-8")
    m = re.search(r"mc:Ignorable=\"([^\"]+)\"", s)
    if not m:
        return xml_bytes
    root_m = re.search(r"<w:document[^>]*>", s)
    root_tag = root_m.group(0)
    new_root = root_tag
    for prefix in m.group(1).split():
        if re.search(r"xmlns:%s=" % re.escape(prefix), new_root):
            continue
        if prefix in _NSMAP:
            new_root = new_root[:-1] + ' xmlns:%s="%s">' % (prefix, _NSMAP[prefix])
    if new_root != root_tag:
        s = s.replace(root_tag, new_root, 1)
    return s.encode("utf-8")
new_doc = fix_ignorable(new_doc)

# ---- 更新 rels：追加图片关系 ----
rels_add = ""
for rid, fn in img_rids.items():
    rels_add += f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{fn}"/>'
rels_bytes = rels_bytes.replace("</Relationships>", rels_add + "</Relationships>")

# ---- 写出新 docx（保留模板所有其他部件）----
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for n, data in parts.items():
        if n == "word/document.xml":
            data = new_doc
        elif n == "word/_rels/document.xml.rels":
            data = rels_bytes.encode("utf-8")
        z.writestr(n, data)
    for rid, fn in img_rids.items():
        z.write(os.path.join(IMGDIR, fn), f"word/media/{fn}")

print("基于模板生成:", OUT, os.path.getsize(OUT))
print("嵌入图片:", len(img_rids))
