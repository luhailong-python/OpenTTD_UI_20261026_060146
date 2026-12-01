#!/usr/bin/env python3
"""Losslessly slice the gpt-image-2.6-sunburst/max 2x2 fair-monetization CNY master sheet
into 4 formal transparent PNGs under assets/online-mobile/207-fair-monetization-cny/,
writing docs/asset-fair-monetization-cny-manifest.json and upserting docs/ART_RESOURCE_INDEX.json.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from PIL import Image


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def trim_alpha(img: Image.Image, pad: int = 10, force_square: bool = True) -> Image.Image:
    rgba = img.convert("RGBA")
    alpha = rgba.getchannel("A")
    clean_alpha = alpha.point(lambda p: 0 if p <= 4 else p)
    bbox = clean_alpha.getbbox()
    if not bbox:
        raise RuntimeError("Empty alpha region in slice!")
    cropped = rgba.crop(bbox)
    w, h = cropped.size
    if force_square:
        side = max(w, h) + pad * 2
        out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        out.paste(cropped, ((side - w) // 2, (side - h) // 2), cropped)
        return out
    out = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    out.paste(cropped, (pad, pad), cropped)
    return out


def main() -> int:
    art_root = Path(__file__).resolve().parent.parent
    src_sheet = art_root / "source-art" / "fair-monetization-cny" / "fair-monetization-icons-sheet.png"
    out_dir = art_root / "assets" / "online-mobile" / "207-fair-monetization-cny"
    out_dir.mkdir(parents=True, exist_ok=True)

    im = Image.open(src_sheet).convert("RGBA")
    w, h = im.size
    alpha = im.getchannel("A")
    px = alpha.load()

    # Auto-detect minimum-alpha split valleys near the center so no icon edge clips
    mx = min(range(int(w * 0.38), int(w * 0.62)), key=lambda x: sum(px[x, y] for y in range(h)))
    my = min(range(int(h * 0.38), int(h * 0.62)), key=lambda y: sum(px[x, y] for x in range(w)))
    print(f"Auto-detected 2x2 split valleys: mx={mx}, my={my} (of {w}x{h})")

    specs = [
        ("fm_207_perm_ad_free_token", "perm-ad-free-token.png", im.crop((0, 0, mx, my))),
        ("fm_207_never_expire_pass", "never-expire-pass-badge.png", im.crop((mx, 0, w, my))),
        ("fm_207_cosmetic_giftbox", "cny-cosmetic-giftbox.png", im.crop((0, my, mx, h))),
        ("fm_207_room_shared_aura", "room-shared-aura-emblem.png", im.crop((mx, my, w, h))),
    ]

    manifest_entries = []
    for item_id, filename, region in specs:
        sliced = trim_alpha(region, pad=10, force_square=True)
        dst = out_dir / filename
        sliced.save(dst, format="PNG")
        digest = sha256_file(dst)
        rel_file = f"assets/online-mobile/207-fair-monetization-cny/{filename}"
        receipt_rel = f"source-art/fair-monetization-cny/{src_sheet.name}.generation.json"
        sw, sh = sliced.size
        manifest_entries.append({
            "id": item_id,
            "file": rel_file,
            "sha256": digest,
            "canvasPx": [sw, sh],
            "pivot": [0.5, 0.5],
            "border": [0, 0, 0, 0],
            "sourceMaster": f"source-art/fair-monetization-cny/{src_sheet.name}",
            "generationReceipt": receipt_rel,
            "model": "gpt-image-2.6-sunburst",
            "quality": "max",
            "usedOpenAiApiKey": True,
        })
        print(f"Sliced {item_id:28s} -> {rel_file} ({sw}x{sh})")

    manifest_path = art_root / "docs" / "asset-fair-monetization-cny-manifest.json"
    with manifest_path.open("w", encoding="utf-8") as fp:
        json.dump(manifest_entries, fp, ensure_ascii=False, indent=2)

    index_path = art_root / "docs" / "ART_RESOURCE_INDEX.json"
    with index_path.open("r", encoding="utf-8") as fp:
        idx = json.load(fp)
    assets = [a for a in idx.get("assets", []) if not a.get("file", "").startswith("assets/online-mobile/207-fair-monetization-cny/")]
    for e in manifest_entries:
        sw, sh = e["canvasPx"]
        assets.append({
            "id": e["id"],
            "file": e["file"],
            "sha256": e["sha256"],
            "canvasPx": [sw, sh],
            "anchorFromTopLeftPx": [sw / 2.0, sh / 2.0],
            "pivotUnity": e["pivot"],
            "borderLeftBottomRightTop": e["border"],
            "sourceManifest": "docs/asset-fair-monetization-cny-manifest.json",
            "additionalManifestReferences": [e["generationReceipt"]],
            "sourceRequirementIds": [],
            "category": "fair-monetization-cny",
            "state": None,
            "direction": None,
            "nativeModelGeneration": True,
            "operation": "lossless alpha-trim slice from gpt-image-2.6-sunburst/max transparent master",
            "userArtAccepted": False,
            "unityValidated": False,
        })
    idx["assets"] = assets
    idx["formalPNGCount"] = len(assets)
    with index_path.open("w", encoding="utf-8") as fp:
        json.dump(idx, fp, ensure_ascii=False, indent=2)

    contact = Image.new("RGBA", (1280, 360), (244, 240, 228, 255))
    for i, e in enumerate(manifest_entries):
        thumb = Image.open(art_root / e["file"]).convert("RGBA")
        thumb.thumbnail((280, 280), Image.Resampling.LANCZOS)
        x = i * 320 + (320 - thumb.width) // 2
        y = (360 - thumb.height) // 2
        contact.paste(thumb, (x, y), thumb)
    contact_path = art_root / "previews" / "fair-monetization-cny-slices-contact.png"
    contact.save(contact_path, format="PNG")
    print(f"Updated ART_RESOURCE_INDEX.json -> formalPNGCount={idx['formalPNGCount']}, contact={contact_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
