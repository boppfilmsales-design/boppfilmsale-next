import raw from "./hub-products.json";

/** One 东渐后台「分发」发布的 AEC 新品（构建期从 /api/hub/export?brand=aec 生成）。 */
export interface HubDoc {
  href: string;
  fileName: string;
  display: string;
  label: string;
  pages: number;
  source: string;
}

export interface HubSectionPiece {
  title: string;
  html: string;
}

export interface HubProduct {
  hubId: number;
  slug: string;
  revision: number;
  hash: string;
  familyCode: string;
  cat: string;
  title: { en: string; zh: string };
  subtitle: { en: string; zh: string };
  summary: { en: string; zh: string };
  images: { src: string; card: string }[];
  specs: { en: string[][]; zh: string[][] };
  docs: HubDoc[];
  video: { provider?: string; id: string; start?: number; poster?: string } | null;
  sections: Record<string, { en?: HubSectionPiece; zh?: HubSectionPiece }>;
  mainUrl: string;
  publishedAt: string;
}

interface HubFile {
  schema: string;
  source: string;
  generatedAt: string;
  count: number;
  products: HubProduct[];
}

const data = raw as unknown as HubFile;

export const HUB_PRODUCTS: HubProduct[] = data.products || [];
export const HUB_GENERATED_AT = data.generatedAt;

export function hubProductBySlug(slug: string): HubProduct | undefined {
  return HUB_PRODUCTS.find((p) => p.slug === slug);
}

export function hubProductsByCat(cat: string): HubProduct[] {
  if (!cat) return [];
  return HUB_PRODUCTS.filter((p) => p.cat === cat);
}
