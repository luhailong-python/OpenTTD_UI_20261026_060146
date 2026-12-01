#!/usr/bin/env python3
"""Losslessly slice the two gpt-image-2.6-sunburst/max sheets into 11 formal transparent PNGs
under assets/online-mobile/206-cross-platform-cny/, preserving original RGBA pixels and writing
docs/asset-cross-platform-cny-manifest.json + updating docs/ART_RESOURCE_INDEX.json.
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


def trim_alpha(img: Image.Image, pad: int = 8, force_square: bool = False) -> Image.Image:
    rgba = img.convert("RGBA")
    alpha = rgba.getchannel("A")
    # Threshold tiny noise alpha <= 4 to pure 0 for crisp sprite bounds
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
    src_ctrl = art_root / "source-art" / "cross-platform-cny" / "cross-platform-controls-sheet.png"
    src_cny = art_root / "source-art" / "cross-platform-cny" / "cny-wealth-decor-sheet.png"
    out_dir = art_root / "assets" / "online-mobile" / "206-cross-platform-cny"
    out_dir.mkdir(parents=True, exist_ok=True)

    im_ctrl = Image.open(src_ctrl).convert("RGBA")
    im_cny = Image.open(src_cny).convert("RGBA")
    cw, ch = im_ctrl.size  # 1024x1024
    mx, my = cw // 2, ch // 2

    # Bottom-right quadrant of controls sheet contains 2x2 medallions:
    # Auto-detect the exact transparent gap row & column between the 2x2 medallions so zero ornaments clip!
    br = im_ctrl.crop((mx, my, cw, ch))
    bw, bh = br.size
    alpha_br = br.getchannel("A")
    px = alpha_br.load()
    # Search middle band [35%..65%] for column/row with minimum alpha sum
    bmx = min(range(int(bw * 0.35), int(bw * 0.65)), key=lambda x: sum(px[x, y] for y in range(bh)))
    bmy = min(range(int(bh * 0.35), int(bh * 0.65)), key=lambda y: sum(px[x, y] for x in range(bw)))
    print(f"Auto-detected 2x2 medallion split valleys: bmx={bmx}, bmy={bmy} (of {bw}x{bh})")

    specs = [
        ("cp_206_joystick_base", "joystick-base.png", im_ctrl.crop((0, 0, mx, my)), True, [0, 0, 0, 0], src_ctrl),
        ("cp_206_joystick_knob", "joystick-knob.png", im_ctrl.crop((mx, 0, cw, my)), True, [0, 0, 0, 0], src_ctrl),
        ("cp_206_gamepad_focus_frame", "gamepad-focus-frame.png", im_ctrl.crop((0, my, mx, ch)), False, [96, 96, 96, 96], src_ctrl),
        ("cp_206_gamepad_confirm", "gamepad-confirm.png", br.crop((0, 0, bmx, bmy)), True, [0, 0, 0, 0], src_ctrl),
        ("cp_206_gamepad_cancel", "gamepad-cancel.png", br.crop((bmx, 0, bw, bmy)), True, [0, 0, 0, 0], src_ctrl),
        ("cp_206_gamepad_lb", "gamepad-lb.png", br.crop((0, bmy, bmx, bh)), True, [0, 0, 0, 0], src_ctrl),
        ("cp_206_gamepad_rb", "gamepad-rb.png", br.crop((bmx, bmy, bw, bh)), True, [0, 0, 0, 0], src_ctrl),
        ("cny_206_corner_lantern", "cny-corner-lantern.png", im_cny.crop((0, 0, mx, my)), False, [0, 0, 0, 0], src_cny),
        ("cny_206_wealth_emblem", "cny-wealth-emblem.png", im_cny.crop((mx, 0, cw, my)), False, [0, 0, 0, 0], src_cny),
        ("cny_206_lucky_koi_knot", "cny-lucky-koi-knot.png", im_cny.crop((0, my, mx, ch)), False, [0, 0, 0, 0], src_cny),
        ("cny_206_banner_accent", "cny-banner-accent.png", im_cny.crop((mx, my, cw, ch)), False, [0, 0, 0, 0], src_cny),
    ]

    manifest_entries = []
    for item_id, filename, region, force_sq, border, src_path in specs:
        sliced = trim_alpha(region, pad=8, force_square=force_sq)
        dst = out_dir / filename
        sliced.save(dst, format="PNG")
        digest = sha256_file(dst)
        rel_file = f"assets/online-mobile/206-cross-platform-cny/{filename}"
        receipt_rel = f"source-art/cross-platform-cny/{src_path.name}.generation.json"
        w, h = sliced.size
        manifest_entries.append({
            "id": item_id,
            "file": rel_file,
            "sha256": digest,
            "canvasPx": [w, h],
            "pivot": [0.5, 0.5],
            "border": border,
            "sourceMaster": f"source-art/cross-platform-cny/{src_path.name}",
            "generationReceipt": receipt_rel,
            "model": "gpt-image-2.6-sunburst",
            "quality": "max",
            "usedOpenAiApiKey": True,
        })
        print(f"Sliced {item_id:28s} -> {rel_file} ({w}x{h}) border={border}")

    manifest_path = art_root / "docs" / "asset-cross-platform-cny-manifest.json"
    with manifest_path.open("w", encoding="utf-8") as fp:
        json.dump(manifest_entries, fp, ensure_ascii=False, indent=2)

    # Upsert entries into docs/ART_RESOURCE_INDEX.json
    index_path = art_root / "docs" / "ART_RESOURCE_INDEX.json"
    with index_path.open("r", encoding="utf-8") as fp:
        idx = json.load(fp)
    assets = [a for a in idx.get("assets", []) if not a.get("file", "").startswith("assets/online-mobile/206-cross-platform-cny/")]
    for e in manifest_entries:
        w, h = e["canvasPx"]
        assets.append({
            "id": e["id"],
            "file": e["file"],
            "sha256": e["sha256"],
            "canvasPx": [w, h],
            "anchorFromTopLeftPx": [w / 2.0, h / 2.0],
            "pivotUnity": e["pivot"],
            "borderLeftBottomRightTop": e["border"],
            "sourceManifest": "docs/asset-cross-platform-cny-manifest.json",
            "additionalManifestReferences": [e["generationReceipt"]],
            "sourceRequirementIds": [],
            "category": "cross-platform-cny",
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

    # Also write a quick contact review preview under previews/
    contact = Image.new("RGBA", (1280, 960), (244, 240, 228, 255))
    for i, e in enumerate(manifest_entries):
        thumb = Image.open(art_root / e["file"]).convert("RGBA")
        thumb.thumbnail((280, 280), Image.Resampling.LANCZOS)
        col = i % 4
        row = i // 4
        x = col * 320 + (320 - thumb.width) // 2
        y = row * 320 + (320 - thumb.height) // 2
        contact.paste(thumb, (x, y), thumb)
    contact_path = art_root / "previews" / "cross-platform-cny-slices-contact.png"
    contact.save(contact_path, format="PNG")
    print(f"Updated ART_RESOURCE_INDEX.json -> formalPNGCount={idx['formalPNGCount']}, contact={contact_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
