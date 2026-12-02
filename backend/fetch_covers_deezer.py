"""Baixa capas oficiais via Deezer API para as faixas que o iTunes não cobriu.

Deezer é gratuito, sem chave e tem o catálogo completo de artistas Sony/Som
Livre no Brasil. Usamos a busca por `track:"..." artist:"..."` e caímos para
busca ampla por artista + top albums caso o track não exista.
"""
from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
COVERS_DIR = HERE / "static" / "covers"
COVERS_DIR.mkdir(parents=True, exist_ok=True)
CATALOG_FILE = HERE / "catalog.py"

UA = "SyncRadar/1.0 (sync@sonymusic.com.br)"


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).strip()


def _get(url: str) -> dict | None:
    try:
        req = Request(url, headers={"User-Agent": UA})
        with urlopen(req, timeout=12) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"    deezer error: {e}")
        return None


def _best_cover(cover: dict | None) -> str | None:
    if not cover:
        return None
    for k in ("cover_xl", "cover_big", "cover_medium", "cover"):
        if cover.get(k):
            return cover[k]
    return None


def _search_track(artist: str, title: str) -> str | None:
    q = f'artist:"{artist}" track:"{title}"'
    data = _get(f"https://api.deezer.com/search?q={quote(q)}&limit=5")
    if not data or not data.get("data"):
        # fallback: busca livre
        data = _get(f"https://api.deezer.com/search?q={quote(f'{artist} {title}')}&limit=5")
    if not data or not data.get("data"):
        return None
    anorm = _norm(artist)
    tnorm = _norm(title)
    best = None
    best_score = -1
    for t in data["data"]:
        an = _norm(t.get("artist", {}).get("name", ""))
        tn = _norm(t.get("title", ""))
        s = 0
        if anorm and anorm in an:
            s += 5
        if an == anorm:
            s += 3
        if tnorm and tnorm in tn:
            s += 5
        if tn == tnorm:
            s += 3
        if s > best_score:
            best_score = s
            best = t
    if best and best_score >= 3:
        return _best_cover(best.get("album"))
    return None


def _top_album_cover(artist: str) -> str | None:
    """Fallback: top track do artista."""
    data = _get(f"https://api.deezer.com/search/artist?q={quote(artist)}&limit=1")
    if not data or not data.get("data"):
        return None
    artist_id = data["data"][0]["id"]
    top = _get(f"https://api.deezer.com/artist/{artist_id}/top?limit=1")
    if not top or not top.get("data"):
        return None
    return _best_cover(top["data"][0].get("album"))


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
    import importlib.util
    spec = importlib.util.spec_from_file_location("catalog", CATALOG_FILE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore
    return list(mod.CATALOG)


def main() -> None:
    tracks = _load_catalog()
    hits = 0
    skipped = 0
    misses: list[str] = []

    # Cache de top album por artista
    artist_cache: dict[str, str | None] = {}

    for i, t in enumerate(tracks, start=1):
        tid = t["id"]
        title = t["title"]
        artist = t["artist"]
        dest = COVERS_DIR / f"official_{tid}.jpg"

        if dest.exists() and dest.stat().st_size > 2000:
            skipped += 1
            continue

        print(f"[{i:03d}/{len(tracks)}] {artist} — {title}")

        cover = _search_track(artist, title)
        if not cover:
            # usa cache ou pega top album do artista
            if artist not in artist_cache:
                artist_cache[artist] = _top_album_cover(artist)
                time.sleep(0.25)
            cover = artist_cache[artist]

        if not cover:
            print("    ✗ no cover")
            misses.append(f"{tid} — {artist} — {title}")
            continue

        if _download(cover, dest):
            hits += 1
            print(f"    ✓ saved ({dest.stat().st_size // 1024} KB)")
        else:
            misses.append(f"{tid} — {artist} — {title}")
            print("    ✗ failed")
        time.sleep(0.15)

    print()
    print(f"Skipped (já tinha): {skipped}")
    print(f"New hits:           {hits}")
    print(f"Misses:             {len(misses)}")
    (HERE / "cover_misses_deezer.txt").write_text("\n".join(misses), encoding="utf-8")


if __name__ == "__main__":
    main()
