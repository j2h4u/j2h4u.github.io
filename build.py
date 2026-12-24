import json
import re
import struct
import zlib
from hashlib import sha256
from html import escape
from pathlib import Path
from shutil import copyfile
from urllib.parse import urlsplit

import segno

root = Path(__file__).resolve().parent
out = root / "dist"
brand_icons = {
    "github": '<svg aria-hidden="true" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path fill="currentColor" d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/></svg>',
    "telegram": '<svg aria-hidden="true" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path fill="currentColor" d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"/></svg>',
}


def https_url(value):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f"Expected a public HTTPS URL: {value}")
    return parsed


def qr(url, filename, scale, light="#ffffff", dark="#111111"):
    segno.make(url, error="m", micro=False).save(
        out / filename, scale=scale, border=4, dark=dark, light=light
    )


def write_app_icon(size):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    # A contact-card glyph on a dark square, with room for launcher cropping.
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            u, v = x / size, y / size
            card = 0.23 <= u < 0.77 and 0.31 <= v < 0.69
            avatar = (u - 0.39) ** 2 + (v - 0.5) ** 2 < 0.065 ** 2
            lines = 0.51 <= u < 0.68 and (0.44 <= v < 0.48 or 0.53 <= v < 0.57)
            color = (20, 23, 36) if not card or avatar or lines else (181, 202, 255)
            rows.extend(color)
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
    png += chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    (out / f"app-icon-{size}.png").write_bytes(png)


def build():
    config = json.loads((root / "links.json").read_text(encoding="utf-8"))
    https_url(config["siteUrl"])
    out.mkdir(exist_ok=True)
    (out / "qr").mkdir(exist_ok=True)
    ids = set()
    cards = []
    for link in config["links"]:
        identifier = link["id"]
        if not re.fullmatch(r"[a-z0-9-]+", identifier) or identifier in ids:
            raise ValueError(f"Invalid or duplicate link ID: {identifier}")
        ids.add(identifier)
        url = link["url"]
        parsed = https_url(url)
        label = escape(link["label"])
        address = escape(link.get("displayUrl", parsed.netloc + parsed.path.rstrip("/")))
        icon = brand_icons.get(link["icon"], escape(link["icon"]))
        filename = f"qr/{identifier}-thumb-inverted.svg"
        qr(url, filename, 8, light=None, dark=(255, 255, 255, 0.70))
        full_filename = f"qr/{identifier}-full-clear.svg"
        qr(url, full_filename, 8, light=None)
        card = f"""<li class="card">
  <a class="destination" href="{escape(url)}">
    <span class="icon" aria-hidden="true">{icon}</span>
    <span><strong>{label}</strong><small>{address}</small></span>
  </a>
  <details name="public-link-qr">
    <summary aria-label="QR code for {label}"><img src="{filename}" alt="" width="33" height="33"></summary>
    <div class="qr-face">
      <strong>{label}</strong>
      <img class="qr-full" src="{full_filename}" alt="QR code for {label}">
      <small>{escape(parsed.netloc + parsed.path.rstrip("/"))}</small>
    </div>
  </details>
</li>"""
        if link.get("extendedOnly", False):
            card = f"<template data-extended>{card}</template>"
        cards.append(card)
    qr(config["siteUrl"], "slide-qr.svg", 24)
    template = (root / "index.template.html").read_text(encoding="utf-8")
    page = template.replace("{{title}}", escape(config["title"])).replace("{{cards}}", "\n".join(cards))
    theme = root / "theme.css"
    version = sha256(theme.read_bytes()).hexdigest()[:12]
    page = page.replace('href="theme.css"', f'href="theme.css?v={version}"')
    (out / "index.html").write_text(page, encoding="utf-8")
    copyfile(root / "theme.css", out / "theme.css")
    copyfile(root / "manifest.webmanifest", out / "manifest.webmanifest")
    for size in (192, 512):
        write_app_icon(size)

    worker = (root / "offline-worker.js").read_text(encoding="utf-8")
    assets = ["/?extended", f"/theme.css?v={version}", "/manifest.webmanifest",
              "/app-icon-192.png", "/app-icon-512.png", "/slide-qr.svg"]
    assets.extend("/" + p.relative_to(out).as_posix() for p in sorted((out / "qr").glob("*.svg")))
    digest = sha256(worker.encode() + page.encode())
    for asset in assets[1:]:
        digest.update((out / asset.split("?")[0].lstrip("/")).read_bytes())
    worker = worker.replace("/* OFFLINE_ASSETS */ []", json.dumps(assets))
    worker = worker.replace("BUILD_VERSION", digest.hexdigest()[:16])
    (out / "offline-worker.js").write_text(worker, encoding="utf-8")


if __name__ == "__main__":
    build()
