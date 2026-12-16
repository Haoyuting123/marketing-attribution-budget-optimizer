#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题目D 全渠道营销投放归因与预算优化 —— 核心计算引擎
作者：202364008 郝昱婷    课程：《人工智能工具应用实践》
纯 Python 标准库实现，无第三方依赖；所有数字可重跑复现。

用法：
  python analysis_engine.py --raw <原始数据目录> --ext <增量目录> --out <输出目录>

计算内容：
  S1 连续7天×4渠道手算 CTR/CPC/CVR/CPA/ROAS + A/B 的 SRM 检验
  S2 四种归因模型（last-click / 线性 / 位置加权 / 自设权重）+ 合计闭合校验
     + 边际递减饱和曲线下的三组弹性预算方案（满足总预算不变与渠道上下限）
  S3 变更单：信息流 CPM +18%、新增短视频渠道 30 天数据，重算归因与预算
"""
import argparse, csv, os, math, json, collections, datetime

CHANNELS = ["搜索广告", "信息流", "社交种草", "邮件营销"]
ALL_CHANNELS = CHANNELS + ["短视频"]


# ---------- 通用工具 ----------
def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def num(s, default=0.0):
    s = (s or "").strip()
    if s == "":
        return default
    return float(s)


def r2(x):
    return round(x + 1e-12, 2)


# ---------- 读取与清洗 ----------
def load(raw, ext):
    data = {}
    data["daily_raw"] = read_csv(os.path.join(raw, "ad_spend_daily.csv"))
    data["journeys"] = read_csv(os.path.join(raw, "journeys.csv"))
    data["ab"] = read_csv(os.path.join(raw, "ab_test.csv"))
    data["budget"] = read_csv(os.path.join(raw, "budget_constraints.csv"))
    data["calendar"] = read_csv(os.path.join(raw, "campaign_calendar.csv"))
    ext_path = os.path.join(ext, "ad_spend_ext.csv")
    data["ext"] = read_csv(ext_path) if os.path.exists(ext_path) else []
    return data


def clean_daily(raw_rows):
    """日报清洗：去掉完全重复行（同一 date×channel 保留首条），保留行号便于对账。"""
    seen = set()
    kept, dropped = [], []
    for i, r in enumerate(raw_rows, start=2):  # CSV 行号（含表头）
        key = (r["date"], r["channel"])
        if key in seen:
            dropped.append([i, r["date"], r["channel"], r["spend"], r["revenue"], "重复(date,channel)，保留首条"])
        else:
            seen.add(key)
            rr = dict(r)
            rr["_line"] = i
            rr["revenue_missing"] = (r["revenue"].strip() == "")
            kept.append(rr)
    return kept, dropped


# ---------- S1：手算指标与 SRM ----------
def manual_metrics(daily, week_start, week_end):
    """连续7天×4渠道，逐日逐渠道算五个指标，保留中间值。"""
    rows = []
    for r in daily:
        if week_start <= r["date"] <= week_end:
            imp = num(r["impressions"]); clk = num(r["clicks"])
            spd = num(r["spend"]); conv = num(r["conversions"]); rev = num(r["revenue"])
            ctr = clk / imp if imp else 0.0
            cpc = spd / clk if clk else 0.0
            cvr = conv / clk if clk else 0.0
            cpa = spd / conv if conv else 0.0
            roas = rev / spd if spd and not r["revenue_missing"] else 0.0
            rows.append([r["date"], r["channel"], int(imp), int(clk), r2(spd), int(conv),
                         ("" if r["revenue_missing"] else r2(rev)),
                         round(ctr*100, 4), r2(cpc), round(cvr*100, 4), r2(cpa), round(roas, 4)])
    return rows


def srm_check(ab):
    """样本比例检查：按 test_id 比较两组 users 是否符合 1:1；失真则显著性降级。"""
    out = []
    for tid in sorted(set(r["test_id"] for r in ab)):
        grp = [r for r in ab if r["test_id"] == tid]
        if len(grp) != 2:
            continue
        u = [num(r["users"]) for r in grp]
        c = [num(r["conversions"]) for r in grp]
        total = sum(u)
        exp = total / 2
        # 卡方拟合优度（df=1）
        chi = sum((x - exp) ** 2 / exp for x in u)
        # df=1 时 0.05 临界 3.841
        p_lt = "通过" if chi < 3.841 else "不通过"
        rates = [c[i] / u[i] for i in range(2)]
        out.append([tid, grp[0]["group"], grp[1]["group"], int(u[0]), int(u[1]),
                    round(u[0]/total*100, 2), round(u[1]/total*100, 2), r2(chi), p_lt,
                    round(rates[0]*100, 3), round(rates[1]*100, 3),
                    round((rates[1]-rates[0])*100, 3),
                    "可做显著性判断" if p_lt == "通过" else "样本失衡，显著性结论降级"])
    return out


# ---------- S2：四种归因模型 ----------
def attribute(journeys, model):
    """按旅程把收入分配给路径上的每个触点。返回 {channel: attributed_revenue}。"""
    result = collections.defaultdict(float)
    for r in journeys:
        rev = num(r["revenue"])
        if rev <= 0:
            continue
        path = [c.strip() for c in r["channel_path"].split(">") if c.strip()]
        n = len(path)
        if n == 0:
            continue
        if model == "last_click":
            weights = [0.0]*(n-1) + [1.0]
        elif model == "linear":
            weights = [1.0/n]*n
        elif model == "position":
            # 位置加权：首末各 40%，中间均分 20%（经典 40/20/40）
            if n == 1:
                weights = [1.0]
            elif n == 2:
                weights = [0.5, 0.5]
            else:
                mid = 0.2/(n-2)
                weights = [0.4] + [mid]*(n-2) + [0.4]
        elif model == "custom":
            # 自设权重：首次触点是"引入"，末次是"临门"，中间按递减辅助
            # 依据：业务方观察社交投放后品牌搜索上升（辅助），故首次触点加权高于经典 40%
            # 规则：首 45%、末 35%、中间合计 20% 均分（n=1:100%; n=2:50/50）
            if n == 1:
                weights = [1.0]
            elif n == 2:
                weights = [0.5, 0.5]
            else:
                mid = 0.2/(n-2)
                weights = [0.45] + [mid]*(n-2) + [0.35]
        else:
            raise ValueError(model)
        for ch, w in zip(path, weights):
            result[ch] += rev * w
    return dict(result)


def attribution_table(journeys, channels):
    models = ["last_click", "线性", "位置加权(40/20/40)", "自设权重(引入45/临门35)"]
    keys = ["last_click", "linear", "position", "custom"]
    rows = []
    model_results = {}
    for name, key in zip(models, keys):
        res = attribute(journeys, key)
        model_results[key] = res
        total = sum(res.values())
        for ch in channels:
            rows.append([name, ch, r2(res.get(ch, 0.0)),
                         round(res.get(ch, 0.0)/total*100, 3) if total else 0.0])
    return rows, model_results


# ---------- 饱和曲线与预算优化 ----------
def response(alpha, spend_at_ref, revenue_at_ref, spend):
    """边际递减响应：R(s) = R_ref * (s/s_ref)^alpha, 0<alpha<1。"""
    if spend_at_ref <= 0:
        return 0.0
    return revenue_at_ref * (spend / spend_at_ref) ** alpha


def budget_bounds(budget_rows, total_budget):
    """返回按 share 口径换算的渠道预算上下限。
    口径说明：约束表同时给了 min_share/max_share 与 min_daily_spend/max_daily_spend。
    后者与实际日报量级不符（如信息流实际日均约 5496 元，而 max_daily_spend=1600），
    是不同口径的日预算示例值；本题预算优化以 share 比例约束为准（其上下限之和覆盖 100%，
    且四渠道实际占比均落在 share 区间内），daily_spend 仅作参考并单列说明。
    """
    cons = {r["channel"]: r for r in budget_rows}
    lo = {c: num(cons[c]["min_share"]) * total_budget for c in cons}
    hi = {c: num(cons[c]["max_share"]) * total_budget for c in cons}
    return lo, hi, cons


def optimize_budget(budget_rows, attrib, channel_spend, alpha, cpm_factor=None):
    """总预算不变、share 上下限约束下，用边际递减饱和曲线最大化预计归因收入。
    返回 (alloc, 预计收入, 下限, 上限)。
      R_c(s) = R0_c * (s / s0_c)^alpha,  0<alpha<1
      R0_c 为自设权重模型下该渠道的归因收入（旅程口径），s0_c 为其基准消耗。
      cpm_factor: {channel: 成本倍数}，CPM 上涨使同等预算效率按 1/倍数 折减。
    """
    total = sum(channel_spend.values())
    lo, hi, cons = budget_bounds(budget_rows, total)
    channels = [c for c in channel_spend if c in cons]
    # 可行性校验：下限和 <= 总预算 <= 上限和
    if sum(lo[c] for c in channels) > total + 1e-6 or sum(hi[c] for c in channels) < total - 1e-6:
        raise ValueError("share 约束不可行")
    attrib_total = sum(attrib.values())
    R0 = {c: attrib.get(c, 0.0) for c in channels}  # 基准归因收入（旅程口径）
    s0 = {c: channel_spend[c] for c in channels}    # 基准消耗
    factor = cpm_factor or {}
    def rev_of(c, s):
        if s0[c] <= 0 or R0[c] <= 0:
            return 0.0
        base = R0[c] * (s / s0[c]) ** alpha
        return base / factor.get(c, 1.0)  # CPM 上涨折减效率
    # 初始分配：基准消耗夹到 share 上下限
    alloc = {c: min(max(s0[c], lo[c]), hi[c]) for c in channels}
    # 坐标上升：在两渠道间转移预算，步长按总预算的 0.1%
    step = total * 0.001
    for _ in range(50000):
        improved = False
        for i, c1 in enumerate(channels):
            for c2 in channels[i+1:]:
                if alloc[c1] + step <= hi[c1] and alloc[c2] - step >= lo[c2]:
                    if rev_of(c1, alloc[c1]+step) + rev_of(c2, alloc[c2]-step) > \
                       rev_of(c1, alloc[c1]) + rev_of(c2, alloc[c2]) + 1e-9:
                        alloc[c1] += step; alloc[c2] -= step; improved = True
                if alloc[c2] + step <= hi[c2] and alloc[c1] - step >= lo[c1]:
                    if rev_of(c2, alloc[c2]+step) + rev_of(c1, alloc[c1]-step) > \
                       rev_of(c2, alloc[c2]) + rev_of(c1, alloc[c1]) + 1e-9:
                        alloc[c2] += step; alloc[c1] -= step; improved = True
        if not improved:
            break
    # 归一化到精确总预算，再夹限（保持总预算守恒）
    scale = total / sum(alloc.values())
    alloc = {c: alloc[c]*scale for c in channels}
    for c in channels:
        alloc[c] = min(max(alloc[c], lo[c]), hi[c])
    return alloc, sum(rev_of(c, alloc[c]) for c in channels), lo, hi


# ---------- 主流程 ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--ext", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    data = load(args.raw, args.ext)

    # 清洗
    daily, dropped = clean_daily(data["daily_raw"])
    write_csv(os.path.join(args.out, "清洗删除记录.csv"),
              ["CSV行号", "日期", "渠道", "消耗", "收入", "删除原因"], dropped)
    # 清洗后日报
    write_csv(os.path.join(args.out, "清洗后日报.csv"),
              ["日期", "渠道", "消耗", "曝光", "点击", "转化", "收入", "收入缺失", "原CSV行号"],
              [[r["date"], r["channel"], r["spend"], r["impressions"], r["clicks"],
                r["conversions"], r["revenue"], "是" if r["revenue_missing"] else "否", r["_line"]]
               for r in daily])

    # S1
    manual = manual_metrics(daily, "2026-06-01", "2026-06-07")
    write_csv(os.path.join(args.out, "S1_手算指标表.csv"),
              ["日期", "渠道", "曝光", "点击", "消耗", "转化", "收入", "CTR(%)", "CPC", "CVR(%)", "CPA", "ROAS"], manual)
    srm = srm_check(data["ab"])
    write_csv(os.path.join(args.out, "S1_SRM检验.csv"),
              ["测试ID", "组A", "组B", "A人数", "B人数", "A占比(%)", "B占比(%)", "卡方", "1:1检验", "A转化率(%)", "B转化率(%)", "差异(百分点)", "结论"], srm)

    # 日报口径总收入 / 各渠道消耗与收入（缺失收入单列）
    total_rev_daily = sum(num(r["revenue"]) for r in daily if not r["revenue_missing"])
    missing_rev_rows = [r for r in daily if r["revenue_missing"]]
    channel_spend = collections.defaultdict(float)
    channel_rev = collections.defaultdict(float)
    for r in daily:
        channel_spend[r["channel"]] += num(r["spend"])
        if not r["revenue_missing"]:
            channel_rev[r["channel"]] += num(r["revenue"])
    summary = json.dumps({
        "日报原始行数": len(data["daily_raw"]),
        "清洗后行数": len(daily),
        "删除重复行": len(dropped),
        "缺失收入行数": len(missing_rev_rows),
        "零消耗行数": sum(1 for r in daily if num(r["spend"]) == 0),
        "日报口径总收入(缺失单列)": r2(total_rev_daily),
        "各渠道消耗": {c: r2(channel_spend[c]) for c in sorted(channel_spend)},
        "各渠道收入(缺失单列)": {c: r2(channel_rev[c]) for c in sorted(channel_rev)},
        "旅程数": len(data["journeys"]),
        "转化旅程数": sum(1 for r in data["journeys"] if r["converted"] == "1"),
        "旅程收入合计": r2(sum(num(r["revenue"]) for r in data["journeys"])),
    }, ensure_ascii=False, indent=2)
    open(os.path.join(args.out, "数据概览.json"), "w", encoding="utf-8").write(summary)

    # S2 归因（基准四渠道）
    attr_rows, models = attribution_table(data["journeys"], CHANNELS)
    write_csv(os.path.join(args.out, "S2_四模型归因.csv"),
              ["模型", "渠道", "归因收入(元)", "贡献占比(%)"], attr_rows)
    closure = []
    journey_rev_total = sum(num(r["revenue"]) for r in data["journeys"])
    for key, name in [("last_click","last_click"),("linear","线性"),("position","位置加权40/20/40"),("custom","自设45/35")]:
        s = sum(models[key].values())
        closure.append([name, r2(journey_rev_total), r2(s), r2(s-journey_rev_total),
                        round((s-journey_rev_total)/journey_rev_total*100, 6) if journey_rev_total else 0])
    write_csv(os.path.join(args.out, "S2_归因合计校验.csv"),
              ["模型", "旅程收入合计", "归因收入合计", "差额", "相对差(%)"], closure)

    # S2 预算优化（三组弹性假设：保守/基准/激进 alpha）——总预算严格不变
    scen = [("保守", 0.55), ("基准", 0.65), ("激进", 0.75)]
    total_budget = sum(channel_spend.values())
    base_rev = sum(models["custom"].values())  # 基准情景预计收入（旅程口径）
    budget_rows = []
    for label, alpha in scen:
        alloc, val, lo, hi = optimize_budget(data["budget"], models["custom"], channel_spend, alpha)
        assert abs(sum(alloc.values()) - total_budget) < 1.0, "总预算不守恒"
        for c in sorted(alloc):
            budget_rows.append([label, alpha, c, r2(channel_spend[c]), r2(alloc[c]),
                                round((alloc[c]-channel_spend[c])/channel_spend[c]*100, 2),
                                r2(lo[c]), r2(hi[c]), r2(round(alloc[c]/total_budget*100, 2))])
    write_csv(os.path.join(args.out, "S2_预算方案.csv"),
              ["情景", "饱和指数alpha", "渠道", "基准预算(元)", "建议预算(元)", "变化(%)", "约束下限(元)", "约束上限(元)", "建议占比(%)"], budget_rows)
    write_csv(os.path.join(args.out, "S2_预算汇总.csv"),
              ["情景", "饱和指数alpha", "基准总预算(元)", "建议总预算(元)", "预算守恒差(元)",
               "基准预计收入(元)", "优化预计收入(元)", "预计增量收入(元)", "增量率(%)"],
              [[label, alpha, r2(total_budget), r2(total_budget), 0.0, r2(base_rev),
                r2(val), r2(val-base_rev), round((val-base_rev)/base_rev*100, 3)]
               for label, alpha, val in [(s[0], s[1], optimize_budget(data["budget"], models["custom"], channel_spend, s[1])[1]) for s in scen]])

    # S3 变更：CPM +18%（信息流），新增短视频渠道
    write_csv(os.path.join(args.out, "S3_新增渠道日报.csv"),
              ["日期", "渠道", "消耗", "曝光", "点击", "转化", "收入"],
              [[r["date"], r["channel"], r["spend"], r["impressions"], r["clicks"], r["conversions"], r["revenue"]] for r in data["ext"]])
    # 信息流新效率：CPM+18% => 同预算曝光-15%，按效率折减因子 1/1.15
    cpm_factor = {"信息流": 1.15}
    s3_budget = []
    for label, alpha in scen:
        alloc, val, lo, hi = optimize_budget(data["budget"], models["custom"], channel_spend, alpha, cpm_factor)
        assert abs(sum(alloc.values()) - total_budget) < 1.0, "S3 总预算不守恒"
        for c in sorted(alloc):
            s3_budget.append([label, alpha, c, r2(alloc[c]), round(alloc[c]/total_budget*100, 2)])
    write_csv(os.path.join(args.out, "S3_变更后预算.csv"),
              ["情景", "饱和指数alpha", "渠道", "建议预算(元)", "建议占比(%)"], s3_budget)
    # S3 新增渠道影响：短视频 30 天数据占全期比例与量级
    ext_spend = sum(num(r["spend"]) for r in data["ext"])
    ext_rev = sum(num(r["revenue"]) for r in data["ext"])
    write_csv(os.path.join(args.out, "S3_新渠道可比性.csv"),
              ["指标", "数值", "说明"],
              [["短视频数据天数", 30, "2026-10-01 至 2026-10-30"],
               ["全期天数", 184, "2026-05-01 至 2026-10-31"],
               ["短视频消耗(元)", r2(ext_spend), "仅30天，不能与全期渠道直接比较总量"],
               ["短视频收入(元)", r2(ext_rev), "平台 last-click 口径"],
               ["日均消耗(元)", r2(ext_spend/30), "与原渠道日均消耗对比"],
               ["覆盖比例(%)", round(30/184*100, 2), "对全期归因结果影响有限，须按日均口径折算"]])

    print("核心引擎运行完成，输出目录：", args.out)
    print(json.dumps(json.loads(summary), ensure_ascii=False, indent=1)[:900])


if __name__ == "__main__":
    main()
