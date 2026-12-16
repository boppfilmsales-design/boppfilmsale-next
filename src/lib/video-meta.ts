/**
 * Real YouTube facts for the product videos embedded on this site.
 *
 * Google requires `uploadDate` on a VideoObject; the hub product pages used to
 * emit a VideoObject with only name/thumbnailUrl/embedUrl, which is what Search
 * Console reported for second.boppfilmsale.com (uploadDate: severe,
 * description: not severe). The values below are read from each video's own
 * YouTube page (`uploadDate` / `shortDescription` / `lengthSeconds`) — never
 * estimated, never made up.
 *
 * Rule: a video whose id is not listed here gets **no VideoObject at all**.
 * A missing video rich result is acceptable; an invented upload date is not.
 * When a new product video is published, add its verified facts here first.
 */

export interface YouTubeFacts {
  /** YouTube video id, 11 characters. */
  id: string;
  /** The video's real title on YouTube. */
  name: string;
  /** Real upload date, ISO 8601 with the offset YouTube publishes. */
  uploadDate: string;
  /** Real video description (YouTube `shortDescription`). */
  description: string;
  /** Real running time in seconds (YouTube `lengthSeconds`). */
  lengthSeconds: number;
}

export const YOUTUBE_FACTS: Record<string, YouTubeFacts> = {
  // 2026-12-05, channel AsiaPacificIndustryGroup
  j6MYlstV1p0: {
    id: "j6MYlstV1p0",
    name: "BOPP Thermal Laminating Film Matt & Glossy 20MIC",
    uploadDate: "2026-12-05T06:47:23-08:00",
    description:
      "BOPP Thermal Laminating Film — Matt & Glossy, 20MIC. For packaging, printing and labeling. " +
      "Asia Pacific Industry Group Co., Limited. Websites: www.boppfilmsales.com | www.apigcl.com. " +
      "Email: sales@boppfilmsales.com | admin@apigcl.com",
    lengthSeconds: 16,
  },
  // 2026-12-08, channel AsiaPacificIndustryGroup
  Yshk2VX2mOg: {
    id: "Yshk2VX2mOg",
    name: "BOPP white film synthetic paper PG-108",
    uploadDate: "2026-12-08T18:26:53-08:00",
    description:
      "Asia Pacific Industry Group Co., Limited\nWebsites: www.boppfilmsales.com | www.apigcl.com\n" +
      "Email: sales@boppfilmsales.com | admin@apigcl.com",
    lengthSeconds: 12,
  },
};

/** ISO 8601 duration, e.g. 16 seconds → "PT16S". */
export function isoDuration(totalSeconds: number): string {
  const s = Math.max(0, Math.round(totalSeconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  return `PT${h ? `${h}H` : ""}${m ? `${m}M` : ""}${sec || (!h && !m) ? `${sec}S` : ""}`;
}

/**
 * The `subjectOf` VideoObject for one embedded video, or null when its real
 * metadata is not known (then the page simply carries no VideoObject).
 */
export function videoObjectLd(
  video: { id?: string | null; poster?: string } | null | undefined,
): Record<string, unknown> | null {
  const id = video && video.id ? String(video.id) : "";
  const facts = id ? YOUTUBE_FACTS[id] : undefined;
  if (!facts) return null;
  return {
    "@type": "VideoObject",
    name: facts.name,
    description: facts.description,
    uploadDate: facts.uploadDate,
    duration: isoDuration(facts.lengthSeconds),
    thumbnailUrl: video?.poster || `https://i.ytimg.com/vi/${facts.id}/hqdefault.jpg`,
    embedUrl: `https://www.youtube-nocookie.com/embed/${facts.id}`,
  };
}
