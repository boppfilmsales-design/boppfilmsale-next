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

## 2026-12-16：hub 视频结构化数据补齐真实 `uploadDate`/`description`（分支 `fix/structured-data-video-uploaddate`，待她拍板后上线）

- **起因**：Google Search Console 12-16 15:04 对 `boppfilmsale.com` 发通知——视频结构化数据缺
  `uploadDate`（严重）、缺 `description`（非严重）。线上 `second` 站 hub 新品页的 `subjectOf` 里
  VideoObject 只有 `name`/`thumbnailUrl`/`embedUrl`，Google 富媒体搜索结果实测报同样的两条。
- **改动**：新增 `src/lib/video-meta.ts`——从 YouTube watch 页原生 JSON-LD 读回的**真实**元数据
  （`uploadDate`/`shortDescription`/`lengthSeconds`），`HubProductPage.tsx` 的 `subjectOf` 改由它生成，
  输出真实 `name`/`description`/`uploadDate`（ISO 8601 带时区）/`duration`/`thumbnailUrl`/`embedUrl`。
  **硬规则：表里没有的视频 id 不输出 VideoObject**（宁可不报，不编上传日期）。
- 现存两条视频：`j6MYlstV1p0`（`2026-12-05T06:47:23-08:00`，Thermal Laminating Matt & Glossy 20MIC）、
  `Yshk2VX2mOg`（`2026-12-08T18:26:53-08:00`，white film synthetic paper PG-108）；新视频发布前先补表。
- 老产品页与全站其余页面本来没有 `offers`，本次未动；`src/data/catalog.ts` 与文案零改动。
- 本地验证：`npx tsc --noEmit` 通过；`npm run build` 通过；对 `out/` 全量 988 个 HTML 扫描——
  3882 个 ld+json 全部可 `JSON.parse`、0 个 Offer、4 个 VideoObject（en/zh × 2 产品）字段齐全。

## 2026-12-17：#76 发布拦截清理后上线（hub 31，23 款 hub 新品）

- 起因：东渐后台 `#76` 发布被亚太侧 `rawLint` 拦下（`descEn` 含 `AEC GROUP` / `Anhui Eastern Communication`）；已在东渐 D1 洗净品牌词与格式，S1–S5 尺寸、包装与装载数据全保留，后台七站发布 revision 5。
- `python3 scripts/sync-hub.py`（23 款）→ `npm run build`（1018 个 HTML，postbuild 508 个中文页 `lang=zh-CN`）→ `wrangler pages deploy out --project-name boppfilmsale-next --branch main`，生产部署 `49c60343`。
- 注意：第一次漏了 `--branch main`，Pages 把它当分支预览（`3331f6d2` / 别名 `fix-structured-data-video-up`），自定义域名未生效，已用 `--branch main` 重推。
- 验证：`/en|zh/products/hub/bopp-tobacco-matte` 均 200，正文含 S1–S5 与 1166/2041、777/1361 箱装载量；`/hub/bopp-tobacco-matte/00.webp` 200；老产品页逐字节未变。
- 分支说明：本次与 12-16 那批同样提交在 `fix/structured-data-video-uploaddate`（线上已含该 VideoObject 修正）；`main` 仍停在本轮之前，是否把分支并回 `main` 待她定。

## 2026-12-19：#76 差异化改版 + 产品名路径上线（hub 31，23 款 hub 新品）
- 东渐 D1 将 `#76` 路径由 `bopp-tobacco-matte` 改为 `bopp-shrinkage-film-inserts-the-tear-tape`，正文差异化重写并补全 techSpecs/applications/packaging，七站发布 revision 7、hash `0083a02a5617`。
- 本仓：`scripts/sync-hub.py` 后用 #76 新条目替换旧条目（另 1 款 #313 hub 32 刚发布未纳入本轮重建），删除旧 `public/hub/bopp-tobacco-matte` 与旧缓存；`scripts/build-seo.mjs` 在 `_redirects` 生成 6 条旧 hub 路径 301（en/zh）；`npm run build`（1018 HTML，postbuild 508 个中文页）→ `wrangler pages deploy out --project-name boppfilmsale-next --branch main`，部署 `a8ee9bdb`。
- 验证：`/en|zh/products/hub/bopp-shrinkage-film-inserts-the-tear-tape` 200，旧 `bopp-tobacco-matte` 301 → 新地址；新版正文、参数表与结构数据齐全。
- 分支说明：与 12-16/17 两批同在 `fix/structured-data-video-uploaddate`（线上含 VideoObject 修正），`main` 仍停在本轮之前，是否并回待她定。

## 2026-12-19：#313 #314 #315 整理差异化并上线七站（hub 32/33/36，26 款 hub 新品）
- 东渐 D1 整理三款（`#313` 双面丙烯酸BOPP涂布膜改产品名路径 `both-side-acrylic-coated-bopp-film-30microns`、family BOPP；`#314` 丙烯酸单面涂布BOPP膜，PDF 沿用 #313 5+5 份；`#315` PE 泡棉胶带母卷和小卷，0 PDF），东渐后台七站发布 hub 32 rev 11 / hub 33 rev 4 / hub 36 rev 4。
- 本仓：`python3 scripts/sync-hub.py`（26 款）→ `npm run build`（1024 HTML）→ `wrangler pages deploy out --project-name boppfilmsale-next --branch main`，部署 `f4c6eec4`（commit `7133790` + `600cff4`）。
- `scripts/build-seo.mjs`：`_redirects` 生成 6 条 `both-side-acrlyic-coated-film-30microns` → 新路径 301（en/zh，无 `.html`/`/`/`.html` 三种）；`public/sitemap.xml` 增 6 条 URL。
- 验证：`/en|zh/products/hub/<3 slugs>` 全 200（#313/#314 各 5 份 ④A PDF，200；#315 0 PDF、6 图）；旧拼写 301 → 新地址。
- 分支说明：与 12-16/17/19 前批同在 `fix/structured-data-video-uploaddate`（线上含 VideoObject 修正），`main` 仍停在本轮之前，是否并回待她定。
