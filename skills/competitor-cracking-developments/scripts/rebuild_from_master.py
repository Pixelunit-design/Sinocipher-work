#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从《竞品与重点企业主库》重建 config/companies.json 与 data/summary_all.json。

v1.0.1 起，主库 xlsx 是企业名录与资质明细的**唯一权威数据源**：
  config/竞品与重点企业主库_20261130.xlsx
    · Sheet「01 企业主表」 224 家 × 24 列
    · Sheet「02 资质证书明细」 10850 条 × 20 列
    · Sheet「00 说明与口径」 编制口径

重建逻辑（口径如实对齐主库说明页，不推测不编造）：
  1. 企业名录以「01 企业主表」为准，一家一行，一级方向即 cat；
     short=企业简称、full=企业全称，并带出二级方向/在册状态/是否我方/资质合计/
     商密有效证书数/BSI情况/许可证号/公众号/官网/内容源状态/名单来源/备注。
  2. 五维计数 wz/ipv6/gm/fips/epri 从「02 资质证书明细」按「企业全称」精确聚合，
     「资质来源」映射见 SRC_MAP。这是**记录数/总数口径**，不是有效数口径，
     有效数仍以 data/competitor_gm.json 为准（切勿混用，见 data/README.md）。
  3. 02 明细中使用简称而非全称的 9 条主体（如 华为、火山引擎）无法精确匹配主表，
     如实计入 meta.unmatched_detail_subjects，不强行归并、不编造。
  4. CNCA / BSI 等主库新增维度单列到 counts 的 cnca/bsi 字段，不塞进旧五维。

用法：python scripts/rebuild_from_master.py
      python scripts/rebuild_from_master.py --check   # 只校验不写盘
"""
import argparse
import json
import sys
from pathlib import Path
from collections import Counter, defaultdict

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / "config" / "竞品与重点企业主库_20261130.xlsx"
COMPANIES_JSON = ROOT / "config" / "companies.json"
SUMMARY_JSON = ROOT / "data" / "summary_all.json"

SHEET_MAIN = "01 企业主表"
SHEET_DETAIL = "02 资质证书明细"

# 主库「资质来源」→ 旧五维字段（总数/记录数口径）
SRC_MAP = {
    "网专产品认证/检测": "wz",
    "IPv6 Ready Logo认证": "ipv6",
    "商用密码认证": "gm",
    "商用密码产品认证(scctc)": "gm",
    "FIPS认证": "fips",
    "电科院EPRI检测报告": "epri",
    "认证认可资质(CNCA)": "cnca",
    "BSI认证": "bsi",
    "BSI ISO/IEC 19790": "bsi",
    "bsi认证": "bsi",
}
DIMS = ("wz", "ipv6", "gm", "fips", "epri", "cnca", "bsi")

# 沿用 v1.0.0 的 10 家核心竞品（按主库企业简称匹配），其余为 watch。
# 注：v1.0.0 的「渔翁信息」在主库已合并为「渔翁云」（同一主体，见 v1.0.0 CHANGELOG），
# 此处按主库实际简称匹配，不沿用旧简称、不改主库数据。
CORE_SHORTS = [
    "江南天安", "海泰方圆", "北京CA", "渔翁云", "数盾科技",
    "吉大正元", "格尔软件", "三未信安", "江南科友", "信安世纪",
]


def clean(v):
    if v is None:
        return ""
    s = str(v).strip()
    return "" if s in ("—", "-", "－") else s


def read_sheet(wb, name):
    if name not in wb.sheetnames:
        sys.exit(f"错误: 主库缺少 Sheet「{name}」，实际为 {wb.sheetnames}")
    rows = list(wb[name].iter_rows(values_only=True))
    header = [str(c).strip() if c else "" for c in rows[0]]
    return rows[1:], {n: i for i, n in enumerate(header)}, header


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验主库，不写盘")
    args = ap.parse_args()

    if not MASTER.exists():
        sys.exit(f"错误: 找不到主库 {MASTER}")

    wb = openpyxl.load_workbook(MASTER, read_only=True, data_only=True)
    main_rows, mi, _ = read_sheet(wb, SHEET_MAIN)
    det_rows, di, _ = read_sheet(wb, SHEET_DETAIL)
    wb.close()

    need_main = ["序号", "企业简称", "企业全称", "一级方向", "二级方向", "国家/地区",
                 "资质合计", "商密有效证书数", "在册状态", "是否我方"]
    miss = [c for c in need_main if c not in mi]
    if miss:
        sys.exit(f"错误: 01 企业主表缺列 {miss}；实际 {list(mi)}")
    need_det = ["企业全称", "资质来源"]
    miss = [c for c in need_det if c not in di]
    if miss:
        sys.exit(f"错误: 02 资质证书明细缺列 {miss}；实际 {list(di)}")

    # ---- 02 明细按企业全称聚合五维 ----
    counts = defaultdict(lambda: {d: 0 for d in DIMS})
    src_unmapped = Counter()
    for r in det_rows:
        full = clean(r[di["企业全称"]])
        src = clean(r[di["资质来源"]])
        if not full:
            continue
        dim = SRC_MAP.get(src)
        if dim:
            counts[full][dim] += 1
        else:
            src_unmapped[src] += 1

    # ---- 01 主表 → 名录 ----
    # 主表有 2 行企业简称为占位/标记（序号72「—」、73「✘ 未在列」）。
    # 全量保留 224 行、序号连续：占位时 short 暂用企业全称，原始标记存 original_short，
    # 不跳过、不编造简称。
    companies, summary = [], []
    seq_expected, seq_bad, placeholder = 0, [], []
    for r in main_rows:
        raw_short = clean(r[mi["企业简称"]])
        full = clean(r[mi["企业全称"]])
        if not full:
            continue
        orig_short = ""
        if not raw_short or raw_short in ("✘ 未在列", "✔ 未在列"):
            short, orig_short = full, (raw_short or "空")
            placeholder.append((r[mi["序号"]], orig_short, full))
        else:
            short = raw_short
        seq_expected += 1
        raw_seq = r[mi["序号"]]
        if raw_seq is not None and str(raw_seq).strip() != str(seq_expected):
            seq_bad.append((seq_expected, raw_seq))

        c5 = counts.get(full, {d: 0 for d in DIMS})
        direction = clean(r[mi["一级方向"]])
        entry = {
            "short": short,
            "full": full,
            "original_short": orig_short,  # 主库原始占位/标记，空表示简称正常
            "categories": [direction] if direction else [],
            "direction": direction,
            "sub_direction": clean(r[mi["二级方向"]]),
            "country": clean(r[mi["国家/地区"]]),
            "counts": {
                "wz": c5["wz"], "ipv6": c5["ipv6"], "gm": c5["gm"],
                "fips": c5["fips"], "epri": c5["epri"],
                "cnca": c5["cnca"], "bsi": c5["bsi"],
                "cert_total": clean(r[mi["资质合计"]]),
                "cert_gm_valid": clean(r[mi["商密有效证书数"]]),
            },
            "register_status": clean(r[mi["在册状态"]]),
            "is_ours": clean(r[mi["是否我方"]]),
            "note": "counts 为 02 资质证书明细按企业全称聚合的【记录数/总数口径】(2026-11-30)，"
                    "非有效数；有效数权威来源仍为 data/competitor_gm.json。"
                    "cert_total/cert_gm_valid 直接取主表口径，不做二次推算。",
            "priority": "core" if short in CORE_SHORTS else "watch",
        }
        # 主表其它列一并带出（若存在）
        for col, key in {
            "名录序号": "name_list_no", "原分类(旧)": "old_category",
            "是否上市": "listing", "企业类型": "company_type",
            "主营/重点产品": "position", "名单来源": "source_list",
            "核验依据": "verify_basis", "工信部许可证号": "license_gm",
            "密码许可号": "license_pwd", "BSI情况": "bsi_note",
            "微信公众号": "wx_name", "官网/内容源": "website",
            "内容源状态": "content_status", "备注": "remark",
        }.items():
            if col in mi:
                entry[key] = clean(r[mi[col]])
        companies.append(entry)

        summary.append({
            "cat": direction,
            "short": short,
            "full": full,
            **{d: c5[d] for d in DIMS},
        })

    fulls_main = {c["full"] for c in companies}
    unmatched = sorted(set(counts) - fulls_main)

    meta = {
        "source": "config/竞品与重点企业主库_20261130.xlsx",
        "sheet_main": SHEET_MAIN,
        "sheet_detail": SHEET_DETAIL,
        "snapshot": "2026-11-30",
        "unique_companies": len(companies),
        "category_rows": len(summary),
        "detail_records": len(det_rows),
        "five_dim_source": "02 资质证书明细「资质来源」按企业全称精确聚合",
        "dim_note": "wz=网专产品认证/检测；ipv6=IPv6 Ready Logo认证；"
                    "gm=商用密码认证+商用密码产品认证(scctc)；fips=FIPS认证；"
                    "epri=电科院EPRI检测报告；cnca/bsi 为主库新增维度，单列不入旧五维。",
        "unmatched_detail_subjects": unmatched,
        "unmatched_note": "02 明细中以简称记录、无法与 01 主表企业全称精确匹配的主体，"
                          "未强行归并、未编造计数。",
        "seq_check": "通过（序号 1..N 连续，全量保留主表所有数据行）" if not seq_bad else f"异常 {seq_bad[:5]}",
        "placeholder_rows": [{"seq": s, "original_short": o, "full": f} for s, o, f in placeholder],
        "placeholder_note": "主表企业简称为占位/标记的行，short 暂用企业全称，"
                            "原始标记存 original_short，序号不跳号、信息不丢失。",
        "priority_note": "core 沿用 v1.0.0 十家核心竞品；其中「渔翁信息」在主库已合并为"
                         "「渔翁云」（同一主体），按主库实际简称匹配。其余 watch。",
        "note": "同一企业一行（主库已按企业全称去重）；排序口径见主库「00 说明与口径」。"
                "本文件由 scripts/rebuild_from_master.py 生成，主库更新后重跑即可。",
    }

    print(f"主表企业: {len(companies)} 家 | 明细: {len(det_rows)} 条 | 汇总行: {len(summary)}")
    print("一级方向:", dict(Counter(c["direction"] for c in companies)))
    print("priority:", dict(Counter(c["priority"] for c in companies)))
    print(f"02明细无法精确匹配主表的主体({len(unmatched)}): {unmatched[:12]}")
    print(f"占位简称行({len(placeholder)}):", [(s, o) for s, o, _ in placeholder])
    if src_unmapped:
        print("未映射资质来源:", dict(src_unmapped))
    if seq_bad:
        print("[WARN] 主表序号不连续:", seq_bad[:5])

    if args.check:
        print("[--check] 仅校验，未写盘")
        return

    COMPANIES_JSON.write_text(
        json.dumps({"meta": meta, "companies": companies}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    SUMMARY_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"已写盘: {COMPANIES_JSON.relative_to(ROOT)} / {SUMMARY_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
