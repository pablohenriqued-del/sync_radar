"""Para tracks que não têm capa oficial baixada (porque o título é fictício do
gerador de catálogo), busca uma capa alternativa do MESMO ARTISTA no iTunes
usando entity=album. Assim cada faixa fica com uma arte real do artista,
mesmo que não seja o single específico.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
COVERS_DIR = HERE / "static" / "covers"
CATALOG_FILE = HERE / "catalog.py"
MISSES_FILE = HERE / "cover_misses.txt"

UA = "SyncRadar/1.0 (sync@sonymusic.com.br)"
ARTIST_ALBUM_URL = "https://itunes.apple.com/search?term={q}&entity=album&limit=5&country={c}"


def upgrade_art(url: str, size: int = 1000) -> str:
    return re.sub(r"\d+x\d+bb\.jpg", f"{size}x{size}bb.jpg", url)


def query_album(artist: str) -> str | None:
    for country in ("BR", "US"):
        url = ARTIST_ALBUM_URL.format(q=quote_plus(artist), c=country)
        try:
            req = Request(url, headers={"User-Agent": UA})
            with urlopen(req, timeout=12) as r:
                data = json.loads(r.read().decode("utf-8"))
        except Exception as e:
            print(f"    iTunes error [{country}]: {e}")
            time.sleep(1.0)
            continue
        for item in data.get("results", []):
            an = item.get("artistName", "")
            if artist.split()[0].lower() in an.lower() or artist.lower() in an.lower():
                art = item.get("artworkUrl100") or item.get("artworkUrl60")
                if art:
                    return upgrade_art(art, 1000)
        time.sleep(0.4)
    return None


def download(url: str, dest: Path) -> bool:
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


def main() -> None:
    misses_raw = MISSES_FILE.read_text(encoding="utf-8").strip().splitlines()
    # Formato: "trk_015 — Ludmilla — Rainha dos Gnomos"
    by_artist: dict[str, list[str]] = {}
    for line in misses_raw:
        parts = line.split(" — ")
        if len(parts) < 3:
            continue
        tid, artist, _ = parts[0].strip(), parts[1].strip(), parts[2].strip()
        by_artist.setdefault(artist, []).append(tid)

    # Para cada artista, baixa uma capa de álbum e aplica a todos os tracks
    artist_art: dict[str, bytes] = {}
    for artist, tids in by_artist.items():
        print(f"[{artist}] {len(tids)} missing tracks")
        art_url = query_album(artist)
        if not art_url:
            print(f"    ✗ nothing for {artist}")
            continue
        # Baixa UMA vez e salva para todos os tracks desse artista
        tmp = COVERS_DIR / f"_artist_{re.sub(r'[^a-z0-9]', '_', artist.lower())}.jpg"
        if not tmp.exists() or tmp.stat().st_size < 2000:
            ok = download(art_url, tmp)
            if not ok:
                print(f"    ✗ download failed for {artist}")
                continue
        data = tmp.read_bytes()
        for tid in tids:
            dest = COVERS_DIR / f"official_{tid}.jpg"
            dest.write_bytes(data)
            print(f"    → {tid} ({len(data) // 1024} KB)")
        time.sleep(0.3)

    print()
    print("Done. Run update_catalog_covers.py next.")


if __name__ == "__main__":
    main()
