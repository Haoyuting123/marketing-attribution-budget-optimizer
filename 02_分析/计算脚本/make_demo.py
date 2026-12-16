#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题目D 演示视频分镜 HTML 生成（Edge 截图后 ffmpeg 合成）。作者：202364008 郝昱婷"""
import os, html
BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAT = os.path.join(BASE, "05_演示", "视频素材")
os.makedirs(MAT, exist_ok=True)
RPT = os.path.join(BASE, "04_报告")
APP = os.path.join(BASE, "03_应用")

# (标题, 讲解要点, 图片路径, 模式)
SLIDES = [
 ("封面：题目D 全渠道营销投放归因与预算优化", [
  "我是23级大数据（商务大数据分析方向）班郝昱婷，学号202364008。",
  "本题基于澜图家居六个月投放数据，完成多归因模型与预算优化。",
  "交付包含：可复现计算脚本、交互式看板、分析报告与完整过程留痕。",
 ], None, None),
 ("S1 数据检查与 SRM 检验", [
  "日报748行，删除12条重复后为736行；19条缺失收入单列、9条零消耗标记。",
  "连续7天×4渠道手算CTR/CPC/CVR/CPA/ROAS共28行，保留全部中间值。",
  "A/B先做样本比例检查：T01、T02均严格1:1，卡方=0，SRM通过后才比较转化率。",
 ], os.path.join(BASE,"02_分析","中间结果","S1_SRM检验.csv"), "text"),
 ("核心程序：四种归因模型", [
  "quality引擎实现last-click、线性、位置加权与自设权重四种归因。",
  "自设权重首45/末35/中20，依据社交投放带动品牌搜索的辅助观察，且避开40/20/40。",
  "右侧为带学号标识的源码截图。",
 ], os.path.join(RPT,"代码2_四模型归因.png"), "img"),
 ("归因结果：闭合校验与渠道差异", [
  "四模型归因收入合计均为550,027.21元，闭合差额为0。",
  "搜索广告从last-click的65.28%降到多触点约48%；社交种草从20.37%升到约34.9%。",
  "712条社交→搜索路径的转化被last-click全记给搜索，是高估的根源。",
 ], os.path.join(RPT,"图1_不同归因模型下的渠道贡献对比.png"), "img"),
 ("预算优化：饱和曲线与三组弹性", [
  "总预算2,156,949.26元严格不变，按min_share/max_share约束分配。",
  "基准方案：搜索44.93%顶格、信息流25.08%压底、社交27.44%、邮件2.55%。",
  "预计增量收入7.99万/9.80万/11.73万元；激进α缺乏实测饱和点支撑，最不可靠。",
 ], os.path.join(RPT,"图2_三组弹性假设下的预计增量收入.png"), "img"),
 ("可交互看板", [
  "看板支持渠道、月份、指标、归因模型、预算情景五类切换，图表与明细同源。",
  "四个KPI卡片展示平台收入、总消耗、转化数与缺失收入行。",
  "离线单文件HTML，双击即可打开；已验证本地与在线登录均有效。",
 ], os.path.join(MAT,"看板截图.png"), "img"),
 ("S3 变更响应与质疑回应", [
  "CPM上涨18%后信息流仍在下限25.08%——变更被约束吸收，如实记录不变。",
  "短视频仅30天数据、缺预算约束，纳入口径表但不分配预算。",
  "质疑三问逐条回应：last-click口径预算差31,909元；α偏差20%时结构稳健。",
 ], os.path.join(RPT,"代码3_饱和曲线预算.png"), "img"),
 ("结论、建议与局限", [
  "结论：last-click高估搜索约17个百分点、低估社交约14个百分点。",
  "建议：并列展示多模型、按基准方案调整预算、补充短视频数据与对照周。",
  "局限：模型非因果真相、旅程为抽样、饱和参数为情景假设，结论不作超数据推断。",
 ], None, None),
]

CSS = """
*{box-sizing:border-box}
body{margin:0;width:1280px;height:720px;background:linear-gradient(135deg,#0f2740,#16324f);
font-family:"Microsoft YaHei","SimHei",sans-serif;color:#eaf1f8;overflow:hidden}
.wrap{width:1160px;margin:0 auto;height:100%;display:flex;flex-direction:column;justify-content:center}
.brand{font-size:14px;color:#7fb2ff;letter-spacing:2px;margin-bottom:6px}
h1{font-size:34px;margin:0 0 8px;color:#fff;font-weight:700}
.rule{width:64px;height:5px;background:#4f8cff;border-radius:3px;margin-bottom:20px}
.cols{display:flex;gap:30px;align-items:flex-start}
.points{flex:1;font-size:18px;line-height:1.8}
.points div{margin:0 0 9px;padding-left:20px;position:relative}
.points div:before{content:"";position:absolute;left:0;top:11px;width:7px;height:7px;background:#4f8cff;border-radius:50%}
.media{width:590px;flex:none;background:#fff;border-radius:10px;padding:12px;box-shadow:0 12px 34px rgba(0,0,0,.35)}
.media img{width:100%;border-radius:5px;display:block}
.media pre{font-size:11px;line-height:1.45;color:#243447;white-space:pre-wrap;word-break:break-all;max-height:510px;overflow:hidden;margin:0}
.foot{position:absolute;bottom:24px;left:60px;font-size:13px;color:#8aa6c4}
.num{position:absolute;top:24px;right:60px;font-size:14px;color:#8aa6c4}
"""

def slide(title, pts, img, mode, idx):
    media = ""
    if img and os.path.exists(img):
        if mode == "img":
            src = "file:///" + img.replace("\\","/")
            media = f'<div class="media"><img src="{src}"></div>'
        else:
            txt = html.escape(open(img,encoding="utf-8").read()[:1600])
            media = f'<div class="media"><pre>{txt}</pre></div>'
    p = "".join(f"<div>{html.escape(x)}</div>" for x in pts)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="wrap"><div class="brand">全渠道营销投放归因与预算优化 · 期末大作业演示</div>
<h1>{html.escape(title)}</h1><div class="rule"></div>
<div class="cols"><div class="points">{p}</div>{media}</div></div>
<div class="num">{idx:02d} / 08</div><div class="foot">202364008 郝昱婷 · 23级大数据（商务大数据分析方向）班 · 指导教师 孙智广</div>
</body></html>"""

if __name__ == "__main__":
    for i,(t,p,img,mode) in enumerate(SLIDES,1):
        out = os.path.join(MAT,f"分镜{i:02d}.html")
        open(out,"w",encoding="utf-8").write(slide(t,p,img,mode,i))
        print(out)
