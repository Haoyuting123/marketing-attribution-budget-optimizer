#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成带学号姓名标识的代码截图 HTML（供 Edge 渲染 PNG）。作者：202364008 郝昱婷"""
import os, html
BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(BASE, "04_报告")

# 代码片段来源：从实际脚本抽取，确保真实
def snippet(fn, start, count):
    p = os.path.join(BASE, "02_分析", "计算脚本", fn)
    lines = open(p, encoding="utf-8").read().splitlines()
    return "\n".join(f"{i+start:>4}  {l}" for i, l in enumerate(lines[start-1:start-1+count]))

SHOTS = [
 ("代码1_读取与清洗", snippet("analysis_engine.py", 20, 24), "读取五张表并对日报按 date×channel 去重，保留原行号"),
 ("代码2_四模型归因", snippet("analysis_engine.py", 104, 30), "last-click / 线性 / 位置加权 / 自设权重四种归因实现"),
 ("代码3_饱和曲线预算", snippet("analysis_engine.py", 168, 24), "边际递减响应与 share 约束下总预算守恒优化"),
]

CSS = """*{box-sizing:border-box}body{margin:0;width:1000px;height:560px;background:#0d1b2a;color:#d6e4f0;
font-family:"Consolas","Courier New",monospace}
.bar{background:#13293d;padding:12px 18px;border-bottom:1px solid #1e3a54;color:#8ab4e0;font-size:13px}
.who{float:right;color:#ffd479;font-weight:bold}
pre{font-size:12.5px;line-height:1.55;margin:16px 20px;color:#dbe7f3}
.cap{position:absolute;bottom:16px;left:20px;color:#6f96bd;font-size:12px}
"""
if __name__ == "__main__":
    for title, code, cap in SHOTS:
        body = (f'<div class="bar">{html.escape(title)} <span class="who">202364008 郝昱婷</span></div>'
                f'<pre>{html.escape(code)}</pre><div class="cap">{html.escape(cap)}</div>')
        p = os.path.join(OUT, title+".html")
        open(p,"w",encoding="utf-8").write(f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>')
        print(p)
