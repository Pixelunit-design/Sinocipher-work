#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""加载竞品主库，输出统一 JSON。

数据来源（v1.0.1 起）：skill 内置 assets/data/竞品与重点企业主库_20261130.xlsx
  · Sheet「01 企业主表」：224 家企业，24 列（含国家/地区、一级/二级方向、微信公众号、
    官网/内容源、内容源状态、在册状态、是否我方、资质合计等）
  · 由《竞品与重点企业主库》（2026-11-30 合并整理版）随包分发，自包含，
    不依赖任何本地存储路径。

v1.0.0 的两个旧表（2026重点企业截止8月初更新版.xlsx / 163家内容源汇总）已废弃删除。
主库未采集「微信号(ID)」「X(Twitter)」两个字段，输出中如实留空并标注，
不推测、不编造。channel 为按主库已有字段做的规则派生，已在注释中标明派生规则。

用法: python load_competitors.py --out competitors.json
特殊需求可用 --master 显式指定其他主库文件。
"""
import argparse
import json
import sys
from pathlib import Path
from collections import Counter

import openpyxl

MASTER_NAME = "竞品与重点企业主库_20261130.xlsx"
SHEET = "01 企业主表"

# 数据只读 skill 内置目录（不依赖任何本地存储路径，兼容所有人电脑习惯）
DATA_DIR = Path(__file__).resolve().parent.parent / "assets" / "data"

# 主库列名 → 输出字段名（输出字段结构保持不变，下游脚本不受影响）
COLS = {
    "序号": "seq",
    "名录序号": "name_list_no",
    "企业简称": "name",
    "企业全称": "full",
    "一级方向": "direction",
    "二级方向": "sub_direction",
    "原分类(旧)": "old_category",
    "国家/地区": "country",
    "是否上市": "listing",
    "企业类型": "company_type",
    "主营/重点产品": "position",
    "名单来源": "source_list",
    "在册状态": "register_status",
    "核验依据": "verify_basis",
    "工信部许可证号": "license_gm",
    "密码许可号": "license_pwd",
    "资质合计": "cert_total",
    "商密有效证书数": "cert_gm_valid",
    "BSI情况": "bsi",
    "微信公众号": "wx_name",
    "官网/内容源": "website",
    "内容源状态": "content_status",
    "是否我方": "is_ours",
    "备注": "remark",
}

# v1.0.0 兼容字段：主库无对应列，留空并标注来源缺失
LEGACY_EMPTY = {
    "wx_id": "",        # 主库未采集微信号(ID)
    "x_account": "",    # 主库未采集 X(Twitter)
}


def resolve(override=None):
    if override:
        p = Path(override)
        if not p.exists():
            sys.exit(f"错误: 指定文件不存在: {p}")
        return p
    p = DATA_DIR / MASTER_NAME
    if p.exists():
        print(f"[数据源] {MASTER_NAME} <- {p}")
        return p
    sys.exit(f"错误: skill 数据目录中找不到 {MASTER_NAME}（应为 {DATA_DIR}），"
             f"请核对文件名或用 --master 指定")


def clean(v):
    """主库用 — 表示缺失，统一转为空字符串，不把占位符当事实。"""
    if v is None:
        return ""
    s = str(v).strip()
    return "" if s in ("—", "-", "－", "无", "N/A") else s


def resolve_short(short_raw, full):
    """主库 01 企业主表有 2 行企业简称为占位/标记（序号72「—」、73「✘ 未在列」）。
    为保证 224 家全量保留、序号连续且信息不丢，占位时暂用企业全称作为 name，
    并把原始标记原样存入 original_short，绝不编造简称。
    """
    s = clean(short_raw)
    if s and s not in ("✘ 未在列", "✔ 未在列"):
        return s, ""
    return full, (s or "空")


def derive_channel(rec):
    """按主库已有字段派生内容获取渠道（规则派生，非原始数据，不编造渠道细节）。"""
    if rec["wx_name"]:
        return "微信公众号"
    if rec["website"]:
        return "官网/内容源"
    if rec["country"] and rec["country"] != "中国":
        return "官网博客/RSS/行业媒体（待补录具体渠道）"
    return "未确认"


def load_master(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    if SHEET not in wb.sheetnames:
        sys.exit(f"错误: 主库缺少 Sheet「{SHEET}」，实际为 {wb.sheetnames}")
    ws = wb[SHEET]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    header = [str(c).strip() if c else "" for c in rows[0]]
    idx = {n: i for i, n in enumerate(header)}
    missing = [c for c in COLS if c not in idx]
    if missing:
        sys.exit(f"错误: 主库 Sheet「{SHEET}」缺少列: {missing}；实际列: {header}")

    out = []
    for r in rows[1:]:
        # 全量保留 224 行：只要企业全称存在就纳入（不因简称占位而跳过）
        raw_full = clean(r[idx["企业全称"]]) if idx["企业全称"] < len(r) else ""
        if not raw_full:
            continue
        rec = {}
        for col, key in COLS.items():
            i = idx[col]
            rec[key] = clean(r[i]) if i < len(r) else ""
        short, orig = resolve_short(r[idx["企业简称"]], raw_full)
        rec["name"] = short
        rec["original_short"] = orig   # 主库原始占位/标记，空字符串表示简称正常
        # v1.0.0 兼容字段
        rec["cat"] = rec["direction"] or ""          # 企业类别 → 新分类「一级方向」
        rec["blog"] = rec["website"] or ""           # 官网/博客 → 官网/内容源
        rec["status"] = rec["content_status"] or ""  # 状态 → 内容源状态
        rec["channel"] = derive_channel(rec)          # 规则派生，见函数注释
        rec.update(LEGACY_EMPTY)
        rec["_missing_fields"] = "主库未采集：微信号(ID)、X(Twitter)；channel 为按公众号/官网字段规则派生"
        out.append(rec)
    return out, header


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", default=None, help="主库 xlsx 路径（不指定则自动寻路）")
    ap.add_argument("--out", default="competitors.json", help="输出 JSON 路径")
    args = ap.parse_args()

    path = resolve(args.master)
    companies, header = load_master(path)

    payload = {
        "meta": {
            "source": f"assets/data/{MASTER_NAME}",
            "sheet": SHEET,
            "snapshot": "2026-11-30",
            "unique_companies": len(companies),
            "columns": len(header),
            "note": "数据来源：竞品与重点企业主库（2026-11-30 合并整理版）；"
                    "原 163 家名单与内容源对照表已废弃。主库未采集字段如实留空，不编造。"
                    "主表 2 行企业简称为占位/标记（序号72「—」、73「✘ 未在列」），"
                    "已全量保留 224 家、序号连续，占位行 name 暂用企业全称，"
                    "原始标记存于 original_short。",
        },
        "companies": companies,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    domestic = [c for c in companies if c["country"] == "中国"]
    unmarked = [c for c in companies if not c["country"]]
    confirmed = [c for c in companies if c["status"] == "已确认"]
    print(f"竞品总数: {len(companies)} (中国 {len(domestic)} / 国外 {len(companies)-len(domestic)-len(unmarked)} / 国家未标注 {len(unmarked)})")
    print(f"内容源已确认: {len(confirmed)} / {len(companies)}")
    print("一级方向分布:", dict(Counter(c["direction"] for c in companies)))
    print(f"输出: {args.out}")

    no_wx = [c["name"] for c in companies if not c["wx_name"]]
    if no_wx:
        print(f"无公众号字段({len(no_wx)}家，含国外企业与未采集): {'、'.join(no_wx[:15])}"
              + ("…" if len(no_wx) > 15 else ""), file=sys.stderr)


if __name__ == "__main__":
    main()
