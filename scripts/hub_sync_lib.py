# -*- coding: utf-8 -*-
"""AEC hub sync — shared builder for the three 东渐 static sites.

One job: take the AEC package published by the 东渐 hub
(`https://www.boppfilmsale.com/api/hub/export?brand=aec`) and turn it into
files a static AEC site can serve:

  * product photos baked with the AEC watermark (墨绿 brand, three lines,
    -30 deg, 14 % opacity, 50 % density — the sparse 口径 used on the
    AEC main site since 2026-12-07). The frame itself is CSS (`.aef`).
  * the ordered document list: `pdfs.aec[]` (④A, each with its original
    fileName and her order) when the package carries it, otherwise the
    documents linked in section s09. PDFs are NOT re-stamped here: the AEC
    brand PDFs already carry the aec-2026 letterhead + sparse watermark, so
    the site links the published public URL as-is (design 7.4).

Brand facts live in one place (`AEC`, `WM`).
"""

import hashlib
import io
import json
import math
import os
import re
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

SITE = "https://www.boppfilmsale.com"
EXPORT_URL = SITE + "/api/hub/export?brand=aec"
UA = "AEC-hub-sync/1.0 (+https://www.boppfilmsale.com)"

AEC = {
    "brand": "aec",
    "h1": "#0A3A2A",
    "accent": "#1C9A70",
    "company": "Anhui Eastern Communication Imp. & Exp. Co., Ltd.",
    "companyZh": "安徽东渐进出口有限公司",
    "site": "www.boppfilmsale.com",
    "phone": "18919659471",
    "email": "sale@boppfilmsale.com",
}

# admin/js/display-gen.js -> COMPANIES.eastern.watermark (the AEC lines)
WM = [
    "Anhui Eastern Communication Imp. & Exp. Co., Ltd.",
    "www.boppfilmsale.com & blog.boppfilmsale.com",
    "Wechat/WhatsApp: 18919659471",
]

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

# 2026-12-07 AEC sparse watermark: 14 % opacity, 50 % density (half the tiles
# of the old display-gen grid, one step larger type).
WM_ALPHA = 0.14
WM_DENSITY = 0.5


# --------------------------------------------------------------- transport ---
HUB_EXPORT_KEY_ENV = "HUB_EXPORT_KEY"


def export_headers():
    """Headers for `/api/hub/export` — the optional `X-Hub-Export-Key`.

    东渐 hub 只有在自己的 Worker 上配置了 `HUB_EXPORT_KEY` 才校验密钥；本机
    配置同名环境变量时自动带上这把钥匙，没配置时请求与原来完全一致（只发
    User-Agent）。
    """
    headers = {"User-Agent": UA}
    key = (os.environ.get(HUB_EXPORT_KEY_ENV) or "").strip()
    if key:
        headers["X-Hub-Export-Key"] = key
    return headers


def http_get(url, timeout=90, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.read()


def fetch_export(export_url=None):
    raw = http_get(export_url or EXPORT_URL, timeout=45, headers=export_headers())
    data = json.loads(raw.decode("utf-8"))
    if data.get("schema") != "hub.export/1" or data.get("brand") != "aec":
        raise SystemExit("unexpected export envelope: %r" % (data.get("schema"),))
    return data


def media_url(rel):
    return rel if rel.startswith("http") else SITE + rel


def fetch_light_catalogue():
    """id / nameEn of the live catalogue, to point '完整技术页' at the right page."""
    raw = http_get(SITE + "/api/data?light=1", timeout=60)
    data = json.loads(raw.decode("utf-8"))
    return (data.get("data") or {}).get("products") or []


def main_product_url(light, title_en):
    for p in light:
        if (p.get("nameEn") or "").strip().lower() == (title_en or "").strip().lower():
            pid = p.get("id")
            if p.get("detailLink"):
                return SITE + "/" + str(p["detailLink"]).lstrip("/")
            if pid:
                return SITE + "/product?id=%s" % pid
    return ""


# ------------------------------------------------------------ image mark ---
def _wm_overlay(width, height, alpha=WM_ALPHA, divisor=20, line_h=1.5,
                group_gap=1.4, h_gap=3.2, density=WM_DENSITY):
    """RGBA overlay with the tiled three-line watermark, rotated -30 deg.

    `density` 0.5 = the sparse 口径: every other tile of the display-gen grid.
    """
    layer = Image.new("RGBA", (width * 2, height * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT_BOLD, max(12, round(width / divisor)))
    line_height = font.size * line_h
    group_height = 3 * line_height + font.size * group_gap
    longest = max(draw.textlength(line, font=font) for line in WM)
    step_x = (longest + font.size * h_gap) / max(0.1, density)
    step_y = group_height / max(0.1, density)
    diagonal = int(math.hypot(width, height))
    cx, cy = width, height
    ox, oy = cx - diagonal, cy - diagonal
    cols = int(diagonal * 2 / step_x) + 2
    rows = int(diagonal * 2 / step_y) + 2
    fill = (30, 58, 42, 255)          # #0A3A2A family, softly
    for gy in range(rows):
        for gx in range(cols):
            x = ox + gx * step_x
            y = oy + gy * step_y
            for i, line in enumerate(WM):
                draw.text((x, y + i * line_height), line, font=font, fill=fill)
    r, g, b, a = layer.split()
    a = a.point(lambda v: int(v * alpha))
    layer = Image.merge("RGBA", (r, g, b, a))
    layer = layer.rotate(30, resample=Image.BICUBIC, center=(cx, cy))
    return layer.crop((cx - width // 2, cy - height // 2,
                       cx - width // 2 + width, cy - height // 2 + height))


def bake_image(raw, max_edge=1600, min_width=500, quality=86):
    """Bare photo -> AEC-watermarked JPEG (no frame; CSS draws the frame)."""
    src = Image.open(io.BytesIO(raw))
    if src.mode in ("RGBA", "LA", "P"):
        rgba = src.convert("RGBA")
        flat = Image.new("RGB", rgba.size, (255, 255, 255))
        flat.paste(rgba, mask=rgba.split()[-1])
        src = flat
    else:
        src = src.convert("RGB")
    sw, sh = src.size
    scale = min(1.0, max_edge / max(sw, sh))
    w, h = round(sw * scale), round(sh * scale)
    if w < min_width:
        h = round(h * (min_width / w))
        w = min_width
    img = src.resize((w, h), Image.LANCZOS)
    overlay = _wm_overlay(w, h)
    out = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return buf.getvalue(), out.size


def jpeg_to_webp(jpeg, quality=84, max_width=None):
    img = Image.open(io.BytesIO(jpeg)).convert("RGB")
    if max_width and img.width > max_width:
        img = img.resize((max_width, round(img.height * max_width / img.width)),
                         Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=quality, method=6)
    return buf.getvalue(), img.size


# --------------------------------------------------------------- documents ---
ALLOWED = {"p", "br", "ol", "ul", "li", "strong", "b", "em", "i", "h3", "h4",
           "table", "thead", "tbody", "tr", "th", "td", "a", "span", "sup", "sub"}


def _abs(rel):
    if not rel:
        return ""
    if rel.startswith("//"):
        return "https:" + rel
    if rel.startswith("http"):
        return rel
    return SITE + ("" if rel.startswith("/") else "/") + rel


def sanitise_section(html_text, doc_map=None):
    """Keep the editor's markup, drop inline styles/comments, absolutise links."""
    doc_map = doc_map or {}
    text = re.sub(r"<!--.*?-->", "", html_text or "", flags=re.S)
    text = re.sub(r'\sstyle="[^"]*"', "", text)
    text = re.sub(r'\sclass="[^"]*"', "", text)

    def fix_href(match):
        href = match.group(1)
        parsed = urllib.parse.urlparse(href)
        if "media=" in href:
            query = urllib.parse.parse_qs(parsed.query)
            key = query.get("media", [""])[0]
            name = urllib.parse.unquote(key).split("/")[-1]
            if name in doc_map:
                return 'href="%s"' % doc_map[name]
        return 'href="%s"' % _abs(href)

    text = re.sub(r'href="([^"]+)"', fix_href, text)
    text = re.sub(r'<(\w+)[^>]*>', lambda m: "<%s>" % m.group(1).lower()
                  if m.group(1).lower() in ALLOWED else "", text)
    text = re.sub(r"</(\w+)>", lambda m: "</%s>" % m.group(1).lower()
                  if m.group(1).lower() in ALLOWED else "", text)
    return text.strip()


def file_name_of(url):
    """Original file name of a document link (`...?media=docs%2F...x.pdf` -> `x.pdf`)."""
    parsed = urllib.parse.urlparse(str(url or ""))
    if parsed.query:
        query = urllib.parse.parse_qs(parsed.query)
        if query.get("media"):
            return urllib.parse.unquote(query["media"][0]).split("/")[-1]
    return urllib.parse.unquote(parsed.path.split("/")[-1]) or "document.pdf"


def plain_summary(html_text, limit=200):
    import html as _html
    text = re.sub(r"<[^>]+>", " ", html_text or "")
    text = re.sub(r"\s+", " ", _html.unescape(text)).strip()
    for prefix in ("Product description", "一、产品说明", "产品说明",
                   "Product Description", "产品概述"):
        if text[:len(prefix)].lower() == prefix.lower():
            text = text[len(prefix):].lstrip(" .。:：")
            break
    if len(text) > limit:
        cut = text[:limit]
        text = (cut[:cut.rfind(" ")] if cut.rfind(" ") > limit * 0.6 else cut) + "…"
    return text


def document_list(pkg):
    """Ordered documents for the site.

    1. `pdfs.aec` — the ④A list: her order, original fileName, public URL
       (brand PDFs already carry the aec-2026 letterhead + sparse watermark).
    2. nothing in the array -> the links written into section s09.
    """
    brand_pack = (pkg.get("pdfs") or {}).get("aec") or []
    docs = []
    if brand_pack:
        for item in brand_pack:
            url = item.get("url") or ""
            if not url:
                continue
            fname = item.get("fileName") or file_name_of(url)
            docs.append({
                "href": _abs(url),
                "fileName": fname,
                "display": fname,
                "label": item.get("label") or fname or "",
                "pages": int(item.get("pages") or 0),
                "source": "hub-4a",
            })
        return docs

    seen = set()
    for lang in ("en", "zh"):
        html_text = ((pkg.get("sections") or {}).get("s09") or {}).get(lang, {}).get("html", "")
        for href, label in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html_text or "", flags=re.S):
            url = _abs(href)
            name = file_name_of(url)
            if url in seen:
                continue
            seen.add(url)
            label_text = re.sub(r"<[^>]+>", "", label).strip()
            pretty = re.sub(r"^\d+-", "", os.path.splitext(name)[0])
            pretty = re.sub(r"^\d+-", "", pretty).replace("-", " ").strip()
            display = re.sub(r"^\d{8,}-", "", name)
            docs.append({
                "href": url,
                "fileName": name,
                "display": display,
                "label": label_text if len(label_text) > 12 else pretty,
                "pages": 0,
                "source": "section-s09",
            })
    return docs


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()
