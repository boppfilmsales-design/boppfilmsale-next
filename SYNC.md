# SYNC.md — second.boppfilmsale.com（东渐第二站）

## 2026-12-09：接通七站同步（hub 新品 #305）

- **托管入口已核实**：Cloudflare Pages 项目 `boppfilmsale-next`（`wrangler pages deploy out`），
  不是 Vercel（仓库里的 `vercel.json` 是历史残留，线上 `server: cloudflare`）。
- 构建期拉取：`scripts/hub_sync_lib.py` + `scripts/sync-hub.py` 读
  `/api/hub/export?brand=aec`，写 `src/data/hub-products.json` 与 `public/hub/<slug>/*.webp`；
  `src/data/catalog.ts`（465 个老产品）与 `product-copy.ts` 一字未改。
- 路由：`/en/products/[...slug]`、`/zh/products/[...slug]` 里先判 `hub/<slug>`，命中走
  `HubProductPage.tsx`（`.aef` 外框、参数表、按序文档原文件名、YouTube 封面点播、
  完整技术页跳主站）；`generateStaticParams` 增补 hub 路由；`generateMetadata` 给 hub
  页独立的 title/description/canonical/hreflang。
- 列表：`bopp-film` 等分类页顶部新增「新品 · 总后台发布」卡片组（`hubProductsByCat`）。
- `scripts/build-seo.mjs`：sitemap 追加 hub URL（lastmod 用发布时间）。
- 部署：`npm run build`（= build-seo + next build + postbuild）→
  `wrangler pages deploy out --project-name boppfilmsale-next`。
  2026-12-09 生产部署 `ffcd70d0`（可回滚上一版 `c8b76a86`，2026-11-14）。
- 验证：`/en|zh/products/hub/bopp-thermal-laminating-film-matt-glossy-20mic`、
  `/en/products/bopp-film`、`/en/products/bopp-film/pearlized-white-opaque-bopp-film`（老页
  文本逐字不变）、`/hub/...webp`、`/sitemap.xml`（含 2 条 hub URL）全 200。

## 2026-12-10：正文内嵌图（`s01`–`s10` 的 `<img>`）本地化（已推仓、未构建）

- `scripts/hub_sync_lib.py`：新增 `body_image_map()` —— `s01`–`s10` 里 `<img src>` 的东渐媒体
  地址（`/api/data?media=…`、`/api/media/…`，带不带域名都算）按**原字节**存到
  `public/hub/<slug>/body-NN.jpg`（页面路径 `/hub/<slug>/body-NN.jpg`），同一次同步里同一个
  文件只下一次；不套外框、不加水印。失败保留原 `src` 并打 `WARNING`，绝不写空链接。
- `sanitise_section()` 增加 `img_map` 参数：`<img>` 先摘出、改好 `src` 再放回（此前标签白名单
  会把对比图整支删掉）。`app/globals.css` 无改动：已有 `img{max-width:100%;height:auto}`。
- 本地实测（hub 3 `bopp-white-opaque` s01 两张对比图）：2 张 80 029 / 66 010 字节、sha256 与源
  一致；`hub-products.json` 里 `/api/data?media=` 命中 0；与旧脚本输出逐字段对比只多这 2 个 `<img>`。
- 未部署：等下次攒批一起构建上线。
