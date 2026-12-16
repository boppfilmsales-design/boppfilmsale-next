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
import html
import io
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

SITE = "https://www.boppfilmsale.com"
EXPORT_URL = SITE + "/api/hub/export?brand=aec&images=bare"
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


# ------------------------------------------------------------ body images ---
# 2026-12-10：正文内嵌图（`s01`–`s10` 里的 `<img>`）也随包本地化。东渐媒体地址
# （`/api/data?media=uploads%2F…` 与 `/api/media/…`，带不带域名都算）按**原字节**
# 存进本站 hub 图目录，HTML 里换成本站路径；不套 CSS 外框、不加水印。下载失败
# （非 200 / 空 / 不是图片）保留原 src，并在 stderr 打印一条明确告警——绝不写死链。
BODY_SECTIONS = tuple("s%02d" % i for i in range(1, 11))
IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.I)
IMG_SRC_RE = re.compile(r"""\bsrc\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
IMG_ALT_RE = re.compile(r"""\balt\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
IMG_TOKEN_RE = re.compile("\x00body-img-(\\d+)\x00")
IMG_EXT = {"JPEG": ".jpg", "MPO": ".jpg", "PNG": ".png", "WEBP": ".webp",
           "GIF": ".gif", "AVIF": ".avif"}
HUB_MEDIA_HOSTS = {"www.boppfilmsale.com", "boppfilmsale.com"}


def hub_media_key(url):
    """A 东渐 media address -> its storage key (`uploads/2026-12-08/x.jpg`).

    `/api/data?media=…` and `/api/media/…`, with or without the domain; any
    other host returns "" because it is not ours to copy.
    """
    value = html.unescape(str(url or "")).strip()
    if not value:
        return ""
    if value.startswith("//"):
        value = "https:" + value
    parsed = urllib.parse.urlparse(value)
    host = (parsed.netloc or "").split("@")[-1].split(":")[0].lower()
    if host and host not in HUB_MEDIA_HOSTS:
        return ""
    path = parsed.path or ""
    if path.rstrip("/").endswith("/api/data"):
        query = urllib.parse.parse_qs(parsed.query)
        return urllib.parse.unquote((query.get("media") or [""])[0]).lstrip("/")
    if path.startswith("/api/media/"):
        return urllib.parse.unquote(path[len("/api/media/"):]).lstrip("/")
    return ""


def _img_src(tag):
    match = IMG_SRC_RE.search(tag or "")
    if not match:
        return ""
    raw = match.group(1) if match.group(1) is not None else (match.group(2) or "")
    return html.unescape(raw).strip()


def image_format(raw):
    """`JPEG` / `PNG` / … when the bytes really are an image, else ""."""
    if not raw:
        return ""
    try:
        with Image.open(io.BytesIO(raw)) as probe:
            fmt = (probe.format or "").upper()
            probe.verify()
        return fmt
    except Exception:
        return ""


def _media_abs(src):
    """`/api/data?media=…` -> the absolute 东渐 address to fetch."""
    if src.startswith("//"):
        return "https:" + src
    if src.startswith("http"):
        return src
    return SITE + ("/" if not src.startswith("/") else "") + src


def body_image_map(pkg, dest_dir, url_prefix):
    """Download every 正文内嵌图 once -> `{media key: local URL}`.

    Only `s01`–`s10` are read. The same file used in several sections, or in
    both languages, is fetched once and shares one local copy. A failed
    download is reported and left out of the map, so `sanitise_section` keeps
    that `<img>`'s original address instead of writing a dead link.
    """
    sections = pkg.get("sections") or {}
    queue, seen = [], set()
    for key in BODY_SECTIONS:
        block = sections.get(key)
        if not isinstance(block, dict):
            continue
        for lang in ("en", "zh"):
            for tag in IMG_TAG_RE.findall((block.get(lang) or {}).get("html") or ""):
                src = _img_src(tag)
                media = hub_media_key(src)
                if media and media not in seen:
                    seen.add(media)
                    queue.append((media, src))
    mapping = {}
    if not queue:
        return mapping
    os.makedirs(dest_dir, exist_ok=True)
    for index, (media, src) in enumerate(queue, 1):
        url = _media_abs(src)
        try:
            raw = http_get(url, timeout=60)
        except Exception as exc:                # noqa: BLE001 — keep the original <img>
            print("WARNING: body image %s not downloaded (%s) — original src kept"
                  % (url, exc), file=sys.stderr)
            continue
        if not raw:
            print("WARNING: body image %s is empty — original src kept" % url,
                  file=sys.stderr)
            continue
        fmt = image_format(raw)
        if not fmt:
            print("WARNING: body image %s is not image bytes — original src kept" % url,
                  file=sys.stderr)
            continue
        name = "body-%02d%s" % (index, IMG_EXT.get(fmt, ".jpg"))
        with open(os.path.join(dest_dir, name), "wb") as fh:
            fh.write(raw)
        mapping[media] = url_prefix.rstrip("/") + "/" + name
        print("  body image %s -> %s" % (name, mapping[media]))
    return mapping


def _rewrite_img_tag(tag, img_map):
    """`<img …>` -> `<img src="…">` on the local copy when we have it.

    The editor's residue (width/height/style) goes, like the rest of the
    sanitiser; the picture itself is untouched. No local copy -> the original
    address stays, never an empty `src`.
    """
    src = _img_src(tag)
    if not src:
        return ""
    local = (img_map or {}).get(hub_media_key(src)) or ""
    src_out = local or src
    alt = IMG_ALT_RE.search(tag or "")
    alt_text = ""
    if alt:
        alt_text = html.unescape(alt.group(1) if alt.group(1) is not None
                                 else (alt.group(2) or ""))
    attr = ' alt="%s"' % alt_text.replace('"', "&quot;") if alt_text else ""
    return '<img src="%s"%s>' % (src_out.replace('"', "&quot;"), attr)


def _abs(rel):
    if not rel:
        return ""
    if rel.startswith("//"):
        return "https:" + rel
    if rel.startswith("http"):
        return rel
    return SITE + ("" if rel.startswith("/") else "/") + rel


def sanitise_section(html_text, doc_map=None, img_map=None):
    """Keep the editor's markup, drop inline styles/comments, absolutise links,
    and point every 正文内嵌图 at the local copy recorded in `img_map`."""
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

    # <img> first: the tag whitelist below would otherwise reduce a picture to a
    # bare <img> and lose it. Each tag is rebuilt, held aside and put back.
    tags = []

    def hold_img(match):
        tag = _rewrite_img_tag(match.group(0), img_map)
        if not tag:
            return ""
        tags.append(tag)
        return "\x00body-img-%d\x00" % (len(tags) - 1)

    text = IMG_TAG_RE.sub(hold_img, text)
    text = re.sub(r'<(\w+)[^>]*>', lambda m: "<%s>" % m.group(1).lower()
                  if m.group(1).lower() in ALLOWED else "", text)
    text = re.sub(r"</(\w+)>", lambda m: "</%s>" % m.group(1).lower()
                  if m.group(1).lower() in ALLOWED else "", text)
    text = IMG_TOKEN_RE.sub(lambda m: tags[int(m.group(1))], text)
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
