#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成题目D分析报告 docx：沿用学校模板的封面/评分表结构，正文按约定字号。
作者：202364008 郝昱婷
"""
import os, sys
from tencent_docx import Document
from tencent_docx.shared import Pt
from tencent_docx.enum.text import WD_ALIGN_PARAGRAPH

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_content import CONTENT
from report_content import CONTENT as C

OUT = os.path.join(BASE, "04_报告", "202364008_郝昱婷_D_分析报告.docx")
REPORT_IMG = os.path.join(BASE, "04_报告")
TPL = r"C:\Users\liuuu\Desktop\期末大作业交付包_23级大数据（商务大数据分析方向）班_混合格式_修订版_20261207\期末大作业交付包_23级大数据（商务大数据分析方向）班\23级大数据（商务大数据分析方向）班\《人工智能工具应用实践》期末大作业-23级大数据（商务大数据分析方向）班.docx"

doc = Document()
# 全局默认字体
st = doc.styles["Normal"]
st.font.name = "宋体"; st.font.size = Pt(12)

def para(text, kind="body"):
    p = doc.add_paragraph()
    run = p.add_run(text)
    if kind == "title":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run.font.name = "黑体"; run.font.size = Pt(18); run.bold = True
    elif kind == "h1":
        run.font.name = "黑体"; run.font.size = Pt(14); run.bold = True
    elif kind == "h2":
        run.font.name = "黑体"; run.font.size = Pt(12); run.bold = True
    elif kind == "cap":
        run.font.name = "宋体"; run.font.size = Pt(10.5)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        run.font.name = "宋体"; run.font.size = Pt(12)
        p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5
    return p

# ===== 封面（沿用模板的字段结构）=====
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run("2026— 2027学年（1）学期").font.size = Pt(14)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("《人工智能工具应用实践》期末大作业"); r.bold = True; r.font.size = Pt(20); r.font.name = "黑体"
doc.add_paragraph()
for line in ["大作业名称：题目D 全渠道营销投放归因与预算优化助手",
             "姓    名：郝昱婷", "年    级：23级",
             "专业班级：23级大数据（商务大数据分析方向）班",
             "学    号：202364008", "指导教师：孙智广"]:
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Pt(40)
    r = p.add_run(line); r.font.size = Pt(14)
doc.add_paragraph()

# 评分表（与模板一致）
t = doc.add_table(rows=8, cols=4); t.style = "Table Grid"
hdr = ["评分标准", "各项标准满分", "学生得分", "总分"]
vals = [("数据/文档预处理","15"),("规则/口径设计","15"),("应用实现与调优","25"),
        ("评测与分析","20"),("报告结构与表达","15"),("创新性与业务价值","10")]
for i, h in enumerate(hdr): t.rows[0].cells[i].text = h
for ri,(name,score) in enumerate(vals, start=1):
    t.rows[ri].cells[0].text = name; t.rows[ri].cells[1].text = score
t.rows[7].cells[0].text = "备注"
t.rows[7].cells[1].text = "如有大段抄袭或雷同文章均为不合格"
p = doc.add_paragraph(); p.add_run("注：评分标准和各项标准满分仅供教师参考。").font.size = Pt(10)
doc.add_page_break()

# ===== 正文 =====
# 插入标题与正文；在"三张图"图注处插入图片
img_map = {
 "图1 不同归因模型下的渠道贡献对比。": "图1_不同归因模型下的渠道贡献对比.png",
 "图2 三组弹性假设下的预计增量收入。": "图2_三组弹性假设下的预计增量收入.png",
 "图3 投放月度趋势与活动期标注。": "图3_投放月度趋势与活动期标注.png",
}
# 表格数据（来自引擎输出，保证与正文数字一致）
TABLES = {
 "四模型归因收入与占比": (["模型","搜索广告","信息流","社交种草","邮件营销"],
   [["last-click","359,037.90 / 65.28%","63,634.81 / 11.57%","112,035.36 / 20.37%","15,319.14 / 2.79%"],
    ["线性","262,554.06 / 47.74%","78,028.84 / 14.19%","187,778.17 / 34.14%","21,666.14 / 3.94%"],
    ["位置加权40/20/40","267,112.23 / 48.56%","73,783.35 / 13.41%","188,470.67 / 34.27%","20,660.97 / 3.76%"],
    ["自设45/35","263,150.40 / 47.84%","73,943.95 / 13.44%","191,971.24 / 34.90%","20,961.62 / 3.81%"]]),
 "基准情景预算方案（总预算守恒）": (["渠道","基准预算(元)","建议预算(元)","变化","占比","约束区间"],
   [["搜索广告","587,310.95","969,090.97","+65.0%","44.93%","20%—45%"],
    ["信息流","1,011,182.18","540,967.24","-46.5%","25.08%","25%—50%"],
    ["社交种草","499,197.91","591,946.73","+18.58%","27.44%","15%—35%"],
    ["邮件营销","59,258.22","54,944.32","-7.28%","2.55%","2%—10%"]]),
 "三组弹性情景汇总": (["情景","α","预计增量收入(元)","增量率"],
   [["保守","0.55","79,940.88","14.53%"],["基准","0.65","98,027.00","17.82%"],["激进","0.75","117,303.98","21.33%"]]),
 "日报异常清单": (["异常类型","条数","处理方式"],
   [["完全重复(date,channel)","12","保留首条，删后736行"],["零消耗日期","9","保留并标记，不算CPC/CPA"],
    ["缺失收入","19","不按0填补，汇总单列"],["零转化有消耗","0","无需处理"]]),
}
def add_table(title, header, rows):
    p = doc.add_paragraph(); r = p.add_run(title); r.bold = True; r.font.size = Pt(11); r.font.name="黑体"
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    for i,h in enumerate(header): t.rows[0].cells[i].text = h
    for row in rows:
        cells = t.add_row().cells
        for i,v in enumerate(row): cells[i].text = str(v)
    doc.add_paragraph()

for text, kind in CONTENT:
    para(text, kind)
    for prefix, fn in img_map.items():
        if text.startswith(prefix):
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(os.path.join(REPORT_IMG, fn), width=Pt(440))
            break
    # 在指定段落后插入关联表格
    if text.startswith("四模型归因结果："):
        add_table("表1 四种归因模型的渠道收入与占比", *TABLES["四模型归因收入与占比"])
    if text.startswith("响应曲线采用边际递减"):
        add_table("表2 基准情景预算方案（总预算 2,156,949.26 元守恒）", *TABLES["基准情景预算方案（总预算守恒）"])
        add_table("表3 三组弹性情景汇总", *TABLES["三组弹性情景汇总"])
    if text.startswith("2. 异常盘点与处理"):
        add_table("表4 投放日报异常清单", *TABLES["日报异常清单"])

doc.save(OUT)
print("报告已生成:", OUT, "| 大小:", os.path.getsize(OUT))
