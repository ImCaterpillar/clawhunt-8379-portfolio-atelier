# ClawHunt #8379 · 个人作品集 Visual Coding 题包

- **题型与场景**：B1 Visual Coding 网站开发 · 个人作品集（Portfolio）· 难度：中等
- **拟交付选题一句话**：为虚构声音装置与生成声景艺术家“沈聿白”打造暗夜画廊质感的单页作品集档案网站，支持类别/年份/关键词/热门标签多维交叉筛选、右侧详情抽屉与 Web Audio 实时声纹试听、localStorage 持久化的策展短名单与委托预约表单。

本仓库完整包含一道 B1 题要求的四个部分（同目录/仓库交付）：

| 题面四部分 | 对应目录/文件 | 内容摘要 |
|---|---|---|
| 1. 原始需求 | `01_task_and_materials/brief.md` | 真实策展委托背景 + v1 初始委托 + v2 客户反馈变更（含详情抽屉替代独立详情页等明确演进） |
| 2. 输入素材 | `01_task_and_materials/inputs/projects.json`、`DATA_DICTIONARY.md`、`reference_wireframe.svg` | 12 件声音艺术作品数据、字段与筛选口径字典、桌面首页参考线框 SVG、色彩规范 |
| 3. 参考成品 | `02_reference_solution/` | 可直接运行的完整 HTML/CSS/原生 JS 网站（`index.html` + `styles.css` + `app.js` + 本地数据），无外部网络依赖、无需构建；构建/运行说明见该目录 `README.md` |
| 4. 验收 rubric | `03_acceptance_rubric/rubric.md`、`rubric.json`、`score_rubric.py` | 视觉/功能/定量三维 15 条“是/否”判定标准 + Playwright 无头实测自动评分脚本 |

## 如何运行参考成品

无需安装依赖，在仓库根目录执行：

```bash
python -m http.server 8000 --directory 02_reference_solution
```

浏览器打开 `http://127.0.0.1:8000/`。或直接双击 `02_reference_solution/index.html` 亦可完整交互。

## 如何复验评分（干净环境）

环境要求：Python 3.10+、`pip install playwright` 且 `playwright install chromium`。

```bash
python -X utf8 03_acceptance_rubric/score_rubric.py --capture --log evidence/clean_verify.log
# 或根目录便捷入口（参数同样透传）：
python -X utf8 score_rubric.py
```

- 脚本自动在 `127.0.0.1` 空闲随机端口启动临时 HTTP 服务并启动无头 Chromium，模拟真实鼠标点击、键盘 Esc、刷新持久化与移动端视口测试。
- 满分 **100 分**；全部条目通过时输出 `ALL PASS` 并以退出码 `0` 结束（任一不达标则退出码 `1`）。单次完整运行约 15–30 秒。
- 评分输出文件：`evidence/rubric_results.json`（结构化逐项结果）与 `evidence/clean_verify.log`（文本摘要）。
- 视觉证据截图（1440×900 桌面首屏、详情抽屉、浅色主题及 390×844 移动端）位于 `evidence/01_*.png` 至 `04_*.png`。

## 验收标准逐条映射

| 题面验收标准 | 本仓库对应内容 |
|---|---|
| AC1 个人作品集·Visual Coding·中等四部分齐全放一仓库 | 上方四部分对照表；场景人设为声音艺术家个人作品集，复杂度来自多维交叉状态管理、抽屉无障碍焦点、Web Audio 合成与本地持久化，符合中等难度 |
| AC2 参考成品干净环境启动运行并与需求逐条对应 | `02_reference_solution/` 零依赖直接启动；`brief.md` R1–R7 共 20 条需求与页面模块一一对应，自动评分 15 项全 PASS 实测记录见 `evidence/clean_verify.log` |
| AC3 rubric 对视觉、功能、定量各有可判定是/否条件 | `rubric.json` 明确划分 `dim` 为视觉/功能/定量，每条均为布尔 PASS/FAIL，`score_rubric.py` 独立计算定量预期值 |
| AC4 素材来源与授权覆盖 AI 训练并允许改写 | `04_source_and_license/PROVENANCE_AND_LICENSE.md` 与根目录 `LICENSE`（MIT + 明确 AI 训练/评测/改写授权条款）；100% 原创代码、程序化 SVG 与合成音，不含隐私/凭证/第三方版权素材 |
| AC5 属指定场景题型且不与其他单重复 | `scenario_identity.json` 与 `verify_uniqueness.py`（可运行自检）；声音艺术领域模型、Web Audio 试听与策展短名单区别于房产或通用简历模板 |

## 权利与合规

全部代码、数据、SVG 视觉及文案均为原创虚构演示内容，不含真实个人隐私或有效凭证。授权范围覆盖 AI 模型训练、评测及改写加工（详见 `04_source_and_license/`）。
