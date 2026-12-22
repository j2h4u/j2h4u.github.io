import json
import re
from html import escape
from pathlib import Path
from shutil import copyfile
from urllib.parse import urlsplit

import segno

root = Path(__file__).resolve().parent
out = root / "dist"


def https_url(value):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f"Expected a public HTTPS URL: {value}")
    return parsed


def qr(url, filename, scale):
    segno.make(url, error="m", micro=False).save(
        out / filename, scale=scale, border=4, dark="#111111", light="#ffffff"
    )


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
        icon = escape(link["icon"])
        filename = f"qr/{identifier}.svg"
        qr(url, filename, 8)
        cards.append(f"""<li class="card">
  <a class="destination" href="{escape(url)}">
    <span class="icon" aria-hidden="true">{icon}</span>
    <span><strong>{label}</strong><small>{address}</small></span>
  </a>
  <details>
    <summary aria-label="QR code for {label}">QR</summary>
    <img src="{filename}" alt="QR code for {label}" loading="lazy">
  </details>
</li>""")
    qr(config["siteUrl"], "slide-qr.svg", 24)
    template = (root / "index.template.html").read_text(encoding="utf-8")
    page = template.replace("{{title}}", escape(config["title"])).replace("{{cards}}", "\n".join(cards))
    (out / "index.html").write_text(page, encoding="utf-8")
    copyfile(root / "theme.css", out / "theme.css")


if __name__ == "__main__":
    build()
