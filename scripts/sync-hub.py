# -*- coding: utf-8 -*-
"""Build-time sync of the 东渐 hub AEC package into the second site.

    python3 scripts/sync-hub.py

Writes src/data/hub-products.json and public/hub/<slug>/*.webp. The 465 legacy
products in src/data/catalog.ts are not touched: hub products have their own
file, their own route (/en/products/hub/<slug>) and their own images.
"""

import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import hub_sync_lib as hub  # noqa: E402

CACHE = os.path.join(HERE, ".hub-cache")

CAT_SLUG = {
    "BOPP": "bopp-film",
    "BOPET": "bopet-film",
    "CPP": "ps-cpp-nylon-film",
    "BOPA": "ps-cpp-nylon-film",
    "POF": "pe-pvc-po-film-bags",
    "PE": "pe-pvc-po-film-bags",
    "PVC": "pe-pvc-po-film-bags",
    "TAPE": "adhesive-tape-glue",
    "PAPER": "paper-products",
    "LABEL": "tear-tape-ribbon-label",
    "MACHINE": "machinery-electronics",
}


def category_slug(pkg):
    family = (pkg.get("familyCode") or "OTHER").upper()
    return CAT_SLUG.get(family, "")


def build(pkg, root, light):
    slug = pkg["slug"]
    img_dir = os.path.join(root, "public", "hub", slug)
    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)

    gallery = []
    for index, image in enumerate(pkg.get("images") or []):
        src = os.path.join(CACHE, "img-%s-%02d.src" % (slug, index))
        if not os.path.exists(src):
            with open(src, "wb") as fh:
                fh.write(hub.http_get(hub.media_url(image["url"])))
        jpeg, _ = hub.bake_image(open(src, "rb").read())
        big, _ = hub.jpeg_to_webp(jpeg, quality=86)
        with open(os.path.join(img_dir, "%02d.webp" % index), "wb") as fh:
            fh.write(big)
        card, _ = hub.jpeg_to_webp(jpeg, quality=82, max_width=760)
        with open(os.path.join(img_dir, "%02d-card.webp" % index), "wb") as fh:
            fh.write(card)
        gallery.append({
            "src": "/hub/%s/%02d.webp" % (slug, index),
            "card": "/hub/%s/%02d-card.webp" % (slug, index),
        })
        print("  image %02d" % index)

    docs = hub.document_list(pkg)
    doc_map = {d["fileName"]: d["href"] for d in docs}
    body_map = hub.body_image_map(pkg, img_dir, "/hub/%s" % slug)
    sections = {}
    for key, block in (pkg.get("sections") or {}).items():
        if not isinstance(block, dict):
            continue
        sections[key] = {}
        for lang in ("en", "zh"):
            piece = block.get(lang) or {}
            html_text = hub.sanitise_section(piece.get("html", ""), doc_map, body_map)
            if html_text:
                sections[key][lang] = {"title": (piece.get("title") or "").strip(), "html": html_text}

    title_en = (pkg.get("title") or {}).get("en") or slug
    return {
        "hubId": pkg["hubId"],
        "slug": slug,
        "revision": pkg.get("revision"),
        "hash": pkg.get("hash"),
        "familyCode": pkg.get("familyCode") or "",
        "cat": category_slug(pkg),
        "title": {"en": title_en, "zh": (pkg.get("title") or {}).get("zh") or title_en},
        "subtitle": {"en": (pkg.get("subtitle") or {}).get("en") or "",
                     "zh": (pkg.get("subtitle") or {}).get("zh") or (pkg.get("subtitle") or {}).get("en") or ""},
        "summary": {
            "en": hub.plain_summary(((pkg.get("sections") or {}).get("s01") or {}).get("en", {}).get("html", ""), 300),
            "zh": hub.plain_summary(((pkg.get("sections") or {}).get("s01") or {}).get("zh", {}).get("html", ""), 240),
        },
        "images": gallery,
        "specs": {"en": [list(r) for r in (pkg.get("specs") or {}).get("en", [])],
                  "zh": [list(r) for r in (pkg.get("specs") or {}).get("zh", [])]},
        "docs": [
            {"href": d["href"], "fileName": d["fileName"],
             "display": d.get("display") or d["fileName"], "label": d["label"],
             "pages": d["pages"], "source": d["source"]}
            for d in docs
        ],
        "video": pkg.get("video") or None,
        "sections": sections,
        "mainUrl": hub.main_product_url(light, title_en),
        "publishedAt": (pkg.get("provenance") or {}).get("publishedAt") or "",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", help="local export JSON instead of the live endpoint")
    ap.add_argument("--root", help="write into another directory (fixture preview)")
    ap.add_argument("--no-light", action="store_true")
    args = ap.parse_args()

    root = os.path.abspath(args.root) if args.root else ROOT
    if args.export:
        with open(args.export, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    else:
        data = hub.fetch_export()
    if not data.get("products"):
        raise SystemExit("export lists no AEC product")
    light = [] if args.no_light else hub.fetch_light_catalogue()

    products = [build(pkg, root, light) for pkg in data["products"]]
    payload = {
        "schema": "aec.hub-site/1",
        "source": hub.EXPORT_URL,
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(products),
        "products": products,
    }
    out_dir = os.path.join(root, "src", "data")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "hub-products.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("wrote %s (%d)" % (out, len(products)))


if __name__ == "__main__":
    main()
