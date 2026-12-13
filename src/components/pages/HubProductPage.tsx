import { CATEGORIES } from "@/data/categories";
import { SITE, UI, type Lang } from "@/content/site";
import { jsonLdScript } from "@/lib/seo";
import type { HubProduct } from "@/data/hub";
import { IconArrow, IconMail, IconShield, IconBox } from "../Icons";
import HubMedia from "../HubMedia";

const SECTION_ORDER = ["s01", "s02", "s04", "s05", "s06", "s07", "s08", "s10"];
const SECTION_TITLES: Record<string, [string, string]> = {
  s01: ["Product description", "产品说明"],
  s02: ["Structure & material", "材料与膜层结构"],
  s03: ["Technical specification", "技术参数"],
  s04: ["Applications", "应用场景"],
  s05: ["Processing & converting guide", "加工与使用建议"],
  s06: ["Packing & shipping", "包装与运输"],
  s07: ["What is confirmed per order", "按订单确认的项目"],
  s08: ["FAQ", "常见问题"],
  s09: ["Related products & documents", "相关产品与资料"],
  s10: ["What to send with your enquiry", "询价需提供的资料"],
};

/** New product published from the 东渐 hub — own route, own .aef frame, ten sections,
    her ordered documents and the YouTube link. Legacy products keep their own pages. */
export default function HubProductPage({ lang, product }: { lang: Lang; product: HubProduct }) {
  const u = UI[lang];
  const zh = lang === "zh";
  const base = zh ? "/zh" : "/en";
  const name = zh ? product.title.zh : product.title.en;
  const altName = zh ? product.title.en : product.title.zh;
  const subtitle = zh ? product.subtitle.zh : product.subtitle.en;
  const summary = zh ? product.summary.zh : product.summary.en;
  const category = product.cat ? CATEGORIES.find((c) => c.slug === product.cat) : undefined;
  const catName = category ? (zh ? category.zh : category.en) : product.familyCode || "AEC";
  const path = `${base}/products/hub/${product.slug}`;
  const specs = (zh ? product.specs.zh : product.specs.en) || [];
  const heroImg = product.images[0] ? `${SITE.baseUrl}${product.images[0].src}` : undefined;
  const mailto = `mailto:${SITE.email}?subject=${encodeURIComponent(
    `${zh ? "产品询价" : "Product enquiry"}: ${name}`,
  )}`;

  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Product",
    name,
    alternateName: altName,
    sku: `AEC-HUB-${product.hubId}`,
    category: catName,
    description: summary,
    image: product.images.slice(0, 3).map((i) => `${SITE.baseUrl}${i.src}`),
    brand: { "@type": "Brand", name: "AEC GROUP" },
    manufacturer: {
      "@type": "Organization",
      name: SITE.legalName,
      address: {
        "@type": "PostalAddress",
        addressLocality: "Hefei",
        addressRegion: "Anhui",
        addressCountry: "CN",
      },
    },
    ...(product.video && product.video.id
      ? {
          subjectOf: {
            "@type": "VideoObject",
            name: `${name} — product video`,
            thumbnailUrl: `https://i.ytimg.com/vi/${product.video.id}/hqdefault.jpg`,
            embedUrl: `https://www.youtube-nocookie.com/embed/${product.video.id}`,
          },
        }
      : {}),
  };

  const breadcrumb = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: u.home, item: `${SITE.baseUrl}${base}` },
      { "@type": "ListItem", position: 2, name: u.productsLabel, item: `${SITE.baseUrl}${base}/products` },
      ...(category
        ? [{ "@type": "ListItem", position: 3, name: catName, item: `${SITE.baseUrl}${base}/products/${category.slug}` }]
        : []),
      { "@type": "ListItem", position: category ? 4 : 3, name, item: `${SITE.baseUrl}${path}` },
    ],
  };

  return (
    <>
      <section className="section tight" style={{ paddingBottom: 0 }}>
        <div className="wrap">
          <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLdScript(jsonLd) }} />
          <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLdScript(breadcrumb) }} />
          <nav className="product-breadcrumb" aria-label="Breadcrumb">
            <a href={base}>{u.home}</a> /{" "}
            <a href={`${base}/products`}>{u.productsLabel}</a> /{" "}
            {category ? (
              <>
                <a href={`${base}/products/${category.slug}`}>{catName}</a> /{" "}
              </>
            ) : null}
            <span aria-current="page">{name}</span>
          </nav>

          <div className="detail-layout">
            <div className="detail-image hub-detail-image">
              <HubMedia
                images={product.images}
                alt={`${name} — ${catName}`}
                video={product.video}
                playLabel={zh ? "产品视频" : "Product video"}
              />
            </div>

            <div className="detail-info">
              <span className="eyebrow">{catName}</span>
              <h1>{name}</h1>
              {subtitle ? <div className="model">{subtitle}</div> : null}
              <p className="lead">{summary}</p>

              <div className="detail-badges">
                <span>
                  <IconShield size={15} /> {zh ? "可提供 TDS / COA / MSDS" : "TDS / COA / MSDS available"}
                </span>
                <span>
                  <IconBox size={15} /> {zh ? "支持寄样试机" : "Trial reels available"}
                </span>
              </div>

              <div className="detail-actions">
                <a href={`${base}/contact`} className="btn btn-primary">
                  {u.requestThis} <IconArrow size={16} />
                </a>
                <a href={mailto} className="btn btn-outline">
                  <IconMail size={16} /> {SITE.email}
                </a>
                {product.mainUrl ? (
                  <a href={product.mainUrl} className="btn btn-outline" target="_blank" rel="noopener">
                    {zh ? "完整技术页" : "Full technical page"} <IconArrow size={16} />
                  </a>
                ) : null}
              </div>

              {altName && altName !== name ? (
                <p className="form-note" style={{ textAlign: "left" }}>
                  {altName}
                </p>
              ) : null}
            </div>
          </div>
        </div>
      </section>

      {specs.length ? (
        <section className="section tight">
          <div className="wrap">
            <div className="section-head">
              <span className="eyebrow">{zh ? "技术参数" : "Technical specification"}</span>
              <h2 className="section-title">{zh ? "主要规格" : "Key specifications"}</h2>
            </div>
            <div className="hub-specs">
              <table>
                <tbody>
                  {specs.map((row) => (
                    <tr key={row[0]}>
                      <th>{row[0]}</th>
                      <td>{row[1]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      ) : null}

      {product.docs.length ? (
        <section className="section tight alt">
          <div className="wrap">
            <div className="section-head">
              <span className="eyebrow">{zh ? "资料" : "Documents"}</span>
              <h2 className="section-title">
                {zh ? "技术资料下载" : "Technical data sheets"} <em className="hub-count">{product.docs.length}</em>
              </h2>
              <p className="section-lead">
                {zh
                  ? "每份文件保留原文件名，顺序与总后台一致；PDF 已套东渐抬头。"
                  : "Each file keeps its original name, in the order set in the hub; every PDF already carries the AEC letterhead."}
              </p>
            </div>
            <ul className="hub-docs">
              {product.docs.map((doc, i) => (
                <li key={doc.href + i}>
                  <a href={doc.href} target="_blank" rel="noopener">
                    <span className="hub-doc-idx">{String(i + 1).padStart(2, "0")}</span>
                    <span className="hub-doc-name">{doc.display}</span>
                    {doc.pages ? <span className="hub-doc-pages">{doc.pages} {zh ? "页" : "pages"}</span> : null}
                    <span className="hub-doc-go">{zh ? "下载" : "Download"} ↓</span>
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </section>
      ) : null}

      <section className="section tight">
        <div className="wrap">
          <div className="section-head">
            <span className="eyebrow">{zh ? "产品资料" : "Product details"}</span>
            <h2 className="section-title">{zh ? "完整说明" : "Full description"}</h2>
          </div>
        </div>
        <div className="wrap hub-sections">
          {SECTION_ORDER.map((key) => {
            const block = product.sections[key];
            if (!block) return null;
            const piece = (zh ? block.zh : block.en) || block.en || block.zh;
            if (!piece || !piece.html) return null;
            const title =
              (piece.title || "").replace(/^\d+[.、\s]*/, "") ||
              SECTION_TITLES[key][zh ? 1 : 0];
            return (
              <details className="hub-sec" key={key} open={key === "s01" || key === "s04"}>
                <summary>{title}</summary>
                <div className="hub-sec-body" dangerouslySetInnerHTML={{ __html: piece.html }} />
              </details>
            );
          })}
        </div>
      </section>
    </>
  );
}
