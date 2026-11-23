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
    ("s01_open", "Sync Radar. O radar inteligente de sincronização musical que conecta briefings criativos ao catálogo da Sony Music em segundos — não em dias.", "Sync Radar · Sony Music"),
    ("s02_home", "Tudo começa no Radar. Um pipeline de um milhão e quatrocentos mil dólares. Cem faixas prontas para licenciar. Briefings urgentes em destaque.", "Radar · pipeline em tempo real"),
    ("s03_tiktok", "O Trend Radar monitora, em tempo real, as faixas que estão esquentando no TikTok — para o representante fazer o pitch antes da concorrência.", "Trend Radar · heating up"),
    ("s04_brands", "O catálogo é organizado por dezesseis categorias de marca. Automotivo. Moda. Luxo. Esportes. Cada faixa é marcada para o contexto certo.", "Match by brand"),
    ("s05_vibe", "O coração do aplicativo: Vibe Search. O representante descreve a cena em linguagem natural.", "Vibe Search · inteligência artificial"),
    ("s06_vibe_type", "Pôr do sol brasileiro, acústico, uplifting.", "Descreva a cena"),
    ("s07_vibe_ai", "O Claude analisa o catálogo inteiro e retorna os matches ranqueados. Vermelho Sol: noventa e quatro por cento de compatibilidade — com a razão exata do porquê funciona.", "AI match · 94%"),
    ("s08_track", "Cada faixa tem detalhes completos: waveform, corte automático na melhor região, duração, clearance.", "Track detail · auto-cut"),
    ("s09_calc", "A calculadora de licença estima o valor em tempo real por mídia, território e janela de uso.", "License calculator"),
    ("s10_clearance", "O Clearance Portal mostra o status jurídico de cada faixa: territórios liberados, samples pendentes, conflitos resolvidos.", "Clearance · direitos"),
    ("s11_briefings", "A caixa de briefings concentra todos os pedidos das agências: valor, urgência, cliente, prazo.", "Briefings · inbox"),
    ("s12_briefing", "Cada briefing abre com suas faixas sugeridas, prontas para votação.", "Briefing · Itaú Summer"),
    ("s13_room", "As Deal Rooms transformam a decisão em processo: as agências votam, e a Sony enxerga as métricas de reproduções e de curtidas em tempo real.", "Deal Rooms · voting live"),
    ("s14_pitch", "Com um toque, a inteligência artificial gera o e-mail de pitch para a agência — no tom certo, com os links prontos.", "Pitch email · 1 toque"),
    ("s15_docs", "Toda proposta vira documento executivo. Especificação técnica, comercial, mercado e planos.", "Docs · business case"),
    ("s16_chart", "As tabelas de retorno e indicadores viram gráficos vetoriais cinematográficos, embutidos dentro do PDF.", "SVG charts · no PDF"),
    ("s17_area", "Payback, receita incremental, projeções — tudo visualizado com a identidade visual da Sony.", "Pipeline forecast"),
    ("s18_studio", "O Brand Studio reposiciona qualquer apresentação para qualquer cliente. Escolha a cor, o fundo, o nome.", "Brand Studio"),
    ("s19_studio2", "Criamos uma skin da Netflix em três toques — e toda a apresentação é remarcada instantaneamente.", "Netflix · instant skin"),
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
            model="gpt-4o-mini-tts",
            voice="onyx",
            speed=1.02,
            response_format="mp3",
            instructions=(
                "Narrate in Brazilian Portuguese (português do Brasil). "
                "Voice: a warm, cinematic, confident Brazilian male narrator in his late 30s, "
                "like a premium Apple keynote or Netflix documentary opener. "
                "Pace: measured and deliberate, with small reverent pauses after key words. "
                "Tone: elevated, calm, inspired, with crisp 'r' and natural 'ão' pronunciation. "
                "Accent: natural Brazilian paulistano — never European Portuguese, never English accent on PT words. "
                "Pronounce 'sync' as 'sinc', 'TikTok' as 'tíqui-tóqui', 'briefing' as 'brífin'. "
                "Pronounce numbers in Portuguese: 'dois milhões', 'cento e trinta'. "
                "Emphasize emotion on brand words like Sony Music, Sync Radar, Vermelho Sol."
            ),
        )
        with open(out, "wb") as f:
            f.write(audio)
        print(f"ok {scene_id} ({len(audio)//1024}kb)")


asyncio.run(main())
print("DONE")
