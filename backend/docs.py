"""Docs module — HTML, PDF, and PPTX rendering with custom branding + live numbers."""
import re
from pathlib import Path
from typing import Dict, List, Optional

import markdown as md
from pptx import Presentation
from pptx.util import Inches, Pt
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
    },
    "comercial": {
        "file": DOCS_DIR / "spec_comercial.md",
        "title": "Especificação Comercial",
        "subtitle": "Business plan, ROI, payback e projeções financeiras",
        "kind": "business",
    },
    "mercado": {
        "file": DOCS_DIR / "spec_market.md",
        "title": "Market Opportunity",
        "subtitle": "Onde atacar com Sync Radar além da música — verticais, TAM e go-to-market",
        "kind": "market",
    },
    "precos": {
        "file": DOCS_DIR / "spec_pricing.md",
        "title": "Pricing & Plans",
        "subtitle": "Três planos, add-ons, unit economics e cenário de ROI",
        "kind": "pricing",
    },
}

# ---------------------------------------------------------------------------
# Branding — swap accent color, label and cover image for other majors
# ---------------------------------------------------------------------------
BRANDS: Dict[str, Dict] = {
    "sony": {
        "id": "sony",
        "label": "Sony Music",
        "tagline": "sync licensing intelligence",
        "accent": "#D91627",
        "accent_soft": "rgba(217, 22, 39, 0.16)",
        "surface": "#030303",
        "hero_image": "https://images.pexels.com/photos/14212135/pexels-photo-14212135.jpeg",
    },
    "universal": {
        "id": "universal",
        "label": "Universal Music Group",
        "tagline": "sync licensing intelligence",
        "accent": "#0066FF",
        "accent_soft": "rgba(0, 102, 255, 0.18)",
        "surface": "#020714",
        "hero_image": "https://images.pexels.com/photos/1032658/pexels-photo-1032658.jpeg",
    },
    "warner": {
        "id": "warner",
        "label": "Warner Music",
        "tagline": "sync licensing intelligence",
        "accent": "#00A99D",
        "accent_soft": "rgba(0, 169, 157, 0.18)",
        "surface": "#031316",
        "hero_image": "https://images.pexels.com/photos/1105666/pexels-photo-1105666.jpeg",
    },
    "bmg": {
        "id": "bmg",
        "label": "BMG",
        "tagline": "publishing intelligence",
        "accent": "#FF6B00",
        "accent_soft": "rgba(255, 107, 0, 0.18)",
        "surface": "#0f0803",
        "hero_image": "https://images.pexels.com/photos/1763067/pexels-photo-1763067.jpeg",
    },
}


def get_brand(brand_id: Optional[str]) -> Dict:
    return BRANDS.get((brand_id or "sony").lower(), BRANDS["sony"])


def list_brands() -> List[Dict]:
    return list(BRANDS.values())


# ---------------------------------------------------------------------------
# Live numbers — inject current dashboard KPIs into the commercial spec
# ---------------------------------------------------------------------------
def _fmt_usd(n: int) -> str:
    if n >= 1_000_000:
        return f"US$ {n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"US$ {n/1_000:.0f}k"
    return f"US$ {n}"


def build_live_ctx(dashboard: dict) -> Dict[str, str]:
    return {
        "LIVE_PIPELINE_USD": _fmt_usd(dashboard.get("pipeline_value_usd", 0)),
        "LIVE_BRIEFINGS": str(dashboard.get("total_briefings", 0)),
        "LIVE_URGENT": str(dashboard.get("urgent", 0)),
        "LIVE_IN_NEGOTIATION": str(dashboard.get("in_negotiation", 0)),
        "LIVE_WON_WEEK": str(dashboard.get("won_this_week", 0)),
        "LIVE_CATALOG_SIZE": str(dashboard.get("catalog_size", 0)),
        "LIVE_TIMESTAMP": dashboard.get("timestamp", ""),
    }


def _inject_live(text: str, ctx: Dict[str, str]) -> str:
    for k, v in ctx.items():
        text = text.replace("{{" + k + "}}", v)
    return text


def list_docs() -> List[Dict]:
    out = []
    for slug, meta in DOC_SLUGS.items():
        exists = meta["file"].exists()
        out.append({
            "slug": slug,
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "kind": meta["kind"],
            "available": exists,
            "html_url": f"/api/docs/{slug}",
            "pdf_url": f"/api/docs/{slug}.pdf",
            "pptx_url": f"/api/docs/{slug}.pptx",
        })
    return out


# ---------------------------------------------------------------------------
# HTML rendering
# ---------------------------------------------------------------------------
_CSS_TEMPLATE = """
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --surface: __SURFACE__;
  --surface-2: #121214;
  --surface-3: #1c1c1e;
  --border: #2c2c2e;
  --border-strong: #3a3a3c;
  --text: #ffffff;
  --text-secondary: #e5e5e7;
  --text-muted: #8e8e93;
  --brand: __ACCENT__;
  --brand-tint: __ACCENT_SOFT__;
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

/* ------- Full-bleed cover ---------- */
.cover {
  position: relative;
  min-height: 100vh;
  padding: 96px 48px 72px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  color: #fff;
  background: #010101;
}
.cover .bg {
  position: absolute; inset: 0;
  background-image: url('__HERO__');
  background-size: cover;
  background-position: center;
  opacity: 0.55;
  filter: saturate(1.15);
}
.cover .scrim {
  position: absolute; inset: 0;
  background:
    radial-gradient(at 100% 0%, var(--brand-tint), transparent 50%),
    linear-gradient(180deg, rgba(1,1,1,0.35) 0%, rgba(1,1,1,0.65) 50%, var(--surface) 100%);
}
.cover .inner { position: relative; z-index: 2; max-width: 720px; }
.cover .rule { width: 32px; height: 3px; background: var(--brand); margin-bottom: 20px; border-radius: 2px; }
.cover .logo-row {
  position: absolute; top: 48px; left: 48px;
  display: flex; align-items: center; gap: 10px;
  z-index: 2;
}
.cover .logo-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--brand); }
.cover .logo-label {
  color: #fff; font-size: 11px; font-weight: 800; letter-spacing: 2.4px; text-transform: uppercase;
}
.cover .logo-divider {
  width: 1px; height: 14px; background: rgba(255,255,255,0.25); margin: 0 4px;
}
.cover .logo-partner {
  color: #fff; font-family: 'Georgia', serif;
  font-size: 17px; font-weight: 900; letter-spacing: 4.5px;
}
.cover .doc-kind {
  color: var(--brand); font-size: 12px; font-weight: 800; letter-spacing: 3px;
  text-transform: uppercase; margin-bottom: 12px;
}
.cover h1 {
  font-family: 'Fraunces', Georgia, serif;
  font-size: 84px; line-height: 0.94; font-weight: 700;
  letter-spacing: -3px; margin: 0 0 16px;
}
.cover .tagline {
  color: #d9d9d9; font-size: 20px; max-width: 620px;
  margin: 0 0 24px; line-height: 1.4;
}
.cover .kv {
  display: flex; gap: 32px; margin-top: 28px; flex-wrap: wrap;
}
.cover .kv > div small {
  display: block; color: #a3a3a3; font-size: 10px; font-weight: 800;
  letter-spacing: 1.6px; text-transform: uppercase; margin-bottom: 4px;
}
.cover .kv > div strong {
  font-family: 'Fraunces', Georgia, serif;
  color: #fff; font-size: 22px; font-weight: 600; letter-spacing: -0.4px;
}

/* ------- Body ---------- */
.wrap { max-width: 820px; margin: 0 auto; padding: 72px 24px 96px; }

h1, h2, h3 {
  font-family: 'Fraunces', Georgia, serif;
  font-weight: 700; letter-spacing: -0.8px; color: var(--text);
}
h2 {
  font-size: 30px; margin-top: 56px; margin-bottom: 12px;
  padding-top: 24px; border-top: 1px solid var(--border);
}
h2:first-of-type { border-top: none; padding-top: 0; margin-top: 0; }
h3 { font-size: 20px; margin-top: 32px; margin-bottom: 10px; color: var(--text-secondary); }
p { margin: 0 0 16px; color: var(--text-secondary); }
strong { color: var(--text); font-weight: 700; }
em { color: var(--brand); font-style: normal; font-weight: 600; }
ul, ol { padding-left: 22px; color: var(--text-secondary); }
li { margin-bottom: 8px; }
li::marker { color: var(--brand); }
code {
  font-family: 'JetBrains Mono', 'SF Mono', Menlo, monospace;
  font-size: 13px; background: var(--surface-2); color: var(--brand);
  padding: 2px 6px; border-radius: 4px;
}
pre {
  background: var(--surface-2); border: 1px solid var(--border);
  border-radius: 12px; padding: 20px; overflow-x: auto; margin: 24px 0;
}
pre code { background: transparent; color: #e5e5e7; padding: 0; font-size: 12.5px; line-height: 1.6; }
table {
  width: 100%; border-collapse: separate; border-spacing: 0;
  margin: 24px 0; background: var(--surface-2); border: 1px solid var(--border);
  border-radius: 12px; overflow: hidden; font-size: 13.5px;
}
thead th {
  background: var(--surface-3); color: var(--text-muted);
  text-align: left; padding: 12px 16px; font-size: 10.5px; font-weight: 800;
  letter-spacing: 1.4px; text-transform: uppercase; border-bottom: 1px solid var(--border);
}
tbody td { padding: 12px 16px; border-bottom: 1px solid var(--border); color: var(--text-secondary); vertical-align: top; }
tbody tr:last-child td { border-bottom: none; }
tbody tr:nth-child(odd) { background: rgba(255,255,255,0.015); }
blockquote {
  border-left: 3px solid var(--brand); margin: 24px 0;
  padding: 8px 0 8px 20px; color: var(--text-muted); font-style: italic;
}
hr { border: none; height: 1px; background: var(--border); margin: 48px 0; }
.live-badge {
  display: inline-block;
  background: var(--brand-tint); color: var(--brand);
  padding: 4px 10px; border-radius: 999px;
  font-size: 10px; font-weight: 800; letter-spacing: 1.4px; text-transform: uppercase;
  margin-left: 8px;
}
.footer-note {
  margin-top: 96px; padding-top: 24px; border-top: 1px solid var(--border);
  color: var(--text-muted); font-size: 12px; text-align: center;
}
.footer-note strong { color: var(--brand); }

@page {
  size: A4; margin: 18mm 14mm; background: var(--surface);
}
@page :first { margin: 0; }
@media print {
  body { background: var(--surface); }
  .cover {
    min-height: 297mm; width: 210mm;
    padding: 40mm 28mm 32mm;
    break-after: page; page-break-after: always;
  }
  .cover h1 { font-size: 72pt; }
  .wrap { padding: 0; max-width: none; }
  h2 { break-before: page; padding-top: 0; border-top: none; }
  h2:first-of-type { break-before: auto; }
  table, pre, blockquote { break-inside: avoid; }
}
"""


def _build_css(brand: Dict) -> str:
    from charts import CHART_CSS
    return (
        _CSS_TEMPLATE.replace("__SURFACE__", brand["surface"])
        .replace("__ACCENT__", brand["accent"])
        .replace("__ACCENT_SOFT__", brand["accent_soft"])
        .replace("__HERO__", brand["hero_image"])
    ) + CHART_CSS


def _extract_title_and_body(md_text: str) -> tuple[str, str, str]:
    lines = md_text.splitlines()
    title = ""
    subtitle_lines: List[str] = []
    body_start = 0
    for i, l in enumerate(lines):
        if l.startswith("# "):
            title = l[2:].strip()
            body_start = i + 1
            break
    for i in range(body_start, len(lines)):
        line = lines[i].strip()
        if line.startswith("---") or line.startswith("## "):
            body_start = i + 1 if line.startswith("---") else i
            break
        if line:
            subtitle_lines.append(line)
    body = "\n".join(lines[body_start:])
    return title, "\n".join(subtitle_lines), body


def _load_md(slug: str, live_ctx: Optional[Dict[str, str]] = None) -> str:
    meta = DOC_SLUGS[slug]
    text = meta["file"].read_text(encoding="utf-8")
    if live_ctx:
        text = _inject_live(text, live_ctx)
    return text


def render_doc_html(
    slug: str,
    brand: Optional[Dict] = None,
    live_ctx: Optional[Dict[str, str]] = None,
) -> str:
    brand = brand or BRANDS["sony"]
    meta = DOC_SLUGS[slug]
    text = _load_md(slug, live_ctx)
    title, subtitle_block, body = _extract_title_and_body(text)

    kv_pairs = []
    for line in subtitle_block.splitlines():
        m = re.match(r"\*\*(.+?):\*\*\s*(.+)", line.strip())
        if m:
            kv_pairs.append((m.group(1).strip(), m.group(2).strip()))

    body_html = md.markdown(body, extensions=["tables", "fenced_code", "toc"])
    from charts import chartify_html
    body_html = chartify_html(body_html, brand)

    kv_html = ""
    if kv_pairs:
        cells = "\n".join(
            f'<div><small>{k}</small><strong>{v}</strong></div>' for k, v in kv_pairs
        )
        kv_html = f'<div class="kv">{cells}</div>'

    doc_kind_map = {
        "tech": "Technical Spec",
        "business": "Commercial Spec",
        "market": "Market Opportunity",
        "pricing": "Pricing & Plans",
    }
    doc_kind = doc_kind_map.get(meta["kind"], "Business Case")

    css = _build_css(brand)

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title} · {brand['label']}</title>
<style>{css}</style>
</head>
<body>
<section class="cover">
  <div class="bg"></div>
  <div class="scrim"></div>
  <div class="logo-row">
    <div class="logo-dot"></div>
    <div class="logo-label">SYNC RADAR</div>
    <div class="logo-divider"></div>
    <div class="logo-partner">{brand['label'].upper()}</div>
  </div>
  <div class="inner">
    <div class="rule"></div>
    <div class="doc-kind">{doc_kind.upper()}</div>
    <h1>{title}</h1>
    <p class="tagline">{meta['subtitle']}</p>
    {kv_html}
  </div>
</section>
<div class="wrap">
  {body_html}
  <div class="footer-note">
    <strong>Sync Radar</strong> · {brand['label']} · documento interno confidencial · Fev/2026
  </div>
</div>
</body>
</html>"""


def render_doc_pdf(
    slug: str,
    brand: Optional[Dict] = None,
    live_ctx: Optional[Dict[str, str]] = None,
) -> bytes:
    from weasyprint import HTML
    html = render_doc_html(slug, brand=brand, live_ctx=live_ctx)
    return HTML(string=html).write_pdf()


# ---------------------------------------------------------------------------
# PPTX rendering — hero cover + section slides + closing
# ---------------------------------------------------------------------------
def _hex_to_rgb(h: str) -> RGBColor:
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _paint_bg(slide, prs, color: RGBColor):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = color
    bg.line.fill.background()
    return bg


def _add_text(slide, x, y, w, h, text, size=18, color=None, bold=False, font="Inter", align=PP_ALIGN.LEFT):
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
    if color is not None:
        r.font.color.rgb = color
    return tb


def _hero_cover_slide(prs, meta: Dict, brand: Dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    surface = _hex_to_rgb(brand["surface"])
    accent = _hex_to_rgb(brand["accent"])
    _paint_bg(slide, prs, surface)

    # Full-width accent bar on top
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.28))
    bar.fill.solid(); bar.fill.fore_color.rgb = accent; bar.line.fill.background()

    # Dark red vignette (radar-image feel) — right block
    vignette = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(6.2), Inches(-3.0), Inches(10), Inches(10),
    )
    vignette.fill.solid(); vignette.fill.fore_color.rgb = accent; vignette.line.fill.background()
    vignette.fill.transparency = 0.7  # not directly supported; fallback: leave solid

    # Brand row
    dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), Inches(0.78), Inches(0.14), Inches(0.14))
    dot.fill.solid(); dot.fill.fore_color.rgb = accent; dot.line.fill.background()
    _add_text(slide, 0.95, 0.7, 2.4, 0.35, "SYNC RADAR",
              size=11, color=_hex_to_rgb("#FFFFFF"), bold=True)
    # divider bar
    divb = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(2.55), Inches(0.78), Inches(0.02), Inches(0.18))
    divb.fill.solid(); divb.fill.fore_color.rgb = _hex_to_rgb("#3a3a3c"); divb.line.fill.background()
    _add_text(slide, 2.7, 0.63, 4, 0.5, brand["label"].upper(),
              size=16, color=_hex_to_rgb("#FFFFFF"), bold=True, font="Georgia")

    # Small rule
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.75), Inches(2.4), Inches(0.5), Inches(0.05))
    rule.fill.solid(); rule.fill.fore_color.rgb = accent; rule.line.fill.background()

    doc_kind_map = {
        "tech": "TECHNICAL SPEC",
        "business": "COMMERCIAL SPEC",
        "market": "MARKET OPPORTUNITY",
        "pricing": "PRICING & PLANS",
    }
    doc_kind = doc_kind_map.get(meta["kind"], "BUSINESS CASE")
    _add_text(slide, 0.75, 2.55, 12, 0.35, doc_kind, size=12, color=accent, bold=True)

    _add_text(slide, 0.75, 3.0, 12.5, 2.4, meta["title"], size=68, color=_hex_to_rgb("#FFFFFF"),
              bold=True, font="Georgia")

    _add_text(slide, 0.75, 5.5, 11, 1.0, meta["subtitle"], size=18, color=_hex_to_rgb("#c9c9cd"))

    _add_text(slide, 0.75, 7.0, 12, 0.3,
              f"{brand['label']}  ·  Documento interno confidencial  ·  Fev / 2026",
              size=10, color=_hex_to_rgb("#8e8e93"))


def _section_slide(prs, section_title: str, bullets: List[str], slide_index: int, total: int, brand: Dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    surface = _hex_to_rgb(brand["surface"])
    accent = _hex_to_rgb(brand["accent"])
    _paint_bg(slide, prs, surface)

    _add_text(slide, 0.6, 0.4, 3, 0.4, f"{slide_index:02d} / {total:02d}",
              size=11, color=_hex_to_rgb("#8e8e93"), bold=True)
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(0.9), Inches(0.4), Inches(0.04))
    rule.fill.solid(); rule.fill.fore_color.rgb = accent; rule.line.fill.background()

    _add_text(slide, 0.6, 1.1, 12, 1.6, section_title, size=36,
              color=_hex_to_rgb("#FFFFFF"), bold=True, font="Georgia")

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(2.8), Inches(12), Inches(4.5))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, b in enumerate(bullets[:7]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        dot = p.add_run()
        dot.text = "●  "
        dot.font.name = "Inter"; dot.font.size = Pt(14); dot.font.color.rgb = accent
        r = p.add_run()
        r.text = b.strip()
        r.font.name = "Inter"; r.font.size = Pt(15); r.font.color.rgb = _hex_to_rgb("#e5e5e7")


def _closing_slide(prs, brand: Dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _paint_bg(slide, prs, _hex_to_rgb(brand["surface"]))
    _add_text(slide, 0.6, 3.0, 12, 1.5, "Sync Radar",
              size=68, color=_hex_to_rgb("#FFFFFF"), bold=True, font="Georgia", align=PP_ALIGN.CENTER)
    _add_text(slide, 0.6, 4.4, 12, 0.7, "Every catalog moment, found.",
              size=22, color=_hex_to_rgb(brand["accent"]), align=PP_ALIGN.CENTER)
    _add_text(slide, 0.6, 6.8, 12, 0.4, f"{brand['label']} · confidential",
              size=10, color=_hex_to_rgb("#8e8e93"), align=PP_ALIGN.CENTER)


def _parse_sections(md_text: str) -> List[tuple[str, List[str]]]:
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


def render_doc_pptx(
    slug: str,
    brand: Optional[Dict] = None,
    live_ctx: Optional[Dict[str, str]] = None,
) -> bytes:
    import io
    brand = brand or BRANDS["sony"]
    meta = DOC_SLUGS[slug]
    text = _load_md(slug, live_ctx)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    _hero_cover_slide(prs, meta, brand)

    sections = _parse_sections(text)
    total = min(len(sections), 12) + 2
    for i, (title, bullets) in enumerate(sections[:12], start=2):
        _section_slide(prs, title, bullets, i - 1, total - 1, brand)

    _closing_slide(prs, brand)

    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()
