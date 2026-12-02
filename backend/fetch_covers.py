"""Baixa as covers do catálogo para /app/backend/static/covers/ e reescreve
`artwork_url` para o caminho local servido pelo próprio backend. Assim o
mobile Expo Go não depende de alcance ao CDN da Unsplash."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import requests

OUT = Path("/app/backend/static/covers")
OUT.mkdir(parents=True, exist_ok=True)
CATALOG = Path("/app/backend/catalog.py")
GEN = Path("/app/backend/gen_catalog.py")

# Extrai todas as URLs únicas que começam com http*
text = CATALOG.read_text(encoding="utf-8")
urls = sorted(set(re.findall(r"https?://[^\s'\"]+\?w=800", text)))
print(f"found {len(urls)} unique http artwork urls")

mapping: dict[str, str] = {}
for i, url in enumerate(urls, 1):
    h = hashlib.md5(url.encode()).hexdigest()[:12]
    name = f"cover_{h}.jpg"
    dest = OUT / name
    local_path = f"/api/covers/{name}"
    mapping[url] = local_path
    if dest.exists() and dest.stat().st_size > 2000:
        print(f"  [{i:>3}/{len(urls)}] cached {name}")
        continue
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "sync-radar-asset-fetcher/1"})
        r.raise_for_status()
        dest.write_bytes(r.content)
        print(f"  [{i:>3}/{len(urls)}] fetched {name}  ({len(r.content)//1024} KB)")
    except Exception as e:
        print(f"  [{i:>3}/{len(urls)}] FAILED {url}: {e}")

# Reescreve as ocorrências no catalog.py
new_text = text
for url, local in mapping.items():
    new_text = new_text.replace(url, local)
CATALOG.write_text(new_text, encoding="utf-8")

# Também atualiza o gerador para futuras regenerações
gen_text = GEN.read_text(encoding="utf-8")
for url, local in mapping.items():
    gen_text = gen_text.replace(url, local)
GEN.write_text(gen_text, encoding="utf-8")

print(f"✓ Rewritten {len(mapping)} URLs in catalog.py and gen_catalog.py")
print(f"✓ Covers dir: {OUT}")
