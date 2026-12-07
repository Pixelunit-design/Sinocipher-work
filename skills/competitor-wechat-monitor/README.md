# competitor-wechat-monitor（竞品公众号内容监控）

监控《竞品与重点企业主库》（2026-11-30 合并整理版，224 家）的公众号/内容源动态，按 9 类信息分类汇总，生成日报/周报/月报。支持 UA 伪装法抓取公众号正文，可选对接本地 wechat-download-api 服务全量拉取文章列表，服务不可用时自动降级。

**当前版本：v1.0.1（2026-11-30）**

## 安装

把整个 `competitor-wechat-monitor/` 文件夹放入 Agent Skills 技能目录：
- 用户级：`~/.workbuddy/skills/competitor-wechat-monitor/`
- 项目级：`{workspace}/.workbuddy/skills/competitor-wechat-monitor/`

运行环境：Python 3.8+、`pip install openpyxl`。**数据已内置、零配置**，不依赖任何本地存储路径。

## 数据来源（v1.0.1 整体替换，v1.0.2 未改动）

**只有一个文件**：`assets/data/竞品与重点企业主库_20261130.xlsx`（随 zip 分发）。

| Sheet | 内容 | 用途 |
|---|---|---|
| `00 说明与口径` | 编制口径、排序规则、CA 退出核验 | 口径依据 |
| `01 企业主表` | **224 家 × 24 列** | 脚本实际读取：国家/地区、一级/二级方向、企业简称/全称、主营定位、微信公众号、官网/内容源、内容源状态、在册状态、是否我方、资质合计等 |
| `02 资质证书明细` | 10850 条 × 20 列 | 跨技能对照用，本技能不直接使用 |

v1.0.2 登记「资讯检索参考源」：政策 / 标准 / 奖项 / 案例征集类资讯以 `sinocipher-news-weekly` v1.0.2 的 234 条台账为准（本包不内嵌、不用作企业名单）。企业名单与上述主库文件在 v1.0.2 **零改动**。

v1.0.0 的两个旧表（163 家名单 + 内容源对照表）已删除。主库为三套名单（163家内容源 / 163家名录 / 182家资质库）按企业全称去重的并集，并入 58家CA、BSI 10家、工信部注销 3家；一级方向：密码技术 43 / CA 82 / 数据安全 99。

## 使用

```bash
# 加载主库 → 输出统一 JSON（224 家）
python scripts/load_competitors.py --out competitors.json

# 指定其它主库文件
python scripts/load_competitors.py --master <path.xlsx> --out competitors.json
```

输出结构：`{meta, companies}`；单条保留 v1.0.0 全部字段并扩展主库字段。主库未采集「微信号(ID)」「X(Twitter)」，输出如实留空并标注；`channel` 为按公众号/官网字段的规则派生，不编造渠道细节。

生成报告时用 `assets/report-template.html` 作骨架；内容获取按三层降级（本地服务 → 搜索聚合 → UA 伪装法核实），详见 `references/methods.md`。

## 文件结构

```
competitor-wechat-monitor/
├── SKILL.md                          # 技能入口（含 version 字段）
├── README.md                         # 本文件
├── CHANGELOG.md                      # 版本记录
├── assets/
│   ├── data/
│   │   └── 竞品与重点企业主库_20261130.xlsx  # ★唯一数据源
│   └── report-template.html          # HTML 报告骨架
├── references/methods.md             # UA伪装法 / 本地服务 / 国外企业渠道 / 合规边界
└── scripts/
    ├── load_competitors.py           # ★主库加载（v1.0.1 重写）
    └── fetch_mp_article.py           # 公众号正文抓取
```

## 修改数据来源

**只动 `assets/data/` 下这一个 xlsx**。换新版主库时同步改 SKILL.md「数据层」表格与 `scripts/load_competitors.py` 顶部的 `MASTER_NAME`；Sheet 名 `01 企业主表` 与 24 个列名（`COLS` 映射）不可随意改动。详见 SKILL.md「备注说明」章节。

## 合规

抓取内容仅用于内部存档/竞品分析参考，不得搬运发布、不得对外输出原文；只抓公开页面，不逆向 API、不模拟登录第三方账号。
