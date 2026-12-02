"""Baixa as capas oficiais de álbum de cada faixa do catálogo via iTunes Search
API (gratuita, sem chave). Substitui os JPGs genéricos no diretório
`static/covers/` e atualiza o `catalog.py` para apontar para os novos arquivos.

Uso: python3 fetch_official_covers.py
"""
from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
COVERS_DIR = HERE / "static" / "covers"
COVERS_DIR.mkdir(parents=True, exist_ok=True)
CATALOG_FILE = HERE / "catalog.py"

ITUNES_URL = "https://itunes.apple.com/search?term={q}&entity=song&limit=1&country={country}"

UA = "SyncRadar/1.0 (sync@sonymusic.com.br)"


def _norm(s: str) -> str:
    """Remove acentos e lowercase para matching."""
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).strip()


def _upgrade_art(url: str, size: int = 1000) -> str:
    """iTunes devolve 100x100. O endpoint deles aceita trocar por 600x600,
    1000x1000 etc. apenas substituindo o segmento `100x100bb.jpg`."""
    return re.sub(r"\d+x\d+bb\.jpg", f"{size}x{size}bb.jpg", url)


def _query(term: str, country: str = "BR") -> dict | None:
    url = ITUNES_URL.format(q=quote_plus(term), country=country)
    try:
        req = Request(url, headers={"User-Agent": UA})
        with urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode("utf-8"))
        return data
    except Exception as e:
        print(f"    iTunes error: {e}")
        return None


def _best_match(data: dict, title: str, artist: str) -> str | None:
    if not data or not data.get("results"):
        return None
    results = data["results"]
    tnorm = _norm(title)
    anorm = _norm(artist)

    def score(r: dict) -> int:
        tn = _norm(r.get("trackName", ""))
        an = _norm(r.get("artistName", ""))
        s = 0
        if tnorm and tnorm in tn:
            s += 5
        if anorm and anorm in an:
            s += 5
        if an == anorm:
            s += 3
        if tn == tnorm:
            s += 3
        return s

    results = sorted(results, key=score, reverse=True)
    best = results[0]
    if score(best) < 3:
        return None
    art = best.get("artworkUrl100") or best.get("artworkUrl60")
    if not art:
        return None
    return _upgrade_art(art, 1000)


def _download(url: str, dest: Path) -> bool:
    try:
        req = Request(url, headers={"User-Agent": UA})
        with urlopen(req, timeout=15) as r:
            data = r.read()
        if len(data) < 2000:
            return False
        dest.write_bytes(data)
        return True
    except Exception as e:
        print(f"    download error: {e}")
        return False


def _load_catalog() -> list[dict]:
    """Importa dinamicamente o catalog.py para pegar a lista de faixas."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("catalog", CATALOG_FILE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore
    return list(mod.CATALOG)


def _update_catalog_file(mapping: dict[str, str]) -> int:
    """Reescreve o catalog.py trocando a `artwork_url` dos track_ids presentes
    no `mapping` (track_id -> novo path relativo, ex.
    `/api/covers/official_trk_001.jpg`)."""
    text = CATALOG_FILE.read_text(encoding="utf-8")
    changed = 0
    # Padrão: "id": "trk_001", seguido mais abaixo por "artwork_url": "..."
    # Faz match por bloco de dict.
    def repl_block(m: re.Match) -> str:
        nonlocal changed
        block = m.group(0)
        id_m = re.search(r'"id"\s*:\s*"([^"]+)"', block)
        if not id_m:
            return block
        tid = id_m.group(1)
        if tid not in mapping:
            return block
        new_url = mapping[tid]
        new_block = re.sub(
            r'"artwork_url"\s*:\s*"[^"]+"',
            f'"artwork_url": "{new_url}"',
            block,
            count=1,
        )
        if new_block != block:
            changed += 1
        return new_block

    text = re.sub(r"\{[^{}]*\"id\"\s*:\s*\"trk_[^\"]+\"[^{}]*\}",
                  repl_block, text, flags=re.DOTALL)
    CATALOG_FILE.write_text(text, encoding="utf-8")
    return changed


def main():
    tracks = _load_catalog()
    print(f"Catalog: {len(tracks)} tracks")

    mapping: dict[str, str] = {}
    hits = 0
    miss: list[str] = []

    for i, t in enumerate(tracks, start=1):
        tid = t["id"]
        title = t["title"]
        artist = t["artist"]
        dest = COVERS_DIR / f"official_{tid}.jpg"

        if dest.exists() and dest.stat().st_size > 2000:
            mapping[tid] = f"/api/covers/official_{tid}.jpg"
            hits += 1
            continue

        print(f"[{i:03d}/{len(tracks)}] {artist} — {title}")

        found = None
        for country in ("BR", "US"):
            term = f"{artist} {title}"
            data = _query(term, country=country)
            art = _best_match(data, title, artist)
            if art:
                found = art
                break
            # tenta só pelo título se primeiro não achou
            data = _query(title, country=country)
            art = _best_match(data, title, artist)
            if art:
                found = art
                break
            time.sleep(0.15)

        if not found:
            print("    ✗ no match")
            miss.append(f"{tid} — {artist} — {title}")
            time.sleep(0.2)
            continue

        ok = _download(found, dest)
        if ok:
            mapping[tid] = f"/api/covers/official_{tid}.jpg"
            hits += 1
            print(f"    ✓ saved ({dest.stat().st_size // 1024} KB)")
        else:
            miss.append(f"{tid} — {artist} — {title}")
            print("    ✗ download failed")
        time.sleep(0.25)  # respeita rate-limit iTunes

    print()
    print(f"Hits:   {hits}/{len(tracks)}")
    print(f"Misses: {len(miss)}")
    if miss[:5]:
        print("Sample misses:")
        for m in miss[:10]:
            print("  -", m)

    # Atualiza catalog.py
    changed = _update_catalog_file(mapping)
    print(f"catalog.py: {changed} artwork_url(s) updated")

    # Salva lista de misses para debug
    (HERE / "cover_misses.txt").write_text("\n".join(miss), encoding="utf-8")


if __name__ == "__main__":
    main()
