#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题目D 图表生成（SVG→HTML，Edge 渲染为 1400×720 PNG，等效 >150dpi、宽>1200px）。
作者：202364008 郝昱婷
图1 不同归因模型下的渠道贡献对比
图2 三组弹性预算方案的预计增量收入
图3 投放月度趋势与活动期标注
"""
import os, csv, html

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(BASE, "02_分析", "中间结果")
OUT = os.path.join(BASE, "04_报告")
os.makedirs(OUT, exist_ok=True)

def rows(name):
    with open(os.path.join(MID, name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}}body{{margin:0;width:1400px;height:720px;background:#fff;
font-family:"Microsoft YaHei","SimHei",sans-serif;color:#1f2937}}
.wrap{{padding:34px 44px}}h1{{font-size:26px;margin:0 0 4px;color:#16324f}}
.sub{{font-size:13px;color:#6b7280;margin-bottom:18px}}
.foot{{position:absolute;bottom:18px;left:44px;font-size:11px;color:#9ca3af}}
svg{{display:block}}
</style></head><body><div class="wrap">{body}</div>
<div class="foot">202364008 郝昱婷 · 23级大数据（商务大数据分析方向）班 · 数据来源：题目D材料包</div>
</body></html>"""

COLORS = ["#2563eb","#0891b2","#f59e0b","#7c3aed","#059669"]

def chart1():
    data = {}
    for r in rows("S2_四模型归因.csv"):
        data.setdefault(r["模型"], {})[r["渠道"]] = float(r["贡献占比(%)"])
    models = list(data.keys())
    chans = ["搜索广告","信息流","社交种草","邮件营销"]
    W,H = 1300,520; L,R,T,B = 70,40,40,90
    pw,ph = W-L-R, H-T-B
    ymax = 70
    parts = [f'<h1>图1 不同归因模型下的渠道贡献对比</h1>',
             '<div class="sub">口径：6,000条用户旅程样本按各模型分配转化收入（55.00万元）；时间范围 2026-05 至 2026-10；纵轴为贡献占比(%)</div>',
             f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    # grid
    for gv in range(0, ymax+1, 10):
        y = T+ph-gv/ymax*ph
        parts.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L+pw}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{L-8}" y="{y+4:.1f}" font-size="12" fill="#6b7280" text-anchor="end">{gv}</text>')
    gw = pw/len(models); bw = gw/(len(chans)+2)
    for mi,m in enumerate(models):
        gx = L+mi*gw
        for ci,ch in enumerate(chans):
            v = data[m].get(ch,0)
            x = gx+gw*0.12+ci*bw
            bh = v/ymax*ph
            parts.append(f'<rect x="{x:.1f}" y="{T+ph-bh:.1f}" width="{bw*0.82:.1f}" height="{bh:.1f}" fill="{COLORS[ci]}" rx="2"><title>{html.escape(m)} {ch}: {v:.1f}%</title></rect>')
            if v>4:
                parts.append(f'<text x="{x+bw*0.41:.1f}" y="{T+ph-bh-4:.1f}" font-size="10" fill="#374151" text-anchor="middle">{v:.0f}</text>')
        parts.append(f'<text x="{gx+gw/2:.1f}" y="{T+ph+20}" font-size="12" fill="#374151" text-anchor="middle">{html.escape(m)}</text>')
    # legend
    for ci,ch in enumerate(chans):
        lx = L+ci*150
        parts.append(f'<rect x="{lx}" y="{H-42}" width="14" height="12" fill="{COLORS[ci]}" rx="2"/>')
        parts.append(f'<text x="{lx+20}" y="{H-32}" font-size="12" fill="#374151">{ch}</text>')
    parts.append('</svg>')
    parts.append('<div class="sub" style="margin-top:6px">图注：last-click 把搜索广告估到 65.3%，自设权重降至 47.8%、社交种草升至 34.9%，量化了"临门渠道被高估、助攻渠道被低估"。样本为抽样旅程，占比仅代表相对贡献。</div>')
    return PAGE.format(body="".join(parts))

def chart2():
    data = {}
    for r in rows("S2_预算汇总.csv"):
        data[r["情景"]] = r
    W,H = 1300,520; L,R,T,B = 90,40,60,110
    pw,ph = W-L-R, H-T-B
    ymax = 130000
    vals = [(k, float(v["预计增量收入(元)"]), float(v["增量率(%)"])) for k,v in data.items()]
    order = ["保守","基准","激进"]
    parts = ['<h1>图2 三组弹性假设下的预计增量收入</h1>',
             '<div class="sub">口径：总预算 2,156,949.26 元保持不变；饱和曲线 R(s)=R0×(s/s0)^α；基准收入 550,027.21 元（旅程口径）</div>',
             f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    for gv in range(0, ymax+1, 20000):
        y = T+ph-gv/ymax*ph
        parts.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L+pw}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{L-8}" y="{y+4:.1f}" font-size="12" fill="#6b7280" text-anchor="end">{gv//10000}万</text>')
    d = dict((k,(v,p)) for k,v,p in vals)
    bw = 180
    for i,k in enumerate(order):
        v,p = d[k]
        x = L+pw*(i+1)/(len(order)+1)-bw/2
        bh = v/ymax*ph
        parts.append(f'<rect x="{x:.1f}" y="{T+ph-bh:.1f}" width="{bw}" height="{bh:.1f}" fill="{COLORS[i]}" rx="3"><title>{k}: {v:.0f}元</title></rect>')
        parts.append(f'<text x="{x+bw/2:.1f}" y="{T+ph-bh-8:.1f}" font-size="15" font-weight="bold" fill="#1f2937" text-anchor="middle">+{v/10000:.2f}万</text>')
        parts.append(f'<text x="{x+bw/2:.1f}" y="{T+ph+bh*0+24:.1f}" font-size="12" fill="#6b7280" text-anchor="middle">α={ {"保守":0.55,"基准":0.65,"激进":0.75}[k] } · +{p:.1f}%</text>')
    parts.append('</svg>')
    parts.append('<div class="sub" style="margin-top:6px">图注：α 越大曲线越平缓、转移预算的收益越高，但"激进"假设最不可靠——数据中没有实测饱和点，α=0.75 缺乏证据支撑，故推荐基准方案（+9.80万元）。</div>')
    return PAGE.format(body="".join(parts))

def chart3():
    import collections
    data = collections.defaultdict(float)
    for r in rows("清洗后日报.csv"):
        if r["收入缺失"]=="否":
            data[r["日期"][:7]] += float(r["收入"])
    months = sorted(data)
    W,H = 1300,520; L,R,T,B = 90,60,60,110
    pw,ph = W-L-R, H-T-B
    ymax = 6000000
    parts = ['<h1>图3 投放月度收入趋势与活动期标注</h1>',
             '<div class="sub">口径：投放日报平台 last-click 收入合计（缺失收入单列，未计入）；2026-05 至 2026-10</div>',
             f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    for gv in range(0, ymax+1, 1000000):
        y = T+ph-gv/ymax*ph
        parts.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L+pw}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{L-8}" y="{y+4:.1f}" font-size="12" fill="#6b7280" text-anchor="end">{gv//10000}万</text>')
    pts=[]
    for i,m in enumerate(months):
        x = L+pw*(i+0.5)/len(months)
        y = T+ph-data[m]/ymax*ph
        pts.append((x,y,m,data[m]))
    poly=" ".join(f"{x:.1f},{y:.1f}" for x,y,_,_ in pts)
    parts.append(f'<polyline points="{poly}" fill="none" stroke="#2563eb" stroke-width="3"/>')
    # 活动期标注（618大促 5/25-6/20，国庆礼遇 9/20-10/8）
    for mi,label in [(1,"618大促"),(5,"国庆礼遇")]:
        x,y,m,v = pts[mi]
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#f59e0b"/>')
        parts.append(f'<text x="{x:.1f}" y="{y-14:.1f}" font-size="12" fill="#b45309" text-anchor="middle">{label}</text>')
    for x,y,m,v in pts:
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#2563eb"><title>{m}: {v:.0f}元</title></circle>')
        parts.append(f'<text x="{x:.1f}" y="{T+ph+22}" font-size="12" fill="#374151" text-anchor="middle">{m}</text>')
        parts.append(f'<text x="{x:.1f}" y="{y-8:.1f}" font-size="11" fill="#6b7280" text-anchor="middle">{v/10000:.0f}万</text>')
    parts.append('</svg>')
    parts.append('<div class="sub" style="margin-top:6px">图注：6月（618大促）与10月（国庆礼遇）收入显著高于其他月份，说明活动期对平台口径收入有明显拉动；但平台收入不等于增量收入，不能据此判断活动真实效果。</div>')
    return PAGE.format(body="".join(parts))

if __name__ == "__main__":
    for fn, gen in [("图1_不同归因模型下的渠道贡献对比",chart1),
                    ("图2_三组弹性假设下的预计增量收入",chart2),
                    ("图3_投放月度趋势与活动期标注",chart3)]:
        p = os.path.join(OUT, fn+".html")
        open(p,"w",encoding="utf-8").write(gen())
        print(p)
