"""Generate narration audio (PT-BR) for the Sync Radar executive showcase."""
import asyncio
import os
from dotenv import load_dotenv
from emergentintegrations.llm.openai import OpenAITextToSpeech

load_dotenv("/app/backend/.env")

AUDIO_DIR = "/app/showcase/audio"
os.makedirs(AUDIO_DIR, exist_ok=True)

# Scenes — (id, narration PT-BR, caption shown on screen)
SCENES = [
    ("s01_open", "Sync Radar. O radar inteligente de sync licensing que conecta briefings criativos ao catálogo da Sony Music em segundos, não em dias.", "Sync Radar · Sony Music"),
    ("s02_home", "Tudo começa no Radar. Pipeline de um milhão e quatrocentos mil dólares, cem faixas prontas para licenciar, briefings urgentes em destaque.", "Radar · pipeline em tempo real"),
    ("s03_tiktok", "Monitoramos faixas aquecendo no TikTok em tempo real, para o rep pitchar antes da concorrência.", "Trend Radar · heating up"),
    ("s04_brands", "O catálogo é organizado por dezesseis categorias de marca. Automotivo, moda, luxo, esportes — cada faixa tagueada para o contexto certo.", "Match by brand"),
    ("s05_vibe", "O coração do app: Vibe Search. O rep descreve a cena em linguagem natural.", "Vibe Search · IA"),
    ("s06_vibe_type", "Por do sol brasileiro, acústico, uplifting.", "Descreva a cena"),
    ("s07_vibe_ai", "Claude analisa o catálogo inteiro e traz os matches ranqueados. Vermelho Sol, noventa e quatro por cento de match, com a razão exata do porquê funciona.", "AI match · 94%"),
    ("s08_track", "Cada faixa tem detalhes completos: waveform, auto-corte na melhor região, duração, clearance.", "Track detail · auto-cut"),
    ("s09_calc", "Calculadora de licença estima a fee em tempo real por mídia, território e janela.", "License calculator"),
    ("s10_clearance", "O Clearance Portal mostra status jurídico de cada faixa: territórios liberados, samples pendentes, conflitos resolvidos.", "Clearance · direitos"),
    ("s11_briefings", "A caixa de briefings concentra todos os pedidos de agência: valor, urgência, cliente, deadline.", "Briefings · inbox"),
    ("s12_briefing", "Cada briefing abre com suas faixas sugeridas, prontas para votação.", "Briefing · Itaú Summer"),
    ("s13_room", "Deal Rooms transformam a decisão em processo: agências votam, o Sony vê analytics de plays e de amor em tempo real.", "Deal Rooms · voting live"),
    ("s14_pitch", "Com um toque, a IA gera o email de pitch pra agência, no tom certo, com os links prontos.", "Pitch email · 1 tap"),
    ("s15_docs", "Toda proposta vira documento executivo. Especificação técnica, comercial, mercado e planos.", "Docs · business case"),
    ("s16_chart", "As tabelas de ROI e KPIs viram gráficos SVG cinematográficos, embutidos no PDF.", "SVG charts · in PDF"),
    ("s17_area", "Payback, receita incremental, projeções — tudo visualizado com a identidade Sony.", "Pipeline forecast"),
    ("s18_studio", "O Brand Studio reposiciona qualquer deck pra qualquer cliente. Escolha a cor, o cover, o nome.", "Brand Studio"),
    ("s19_studio2", "Criamos uma skin Netflix em três toques, e todo o deck rebranda instantaneamente.", "Netflix · instant skin"),
    ("s20_close", "Sync Radar. Cada momento do catálogo, encontrado. Sony Music.", "Every catalog moment, found."),
]


async def main():
    tts = OpenAITextToSpeech(api_key=os.getenv("EMERGENT_LLM_KEY"))
    for scene_id, text, _caption in SCENES:
        out = os.path.join(AUDIO_DIR, f"{scene_id}.mp3")
        if os.path.exists(out) and os.path.getsize(out) > 2000:
            print(f"skip {scene_id}")
            continue
        audio = await tts.generate_speech(
            text=text,
            model="tts-1-hd",
            voice="onyx",
            speed=1.0,
            response_format="mp3",
        )
        with open(out, "wb") as f:
            f.write(audio)
        print(f"ok {scene_id} ({len(audio)//1024}kb)")


asyncio.run(main())
print("DONE")
