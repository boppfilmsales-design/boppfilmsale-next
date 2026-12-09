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
