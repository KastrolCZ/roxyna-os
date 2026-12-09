#!/usr/bin/env python3
"""Generate WORKING/INTERIM Roxyna OS visual assets from roxyna-mark-working.svg.
Nothing produced here is a final brand asset (see design/brand rules)."""
import subprocess, os, re
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SF = os.path.join(HERE, "..", "system_files")
MARK = open(os.path.join(HERE, "roxyna-mark-working.svg")).read()

def w(path, data=None, img=None):
    for pre in ("overrides/", "desktop/kinoite/", "desktop/shared/"):
        if path.startswith(pre): path = path[len(pre):]
    p = os.path.join(SF, path); os.makedirs(os.path.dirname(p), exist_ok=True)
    if img is not None: img.save(p)
    else: open(p, "w").write(data)
    return p

def render(svg, size_w, size_h=None):
    tmp = os.path.join(HERE, ".tmp.svg"); open(tmp, "w").write(svg)
    out = os.path.join(HERE, ".tmp.png")
    cmd = ["rsvg-convert", "-w", str(size_w)] + (["-h", str(size_h)] if size_h else []) + [tmp, "-o", out]
    subprocess.run(cmd, check=True)
    im = Image.open(out).convert("RGBA"); im.load()
    os.remove(tmp); os.remove(out); return im

def mono(color):
    s = re.sub(r'<linearGradient.*?</linearGradient>', '', MARK, flags=re.S)
    s = s.replace('fill="url(#g)"', f'fill="{color}"')
    s = re.sub(r'<path fill="#00C8FF"', f'<path fill="{color}"', s)
    return s

# Star must stay visible in mono: counter is transparent, star drawn in same colour -> fine.
WHITE, DARK = mono("#F5F7FA"), mono("#050814")

# --- SVG logos (icon theme) ---
for name in ("places/distributor-logo.svg", "places/roxyna-logo.svg", "places/bazzite-logo-le.svg"):
    w(f"overrides/usr/share/icons/hicolor/scalable/{name}", MARK)
w("overrides/usr/share/icons/hicolor/scalable/places/distributor-logo-white.svg", WHITE)
w("overrides/usr/share/pixmaps/fedora_whitelogo.svg", WHITE)
w("overrides/usr/share/pixmaps/fedora-logo-sprite.svg", MARK)

# --- PNG icons ---
for s in (16, 22, 24, 32, 36, 48, 96, 256):
    im = render(MARK, s)
    for n in ("bazzite-logo-icon", "roxyna-logo-icon"):
        w(f"overrides/usr/share/icons/hicolor/{s}x{s}/{n}.png", img=im)
w("overrides/etc/favicon.png", img=render(MARK, 16))
w("overrides/usr/share/pixmaps/system-logo-white.png", img=render(WHITE, 252))
w("overrides/usr/share/pixmaps/fedora-logo-sprite.png", img=render(MARK, 128))

# --- horizontal logo (mark + wordmark, Inter placeholder font) ---
def lockup(color, W, H, mark_fill):
    mh = int(H * 0.86); my = (H - mh) // 2
    inner = re.sub(r'^<svg[^>]*>|</svg>$', '', mark_fill.strip())
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
           f'<svg x="0" y="{my}" width="{mh}" height="{mh}" viewBox="0 0 512 512">{inner}</svg>'
           f'<text x="{mh + H*0.18}" y="{H*0.70}" font-family="Inter" font-weight="500" '
           f'font-size="{H*0.62}" fill="{color}">Roxyna</text></svg>')
    return render(svg, W, H)
for fn, (W, H) in {"fedora-logo.png": (521, 164), "fedora_logo_med.png": (279, 80),
                   "fedora_whitelogo_med.png": (279, 80), "fedora-logo-small.png": (150, 47),
                   "fedora-gdm-logo.png": (149, 43)}.items():
    w(f"overrides/usr/share/pixmaps/{fn}", img=lockup("#F5F7FA", W, H, WHITE))
w("desktop/shared/usr/share/plymouth/themes/spinner/watermark.png", img=lockup("#F5F7FA", 298, 86, WHITE))
w("../design-work/preview/lockup-light-bg.png", img=lockup("#050814", 521, 164, DARK))

# --- wallpapers ---
def wallpaper(W, H, variant):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); x /= W; y /= H
    base = np.array([5, 8, 20], np.float32) if variant == "dark" else np.array([16, 24, 38], np.float32)
    img = np.ones((H, W, 3), np.float32) * base
    def glow(cx, cy, r, col, a):
        d = np.sqrt(((x - cx) * W / H) ** 2 + (y - cy) ** 2) / r
        g = np.clip(1 - d, 0, 1) ** 2.2 * a
        return g[..., None] * np.array(col, np.float32)
    img += glow(0.12, 0.05, 0.9, (0, 200, 255), 0.55)
    img += glow(0.62, 0.55, 0.85, (52, 120, 246), 0.45)
    img += glow(0.95, 1.0, 0.95, (122, 77, 255), 0.75)
    rng = np.random.default_rng(7); img += rng.normal(0, 0.8, img.shape)  # anti-banding
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    # big faint mark, right side
    m = render(mono("#FFFFFF"), int(H * 0.7)); a = m.split()[3].point(lambda v: int(v * 0.05)); m.putalpha(a)
    im.alpha_composite(m, (int(W * 0.60), int(H * 0.15)))
    return im.convert("RGB")
WP = "desktop/kinoite/usr/share/wallpapers/Roxyna"
meta = '{"KPlugin":{"Id":"Roxyna","Name":"Roxyna (working)","Authors":[{"Name":"Roxyna"}],"License":"Proprietary"}}\n'
w(f"{WP}/metadata.json", meta)
w(f"{WP}/contents/images/3840x2160.png", img=wallpaper(3840, 2160, "dark"))
w(f"{WP}/contents/images/2560x1440.png", img=wallpaper(2560, 1440, "dark"))
w(f"{WP}/contents/images/1920x1080.png", img=wallpaper(1920, 1080, "dark"))
w("desktop/kinoite/usr/share/backgrounds/roxyna/roxyna-dark-working.png", img=wallpaper(3840, 2160, "dark"))
w("../design-work/preview/wallpaper.png", img=wallpaper(1280, 720, "dark"))

# --- fastfetch ASCII logo (uses $1..$6 colours) ---
art = open("/tmp/claude-0/s/249961026912/scratchpad/ref/bazzite/system_files/desktop/shared/usr/share/ublue-os/bazzite/logo.txt") if False else None
print("assets done")
