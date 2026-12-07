# sinocipher-news-weekly（中安云科安全资讯周览）

按资讯来源清单和指定日期，核验并编写中安云科安全资讯周览、速览及续期改稿；聚焦数据安全、密码技术（包括零信任）和 CA，先按价值与热度筛选 6—10 条正文，再按资讯属性分类，含热点导览、评论、取舍及来源说明。不用于泛科技新闻、竞品调研或漏洞处置。

**当前版本：v1.0.2（2026-12-07）**

## 安装

把整个 `sinocipher-news-weekly/` 文件夹放入 Agent Skills 技能目录：
- 用户级：`~/.workbuddy/skills/sinocipher-news-weekly/`
- 项目级：`{workspace}/.workbuddy/skills/sinocipher-news-weekly/`

无需 Python 依赖，纯文本技能，装上即用。

## 数据来源（v1.0.2 更新）

| 文件 | 用途 |
|---|---|
| `references/sources/资讯来源台账.md` | **唯一权威来源清单**，234 条长表，按 12 类分组；纯文本可直接读 |
| `references/sources/资讯来源台账_20261207.xlsx` | 权威原件（00 说明与口径 + 01 资讯来源清单；2026-12-07 增补版），随包分发 |

由《安全资讯来源清单V3.md》十三章 15 张机构表合并而来，2026-12-07 于 01 长表表尾追加第零章 5 条（案例征集 / 典型方案 / 奖项申报信息源，序号 230—234），前 229 条未改动；V3 未并入长表的「使用建议」「信息搜集模板」作为附录 A/B 完整保留于台账 md。能力方向用于资讯归集：密码技术 / CA / 数据安全 / 通用。

来源优先顺序：用户本次提供或指定的新清单 → 包内台账。周报编写规则、取舍逻辑与 6—10 条硬性总量不受数据来源变更影响。

## 文件结构

```
sinocipher-news-weekly/
├── SKILL.md                       # 技能入口（含 version 字段）
├── README.md                      # 本文件
├── CHANGELOG.md                   # 版本记录
└── references/
    ├── sources/
    │   ├── 资讯来源台账.md           # ★唯一权威来源清单
    │   └── 资讯来源台账_20261207.xlsx
    ├── acquisition.md             # 获取方式（首要入口）
    ├── directions.md              # 业务范围、分类与读者
    ├── editorial-review.md        # 写作与读者模拟
    ├── formats.md                 # 成稿模板
    ├── platforms.md               # 平台适配
    ├── selection.md               # 取舍与去向
    ├── special-tracking.md        # 专项跟踪
    ├── test-cases.md              # 典型场景（维护时自检）
    └── verification.md            # 核验与异常
```

## 调用示例

> 使用 sinocipher-news-weekly，按 2026年11月24日—11月30日、包内资讯来源台账及所附参考，围绕数据安全、密码技术（包括零信任）和 CA，先按价值与热度筛选 6—10 条正文，再按资讯属性分类，并与提供的往期去重。

## 维护

- 换来源清单：替换 `references/sources/` 下两个文件，并同步更新 SKILL.md 「输入与来源」中的文件名。
- 数据来源变更、编写规则改动请记入 `CHANGELOG.md` 并递增 `SKILL.md` 的 `version`。
