# 参考成品运行说明（02_reference_solution）

纯静态 HTML / CSS / 原生 JavaScript 实现，无任何外部 CDN、字体或图片依赖，作品封面均为根据数据实时生成的原创内联 SVG 声纹图，试听音频由 Web Audio API 实时合成。

## 启动方式（任选其一）

1. 本地 HTTP 服务（推荐）：
   ```bash
   cd 02_reference_solution
   python -m http.server 8765
   # 浏览器访问 http://127.0.0.1:8765
   ```
2. 直接双击 `index.html`（数据通过 `data/bundle.js` 同步注入，无 fetch 跨域限制）。

## 目录文件

- `index.html`：页面结构、语义化地标、详情抽屉与短名单面板
- `styles.css`：深/浅色设计系统变量、响应式断点（960px / 640px）、`prefers-reduced-motion`
- `app.js`：筛选/搜索/排序、localStorage 持久化短名单与主题、Esc/焦点圈定无障碍抽屉、Web Audio 试听、表单校验
- `data/projects.json` 与 `data/bundle.js`：12 件作品集原始数据（与 `01_task_and_materials/inputs/projects.json` 一致）

无需 npm install 或构建步骤。
