# 数据字典与口径定义（projects.json）

| 字段 | 类型 | 含义 | 前端用途 |
|---|---|---|---|
| id | string | 唯一编号 `p01`–`p12` | 卡片 `data-project-id`、收藏标识 |
| title / en | string | 中文名 / 英文名 | 卡片标题、详情标题、搜索索引 |
| year | number | 创作年份（2021–2026） | 年份筛选、排序、卡片元信息 |
| category | string | 三大媒介之一：`声音装置` / `空间交互` / `生成声景` | 类别筛选按钮与卡片标签 |
| tags | string[] | 每件 3 个标签（部分跨作品共享） | 热门标签筛选与搜索匹配 |
| venue | string | 展出机构或空间名称 | 卡片与抽屉展示、搜索匹配 |
| palette | string[3] | 主色、底色、高光色（HEX） | 程序化 SVG 声纹封面配色 |
| seed | number | 波形相位与音频基频种子 | SVG 波形相位与 Web Audio 频率计算 |
| duration | string | 展出或循环时长 | 卡片元信息 |
| materials | string | 核心材料与技术硬件 | 详情抽屉、搜索匹配 |
| summary | string | 一句话策展陈述 | 详情抽屉、搜索匹配 |
| specs | object | 4 项技术参数键值对（含数值/字符串） | 详情抽屉技术参数表 |

## 筛选与定量口径（rubric 据此独立核对）

- **类别 + 年份 + 标签 + 关键词**为交集（AND）关系；关键词为空时不限制，非空时对 `title + en + venue + materials + summary + tags.join(' ')` 做不区分大小写子串匹配。
- 页面文案 `#result-count` 必须严格等于 `显示 {filtered.length} / 12 件作品`。
- `#project-grid` 的子元素 `.project-card` 数量、`#project-grid` 的 `data-count` 属性、`#result-count` 中的 X 三者必须一致，且与 Python 独立过滤结果一致。
- 收藏短名单存储键：`syb_shortlist_v1`（JSON 字符串数组，如 `["p01","p04"]`）。
- 主题存储键：`syb_theme_v1`（`"dark"` 或 `"light"`），并同步在 `<html data-theme="...">` 上。
- 热门标签取出现频次最高的前 8 个（频次并列按 Unicode 字典序），文案格式 `# 标签 (n)`。
