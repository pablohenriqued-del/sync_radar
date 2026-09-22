"""Docs module — render spec markdown as beautiful HTML, PDF, and PPTX."""
import re
from pathlib import Path
from typing import Dict, List

import markdown as md
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

DOCS_DIR = Path(__file__).parent.parent / "memory"

DOC_SLUGS = {
    "tecnica": {
        "file": DOCS_DIR / "spec_tecnica.md",
        "title": "Especificação Técnica",
        "subtitle": "Arquitetura, stack, cronograma e custos de engenharia",
        "kind": "tech",
        "accent": "#D91627",
    },
    "comercial": {
        "file": DOCS_DIR / "spec_comercial.md",
        "title": "Especificação Comercial",
        "subtitle": "Business plan, ROI, payback e projeções financeiras",
        "kind": "business",
        "accent": "#D91627",
    },
}


def list_docs() -> List[Dict]:
    out = []
    for slug, meta in DOC_SLUGS.items():
        exists = meta["file"].exists()
        out.append({
            "slug": slug,
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "kind": meta["kind"],
            "accent": meta["accent"],
            "available": exists,
            "html_url": f"/api/docs/{slug}",
            "pdf_url": f"/api/docs/{slug}.pdf",
            "pptx_url": f"/api/docs/{slug}.pptx",
        })
    return out


# ---------------------------------------------------------------------------
# HTML rendering
# ---------------------------------------------------------------------------
_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --surface: #030303;
  --surface-2: #121212;
  --surface-3: #1c1c1e;
  --border: #2c2c2e;
  --border-strong: #3a3a3c;
  --text: #ffffff;
  --text-secondary: #e5e5e7;
  --text-muted: #8e8e93;
  --brand: #D91627;
  --brand-tint: rgba(217, 22, 39, 0.14);
  --success: #32d74b;
}

* { box-sizing: border-box; }
html, body {
  margin: 0; padding: 0;
  background: var(--surface);
  color: var(--text);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-size: 15px;
  line-height: 1.65;
}

.wrap { max-width: 820px; margin: 0 auto; padding: 48px 24px 96px; }

.hero {
  border: 1px solid var(--border);
  border-radius: 24px;
  padding: 40px;
  background:
    radial-gradient(at 100% 0%, rgba(217,22,39,0.18), transparent 45%),
    linear-gradient(180deg, #0e0e0f 0%, #050505 100%);
  margin-bottom: 48px;
}
.eyebrow {
  color: var(--brand);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 2.4px;
  text-transform: uppercase;
  margin-bottom: 8px;
}
.hero h1 {
  font-family: 'Fraunces', Georgia, serif;
  font-size: 48px;
  font-weight: 700;
  letter-spacing: -1.6px;
  line-height: 1.05;
  margin: 0 0 12px;
}
.hero .subtitle {
  color: var(--text-muted);
  font-size: 16px;
  max-width: 640px;
  margin: 0;
}
.hero .meta {
  display: flex; gap: 24px; margin-top: 24px;
  flex-wrap: wrap;
}
.hero .meta > div { min-width: 100px; }
.hero .meta small {
  display: block;
  color: var(--text-muted);
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 1.5px;
  text-transform: uppercase;
  margin-bottom: 4px;
}
.hero .meta strong {
  font-family: 'Fraunces', Georgia, serif;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.4px;
}

h1, h2, h3 {
  font-family: 'Fraunces', Georgia, serif;
  font-weight: 700;
  letter-spacing: -0.8px;
  color: var(--text);
}
h2 {
  font-size: 30px;
  margin-top: 56px;
  margin-bottom: 12px;
  padding-top: 24px;
  border-top: 1px solid var(--border);
}
h2:first-of-type { border-top: none; padding-top: 0; }
h3 {
  font-size: 20px;
  margin-top: 32px;
  margin-bottom: 10px;
  color: var(--text-secondary);
}
p { margin: 0 0 16px; color: var(--text-secondary); }
strong { color: var(--text); font-weight: 700; }
em { color: var(--brand); font-style: normal; font-weight: 600; }

ul, ol { padding-left: 22px; color: var(--text-secondary); }
li { margin-bottom: 8px; }
li::marker { color: var(--brand); }

code {
  font-family: 'JetBrains Mono', 'SF Mono', Menlo, monospace;
  font-size: 13px;
  background: var(--surface-2);
  color: #ff7080;
  padding: 2px 6px;
  border-radius: 4px;
}
pre {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  overflow-x: auto;
  margin: 24px 0;
}
pre code {
  background: transparent;
  color: #e5e5e7;
  padding: 0;
  font-size: 12.5px;
  line-height: 1.6;
}

table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  margin: 24px 0;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
  font-size: 13.5px;
}
thead th {
  background: var(--surface-3);
  color: var(--text-muted);
  text-align: left;
  padding: 12px 16px;
  font-size: 10.5px;
  font-weight: 800;
  letter-spacing: 1.4px;
  text-transform: uppercase;
  border-bottom: 1px solid var(--border);
}
tbody td {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border);
  color: var(--text-secondary);
  vertical-align: top;
}
tbody tr:last-child td { border-bottom: none; }
tbody tr:nth-child(odd) { background: rgba(255,255,255,0.015); }

blockquote {
  border-left: 3px solid var(--brand);
  margin: 24px 0;
  padding: 8px 0 8px 20px;
  color: var(--text-muted);
  font-style: italic;
}

hr {
  border: none;
  height: 1px;
  background: var(--border);
  margin: 48px 0;
}

.footer-note {
  margin-top: 96px;
  padding-top: 24px;
  border-top: 1px solid var(--border);
  color: var(--text-muted);
  font-size: 12px;
  text-align: center;
}
.footer-note strong { color: var(--brand); }

/* Print */
@page {
  size: A4;
  margin: 18mm 14mm;
  background: #030303;
}
@media print {
  body { background: #030303; }
  .wrap { padding: 0; max-width: none; }
  .hero { break-inside: avoid; }
  h2 { break-before: page; padding-top: 0; border-top: none; }
  h2:first-of-type { break-before: auto; }
  table, pre, blockquote { break-inside: avoid; }
}
"""


def _extract_title_and_body(md_text: str) -> tuple[str, str, str]:
    """Split off the first H1 (title) and any subtitle/version lines."""
    lines = md_text.splitlines()
    title = ""
    subtitle_lines: List[str] = []
    body_start = 0
    for i, l in enumerate(lines):
        if l.startswith("# "):
            title = l[2:].strip()
            body_start = i + 1
            break
    # collect metadata block until first --- or ##
    for i in range(body_start, len(lines)):
        line = lines[i].strip()
        if line.startswith("---") or line.startswith("## "):
            body_start = i + 1 if line.startswith("---") else i
            break
        if line:
            subtitle_lines.append(line)
    body = "\n".join(lines[body_start:])
    return title, "\n".join(subtitle_lines), body


def render_doc_html(slug: str) -> str:
    meta = DOC_SLUGS[slug]
    text = meta["file"].read_text(encoding="utf-8")
    title, subtitle_block, body = _extract_title_and_body(text)

    # parse metadata pairs like "**Autor:** ..."
    kv_pairs = []
    for line in subtitle_block.splitlines():
        m = re.match(r"\*\*(.+?):\*\*\s*(.+)", line.strip())
        if m:
            kv_pairs.append((m.group(1).strip(), m.group(2).strip()))

    body_html = md.markdown(body, extensions=["tables", "fenced_code", "toc"])

    meta_html = ""
    if kv_pairs:
        cells = "\n".join(
            f'<div><small>{k}</small><strong>{v}</strong></div>' for k, v in kv_pairs
        )
        meta_html = f'<div class="meta">{cells}</div>'

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title} · Sync Radar</title>
<style>{_CSS}</style>
</head>
<body>
<div class="wrap">
  <section class="hero">
    <div class="eyebrow">SYNC RADAR · SONY MUSIC</div>
    <h1>{title}</h1>
    <p class="subtitle">{meta['subtitle']}</p>
    {meta_html}
  </section>
  {body_html}
  <div class="footer-note">
    <strong>Sync Radar</strong> · Documento interno confidencial · Fev/2026
  </div>
</div>
</body>
</html>"""


def render_doc_pdf(slug: str) -> bytes:
    from weasyprint import HTML
    html = render_doc_html(slug)
    return HTML(string=html).write_pdf()


# ---------------------------------------------------------------------------
# PPTX rendering — executive summary slides from the markdown structure
# ---------------------------------------------------------------------------
_BG = RGBColor(0x03, 0x03, 0x03)
_SURFACE_2 = RGBColor(0x12, 0x12, 0x12)
_BRAND = RGBColor(0xD9, 0x16, 0x27)
_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
_MUTED = RGBColor(0x8E, 0x8E, 0x93)
_TEXT = RGBColor(0xE5, 0xE5, 0xE7)


def _paint_bg(slide, prs):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = _BG
    bg.line.fill.background()
    return bg


def _add_text(slide, x, y, w, h, text, size=18, color=_WHITE, bold=False, font="Inter", align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def _title_slide(prs, slug: str, meta: Dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    _paint_bg(slide, prs)

    # Red accent bar top-right
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(11.5), Inches(0), Inches(2), Inches(0.4))
    bar.fill.solid(); bar.fill.fore_color.rgb = _BRAND; bar.line.fill.background()

    _add_text(slide, 0.6, 0.6, 5, 0.4, "SYNC RADAR · SONY MUSIC", size=11, color=_BRAND, bold=True)
    _add_text(slide, 0.6, 2.6, 12, 1.6, meta["title"], size=54, color=_WHITE, bold=True, font="Georgia")
    _add_text(slide, 0.6, 4.4, 10, 1.2, meta["subtitle"], size=18, color=_MUTED)
    _add_text(slide, 0.6, 6.6, 12, 0.4, "Documento interno confidencial · Fev/2026", size=10, color=_MUTED)


def _section_slide(prs, section_title: str, bullets: List[str], slide_index: int, total: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _paint_bg(slide, prs)

    # Number & rule
    _add_text(slide, 0.6, 0.4, 3, 0.4, f"{slide_index:02d} / {total:02d}", size=11, color=_MUTED, bold=True)
    # top rule
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(0.9), Inches(0.4), Inches(0.04))
    rule.fill.solid(); rule.fill.fore_color.rgb = _BRAND; rule.line.fill.background()

    _add_text(slide, 0.6, 1.1, 12, 1.6, section_title, size=36, color=_WHITE, bold=True, font="Georgia")

    # bullets
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(2.8), Inches(12), Inches(4.5))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, b in enumerate(bullets[:7]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        # accent dot
        dot = p.add_run()
        dot.text = "●  "
        dot.font.name = "Inter"; dot.font.size = Pt(14); dot.font.color.rgb = _BRAND
        r = p.add_run()
        r.text = b.strip()
        r.font.name = "Inter"; r.font.size = Pt(15); r.font.color.rgb = _TEXT


def _closing_slide(prs, meta: Dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _paint_bg(slide, prs)
    _add_text(slide, 0.6, 3.2, 12, 1.5, "Sync Radar", size=64, color=_WHITE, bold=True, font="Georgia", align=PP_ALIGN.CENTER)
    _add_text(slide, 0.6, 4.4, 12, 0.7, "Every catalog moment, found.", size=20, color=_BRAND, align=PP_ALIGN.CENTER)
    _add_text(slide, 0.6, 6.8, 12, 0.4, "sync-radar · confidential", size=10, color=_MUTED, align=PP_ALIGN.CENTER)


def _parse_sections(md_text: str) -> List[tuple[str, List[str]]]:
    """Grab every H2 section and its top bullet points / first sentences."""
    lines = md_text.splitlines()
    sections: List[tuple[str, List[str]]] = []
    current_title = None
    current_body: List[str] = []
    for line in lines:
        if line.startswith("## "):
            if current_title:
                sections.append((current_title, current_body))
            current_title = re.sub(r"^##\s+\d+\.?\s*", "", line).strip()
            current_body = []
        elif current_title is not None:
            current_body.append(line)
    if current_title:
        sections.append((current_title, current_body))

    # For each section, extract short bullets/sentences
    result: List[tuple[str, List[str]]] = []
    for title, body in sections:
        bullets: List[str] = []
        for line in body:
            s = line.strip()
            if not s:
                continue
            if s.startswith("- ") or s.startswith("* "):
                bullets.append(_clean(s[2:]))
            elif s.startswith("|") or s.startswith("```") or s.startswith("###"):
                continue
            elif re.match(r"^\*\*.+\*\*\s*[—-]", s):
                bullets.append(_clean(s))
            elif s.endswith(":"):
                continue
            else:
                if len(bullets) < 5 and len(s) > 30 and not s.startswith("|"):
                    bullets.append(_clean(s))
            if len(bullets) >= 6:
                break
        if not bullets:
            bullets = [_clean(line) for line in body[:4] if line.strip()]
        result.append((title, bullets[:6]))
    return result


def _clean(s: str) -> str:
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\*(.+?)\*", r"\1", s)
    s = re.sub(r"`(.+?)`", r"\1", s)
    s = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", s)
    return s.strip()


def render_doc_pptx(slug: str) -> bytes:
    import io
    meta = DOC_SLUGS[slug]
    text = meta["file"].read_text(encoding="utf-8")

    prs = Presentation()
    prs.slide_width = Inches(13.333)  # widescreen 16:9
    prs.slide_height = Inches(7.5)

    _title_slide(prs, slug, meta)

    sections = _parse_sections(text)
    total = min(len(sections), 12) + 2  # cap slides
    for i, (title, bullets) in enumerate(sections[:12], start=2):
        _section_slide(prs, title, bullets, i - 1, total - 1)

    _closing_slide(prs, meta)

    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()
