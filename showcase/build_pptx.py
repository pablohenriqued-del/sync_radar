"""Generate the Sync Radar executive PPTX presentation in Portuguese.

Layout per slide:
- Pure black background with a subtle Sony-red bloom top-right
- Left half: feature screenshot with soft drop shadow
- Right half: eyebrow (section · counter), big title, 3-4 bullets, brand footer
- Brand mark top-left (red dot + SYNC RADAR + SONY MUSIC)
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

SHOTS = Path("/app/showcase/shots")
OUT = Path("/app/backend/static/sync_radar_showcase.pptx")
OUT.parent.mkdir(parents=True, exist_ok=True)

# 16:9 widescreen
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

RED = RGBColor(0xD9, 0x16, 0x27)      # Sony Music red
RED_SOFT = RGBColor(0x5A, 0x08, 0x10)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xE5, 0xE5, 0xE7)
MUTED = RGBColor(0xA0, 0xA0, 0xA5)
DARK = RGBColor(0x05, 0x05, 0x05)
SURF = RGBColor(0x0A, 0x0A, 0x0B)
BORDER = RGBColor(0x1C, 0x1C, 0x1E)


def no_border(shape):
    shape.line.fill.background()


def solid(shape, color: RGBColor):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color


def add_text(
    slide, x, y, w, h, text, *,
    size=14, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
    font_name="Helvetica Neue", spacing=0.0, anchor=MSO_ANCHOR.TOP,
):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    tf.text = ""
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    if spacing:
        r.font.name = font_name
    return tb, p


def add_background(slide):
    """Dark base + subtle red radial bloom top-right (approx. with overlapping ellipses)."""
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    no_border(bg)
    solid(bg, DARK)

    # Bloom: overlapping semi-transparent reds in the top-right
    # python-pptx doesn't expose alpha easily on fill, so we approximate with a
    # red rounded blob of dark red with no border — looks like a glow.
    blob = slide.shapes.add_shape(MSO_SHAPE.OVAL,
        Inches(9.0), Inches(-2.0), Inches(7), Inches(5))
    no_border(blob)
    solid(blob, RED_SOFT)
    blob.shadow.inherit = False

    # Thin top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
        0, 0, SLIDE_W, Inches(0.05))
    no_border(bar)
    solid(bar, RED)


def add_brand_mark(slide):
    """Top-left brand mark: red dot + SYNC RADAR + SONY MUSIC."""
    dot = slide.shapes.add_shape(MSO_SHAPE.OVAL,
        Inches(0.65), Inches(0.52), Inches(0.14), Inches(0.14))
    no_border(dot); solid(dot, RED)
    add_text(slide, Inches(0.90), Inches(0.42), Inches(4), Inches(0.3),
             "SYNC RADAR", size=11, bold=True, color=WHITE)
    add_text(slide, Inches(0.90), Inches(0.68), Inches(4), Inches(0.3),
             "SONY MUSIC", size=9, bold=True, color=MUTED)


def add_counter(slide, idx, total):
    add_text(slide, Inches(11.8), Inches(0.48), Inches(1.3), Inches(0.3),
             f"{idx:02d} / {total:02d}", size=10, bold=True, color=LIGHT,
             align=PP_ALIGN.RIGHT)


def add_footer(slide):
    add_text(slide, 0, Inches(7.1), SLIDE_W, Inches(0.3),
             "SYNC RADAR  ·  BUSINESS CASE  ·  SONY MUSIC",
             size=8, bold=True, color=MUTED, align=PP_ALIGN.CENTER)


def add_image_card(slide, image_path, left, top, w, h, radius=0.18):
    """Add image with a subtle 'device' card feel: shadow panel + image."""
    # Shadow panel (slightly larger behind)
    pad = Inches(0.06)
    shadow = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
        left - pad, top - pad + Inches(0.1),
        w + pad * 2, h + pad * 2)
    shadow.adjustments[0] = radius
    no_border(shadow)
    solid(shadow, RGBColor(0x00, 0x00, 0x00))
    # The accent stripe on the left
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
        left - Inches(0.08), top, Inches(0.04), h)
    no_border(stripe); solid(stripe, RED)
    # The actual image
    pic = slide.shapes.add_picture(str(image_path), left, top, width=w, height=h)
    return pic


def add_eyebrow(slide, x, y, w, text):
    """Red eyebrow with accent dashes on both sides."""
    add_text(slide, x, y, w, Inches(0.35), text,
             size=11, bold=True, color=RED, spacing=2.0)
    # left dash
    dl = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
        x, y + Inches(0.15), Inches(0.25), Inches(0.03))
    no_border(dl); solid(dl, RED)


def add_title(slide, x, y, w, h, text):
    add_text(slide, x, y, w, h, text,
             size=40, bold=True, color=WHITE)


def add_bullets(slide, x, y, w, h, bullets):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(12)
        p.line_spacing = 1.25
        # red dot
        r1 = p.add_run()
        r1.text = "•  "
        r1.font.size = Pt(16); r1.font.bold = True; r1.font.color.rgb = RED
        r2 = p.add_run()
        r2.text = b
        r2.font.size = Pt(15)
        r2.font.color.rgb = LIGHT
        r2.font.name = "Helvetica Neue"


# ---------------------------------------------------------------------------
# Slides content (PT-BR)
# ---------------------------------------------------------------------------
SLIDES = [
    # (shot, eyebrow, title, bullets, right_aligned_image?)
    dict(
        shot="01_home.png",
        eyebrow="ABERTURA",
        title="Sync Radar.\nCada momento do catálogo,\nencontrado.",
        bullets=[
            "O radar inteligente de sincronização musical da Sony Music.",
            "Conecta briefings criativos ao catálogo em segundos — não em dias.",
            "Uma ferramenta nativa iOS e Android, construída para o time comercial global.",
        ],
        hero=True,
    ),
    dict(
        shot="01_home.png",
        eyebrow="HOME · RADAR",
        title="Pipeline em tempo real",
        bullets=[
            "Visão imediata do funil: US$ 1,4 milhão em sync em andamento.",
            "Cem faixas prontas para licenciar, taggeadas por vibe, BPM e key.",
            "Briefings urgentes em destaque com deadlines e valores.",
            "Atalhos rápidos para Clearance, Docs e Business Case.",
        ],
    ),
    dict(
        shot="01b_home_scroll.png",
        eyebrow="TREND RADAR",
        title="Faixas esquentando no TikTok",
        bullets=[
            "Monitora em tempo real quais faixas do catálogo estão viralizando.",
            "Permite ao rep antecipar o pitch antes da concorrência chegar.",
            "Score de 'heat' atualizado por região e por nicho de audiência.",
        ],
    ),
    dict(
        shot="10_brands.png",
        eyebrow="BRAND MATCH",
        title="16 categorias de marca",
        bullets=[
            "Catálogo organizado por contexto comercial, não só gênero musical.",
            "Automotivo, moda, luxo, esportes, tech, beleza, fast food, streaming…",
            "Cada faixa recebe múltiplas tags de marca para combinar com qualquer briefing.",
            "Reduz em 70% o tempo de curadoria manual pelo rep.",
        ],
    ),
    dict(
        shot="02_vibe_empty.png",
        eyebrow="VIBE SEARCH · IA",
        title="Descreva a cena.\nA IA encontra a trilha.",
        bullets=[
            "Coração do app: busca por linguagem natural, não por palavras-chave.",
            "O rep digita o mood da cena, da marca ou do briefing.",
            "A IA entende contexto, emoção e referências culturais brasileiras.",
            "Powered by Claude 5 Sonnet via Emergent LLM Key.",
        ],
    ),
    dict(
        shot="02b_vibe_typed.png",
        eyebrow="VIBE SEARCH · PROMPT",
        title="\"Pôr do sol brasileiro,\nacústico, uplifting.\"",
        bullets=[
            "Exemplo real de prompt de um rep para a campanha Itaú Summer 2026.",
            "A IA não procura palavras literais — procura a vibe correspondente no catálogo.",
            "Funciona em português, inglês e espanhol sem perda de qualidade.",
        ],
    ),
    dict(
        shot="02c_vibe_results.png",
        eyebrow="VIBE SEARCH · RESULTADOS IA",
        title="94% match em 8 segundos",
        bullets=[
            "Vermelho Sol · Marília Mendonça: 94% de compatibilidade semântica.",
            "A IA retorna o motivo exato de cada match — explicabilidade total.",
            "Resultados ranqueados por fit, não por popularidade.",
            "Rep passa direto para pitch, calculadora ou Deal Room.",
        ],
    ),
    dict(
        shot="03_track.png",
        eyebrow="TRACK DETAIL · AUTO-CUT",
        title="Waveform e corte automático",
        bullets=[
            "Tela completa de cada faixa: waveform, BPM, duração e tags.",
            "Corte automático sugere o trecho de 15 ou 30 segundos mais forte.",
            "Preview direto no app — sem sair para outra ferramenta.",
            "Status de clearance e territórios já visíveis na mesma tela.",
        ],
    ),
    dict(
        shot="13_calc.png",
        eyebrow="LICENSE CALCULATOR",
        title="Fee calculado em tempo real",
        bullets=[
            "Calculadora de licença integrada a cada faixa do catálogo.",
            "Valor estimado por mídia, território, janela de uso e exclusividade.",
            "Simula cenários de TV, digital, OOH e sync global em segundos.",
            "Gera o número que vai direto para o pitch e para o deck comercial.",
        ],
    ),
    dict(
        shot="04_clearance.png",
        eyebrow="CLEARANCE PORTAL",
        title="Direitos, sem surpresas",
        bullets=[
            "Status jurídico de cada faixa em tempo real.",
            "Territórios liberados, bloqueados ou pendentes — já destacados.",
            "Samples, co-publishers e conflitos identificados automaticamente.",
            "O rep sabe exatamente o que pode vender antes de prometer para a agência.",
        ],
    ),
    dict(
        shot="05_briefings.png",
        eyebrow="BRIEFINGS INBOX",
        title="Todos os pedidos num só lugar",
        bullets=[
            "Caixa centralizada com todos os briefings das agências.",
            "Valor, cliente, urgência, prazo — organizados por prioridade.",
            "Integra diretamente com Gmail e Resend para alertas.",
            "Nenhum briefing cai em caixa de email esquecida.",
        ],
    ),
    dict(
        shot="05b_briefing_detail.png",
        eyebrow="BRIEFING · ITAÚ SUMMER",
        title="Faixas sugeridas pela IA",
        bullets=[
            "Cada briefing abre com as três melhores faixas já pré-selecionadas.",
            "A IA cruza o mood, o cliente e o histórico de syncs aprovados.",
            "Um clique leva o rep direto para a Deal Room daquele briefing.",
        ],
    ),
    dict(
        shot="06_deal_room.png",
        eyebrow="DEAL ROOMS",
        title="Decisão como processo, não email",
        bullets=[
            "Sala virtual onde a agência vota entre as faixas sugeridas.",
            "Sony vê em tempo real: quantos plays, quantos 'love', quantos 'pass'.",
            "Guest Mode permite acesso da agência sem criar conta.",
            "Analytics completo: quem viu, quando votou, qual trecho ouviu mais.",
        ],
    ),
    dict(
        shot="12_pitch.png",
        eyebrow="AI PITCH EMAIL",
        title="E-mail de pitch em 1 toque",
        bullets=[
            "A IA gera o email de pitch completo para a agência em segundos.",
            "Tom adaptado ao cliente, menção à vibe, link da faixa e do deck.",
            "Rep só revisa e dispara — não começa mais do zero.",
            "Reduz tempo de resposta a briefings de 2 dias para 2 horas.",
        ],
    ),
    dict(
        shot="07_docs_index.png",
        eyebrow="DOCS · BUSINESS CASE",
        title="Especificações executivas",
        bullets=[
            "Quatro documentos gerados dinamicamente: Técnica, Comercial, Mercado e Preços.",
            "Visualização nativa no app em HTML, com typography de alta qualidade.",
            "Export instantâneo em PDF (WeasyPrint) e PPTX (python-pptx).",
            "Base de conhecimento para qualquer board review, investor update ou RFP.",
        ],
    ),
    dict(
        shot="11b_doc_chart1.png",
        eyebrow="SVG CHARTS · NO PDF",
        title="Gráficos vetoriais nativos",
        bullets=[
            "Cada tabela de ROI, OPEX, KPI ou pipeline vira gráfico SVG cinematográfico.",
            "Renderização direta no PDF — nunca imagens rasterizadas.",
            "Parser PT-BR entende 'US$ 8,1 mi' ou '676.000' automaticamente.",
            "36+ charts gerados por documento, 100% com a identidade da marca.",
        ],
    ),
    dict(
        shot="11d_doc_area.png",
        eyebrow="FORECAST · 3 ANOS",
        title="Payback, receita, projeções",
        bullets=[
            "Gráfico de área multi-série para visualizar a curva financeira.",
            "Deal velocity + expansão de catálogo + redução de custo somados ao total.",
            "Payback em 4 meses, NPV de US$ 42 milhões em 3 anos.",
            "Formatação herda automaticamente a brand skin ativa.",
        ],
    ),
    dict(
        shot="08_studio.png",
        eyebrow="BRAND STUDIO",
        title="Qualquer deck, qualquer marca",
        bullets=[
            "Ferramenta visual para criar skins customizadas em minutos.",
            "Nome, cor hex, capa, tagline — 12 swatches + input livre.",
            "Preview ao vivo mostra como vai ficar o documento final.",
            "Suporta Sony, Universal, Warner, BMG + ilimitadas brands customizadas.",
        ],
    ),
    dict(
        shot="08b_studio_filled.png",
        eyebrow="NETFLIX · SKIN INSTANTÂNEA",
        title="3 toques para rebrand total",
        bullets=[
            "Nome da marca, cor de acento, capa da escolha — e pronto.",
            "Todos os 4 documentos passam a renderizar na identidade da nova marca.",
            "PDF, PPTX e preview in-app atualizados em tempo real.",
            "Vendedor da Sony customiza o deck antes de cada reunião com a agência.",
        ],
    ),
    dict(
        shot="01_home.png",
        eyebrow="ENCERRAMENTO",
        title="Every catalog moment,\nfound.",
        bullets=[
            "Sync Radar é a diferença entre reagir a um briefing e antecipá-lo.",
            "Construído nativamente para iOS e Android, com SDK 58 e React Native 0.88.",
            "100% integrado com o catálogo e com o workflow comercial da Sony Music.",
            "Pronto para escalar para Universal, Warner, BMG e qualquer outra editora.",
        ],
        hero=True,
    ),
]


def build_slide(prs, idx, total, data):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    add_background(slide)
    add_brand_mark(slide)
    add_counter(slide, idx, total)
    add_footer(slide)

    shot_path = SHOTS / data["shot"]
    if not shot_path.exists():
        shot_path = SHOTS / "01_home.png"

    hero = data.get("hero", False)
    if hero:
        # Hero layout: small image on the right, big message on the left
        add_image_card(
            slide, shot_path,
            left=Inches(8.4), top=Inches(1.5),
            w=Inches(3.0), h=Inches(5.0),
        )
        add_eyebrow(slide, Inches(0.9), Inches(1.6), Inches(6), data["eyebrow"])
        add_title(slide, Inches(0.9), Inches(2.1), Inches(7.2), Inches(2.6), data["title"])
        add_bullets(slide, Inches(0.9), Inches(4.8), Inches(7.0), Inches(2.0), data["bullets"])
    else:
        # Standard layout: image on the left, content on the right
        # The phone screenshots are 780x1688 (phone-shaped)
        is_wide = "11" in data["shot"]  # doc chart shots
        if is_wide:
            add_image_card(
                slide, shot_path,
                left=Inches(0.75), top=Inches(1.4),
                w=Inches(6.0), h=Inches(5.0),
            )
        else:
            add_image_card(
                slide, shot_path,
                left=Inches(1.3), top=Inches(1.2),
                w=Inches(2.7), h=Inches(5.8),
            )

        right_x = Inches(5.8 if not is_wide else 7.2)
        right_w = Inches(7.0 if not is_wide else 5.6)
        add_eyebrow(slide, right_x, Inches(1.5), right_w, data["eyebrow"])
        add_title(slide, right_x, Inches(2.0), right_w, Inches(1.8), data["title"])
        add_bullets(slide, right_x, Inches(4.0), right_w, Inches(2.8), data["bullets"])


def main():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    total = len(SLIDES)
    for i, data in enumerate(SLIDES, 1):
        build_slide(prs, i, total, data)

    prs.save(str(OUT))
    size_kb = OUT.stat().st_size / 1024
    print(f"✓ {OUT}  ({size_kb:.0f} KB, {total} slides)")


if __name__ == "__main__":
    main()
