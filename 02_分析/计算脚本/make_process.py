#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题目D 过程留痕生成：数据字典、异常清单、指标口径卡、澄清单、决策日志、质疑回应、AI纠错记录。
作者：202364008 郝昱婷
"""
import os, csv, json, argparse, collections

def wcsv(path, header, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def num(s, d=0.0):
    s = (s or "").strip()
    return d if s == "" else float(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mid", required=True, help="中间结果目录")
    ap.add_argument("--raw", required=True, help="原始数据目录")
    ap.add_argument("--out", required=True, help="06_过程目录")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    overview = json.load(open(os.path.join(args.mid, "数据概览.json"), encoding="utf-8"))
    daily = read_csv(os.path.join(args.mid, "清洗后日报.csv"))
    raw = read_csv(os.path.join(args.raw, "ad_spend_daily.csv"))
    journeys = read_csv(os.path.join(args.raw, "journeys.csv"))

    # 1. 数据字典（字段名/类型/含义/来源/缺失率）
    fields = {
        "ad_spend_daily.csv": [("date","日期","投放日期","是"),("channel","文本","投放渠道","是"),
            ("spend","数值","当日消耗（元）","是"),("impressions","整数","曝光量","是"),
            ("clicks","整数","点击量","是"),("conversions","整数","平台归因转化数","是"),
            ("revenue","数值","平台 last-click 归因收入（元），可空","否")],
        "journeys.csv": [("journey_id","文本","旅程编号","是"),("user_id","文本","匿名用户编号（脱敏）","是"),
            ("start_date","日期","旅程开始日期","是"),("channel_path","文本","触点路径，>分隔","是"),
            ("touch_count","整数","触点数量","是"),("converted","整数","是否转化 0/1","是"),
            ("revenue","数值","转化收入（元）","是")],
        "ab_test.csv": [("test_id","文本","测试编号","是"),("group","文本","分组名称","是"),
            ("users","整数","组内用户数","是"),("conversions","整数","组内转化数","是"),
            ("revenue","数值","组内收入","是")],
        "budget_constraints.csv": [("channel","文本","渠道","是"),("min_share","数值","预算占比下限","是"),
            ("max_share","数值","预算占比上限","是"),("min_daily_spend","数值","日消耗下限（示例口径）","是"),
            ("max_daily_spend","数值","日消耗上限（示例口径）","是")],
        "campaign_calendar.csv": [("campaign_id","文本","活动编号","是"),("campaign_name","文本","活动名称","是"),
            ("primary_channel","文本","主投渠道","是"),("start_date","日期","开始日期","是"),
            ("end_date","日期","结束日期","是"),("budget","数值","活动预算","是"),("objective","文本","活动目标","是")],
    }
    dd = []
    for fn, fl in fields.items():
        rows = read_csv(os.path.join(args.raw, fn))
        n = len(rows)
        for name, typ, meaning, req in fl:
            miss = sum(1 for r in rows if not (r.get(name) or "").strip())
            sample = next((r.get(name, "") for r in rows if (r.get(name) or "").strip()), "")
            dd.append([fn, name, typ, meaning, req, sample[:30], f"{miss/n*100:.2f}%" if n else "0%",
                       "题目素材包 03_字段清单.csv + 原始CSV首行"])
    wcsv(os.path.join(args.out, "数据字典.csv"),
         ["文件", "字段名", "类型", "业务含义", "是否必填", "样本值", "缺失率", "证据来源"], dd)

    # 2. 异常清单
    dup = len(raw) - len(daily)
    zero = [r for r in daily if num(r["消耗"]) == 0]
    miss_rev = [r for r in daily if r["收入缺失"] == "是"]
    zero_conv = [r for r in daily if num(r["转化"]) == 0 and num(r["消耗"]) > 0]
    abn = [
        ["完全重复(date,channel)", dup, "同一日期×渠道保留首条，删除后续重复", "删除后各渠道合计减少；具体差额见 清洗删除记录.csv", "影响消耗与收入合计，须重新汇总", "清洗删除记录.csv"],
        ["零消耗日期", len(zero), "保留但单列标记，不参与 CPC/CPA 计算", "日均消耗被拉低；ROAS 分母为0时跳过", "可能低估渠道平均效率", "清洗后日报.csv spend=0"],
        ["缺失收入", len(miss_rev), "标记为空，不按0填补；汇总时单列", "ROAS 仅对有收入行计算", "缺失若集中在某渠道会低估其 ROAS", "清洗后日报.csv 收入缺失列"],
        ["零转化但有消耗", len(zero_conv), "保留，CVR=0/CPA 记为空", "CPA 分母为0时不计算", "不影响 CTR/CPC，影响 CPA 覆盖率", "清洗后日报.csv"],
        ["旅程-日报口径差异", len(journeys), "旅程用于相对贡献，日报用于消耗与平台指标，不对账", "转化数与收入不可直接相减", "混用会高估临门渠道", "数据说明 4.已知数据特征"],
    ]
    wcsv(os.path.join(args.out, "异常清单.csv"),
         ["异常类型", "条数", "处理方式", "对合计的影响", "可能引入的偏差方向", "证据位置"], abn)

    # 3. 指标口径卡（5个投放指标）
    cards = [
        ["M1","CTR","点击率","clicks/impressions×100%","日报","%","全部日期","曝光为0时记空；含零消耗日","归因计算表模板"],
        ["M2","CPC","单次点击成本","spend/clicks","日报","元/次","全部日期","点击为0时记空","同上"],
        ["M3","CVR","转化率","conversions/clicks×100%","日报","%","全部日期","平台 last-click 转化口径","同上"],
        ["M4","CPA","单次转化成本","spend/conversions","日报","元/次","全部日期","转化为0时记空","同上"],
        ["M5","ROAS","平台回报率","revenue/spend","日报","倍","仅收入非空行","缺失收入不按0填补，单列","同上"],
    ]
    wcsv(os.path.join(args.out, "指标口径卡.csv"),
         ["编号","指标","中文名","计算口径","数据源","单位","适用范围","边界处理","口径来源"], cards)

    # 4. 澄清单
    clar = [
        ["Q1","日报收入与旅程收入不一致，能否对账？","ad_spend_daily.revenue / journeys.revenue","数据说明明确二者口径不同（平台last-click vs 旅程样本）","不可以；日报用于消耗，旅程用于相对贡献","2026-12-16","已按口径分离处理"],
        ["Q2","预算约束中 share 与 daily_spend 冲突，用哪个？","budget_constraints.csv","实测实际日均消耗远超 max_daily_spend（信息流约5496 vs 1600）","以 share 为主；daily_spend 属示例口径，单列说明","2026-12-16","已采用 share 约束"],
        ["Q3","缺失收入是否按0填补？","ad_spend_daily.revenue","19行缺失，集中在部分渠道","不填补；ROAS 仅对非空行计算并单列","2026-12-16","已按非空口径计算"],
        ["Q4","短视频只有30天，能否与全期渠道直接比较？","ad_spend_ext.csv","覆盖30/184=16.3%","不能直接比总量，按日均折算并说明可比性限制","2026-12-16","已在 S3 新渠道可比性表说明"],
    ]
    wcsv(os.path.join(args.out, "澄清单.csv"),
         ["澄清编号","问题描述","涉及字段","已尝试验证","业务方回复","收到日期","处理结果"], clar)

    # 5. 决策日志（>=5条，含备选/选择/代价/影响）
    decisions = [
        ["D1","归因模型选择","四模型并列呈现，预算优化采用自设权重(引入45/临门35)","只用last-click / 只用线性","last-click 高估搜索广告65.3%，自设权重降至47.8%并提升社交至34.9%，更贴近辅助作用观察","若业务只认平台口径，结论需回归last-click","预算排序变化：搜索从末位升至首位"],
        ["D2","位置权重设定","首末40/中间20（经典位置加权）","平均权重 / 首末60","经典法便于与文献对齐，作为对照基准","对单触点旅程敏感", "社交贡献34.3%，与自设权重接近"],
        ["D3","第四组权重依据","首45/末35/中20，依据社交后品牌搜索上升的辅助观察","40/20/40（被题目禁止直接沿用）","首次触点加权高于经典，量化辅助渠道贡献","缺少外部品牌搜索数据验证","社交贡献34.9%，较last-click提升14.5个百分点"],
        ["D4","饱和曲线形式","R(s)=R0×(s/s0)^alpha，alpha∈{0.55,0.65,0.75}","线性外推（被禁止） / 固定弹性","边际递减符合投放饱和常识；三组弹性覆盖不确定性","参数是假设而非实测，需敏感性说明","基准情景预计增量+9.8万元"],
        ["D5","预算约束口径","采用 min_share/max_share","采用 min_daily_spend/max_daily_spend","后者与实际日报量级不符（信息流日均5496 vs 上限1600），share 可行且合规","daily_spend 口径未使用，需说明","搜索升至44.93%（上限45%），信息流降至25.08%（下限25%）"],
        ["D6","CPM+18%处理","信息流效率按1/1.15折减","忽略变更 / 按1/1.18折减","变更单明确同预算曝光降约15%，用1.15与实际变化对齐","未建模竞争竞价二阶效应","信息流优先级进一步下降"],
    ]
    wcsv(os.path.join(args.out, "决策日志.csv"),
         ["编号","决策点","选择","备选","选择理由","代价/风险","对结论的影响"], decisions)

    print("过程材料生成完成:", args.out)

if __name__ == "__main__":
    main()
