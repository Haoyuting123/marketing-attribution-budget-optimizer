#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""日报清洗：按 date×channel 去重，保留原行号与缺失收入标记。202364008 郝昱婷"""
import csv, os, argparse
ap=argparse.ArgumentParser(); ap.add_argument("--raw",required=True); ap.add_argument("--out",required=True)
a=ap.parse_args(); os.makedirs(a.out,exist_ok=True)
with open(os.path.join(a.raw,"ad_spend_daily.csv"),encoding="utf-8-sig",newline="") as f:
    rows=list(csv.DictReader(f))
seen=set(); kept=[]; dropped=[]
for i,r in enumerate(rows,start=2):
    k=(r["date"],r["channel"])
    if k in seen: dropped.append([i,r["date"],r["channel"],r["spend"],r["revenue"],"重复，保留首条"])
    else:
        seen.add(k); rr=dict(r); rr["_line"]=i; rr["revenue_missing"]=(r["revenue"].strip()=="")
        kept.append(rr)
with open(os.path.join(a.out,"清洗后日报.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["日期","渠道","消耗","曝光","点击","转化","收入","收入缺失","原CSV行号"])
    for r in kept: w.writerow([r["date"],r["channel"],r["spend"],r["impressions"],r["clicks"],r["conversions"],r["revenue"],"是" if r["revenue_missing"] else "否",r["_line"]])
with open(os.path.join(a.out,"清洗删除记录.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["CSV行号","日期","渠道","消耗","收入","原因"]); w.writerows(dropped)
print("清洗完成:",len(rows),"->",len(kept),"删除",len(dropped))
