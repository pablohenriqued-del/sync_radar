"""Atualiza o catalog.py para apontar as artwork_url para as capas oficiais
baixadas via fetch_official_covers.py (arquivos `official_<track_id>.jpg`).

Faz um pass linha-a-linha para evitar problemas com regex em dicts
multi-linha / single-quote do catálogo.
"""
from pathlib import Path
import re

HERE = Path(__file__).parent
COVERS_DIR = HERE / "static" / "covers"
CATALOG_FILE = HERE / "catalog.py"


def main() -> None:
    lines = CATALOG_FILE.read_text(encoding="utf-8").splitlines(keepends=True)
    current_id: str | None = None
    out_lines: list[str] = []
    changed = 0

    id_re = re.compile(r"'id'\s*:\s*'(trk_[^']+)'")
    art_re = re.compile(r"('artwork_url'\s*:\s*')([^']+)(')")

    for ln in lines:
        m_id = id_re.search(ln)
        if m_id:
            current_id = m_id.group(1)

        m_art = art_re.search(ln)
        if m_art and current_id:
            dest = COVERS_DIR / f"official_{current_id}.jpg"
            if dest.exists() and dest.stat().st_size > 2000:
                new_url = f"/api/covers/official_{current_id}.jpg"
                if m_art.group(2) != new_url:
                    ln = art_re.sub(lambda mm: f"{mm.group(1)}{new_url}{mm.group(3)}", ln)
                    changed += 1

        out_lines.append(ln)

    CATALOG_FILE.write_text("".join(out_lines), encoding="utf-8")
    print(f"catalog.py: {changed} artwork_url(s) updated")


if __name__ == "__main__":
    main()
