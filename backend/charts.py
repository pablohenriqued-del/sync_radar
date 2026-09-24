"""SVG chart injection — parses HTML tables, detects numeric columns and
prepends beautiful, brand-tinted SVG charts. Works both in-app (WebView)
and in the print/PDF (WeasyPrint) pipeline."""
from __future__ import annotations

import re
from html import unescape
from typing import Dict, List, Optional, Tuple

TABLE_RE = re.compile(r"<table>(.*?)</table>", re.DOTALL)
TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL)
TH_RE = re.compile(r"<th[^>]*>(.*?)</th>", re.DOTALL)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")


def _strip(text: str) -> str:
    return unescape(TAG_RE.sub("", text)).strip()


def _parse_number(raw: str) -> Optional[float]:
    """Portuguese-aware number parser. Handles:
    - "US$ 8,1 mi"     -> 8_100_000
    - "676.000"         -> 676_000
    - "US$ 45.000"      -> 45_000
    - "22%"             -> 22
    - "3,8"             -> 3.8
    - "1.234,56"        -> 1234.56
    Returns None if not parseable.
    """
    s = raw.strip()
    if not s:
        return None

    # Range like "2-5 dias" — not a single value
    if re.search(r"\d+\s*[-–]\s*\d+", s):
        return None

    mult = 1.0
    low = s.lower()
    if re.search(r"\b(bi|bilh[ãa]o|bilh[õo]es)\b", low):
        mult = 1_000_000_000
    elif re.search(r"\b(mi|milh[ãa]o|milh[õo]es|m)\b", low) and not re.search(r"\bmes\b", low):
        # only pick "M" as million when standalone (US$ 3M) — but tolerable
        mult = 1_000_000
    elif re.search(r"\b(mil|k)\b", low):
        mult = 1_000

    m = re.search(r"-?\d[\d\.,]*", s)
    if not m:
        return None
    num = m.group(0)

    if "," in num and "." in num:
        # PT format: dots are thousands, comma is decimal
        num = num.replace(".", "").replace(",", ".")
    elif "," in num:
        parts = num.split(",")
        if len(parts) == 2 and 0 < len(parts[1]) <= 2:
            num = num.replace(",", ".")
        else:
            num = num.replace(",", "")
    elif "." in num:
        parts = num.split(".")
        # Thousands separators when every non-first part is exactly 3 digits
        if len(parts) >= 2 and all(len(p) == 3 for p in parts[1:]):
            num = num.replace(".", "")

    try:
        return float(num) * mult
    except ValueError:
        return None


def _parse_table(block: str) -> Optional[Dict]:
    """Parse a table into headers + rows of cells."""
    rows = TR_RE.findall(block)
    if len(rows) < 2:
        return None

    # First row: headers (th)
    ths = TH_RE.findall(rows[0])
    if not ths:
        # Maybe headers are first row of td
        tds = TD_RE.findall(rows[0])
        if not tds:
            return None
        headers = [_strip(t) for t in tds]
        data_rows = rows[1:]
    else:
        headers = [_strip(t) for t in ths]
        data_rows = rows[1:]

    parsed: List[List[str]] = []
    for r in data_rows:
        cells = TD_RE.findall(r)
        if not cells:
            continue
        parsed.append([_strip(c) for c in cells])

    if not parsed:
        return None
    return {"headers": headers, "rows": parsed}


def _numeric_columns(rows: List[List[str]]) -> List[int]:
    """Return indices of columns that are ≥60% numeric across rows."""
    if not rows:
        return []
    n_cols = max(len(r) for r in rows)
    numeric_cols = []
    for c in range(n_cols):
        vals = 0
        numeric = 0
        for r in rows:
            if c < len(r):
                vals += 1
                if _parse_number(r[c]) is not None:
                    numeric += 1
        if vals >= 2 and numeric / vals >= 0.6:
            numeric_cols.append(c)
    return numeric_cols


def _looks_temporal(labels: List[str]) -> bool:
    """Detect Ano/Mês/Q/M0..M60/etc. time-series labels."""
    time_patterns = [
        r"^\s*ano\s*\d+",
        r"^\s*m\d+",
        r"^\s*q[1-4]",
        r"^\s*(jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)",
        r"20\d\d",
        r"^\s*(kickoff|payback|ga)\b",
    ]
    hits = 0
    for l in labels:
        low = l.lower()
        for p in time_patterns:
            if re.search(p, low):
                hits += 1
                break
    return len(labels) > 0 and hits / len(labels) >= 0.5


PALETTE = [
    "#FFFFFF",
    "rgba(255,255,255,0.55)",
    "rgba(255,255,255,0.35)",
]


def _fmt_short(v: float) -> str:
    a = abs(v)
    sign = "-" if v < 0 else ""
    if a >= 1_000_000_000:
        return f"{sign}{a/1_000_000_000:.1f}B"
    if a >= 1_000_000:
        return f"{sign}{a/1_000_000:.1f}M"
    if a >= 1_000:
        return f"{sign}{a/1_000:.1f}k"
    if a >= 100:
        return f"{sign}{a:.0f}"
    return f"{sign}{a:.1f}".rstrip("0").rstrip(".")


def _bar_chart_svg(
    labels: List[str],
    series: List[Tuple[str, List[float]]],
    accent: str,
) -> str:
    """Horizontal grouped bar chart. Wide brand-tinted."""
    n_rows = len(labels)
    n_series = len(series)
    row_h = 42 if n_series == 1 else 56
    top_pad = 30
    bottom_pad = 14
    left_pad = 240
    right_pad = 90
    chart_h = n_rows * row_h + top_pad + bottom_pad
    chart_w = 900

    # Truncate very long labels
    def _fit(l: str) -> str:
        l = l.strip()
        return l if len(l) <= 34 else l[:31] + "…"

    labels = [_fit(l) for l in labels]

    all_vals = [v for _, vs in series for v in vs]
    vmax = max(all_vals) if all_vals else 1
    vmin = min(0.0, min(all_vals) if all_vals else 0)
    span = max(vmax - vmin, 1e-9)
    plot_w = chart_w - left_pad - right_pad

    def x_of(v: float) -> float:
        return left_pad + (v - vmin) / span * plot_w

    x_zero = x_of(0)

    parts: List[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {chart_w} {chart_h}" '
        f'preserveAspectRatio="xMidYMid meet" role="img" '
        f'style="width:100%;height:auto;max-height:{chart_h}px;display:block;">'
    )
    parts.append(
        f'<defs><linearGradient id="barGrad" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{accent}" stop-opacity="0.9"/>'
        f'<stop offset="100%" stop-color="{accent}" stop-opacity="0.55"/>'
        f'</linearGradient></defs>'
    )
    # Baseline (zero) vertical
    parts.append(
        f'<line x1="{x_zero:.1f}" y1="{top_pad-4}" x2="{x_zero:.1f}" y2="{chart_h-bottom_pad+4}" '
        f'stroke="rgba(255,255,255,0.12)" stroke-width="1"/>'
    )

    for i, label in enumerate(labels):
        y_center = top_pad + i * row_h + row_h / 2
        # Label
        parts.append(
            f'<text x="{left_pad - 12:.1f}" y="{y_center + 4:.1f}" '
            f'text-anchor="end" fill="rgba(255,255,255,0.86)" '
            f'font-family="Inter,-apple-system,Segoe UI,sans-serif" '
            f'font-size="12" font-weight="600">{_escape(label)}</text>'
        )
        bar_area_h = row_h - 10
        for s_i, (_s_name, vs) in enumerate(series):
            v = vs[i] if i < len(vs) else 0.0
            band_h = bar_area_h / n_series
            y = top_pad + i * row_h + 5 + s_i * band_h
            h = band_h - 4
            x1 = min(x_zero, x_of(v))
            x2 = max(x_zero, x_of(v))
            w = max(x2 - x1, 2)
            fill = "url(#barGrad)" if s_i == 0 else PALETTE[min(s_i, len(PALETTE) - 1)]
            parts.append(
                f'<rect x="{x1:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                f'rx="3" ry="3" fill="{fill}"/>'
            )
            parts.append(
                f'<text x="{x2 + 6:.1f}" y="{y + h/2 + 4:.1f}" '
                f'fill="rgba(255,255,255,0.88)" '
                f'font-family="Inter,-apple-system,Segoe UI,sans-serif" '
                f'font-size="11" font-weight="700">{_fmt_short(v)}</text>'
            )

    # Legend if multi-series
    if n_series > 1:
        lx = left_pad
        ly = chart_h - 4
        pieces: List[str] = []
        for i, (name, _) in enumerate(series):
            fill = accent if i == 0 else PALETTE[min(i, len(PALETTE) - 1)]
            pieces.append(
                f'<g transform="translate({lx},{ly})">'
                f'<rect x="0" y="-8" width="12" height="8" rx="2" fill="{fill}"/>'
                f'<text x="18" y="-1" fill="rgba(255,255,255,0.68)" '
                f'font-family="Inter,-apple-system,Segoe UI,sans-serif" '
                f'font-size="10" font-weight="700" letter-spacing="0.8">'
                f'{_escape(name).upper()}</text>'
                f'</g>'
            )
            lx += 24 + max(50, 6 * len(name))
        parts.append("".join(pieces))

    parts.append("</svg>")
    return "".join(parts)


def _area_chart_svg(
    labels: List[str],
    series: List[Tuple[str, List[float]]],
    accent: str,
) -> str:
    """Multi-series area/line chart for temporal data."""
    n = len(labels)
    if n < 2:
        return ""
    chart_w = 820
    chart_h = 340
    top_pad = 30
    bottom_pad = 40
    left_pad = 60
    right_pad = 28
    plot_w = chart_w - left_pad - right_pad
    plot_h = chart_h - top_pad - bottom_pad

    all_vals = [v for _, vs in series for v in vs]
    vmax = max(all_vals) if all_vals else 1
    vmin = min(all_vals) if all_vals else 0
    if vmax == vmin:
        vmax = vmin + 1
    # Pad range 8% above and below
    span = vmax - vmin
    vmax += span * 0.12
    vmin -= span * 0.05
    span = vmax - vmin

    def x_of(i: int) -> float:
        return left_pad + i / max(n - 1, 1) * plot_w

    def y_of(v: float) -> float:
        return top_pad + (1 - (v - vmin) / span) * plot_h

    parts: List[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {chart_w} {chart_h}" '
        f'preserveAspectRatio="xMidYMid meet" role="img" '
        f'style="width:100%;height:auto;max-height:{chart_h}px;display:block;">'
    )
    parts.append(
        f'<defs><linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{accent}" stop-opacity="0.42"/>'
        f'<stop offset="100%" stop-color="{accent}" stop-opacity="0.02"/>'
        f'</linearGradient></defs>'
    )
    # Y grid lines
    for g in range(4):
        y = top_pad + g / 3 * plot_h
        v = vmax - g / 3 * span
        parts.append(
            f'<line x1="{left_pad}" y1="{y:.1f}" x2="{chart_w-right_pad}" '
            f'y2="{y:.1f}" stroke="rgba(255,255,255,0.06)" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left_pad-8}" y="{y+4:.1f}" text-anchor="end" '
            f'fill="rgba(255,255,255,0.42)" '
            f'font-family="Inter,-apple-system,Segoe UI,sans-serif" '
            f'font-size="10" font-weight="600">{_fmt_short(v)}</text>'
        )
    # Zero baseline
    if vmin < 0 < vmax:
        y = y_of(0)
        parts.append(
            f'<line x1="{left_pad}" y1="{y:.1f}" x2="{chart_w-right_pad}" '
            f'y2="{y:.1f}" stroke="rgba(255,255,255,0.22)" stroke-width="1" '
            f'stroke-dasharray="4 3"/>'
        )

    # Series
    colors_for_series = [accent, "#FFFFFF", "rgba(255,255,255,0.55)", "rgba(255,255,255,0.35)"]
    for s_i, (name, vs) in enumerate(series):
        color = colors_for_series[s_i % len(colors_for_series)]
        # Line path
        pts = [f"{x_of(i):.1f},{y_of(v):.1f}" for i, v in enumerate(vs)]
        if s_i == 0:
            # Area fill
            area = f"M{pts[0]} " + " L".join(pts[1:]) + \
                   f" L{x_of(n-1):.1f},{y_of(vmin):.1f} L{x_of(0):.1f},{y_of(vmin):.1f} Z"
            parts.append(f'<path d="{area}" fill="url(#areaGrad)"/>')
        dash = ' stroke-dasharray="4 3"' if s_i > 0 else ""
        parts.append(
            f'<polyline points="{" ".join(pts)}" fill="none" '
            f'stroke="{color}" stroke-width="{2.5 if s_i==0 else 1.6}" '
            f'stroke-linecap="round" stroke-linejoin="round"{dash}/>'
        )
        # Dots + value labels at last point
        for i, v in enumerate(vs):
            x = x_of(i); y = y_of(v)
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3.2 if s_i==0 else 2.2}" '
                f'fill="{color}" stroke="#030303" stroke-width="1.5"/>'
            )
        # Label of last value
        last_x = x_of(n - 1); last_y = y_of(vs[-1])
        parts.append(
            f'<text x="{last_x + 6:.1f}" y="{last_y + 3:.1f}" '
            f'fill="{color}" '
            f'font-family="Inter,-apple-system,Segoe UI,sans-serif" '
            f'font-size="11" font-weight="800">{_fmt_short(vs[-1])}</text>'
        )

    # X labels
    step = max(1, n // 10)
    for i, l in enumerate(labels):
        if i % step != 0 and i != n - 1:
            continue
        parts.append(
            f'<text x="{x_of(i):.1f}" y="{chart_h - bottom_pad + 22:.1f}" '
            f'text-anchor="middle" fill="rgba(255,255,255,0.55)" '
            f'font-family="Inter,-apple-system,Segoe UI,sans-serif" '
            f'font-size="10" font-weight="600">{_escape(l)[:12]}</text>'
        )

    # Legend
    if len(series) > 1:
        lx = left_pad
        ly = top_pad - 12
        pieces: List[str] = []
        for i, (name, _) in enumerate(series):
            color = colors_for_series[i % len(colors_for_series)]
            pieces.append(
                f'<g transform="translate({lx},{ly})">'
                f'<line x1="0" y1="0" x2="16" y2="0" stroke="{color}" stroke-width="2.5" '
                f'stroke-linecap="round"/>'
                f'<text x="22" y="4" fill="rgba(255,255,255,0.7)" '
                f'font-family="Inter,-apple-system,Segoe UI,sans-serif" '
                f'font-size="10" font-weight="700" letter-spacing="0.6">'
                f'{_escape(name).upper()}</text>'
                f'</g>'
            )
            lx += 40 + max(50, 6 * len(name))
        parts.append("".join(pieces))

    parts.append("</svg>")
    return "".join(parts)


def _escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def chartify_html(body_html: str, brand: Dict) -> str:
    """Post-process markdown-rendered HTML: for every <table> that has numeric
    columns, wrap it with a beautiful SVG chart figure."""
    accent = brand.get("accent", "#D91627")

    def replace(match: re.Match) -> str:
        table_html = match.group(0)
        inner = match.group(1)
        parsed = _parse_table(inner)
        if not parsed:
            return table_html

        headers = parsed["headers"]
        rows = parsed["rows"]
        num_cols = _numeric_columns(rows)
        if not num_cols:
            return table_html
        # Choose label column: prefer first non-numeric column
        label_col = 0
        for i in range(len(headers)):
            if i not in num_cols:
                label_col = i
                break

        labels = [r[label_col] if label_col < len(r) else "" for r in rows]
        # Clean bold markdown/asterisks from labels
        labels = [re.sub(r"\*+", "", l).strip() for l in labels]

        # Numeric series
        series: List[Tuple[str, List[float]]] = []
        for c in num_cols:
            if c == label_col:
                continue
            name = headers[c] if c < len(headers) else f"Série {c+1}"
            name = re.sub(r"\*+", "", name).strip()
            values: List[float] = []
            for r in rows:
                val = _parse_number(r[c]) if c < len(r) else None
                values.append(val if val is not None else 0.0)
            series.append((name, values))

        if not series:
            return table_html

        # Skip tiny tables that don't benefit from a chart
        if len(rows) < 2:
            return table_html

        # Skip when values span too many orders of magnitude (mixed units in
        # one column, e.g., "4 meses", "8.1×", "42M USD", "118%") — chart would
        # squash small bars to invisibility. Ratio > 500 → keep table only.
        first_vals = [abs(v) for v in series[0][1] if v]
        if first_vals:
            ratio = max(first_vals) / max(min(first_vals), 1e-9)
            if ratio > 500 and len(series) == 1:
                return table_html

        chart_kind = "area" if _looks_temporal(labels) and len(rows) >= 3 else "bar"
        # For grouped bars with many rows, still prefer bars
        try:
            if chart_kind == "area":
                svg = _area_chart_svg(labels, series, accent)
            else:
                svg = _bar_chart_svg(labels, series, accent)
        except Exception:
            return table_html

        if not svg:
            return table_html

        caption = ""
        if len(series) == 1:
            caption = headers[num_cols[0]] if num_cols[0] < len(headers) else ""
        else:
            caption = " · ".join([re.sub(r"\*+", "", n).strip() for n, _ in series])

        return (
            f'<figure class="chart-figure" data-kind="{chart_kind}">'
            f'<div class="chart-svg">{svg}</div>'
            f'<figcaption>{_escape(caption)[:120]}</figcaption>'
            f'</figure>{table_html}'
        )

    return TABLE_RE.sub(replace, body_html)


CHART_CSS = """
.chart-figure {
  margin: 32px 0 12px;
  padding: 24px 20px 18px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.005));
  page-break-inside: avoid;
  break-inside: avoid;
}
.chart-figure .chart-svg { width: 100%; }
.chart-figure figcaption {
  margin-top: 12px;
  color: var(--text-muted);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 1.4px;
  text-transform: uppercase;
  text-align: center;
}
.chart-figure + table {
  margin-top: 8px;
  font-size: 12.5px;
  opacity: 0.9;
}
@media print {
  .chart-figure { break-inside: avoid; page-break-inside: avoid; }
}
"""
