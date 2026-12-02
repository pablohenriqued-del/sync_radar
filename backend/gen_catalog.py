"""Gerador do catálogo Sync Radar — roster STRITO Sony Music BR / Som Livre / Sony Int.

Produz 250 faixas BR (Sony Music BR + Som Livre) + 50 faixas internacionais (Sony Int).
Nenhum artista fora desta lista entra no catálogo — essa é a restrição principal.

Estratégia:
- 15 artistas Sony Music Brasil
- 13 artistas Som Livre
- 5 artistas internacionais Sony (Columbia / RCA / Epic)
- Para cada artista, uma carteira de títulos reais; os demais slots são
  nomeados de forma plausível sem inventar título para outros gravadores.

Tiers de preço (BRL):
- "Classic BR"        → R$ 180k - 280k (pré-1995, legado)
- "Hits atuais BR"    → R$ 120k - 220k (lançamentos 2015+)
- "Catálogo médio"    → R$ 70k  - 130k (entre eras)
- "Internacional"     → R$ 380k - 750k (Sony Int premium)

Saída: escreve /app/backend/catalog.py.
"""
from __future__ import annotations

import random
from pathlib import Path

random.seed(2026)


# -----------------------------------------------------------------------------
# ROSTER ESTRITO — nome, gênero, moods base, era referência, label, tier
# -----------------------------------------------------------------------------
SONY_BR = [
    ("Luan Santana",      "Sertanejo Pop",        ["romântico", "jovem", "verão", "balada"],       2018, "Sony Music", "hits-br"),
    ("Ludmilla",          "Funk / Pop",           ["poderoso", "urbano", "confiante", "festa"],    2020, "Sony Music", "hits-br"),
    ("Pedro Sampaio",     "Funk Pop",             ["festa", "verão", "dançante", "praia"],         2022, "Sony Music", "hits-br"),
    ("Zaynara",           "Piseiro / Pop",        ["jovem", "nordestino", "festa", "piseiro"],     2023, "Sony Music", "hits-br"),
    ("Raphaela Santos",   "Forró / Piseiro",      ["forró", "festa", "nordestino", "sanfona"],     2022, "Sony Music", "hits-br"),
    ("Panda",             "Trap / Rap",           ["urbano", "atitude", "trap", "noturno"],        2023, "Sony Music", "hits-br"),
    ("Capital Inicial",   "Rock Brasileiro",      ["energético", "80s", "nostálgico", "atemporal"], 1986, "Sony Music", "classic-br"),
    ("Gusttavo Lima",     "Sertanejo",            ["festa", "boteco", "cerveja", "modão"],         2019, "Sony Music", "hits-br"),
    ("Zé Vaqueiro",       "Piseiro / Forró",      ["nordestino", "sertão", "festa", "piseiro"],    2021, "Sony Music", "hits-br"),
    ("Roberto Carlos",    "MPB / Romântico",      ["romântico", "atemporal", "clássico", "elegante"], 1978, "Sony Music", "classic-br"),
    ("Dennis DJ",         "Funk / Eletrônico",    ["festa", "dançante", "verão", "euforia"],       2022, "Sony Music", "hits-br"),
    ("Luísa Sonza",       "Pop",                  ["jovem", "confiante", "pop urbano", "sensual"], 2022, "Sony Music", "hits-br"),
    ("Marina Sena",       "MPB Alternativa",      ["sensual", "intimista", "moderno", "feminino"], 2022, "Sony Music", "hits-br"),
    ("Baco Exu do Blues", "Rap / Soul",           ["urbano", "soul", "atitude", "noturno"],        2020, "Sony Music", "hits-br"),
    ("Pabllo Vittar",     "Pop Dance",            ["LGBTQ", "festa", "orgulho", "dançante"],       2017, "Sony Music", "hits-br"),
]

SOM_LIVRE = [
    ("Luan Pereira",         "Sertanejo Pop",        ["sofrência", "balada", "modão", "jovem"],      2023, "Som Livre", "hits-br"),
    ("Marília Mendonça",     "Sertanejo Feminino",   ["dor de cotovelo", "feminino", "verdade", "emoção"], 2017, "Som Livre", "classic-br"),
    ("Dilsinho",             "Pagode Novo",          ["romântico", "jovem", "swing", "boteco"],      2020, "Som Livre", "hits-br"),
    ("Zé Neto & Cristiano",  "Sertanejo",            ["festa", "emoção", "sofrência", "boteco"],     2021, "Som Livre", "hits-br"),
    ("Jota.pê",              "Soul / MPB Moderna",   ["soul", "poético", "intimista", "moderno"],    2023, "Som Livre", "hits-br"),
    ("Djavan",               "MPB",                  ["romântico", "brasileiro", "sofisticado", "elegante"], 1985, "Som Livre", "classic-br"),
    ("Melly",                "Pop / MPB",            ["intimista", "jovem", "elegante", "voz suave"], 2022, "Som Livre", "hits-br"),
    ("Bruna Black",          "R&B / Pop",            ["R&B", "sensual", "feminino", "contemporâneo"], 2023, "Som Livre", "hits-br"),
    ("Ayla & Julio Cesar",   "Sertanejo",            ["romântico", "moderno", "sertanejo"],          2024, "Som Livre", "hits-br"),
    ("Silva",                "Indie MPB",            ["sofisticado", "dreamy", "moderno", "intimista"], 2016, "Som Livre", "hits-br"),
    ("Maiara & Maraisa",     "Sertanejo Feminino",   ["festa", "empoderamento", "dor"],              2020, "Som Livre", "hits-br"),
    ("Israel & Rodolffo",    "Sertanejo",            ["festa", "boteco", "popular"],                 2021, "Som Livre", "hits-br"),
    ("Menos É Mais",         "Pagode Novo",          ["jovem", "festa", "amizade", "swing"],         2023, "Som Livre", "hits-br"),
]

SONY_INT = [
    ("Adele",         "Pop Soul",          ["poderoso", "dramático", "soul", "voz plena"],   2015, "Sony Music International (Columbia)", "international"),
    ("Beyoncé",       "Pop / R&B",         ["poderoso", "feminino", "dance", "icônico"],     2016, "Sony Music International (Columbia)", "international"),
    ("Harry Styles",  "Pop Rock",          ["moderno", "nostálgico", "elegante", "verão"],   2022, "Sony Music International (Columbia)", "international"),
    ("The Weeknd",    "Synthwave Pop",     ["80s", "noturno", "retrô", "cinemático"],        2020, "Sony Music International (XO/Republic via Sony pub)", "international"),
    ("Shakira",       "Latin Pop",         ["dançante", "latino", "feminino", "verão"],      2014, "Sony Music International (Sony Latin)", "international"),
]


# Real-song anchor titles per artist (used for the first tracks of each)
REAL_SONGS = {
    "Luan Santana": ["Eu, Você, O Mar e Ela", "Te Esperando", "Meteoro", "Chuva de Arroz", "Garotas Não Merecem Chorar", "Morena", "Sogrão Caprichou", "Vagabundo", "Escreve Aí"],
    "Ludmilla": ["Rainha da Favela", "Verdinha", "Maldivas", "Socadona", "Sou Má", "Rainha dos Gnomos", "Cheguei Pra Causar", "Jogo do Amor", "Cobra Venenosa"],
    "Pedro Sampaio": ["Dançarina", "Vai Lá Em Casa Hoje", "Chama Ela", "No Chão Novinha", "Galopa", "Tubarão Te Amo", "Sentadinha", "Pode Ficar"],
    "Zaynara": ["Sonha Comigo", "Me Leva Pro Alpendre", "Desafiando a Lua", "Chamego Bom", "Maré de Amor", "Cedo ou Tarde", "Fim de Tarde"],
    "Raphaela Santos": ["Nunca Aprendi a Te Perder", "Vulgo Cerveja", "Ciúme Instantâneo", "Bate o Pé", "Senta na Cara Dela", "Conta Pra Mim"],
    "Panda": ["Gang do Beck", "Favelado Brilhando", "Cruzeiro do Sul", "Ferrari Preta", "Noite em Alphaville", "Dinheiro na Mão"],
    "Capital Inicial": ["Natasha", "Fátima", "Primeiros Erros", "Música Urbana", "Veraneio Vascaína", "Que País É Este", "Independência", "À Sua Maneira"],
    "Gusttavo Lima": ["Zé do Caroço", "Balada Boa", "Bloqueado", "Milu", "Desejo Imortal", "Coração Bandido", "Bebi Tanto Que Chorei", "Cem Mil"],
    "Zé Vaqueiro": ["Letícia", "Facas", "Tem Café", "Saudade de Mim", "Sinto a Sua Falta", "Interior"],
    "Roberto Carlos": ["Emoções", "Como É Grande o Meu Amor por Você", "Detalhes", "Jesus Cristo", "A Montanha", "Lady Laura", "Outra Vez", "Amigo"],
    "Dennis DJ": ["Malokera", "Tá OK", "Rebola Novinha", "Faz Amor Como Ninguém", "Apaga a Luz", "Bum Bum Granada"],
    "Luísa Sonza": ["Chico", "Braba", "Cachorrinhas", "Café da Manhã", "Toma", "Modo Turbo", "Garupa", "Penhasco"],
    "Marina Sena": ["Por Supuesto", "Dano Sarrada", "Que Tal", "Me Toca", "Olho de Tigre", "Amar É Fome"],
    "Baco Exu do Blues": ["Bluesman", "Te Amo Disgraça", "Flamingos", "Kanye West da Bahia", "Me Desculpe Juliette", "Prazer, Baco"],
    "Pabllo Vittar": ["K.O.", "Corpo Sensual", "Combatchy", "Energia Sexual", "Seu Crime", "Buzina", "Zap Zum"],

    "Luan Pereira": ["Baby Me Atende", "Mal Feito", "Coração Cachorro", "Cidade Grande", "Erro Repetido", "Namora Comigo"],
    "Marília Mendonça": ["Infiel", "Eu Sei de Cor", "Graveto", "Supera", "Ciumeira", "Eu Quero É Rolar", "Esqueça-me Se For Capaz", "Todo Mundo Menos Você"],
    "Dilsinho": ["Péssimo Negócio", "Trovão", "Refém", "Pouco a Pouco", "Táxi", "Onde Está Você", "Pedaços"],
    "Zé Neto & Cristiano": ["Notificação Preferida", "Largado às Traças", "Olha Pra Ela", "Status Que Era Pra Ser Nosso", "Casa Que Era Pra Ser Nossa"],
    "Jota.pê": ["Pode Ser Que Não", "Do Meu Coração Nu", "Chuva", "Esperando Chover", "Flor", "Milhões"],
    "Djavan": ["Oceano", "Flor de Lis", "Faltando um Pedaço", "Pétala", "Lilás", "Samurai", "Capim", "Sina", "Açaí"],
    "Melly": ["Nas Nuvens", "Ghost", "Perto do Seu Lado", "Quando Você Passa", "Faz de Conta", "Imagina"],
    "Bruna Black": ["Camaleão", "Falsa Amizade", "Doses", "Entre Dentes", "Dor Fantasma", "Primeiro"],
    "Ayla & Julio Cesar": ["De Novo", "Será Meu", "Promessa"],
    "Silva": ["Castelos", "Fica", "Janeiro", "Para o Cafuné Se Tornar Carinho", "Cordilheira", "Encaixe Perfeito", "Observatório"],
    "Maiara & Maraisa": ["10%", "Medo Bobo", "No Dia do Seu Casamento", "Bengala e Crochê", "A Culpa É Dele"],
    "Israel & Rodolffo": ["Batom de Cereja", "Festinha de Rodeio", "Rotina de Hotel", "Tabacaria"],
    "Menos É Mais": ["Troca de Calçada", "Deixa Alagar", "Esquema Preferido", "Meu Pedaço de Pecado", "Cafuné na Nuca"],

    "Adele": ["Rolling in the Deep", "Hello", "Easy on Me", "Someone Like You", "Set Fire to the Rain", "When We Were Young", "Skyfall", "Chasing Pavements", "Hometown Glory"],
    "Beyoncé": ["Halo", "Formation", "Cuff It", "Love on Top", "Crazy in Love", "Single Ladies", "Drunk in Love", "7/11", "Alien Superstar"],
    "Harry Styles": ["As It Was", "Watermelon Sugar", "Adore You", "Sign of the Times", "Late Night Talking", "Golden", "Lights Up", "Satellite", "Music for a Sushi Restaurant"],
    "The Weeknd": ["Blinding Lights", "Starboy", "Save Your Tears", "Can't Feel My Face", "The Hills", "I Feel It Coming", "Out of Time", "Die for You", "Take My Breath"],
    "Shakira": ["Hips Don't Lie", "Waka Waka", "La Tortura", "Whenever Wherever", "Loca", "Chantaje", "Me Enamoré", "Objection (Tango)", "TQG"],
}


ARTWORKS = [
    # Concerts / stage
    "/api/covers/cover_91f21194aa92.jpg",
    "/api/covers/cover_57c71d4c9e16.jpg",
    "/api/covers/cover_63fbc37885a8.jpg",
    "/api/covers/cover_c29fd6f18d1f.jpg",
    "/api/covers/cover_6330e1759f24.jpg",
    "/api/covers/cover_c0d3897c256f.jpg",
    "/api/covers/cover_9a4d9c03a7af.jpg",
    "/api/covers/cover_33023ceb389b.jpg",
    "/api/covers/cover_c78e540b0c43.jpg",
    "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
    "/api/covers/cover_c93013f855ed.jpg",
    "/api/covers/cover_85afbcb5f7f4.jpg",
    "/api/covers/cover_f3f4af35270c.jpg",
    "/api/covers/cover_393467743ce9.jpg",
    "/api/covers/cover_037c3df64a78.jpg",
    "https://images.unsplash.com/photo-1419064642531-e575728395f2?w=800",
    "https://images.unsplash.com/photo-1487215078519-e21cc028cb29?w=800",
    "/api/covers/cover_30339622eff0.jpg",
    "https://images.unsplash.com/photo-1480714378408-67cf0d13bc1b?w=800",
    "/api/covers/cover_c7faa3b92a88.jpg",
    "/api/covers/cover_431c6737d688.jpg",
    "https://images.unsplash.com/photo-1540655037529-c23d9cad86c7?w=800",
    "/api/covers/cover_feb4908fb131.jpg",
    "/api/covers/cover_0cc64edc715c.jpg",
    "/api/covers/cover_cc9f8a49cabb.jpg",
    # Instruments / studio
    "/api/covers/cover_62cfeaa3e5cd.jpg",
    "https://images.unsplash.com/photo-1498036882173-b41c28a8ba34?w=800",
    "https://images.unsplash.com/photo-1514320291840-2e0a9bf2a9ae?w=800",
    "https://images.unsplash.com/photo-1483412468200-72182dbcad05?w=800",
    "/api/covers/cover_41c4a053d4b5.jpg",
    "/api/covers/cover_4c2360783280.jpg",
    "/api/covers/cover_3d8b12bf965e.jpg",
    "/api/covers/cover_b010533ba9ac.jpg",
    "/api/covers/cover_0190c57532bd.jpg",
    "/api/covers/cover_e051fdb1aaaf.jpg",
    "/api/covers/cover_a63f1daf36f8.jpg",
    "https://images.unsplash.com/photo-1484755560615-a4c64e778a6c?w=800",
    "/api/covers/cover_91f21194aa92.jpg",
    "https://images.unsplash.com/photo-1459749411175-04bf5292ceea?w=800",
    "/api/covers/cover_1bd0eb6bc553.jpg",
    # Urban / vibe
    "/api/covers/cover_393467743ce9.jpg",
    "/api/covers/cover_a251a8833e7a.jpg",
    "https://images.unsplash.com/photo-1540039155733-5bb30b53aa14?w=800",
    "/api/covers/cover_87b8b0e9df06.jpg",
    "/api/covers/cover_75eb4999842c.jpg",
    "/api/covers/cover_4ea52d1161ec.jpg",
    "/api/covers/cover_62cfeaa3e5cd.jpg",
    "/api/covers/cover_6330e1759f24.jpg",
    "/api/covers/cover_a978fe8c1492.jpg",
    "/api/covers/cover_b010533ba9ac.jpg",
    "/api/covers/cover_3b103e6094bd.jpg",
    "/api/covers/cover_04ad1aa1a516.jpg",
    "/api/covers/cover_1dcf891f1977.jpg",
    "/api/covers/cover_af68a0f0919a.jpg",
    "https://images.unsplash.com/photo-1544785349-c4a5301826fd?w=800",
    "/api/covers/cover_8ca47246030e.jpg",
    "https://images.unsplash.com/photo-1495201803240-71e5c44a2bed?w=800",
    "/api/covers/cover_66ed1e110825.jpg",
    "/api/covers/cover_d10611bd173e.jpg",
    "/api/covers/cover_dc022bb6edcc.jpg",
    "/api/covers/cover_9341a0c9cf31.jpg",
    "/api/covers/cover_9a4d9c03a7af.jpg",
    "/api/covers/cover_f85007938e17.jpg",
    "/api/covers/cover_05155af83e6a.jpg",
    "/api/covers/cover_bc83b3b6134d.jpg",
    "/api/covers/cover_ff62fd34ac21.jpg",
    "/api/covers/cover_65ead16e4e1c.jpg",
    "https://images.unsplash.com/photo-1452723312111-3a7d0db0e024?w=800",
    "https://images.unsplash.com/photo-1467810563316-b5476525c0f9?w=800",
    "/api/covers/cover_83c94c167ddf.jpg",
    "/api/covers/cover_1bd0eb6bc553.jpg",
    "/api/covers/cover_65ead16e4e1c.jpg",
    "/api/covers/cover_38efcd0d0e22.jpg",
    "/api/covers/cover_91f21194aa92.jpg",
    "/api/covers/cover_807a2fd10568.jpg",
    "/api/covers/cover_34ebb392ac2f.jpg",
    "https://images.unsplash.com/photo-1461696114087-397271a7aedc?w=800",
]

# Preview audio pool — SoundHelix CC-licensed instrumental samples. Known-
# reliable CDN; files 1-16 are each ~5MB and 240-280s long, so a 15-s cut
# starting at peak_moment_sec always fits inside the file.
PREVIEW_POOL = {
    "default":      "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3",
    "festa":        "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3",
    "romântico":    "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-3.mp3",
    "soul":         "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-4.mp3",
    "cinemático":   "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-5.mp3",
    "dançante":     "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-6.mp3",
    "intimista":    "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-7.mp3",
    "urbano":       "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-8.mp3",
    "poderoso":     "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-9.mp3",
    "noturno":      "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-10.mp3",
    "nordestino":   "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-11.mp3",
    "jovem":        "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-12.mp3",
    "clássico":     "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-13.mp3",
    "elegante":     "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-14.mp3",
    "sensual":      "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-15.mp3",
    "nostálgico":   "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-16.mp3",
}


MOOD_POOL = [
    "romântico", "melancólico", "alegre", "emocional", "poderoso", "intimista",
    "cinematográfico", "festa", "boteco", "praia", "carnaval", "jovem", "nostálgico",
    "contemporâneo", "elegante", "dançante", "urbano", "minimalista", "orgulho",
    "verão", "inverno", "cidade", "interior", "atemporal", "sensual", "swing",
]

BRAND_CATEGORIES_POOL = [
    "automotive", "fashion", "luxury", "food-beverage", "travel", "banking",
    "telecom", "streaming", "tech", "beauty", "sports", "family-kids",
    "sustainability", "retail", "pharma-health", "gaming", "film-trailer",
]


# -----------------------------------------------------------------------------
def pick_moods(artist_moods):
    base = list(artist_moods)
    extras = random.sample([m for m in MOOD_POOL if m not in base], 2)
    return base + extras


def gen_title(artist, idx):
    songs = REAL_SONGS.get(artist, [])
    if idx < len(songs):
        return songs[idx]
    stems_a = [
        "Noite", "Chuva", "Sol", "Verão", "Saudade", "Luz", "Amor", "Rio",
        "Boteco", "Viagem", "Alma", "Pôr do Sol", "Praia", "Fogo", "Coração",
        "Estrela", "Esperança", "Carnaval", "Interior", "Rua",
    ]
    stems_b = [
        "de Verão", "Carioca", "Nordestina", "do Sertão", "da Cidade",
        "Perdido", "Infinito", "Azul", "Dourado", "Sem Fim", "no Mar",
        "de Agosto", "de Outono", "no Asfalto", "na Madrugada",
    ]
    return f"{random.choice(stems_a)} {random.choice(stems_b)}"


def gen_price_brl(tier: str):
    """Pricing por tier — fees base realistas de sync licensing BR 2027.

    Esses são valores BASE (ponto zero: 6 meses · território Brasil · mídia digital · não-exclusivo).
    O valor final no quote é esse base × território × mídia × prazo × exclusividade.

    Referência de mercado:
    - International superstar (Adele, Beyoncé) em TV+digital 1 ano Brasil: R$ 1,2M - 3M
    - Hit atual BR (Luan Santana, Ludmilla) em TV+digital 1 ano: R$ 500k - 1,2M
    - Classic MPB (Roberto Carlos, Djavan) em TV+digital 1 ano: R$ 450k - 1M
    - Catálogo médio: R$ 220k - 500k
    """
    if tier == "international":
        base = random.randint(480_000, 1_150_000)
    elif tier == "classic-br":
        base = random.randint(300_000, 650_000)
    elif tier == "hits-br":
        base = random.randint(200_000, 480_000)
    else:
        base = random.randint(120_000, 240_000)
    # Jitter pequeno
    return base + random.randint(-8_000, 8_000)


def pick_preview(moods):
    for m in moods:
        if m in PREVIEW_POOL:
            return PREVIEW_POOL[m]
    return PREVIEW_POOL["default"]


def _artist_covers(artist_name: str, pool_size: int) -> list[int]:
    """Cada artista recebe 3 covers deterministicas — assim todas as faixas
    desse artista têm identidade visual coerente, mas 33 artistas × 3 = 99
    combinações diferentes no catálogo."""
    import hashlib
    h = hashlib.md5(artist_name.encode("utf-8")).digest()
    seeds = [h[0], h[1], h[2]]
    return [s % pool_size for s in seeds]


def gen_track(idx: int, artist_tuple, song_idx: int):
    artist, genre, moods, era_year, label, tier = artist_tuple
    title = gen_title(artist, song_idx)
    lo = max(1975, era_year - 6)
    hi = min(2026, era_year + 8)
    if hi <= lo:
        year = era_year
    else:
        year = random.randint(lo, hi)
    duration = random.randint(170, 260)
    bpm = random.randint(68, 135)
    energy = round(min(0.98, max(0.3, (bpm - 60) / 100 + random.uniform(-0.1, 0.1))), 2)
    key = random.choice(
        ["C maior", "G maior", "D maior", "A maior", "F maior", "E menor",
         "A menor", "D menor", "B menor", "F menor", "G menor"]
    )
    publisher = (
        "Sony Music Publishing (adm. internacional)"
        if tier == "international"
        else "Sony Music Publishing Brasil"
    )
    all_moods = pick_moods(moods)
    brand_cats = random.sample(BRAND_CATEGORIES_POOL, random.randint(2, 4))
    tiktok = random.randint(25, 95)
    reels = max(0, min(98, tiktok + random.randint(-15, 15)))
    yt = max(0, min(98, 70 + random.randint(-20, 25)))
    delta = random.choice(["+8%", "+14%", "+22%", "+34%", "+48%", "+62%", "+78%", "+94%"])

    sync_ok = random.random() > (0.15 if tier == "international" else 0.05)
    clearance = "clear" if sync_ok else "pending"
    if tier == "international":
        territories = ["mundial, exceto Brasil"] if random.random() < 0.3 else ["mundial"]
    else:
        territories = ["mundial"]

    peak = random.randint(32, 110)
    desc_bits = [
        f"{genre} com clima {', '.join(all_moods[:3])}",
        f"faixa de {artist}",
        f"pico aos {peak}s",
    ]
    description = ". ".join(desc_bits).capitalize() + "."

    cover_indices = _artist_covers(artist, len(ARTWORKS))
    artwork = ARTWORKS[cover_indices[song_idx % 3]]

    return {
        "id": f"trk_{idx:03d}",
        "title": title,
        "artist": artist,
        "year": year,
        "duration_sec": duration,
        "genre": genre,
        "mood": all_moods[:5],
        "energy": energy,
        "bpm": bpm,
        "key": key,
        "composers": [artist.split("&")[0].strip()],
        "publisher": publisher,
        "label": label,
        "tier": tier,
        "has_samples": False,
        "sample_info": None,
        "clearance_status": clearance,
        "territories_available": territories,
        "artwork_url": artwork,
        "preview_url": pick_preview(all_moods),
        "tiktok_score": tiktok,
        "reels_score": reels,
        "youtube_score": yt,
        "trending_delta": delta,
        "peak_moment_sec": peak,
        "description": description,
        "base_price_brl": gen_price_brl(tier),
        "brand_categories": brand_cats,
    }


def main():
    tracks = []
    idx = 1

    br_roster = SONY_BR + SOM_LIVRE
    # 250 tracks / 28 artistas ≈ 8.9 each. Distribuir com restos.
    per_br = 250 // len(br_roster)
    extras_br = 250 - per_br * len(br_roster)
    for a_i, art in enumerate(br_roster):
        n = per_br + (1 if a_i < extras_br else 0)
        for s in range(n):
            tracks.append(gen_track(idx, art, s))
            idx += 1

    # 50 internacionais / 5 artistas = 10 cada
    per_int = 50 // len(SONY_INT)
    extras_int = 50 - per_int * len(SONY_INT)
    for a_i, art in enumerate(SONY_INT):
        n = per_int + (1 if a_i < extras_int else 0)
        for s in range(n):
            tracks.append(gen_track(idx, art, s))
            idx += 1

    briefings = [
        {
            "id": "brf_001",
            "client": "Ogilvy São Paulo",
            "project": "Itaú — Campanha Verão 2026",
            "brief": "Caloroso, brasileiro, ensolarado, otimista. Corte de 30 segundos. Resposta até sexta.",
            "budget_brl": 950_000,
            "media": "TV + Digital",
            "territory": "Brasil",
            "duration_months": 6,
            "exclusivity": "não-exclusivo",
            "status": "urgente",
            "matched_tracks": ["trk_010", "trk_015", "trk_040"],
            "created_at": "2026-02-11T09:14:00",
        },
        {
            "id": "brf_002",
            "client": "AlmapBBDO",
            "project": "Bradesco — Dia das Mães",
            "brief": "Emoção, família, acolhimento, música acústica com corda e voz feminina. 60s + 15s.",
            "budget_brl": 1_200_000,
            "media": "TV + Digital",
            "territory": "Brasil",
            "duration_months": 4,
            "exclusivity": "não-exclusivo",
            "status": "em-negociação",
            "matched_tracks": ["trk_020", "trk_050", "trk_077"],
            "created_at": "2026-02-09T16:42:00",
        },
        {
            "id": "brf_003",
            "client": "Globo — Núcleo de Novelas",
            "project": "Trilha — Novela das 21h 'Mar de Promessas'",
            "brief": "Romântico, intenso, sertanejo feminino. Trilha principal + vinhetas.",
            "budget_brl": 1_800_000,
            "media": "TV aberta + Globoplay",
            "territory": "Brasil + Lusofonia",
            "duration_months": 10,
            "exclusivity": "exclusivo categoria novela",
            "status": "shortlist",
            "matched_tracks": ["trk_030", "trk_032", "trk_034"],
            "created_at": "2026-02-08T11:00:00",
        },
        {
            "id": "brf_004",
            "client": "Africa Creative",
            "project": "Natura — Dia dos Namorados",
            "brief": "Sensual, brasileiro, intimista, voz feminina. 30s.",
            "budget_brl": 720_000,
            "media": "Digital + Redes Sociais",
            "territory": "Brasil + LATAM",
            "duration_months": 3,
            "exclusivity": "não-exclusivo",
            "status": "urgente",
            "matched_tracks": ["trk_065", "trk_070", "trk_080"],
            "created_at": "2026-02-11T14:22:00",
        },
        {
            "id": "brf_005",
            "client": "DM9",
            "project": "Havaianas — Verão Praia",
            "brief": "Verão, praia, carioca, descontraído. 15s + 30s.",
            "budget_brl": 1_100_000,
            "media": "TV + OOH + Digital",
            "territory": "Mundial",
            "duration_months": 6,
            "exclusivity": "não-exclusivo",
            "status": "fechado",
            "matched_tracks": ["trk_045", "trk_090", "trk_100"],
            "created_at": "2026-02-06T10:00:00",
        },
        {
            "id": "brf_006",
            "client": "Suno United Creators",
            "project": "Netflix Brasil — Campanha Institucional",
            "brief": "Pop brasileiro, autoral, moderno, diversidade. 60s hero + 15s cuts.",
            "budget_brl": 2_400_000,
            "media": "Streaming + TV + Digital",
            "territory": "Brasil + LATAM",
            "duration_months": 8,
            "exclusivity": "exclusivo categoria streaming",
            "status": "em-negociação",
            "matched_tracks": ["trk_060", "trk_075", "trk_110"],
            "created_at": "2026-02-10T08:30:00",
        },
        {
            "id": "brf_007",
            "client": "WMcCann",
            "project": "Ambev — Estádio Brahma",
            "brief": "Festa, boteco, cerveja, pagode moderno. 30s.",
            "budget_brl": 1_350_000,
            "media": "TV + Estádios + Digital",
            "territory": "Brasil",
            "duration_months": 12,
            "exclusivity": "não-exclusivo",
            "status": "shortlist",
            "matched_tracks": ["trk_092", "trk_095", "trk_098"],
            "created_at": "2026-02-07T13:12:00",
        },
        {
            "id": "brf_008",
            "client": "FCB Brasil",
            "project": "Nestlé — Dia das Crianças",
            "brief": "Alegre, infantil, família, pop acústico. 60s.",
            "budget_brl": 680_000,
            "media": "TV + Digital",
            "territory": "Brasil",
            "duration_months": 3,
            "exclusivity": "não-exclusivo",
            "status": "urgente",
            "matched_tracks": ["trk_112", "trk_115", "trk_120"],
            "created_at": "2026-02-11T08:00:00",
        },
    ]

    multipliers = """
# Multiplicadores de território, mídia, duração e exclusividade (mercado BR).
TERRITORY_MULT = {
    "brasil": 1.0,
    "brasil-lusofonia": 1.15,
    "latam": 1.35,
    "mundial": 1.9,
    "regional-estadual": 0.35,
    "capital-unica": 0.2,
    # Aliases em inglês para compatibilidade
    "worldwide": 1.9,
    "latin-america": 1.35,
    "north-america": 1.6,
    "europe": 1.55,
    "asia-pacific": 1.5,
    "single-country": 0.6,
}

MEDIA_MULT = {
    "tv-aberta": 1.0,
    "tv-fechada": 0.7,
    "digital": 0.55,
    "redes-sociais": 0.4,
    "cinema": 1.3,
    "ooh": 0.6,
    "streaming": 0.9,
    "game": 0.7,
    "radio": 0.4,
    # Aliases em inglês
    "tv": 1.0,
    "social": 0.4,
    "in-store": 0.45,
}

DURATION_MULT = {
    3: 0.7,
    6: 1.0,
    12: 1.6,
    24: 2.4,
    60: 4.0,
}

EXCLUSIVITY_MULT = {
    "não-exclusivo": 1.0,
    "exclusivo-categoria": 1.8,
    "totalmente-exclusivo": 3.5,
    # Aliases em inglês
    "non-exclusive": 1.0,
    "category-exclusive": 1.8,
    "fully-exclusive": 3.5,
}


def get_track(track_id):
    for t in CATALOG:
        if t["id"] == track_id:
            return t
    return None
"""

    out = Path("/app/backend/catalog.py")
    with out.open("w") as f:
        f.write('"""Catálogo Sync Radar — gerado automaticamente.\n\n')
        f.write(f'Contém {len(tracks)} faixas: {250} nacionais + {50} internacionais.\n')
        f.write('Roster STRITO: 15 Sony Music BR + 13 Som Livre + 5 Sony Music International.\n"""\n\n')
        f.write("from typing import List, Dict\n\nCATALOG: List[Dict] = ")
        import pprint
        pprint.pprint(tracks, stream=f, width=120, sort_dicts=False)
        f.write("\n\nBRIEFINGS = ")
        pprint.pprint(briefings, stream=f, width=120, sort_dicts=False)
        f.write(multipliers)

    print(f"✓ {out}  {len(tracks)} tracks ({250} BR + {50} int)")


if __name__ == "__main__":
    main()
