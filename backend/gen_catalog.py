"""Generate the expanded Sync Radar catalog.

Produces 250 Brazilian tracks + 50 international tracks (Sony Music artists only,
no Warner/Universal/EMI legacy).

Strategy:
- Hand-curated roster of ~55 real Sony Music Brasil artists with their core genres
  and representative songs. Each artist contributes 2-8 tracks (some extras created
  from the artist's typical repertoire to reach the target count).
- 50 international Sony Music (Columbia, RCA, Epic, Arista) artists.

Output: writes /app/backend/catalog.py in place.
"""
from __future__ import annotations

import random
from pathlib import Path

random.seed(2026)

# -----------------------------------------------------------------------------
# Real Sony Music Brasil roster — artist, primary genre, typical moods, era hint
# -----------------------------------------------------------------------------
BR_ARTISTS = [
    # ---------- Sertanejo (biggest slice) ----------
    ("Chitãozinho & Xororó", "Sertanejo Clássico", ["atemporal", "popular", "karaokê", "emoção"], 1990),
    ("Daniel", "Sertanejo Romântico", ["romântico", "clássico", "melódico"], 1998),
    ("Zé Ramalho", "Sertanejo Nordestino", ["poético", "místico", "nordestino", "forte"], 1988),
    ("Gusttavo Lima", "Sertanejo", ["festa", "boteco", "cerveja", "modão"], 2019),
    ("Henrique & Juliano", "Sertanejo Universitário", ["emoção", "família", "popular", "intenso"], 2022),
    ("Jorge & Mateus", "Sertanejo Universitário", ["romântico", "jovem", "balada"], 2020),
    ("Marília Mendonça", "Sertanejo Feminino", ["dor de cotovelo", "feminino", "verdade", "emoção"], 2017),
    ("Maiara & Maraisa", "Sertanejo Feminino", ["festa", "empoderamento", "dor"], 2020),
    ("Zé Neto & Cristiano", "Sertanejo", ["festa", "emoção", "sofrência"], 2021),
    ("Victor & Leo", "Sertanejo Melódico", ["romântico", "família", "emoção", "interior"], 2010),
    ("Michel Teló", "Sertanejo Pop", ["dançante", "festa", "popular"], 2012),
    ("Luan Santana", "Sertanejo Pop", ["romântico", "jovem", "verão", "praia"], 2018),
    ("Paula Fernandes", "Sertanejo Feminino", ["natureza", "poético", "pacato", "voz suave"], 2011),
    ("César Menotti & Fabiano", "Sertanejo", ["modão", "clássico", "simples"], 2005),
    ("Marcos & Belutti", "Sertanejo Universitário", ["festa", "amizade", "balada"], 2015),
    ("Munhoz & Mariano", "Sertanejo Universitário", ["festa", "boteco", "popular"], 2013),
    ("Fernando & Sorocaba", "Sertanejo", ["sofrência", "balada", "amizade"], 2014),
    ("Jads & Jadson", "Sertanejo", ["festa", "sofrência"], 2019),
    ("Simone Mendes", "Sertanejo Feminino", ["emoção", "mulher forte", "pop"], 2023),
    ("Simone & Simaria", "Sertanejo Feminino", ["festa", "empoderamento", "latino"], 2018),
    ("Léo Chaves", "Sertanejo Melódico", ["romântico", "voz suave"], 2016),
    ("Zé Felipe", "Sertanejo Pop", ["festa", "jovem", "pop"], 2022),

    # ---------- MPB / Clássicos ----------
    ("Djavan", "MPB", ["romântico", "brasileiro", "sofisticado", "elegante"], 1985),
    ("Chico Buarque", "MPB", ["poético", "reflexivo", "clássico", "melancólico"], 1978),
    ("Gal Costa", "MPB", ["sofisticado", "orgulhoso", "cinematográfico", "brasileiro"], 1994),
    ("Milton Nascimento", "MPB / Clube da Esquina", ["espiritual", "Minas", "voz celeste"], 1980),
    ("Maria Rita", "MPB Moderna", ["elegante", "voz plena", "samba-jazz"], 2007),
    ("Seu Jorge", "MPB / Samba", ["cool", "boteco", "Rio", "sofisticado"], 2010),
    ("Vanessa da Mata", "MPB Pop", ["caloroso", "feminino", "verão"], 2014),
    ("Nando Reis", "Rock MPB", ["poético", "intimista", "paulista"], 2003),
    ("Tiago Iorc", "Pop Acústico", ["intimista", "romântico", "voz e violão"], 2015),
    ("Silva", "Indie MPB", ["sofisticado", "dreamy", "moderno"], 2016),
    ("Zeca Baleiro", "MPB Alternativo", ["criativo", "irreverente"], 2002),
    ("Beto Guedes", "MPB / Clube da Esquina", ["poético", "contemplativo"], 1981),
    ("Oswaldo Montenegro", "MPB Poético", ["reflexivo", "voz grave", "poema"], 1990),
    ("Fernanda Takai", "MPB Suave", ["intimista", "elegante"], 2012),
    ("Chico César", "MPB Nordestino", ["poético", "mestiço"], 2008),
    ("Zé Ramalho", "MPB Nordestino", ["místico", "poético", "voz forte"], 1988),

    # ---------- Samba / Pagode ----------
    ("Zeca Pagodinho", "Samba / Pagode", ["leve", "boteco", "feliz", "popular"], 2002),
    ("Thiaguinho", "Pagode", ["alegre", "festa", "verão"], 2013),
    ("Péricles", "Pagode Romântico", ["romântico", "swing", "elegante"], 2019),
    ("Arlindo Cruz", "Samba", ["raiz", "mangueira", "popular"], 2008),
    ("Dilsinho", "Pagode Novo", ["romântico", "jovem"], 2020),
    ("Menos é Mais", "Pagode Novo", ["jovem", "festa", "amizade"], 2023),
    ("Raça Negra", "Pagode", ["romântico", "swing", "clássico"], 1996),
    ("Alexandre Pires", "Samba / Pagode", ["romântico", "clássico", "melódico"], 2001),

    # ---------- Axé ----------
    ("Ivete Sangalo", "Axé Pop", ["festa", "carnaval", "baiano", "alegre"], 2001),
    ("Daniela Mercury", "Axé", ["caloroso", "percussão", "orgulho baiano"], 1992),
    ("Natiruts", "Reggae", ["positivo", "praia", "consciente"], 2012),

    # ---------- Rock Brasileiro (Sony) ----------
    ("Capital Inicial", "Rock Brasileiro", ["energético", "80s", "nostálgico"], 1986),
    ("Paralamas do Sucesso", "Rock Pop", ["praia", "esperança", "verão"], 1989),
    ("Titãs", "Rock Brasileiro", ["crítico", "urbano", "80s"], 1989),
    ("Skank", "Rock Pop", ["praia", "alegre", "anos 90"], 1996),
    ("Raul Seixas", "Rock Brasileiro", ["irreverente", "místico", "atemporal"], 1975),
    ("Pitty", "Rock Alternativo", ["forte", "feminino", "rebelde"], 2008),
    ("Raimundos", "Rock / Punk", ["pesado", "forrock", "nordestino"], 1998),
    ("Rita Lee", "Rock Pop", ["irreverente", "feminina", "clássica"], 1980),

    # ---------- Pop / Urbano ----------
    ("Ludmilla", "Funk / Pop", ["poderoso", "urbano", "confiante"], 2020),
    ("Luísa Sonza", "Pop", ["jovem", "confiante", "pop urbano"], 2022),
    ("Pabllo Vittar", "Pop Dance", ["LGBTQ", "festa", "orgulho"], 2017),
    ("Gloria Groove", "Pop / Rap", ["urbano", "poderoso", "performático"], 2021),
    ("Vitor Kley", "Pop Acústico", ["leve", "verão", "jovem"], 2018),
    ("Melim", "Pop Acústico", ["acolhedor", "família", "verão"], 2018),
    ("Pedro Sampaio", "Funk Pop", ["festa", "verão", "dançante"], 2022),
    ("Gaby Amarantos", "Tecnobrega / Pop", ["festa", "paraense", "percussão"], 2012),

    # ---------- Funk / MCs ----------
    ("MC Kevinho", "Funk", ["festa", "jovem", "dançante"], 2017),
    ("MC Guimê", "Funk", ["urbano", "jovem"], 2015),
    ("MC Marcinho", "Funk Clássico", ["romântico", "anos 90"], 1996),

    # ---------- Eletrônico ----------
    ("Alok", "EDM / Progressive House", ["épico", "internacional", "cinematográfico"], 2017),
    ("Vintage Culture", "Electronic / House", ["dançante", "internacional", "sunset"], 2020),

    # ---------- Gospel / Religioso ----------
    ("Padre Fábio de Melo", "Religioso", ["fé", "paz", "inspirador"], 2012),
    ("Padre Marcelo Rossi", "Religioso", ["natal", "paz", "família"], 2008),
    ("Bruna Karla", "Gospel", ["fé", "superação", "emocional"], 2011),
    ("Preto no Branco", "Gospel Moderno", ["esperança", "jovem", "fé"], 2019),
    ("Priscilla Alcantara", "Gospel Pop", ["pop", "jovem", "fé"], 2020),
]

INT_ARTISTS = [
    # ---------- Columbia / RCA / Epic / Arista = Sony Music International ----------
    ("Adele", "Pop Soul", ["poderoso", "dramático", "soul"], 2015),
    ("Beyoncé", "Pop / R&B", ["poderoso", "feminino", "dance"], 2016),
    ("Harry Styles", "Pop Rock", ["moderno", "nostálgico", "elegante"], 2022),
    ("The Weeknd", "Synthwave Pop", ["80s", "noturno", "retrô", "cinemático"], 2020),
    ("Doja Cat", "Pop / Rap", ["sexy", "irreverente", "dançante"], 2021),
    ("Shakira", "Latin Pop", ["dançante", "latino", "feminino"], 2014),
    ("Future", "Hip Hop", ["urbano", "trap", "atlanta"], 2021),
    ("Travis Scott", "Hip Hop", ["cinemático", "trap", "psicodélico"], 2020),
    ("Khalid", "R&B Pop", ["intimista", "acolhedor", "voz grave"], 2019),
    ("Pharrell Williams", "Pop / Funk", ["feliz", "dançante", "retrô"], 2014),
    ("Alicia Keys", "R&B / Soul", ["elegante", "voz plena", "intimista"], 2010),
    ("Mariah Carey", "Pop Clássico", ["natal", "voz sobrenatural", "popular"], 1994),
    ("Celine Dion", "Pop Adult", ["dramático", "voz plena", "cinematográfico"], 1997),
    ("David Guetta", "Electronic", ["dançante", "festival", "global"], 2018),
    ("Calvin Harris", "Electronic", ["dançante", "verão", "euforia"], 2017),
    ("One Direction", "Pop", ["jovem", "nostálgico", "2010s"], 2014),
    ("Pink", "Pop Rock", ["rebelde", "forte", "pop"], 2008),
    ("Daft Punk", "Electronic", ["futurista", "disco", "cult"], 2013),
    ("Michael Jackson", "Pop Clássico", ["dançante", "icônico", "80s"], 1983),
    ("Whitney Houston", "Pop / Soul", ["voz plena", "cinematográfico", "clássico"], 1992),
    ("Bob Dylan", "Folk Rock", ["poético", "clássico", "contemplativo"], 1965),
    ("Bruce Springsteen", "Rock Clássico", ["americana", "épico", "clássico"], 1984),
    ("Billy Joel", "Pop Rock", ["clássico", "piano", "narrativo"], 1980),
    ("System of a Down", "Rock / Metal", ["pesado", "intenso", "protesto"], 2001),
    ("Foo Fighters", "Rock Alternativo", ["enérgico", "rock"], 2011),
    ("Rage Against the Machine", "Rock / Rap", ["pesado", "protesto", "intenso"], 1999),
    ("AC/DC", "Hard Rock", ["pesado", "enérgico", "clássico"], 1980),
    ("Nas", "Hip Hop", ["poético", "nova york", "clássico"], 1994),
    ("A$AP Rocky", "Hip Hop", ["cool", "estiloso", "trap"], 2015),
    ("Bob Marley", "Reggae", ["positivo", "consciente", "atemporal"], 1977),
    ("Olivia Rodrigo", "Pop Rock", ["dramático", "jovem", "angst"], 2021),
    ("Tyler The Creator", "Hip Hop / Alt", ["criativo", "irreverente", "moderno"], 2021),
    ("Rosalía", "Flamenco Pop", ["mediterrâneo", "experimental", "feminino"], 2022),
    ("Camila Cabello", "Latin Pop", ["latino", "feminino", "verão"], 2019),
    ("Shawn Mendes", "Pop Acústico", ["romântico", "jovem", "voz suave"], 2018),
    ("Meghan Trainor", "Pop Vintage", ["divertido", "feminino", "retrô"], 2016),
    ("P!nk", "Pop Rock", ["forte", "rebelde"], 2017),
    ("George Michael", "Pop Clássico", ["80s", "voz elegante", "glamour"], 1987),
    ("Stevie Wonder", "Soul / Funk", ["clássico", "feel-good", "virtuoso"], 1976),
    ("Billie Holiday", "Jazz Clássico", ["atemporal", "jazz", "melancólico"], 1944),
    ("Miles Davis", "Jazz", ["cool", "moderno", "atemporal"], 1959),
    ("Herbie Hancock", "Jazz Fusion", ["sofisticado", "experimental"], 1973),
    ("Outkast", "Hip Hop / Funk", ["criativo", "southern", "clássico"], 2003),
    ("Lil Nas X", "Pop / Rap", ["irreverente", "moderno", "queer"], 2021),
    ("Marc Anthony", "Salsa", ["latino", "festa", "voz plena"], 2013),
    ("Carlos Vives", "Vallenato Pop", ["caribenho", "festa", "praia"], 2017),
    ("Ricky Martin", "Latin Pop", ["dançante", "latino", "feminino"], 1999),
    ("Enrique Iglesias", "Latin Pop", ["romântico", "latino", "voz suave"], 2014),
    ("ROSÉ", "K-Pop / Pop", ["jovem", "moderno", "global"], 2024),
    ("ATEEZ", "K-Pop", ["jovem", "dançante", "performático"], 2023),
]

# Representative real song titles per artist to anchor realism (first few items)
REAL_SONGS = {
    "Djavan": ["Oceano", "Flor de Lis", "Faltando um Pedaço", "Pétala", "Lilás", "Samurai", "Capim"],
    "Chico Buarque": ["Trocando em Miúdos", "O que Será", "Construção", "Apesar de Você", "Roda Viva"],
    "Gal Costa": ["Aquarela do Brasil", "Festa do Interior", "Chuva de Prata", "Vaca Profana"],
    "Milton Nascimento": ["Travessia", "Maria, Maria", "Encontros e Despedidas", "Tudo que Você Podia Ser"],
    "Maria Rita": ["A Festa", "Encontros e Despedidas", "Cara Valente"],
    "Seu Jorge": ["Carolina", "Mania de Peitão", "Burguesinha", "Tive Razão"],
    "Vanessa da Mata": ["Ai, Ai, Ai…", "Boa Sorte", "Amado", "Não Me Deixe Só"],
    "Nando Reis": ["All Star", "Por Onde Andei", "Relicário"],
    "Tiago Iorc": ["Amei Te Ver", "Coisas Que a Gente Fala", "Masquerade"],
    "Silva": ["Castelos", "Fica", "Janeiro", "Para o Cafuné Se Tornar Carinho"],
    "Zeca Pagodinho": ["Deixa a Vida Me Levar", "Camarão que Dorme a Onda Leva", "Verdade"],
    "Thiaguinho": ["Ousadia e Alegria", "Vamo Beber", "Caraca Muleke"],
    "Péricles": ["Tão Bem", "Melhor Eu Ir", "Falta Você"],
    "Arlindo Cruz": ["O Show Tem Que Continuar", "Meu Lugar"],
    "Dilsinho": ["Péssimo Negócio", "Trovão", "Refém"],
    "Ivete Sangalo": ["Festa", "Eva", "Sorte Grande", "Céu da Boca"],
    "Daniela Mercury": ["O Canto da Cidade", "Rapunzel", "Nobre Vagabundo"],
    "Capital Inicial": ["Natasha", "Fátima", "Primeiros Erros", "Música Urbana"],
    "Paralamas do Sucesso": ["Lanterna dos Afogados", "Meu Erro", "Lourinha Bombril"],
    "Titãs": ["Epitáfio", "Flores", "Sonífera Ilha", "Pra Dizer Adeus"],
    "Skank": ["Vou Deixar", "Pacato Cidadão", "É Uma Partida de Futebol"],
    "Raul Seixas": ["Maluco Beleza", "Metamorfose Ambulante", "Gita"],
    "Pitty": ["Admirável Chip Novo", "Na Sua Estante"],
    "Chitãozinho & Xororó": ["Evidências", "Ainda Ontem Chorei de Saudade", "Página de Amigos"],
    "Daniel": ["Estou Apaixonado", "A Carta", "Pai"],
    "Gusttavo Lima": ["Zé do Caroço", "Balada Boa", "Bloqueado", "Milu"],
    "Henrique & Juliano": ["Flores em Vida", "Vidinha de Balada", "Como é Que a Gente Fica"],
    "Jorge & Mateus": ["Propaganda", "Logo Eu", "Sosseguei"],
    "Marília Mendonça": ["Infiel", "Eu Sei de Cor", "Graveto", "Supera"],
    "Maiara & Maraisa": ["10%", "Medo Bobo", "No Dia do Seu Casamento"],
    "Zé Neto & Cristiano": ["Notificação Preferida", "Largado às Traças"],
    "Victor & Leo": ["Borboletas", "Tem Que Ser Você"],
    "Michel Teló": ["Ai Se Eu Te Pego", "Humilde Residência"],
    "Luan Santana": ["Eu, Você, O Mar e Ela", "Te Esperando", "Meteoro", "Chuva de Arroz"],
    "Paula Fernandes": ["Pássaro de Fogo", "Jeito de Mato", "Não Precisa"],
    "Ludmilla": ["Rainha da Favela", "Verdinha", "Maldivas", "Socadona"],
    "Luísa Sonza": ["Chico", "Braba", "Cachorrinhas"],
    "Pabllo Vittar": ["K.O.", "Corpo Sensual", "Combatchy"],
    "Gloria Groove": ["A Tua Voz", "Vermelho", "Bonekinha"],
    "Vitor Kley": ["O Sol", "Pupila"],
    "Melim": ["Meu Abrigo", "Dengo", "Eu Feat. Você"],
    "Pedro Sampaio": ["Dançarina", "Vai Lá Em Casa Hoje"],
    "Alok": ["Hear Me Now", "Ocean", "Me and You"],
    "Adele": ["Rolling in the Deep", "Hello", "Easy on Me", "Someone Like You"],
    "The Weeknd": ["Blinding Lights", "Starboy", "Save Your Tears"],
    "Beyoncé": ["Halo", "Formation", "Cuff It", "Love on Top"],
    "Harry Styles": ["As It Was", "Watermelon Sugar", "Adore You"],
    "Doja Cat": ["Woman", "Say So", "Kiss Me More"],
    "Shakira": ["Hips Don't Lie", "Waka Waka", "La Tortura"],
    "Michael Jackson": ["Billie Jean", "Thriller", "Smooth Criminal"],
    "Whitney Houston": ["I Will Always Love You", "I Wanna Dance with Somebody"],
}

ARTWORKS = [
    "https://images.unsplash.com/photo-1507838153414-b4b713384a76?w=800",
    "https://images.unsplash.com/photo-1470019693664-1d202d2c0907?w=800",
    "https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?w=800",
    "https://images.unsplash.com/photo-1483729558449-99ef09a8c325?w=800",
    "https://images.unsplash.com/photo-1516280440614-37939bbacd81?w=800",
    "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?w=800",
    "https://images.unsplash.com/photo-1470225620780-dba8ba36b745?w=800",
    "https://images.unsplash.com/photo-1526478806334-5fd488fcaabc?w=800",
    "https://images.unsplash.com/photo-1508700929628-666bc8bd84ea?w=800",
    "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
    "https://images.unsplash.com/photo-1483821757152-97867ff8c81c?w=800",
    "https://images.unsplash.com/photo-1445375011782-2384686778a0?w=800",
    "https://images.unsplash.com/photo-1499415479124-43c32433a620?w=800",
    "https://images.unsplash.com/photo-1514525253161-7a46d19cd819?w=800",
    "https://images.unsplash.com/photo-1518709268805-4e9042af2176?w=800",
    "https://images.unsplash.com/photo-1419064642531-e575728395f2?w=800",
    "https://images.unsplash.com/photo-1487215078519-e21cc028cb29?w=800",
    "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=800",
    "https://images.unsplash.com/photo-1480714378408-67cf0d13bc1b?w=800",
    "https://images.unsplash.com/photo-1418985991508-e47386d96a71?w=800",
    "https://images.unsplash.com/photo-1519389950473-47ba0277781c?w=800",
    "https://images.unsplash.com/photo-1540655037529-c23d9cad86c7?w=800",
    "https://images.unsplash.com/photo-1498038432885-c6f3f1b912ee?w=800",
    "https://images.unsplash.com/photo-1509631179647-0177331693ae?w=800",
    "https://images.unsplash.com/photo-1491438590914-bc09fcaaf77a?w=800",
]

MOOD_POOL = [
    "romântico", "melancólico", "alegre", "emocional", "poderoso", "intimista",
    "cinematográfico", "festa", "boteco", "praia", "carnaval", "jovem", "nostálgico",
    "contemporâneo", "elegante", "dançante", "urbano", "minimalista", "orgulho",
    "verão", "inverno", "cidade", "interior", "atemporal",
]

BRAND_CATEGORIES_POOL = [
    "automotive", "fashion", "luxury", "food-beverage", "travel", "banking",
    "telecom", "streaming", "tech", "beauty", "sports", "family-kids",
    "sustainability", "retail", "pharma-health", "gaming", "film-trailer",
]


def pick_moods(artist_moods):
    base = list(artist_moods)
    extras = random.sample([m for m in MOOD_POOL if m not in base], 2)
    return base + extras


def gen_title(artist, idx):
    songs = REAL_SONGS.get(artist, [])
    if idx < len(songs):
        return songs[idx]
    # Generate contextually plausible BR title from mood words
    stems_a = [
        "Noite", "Chuva", "Sol", "Verão", "Saudade", "Luz", "Amor", "Rio",
        "Boteco", "Viagem", "Alma", "Pôr do sol", "Praia", "Fogo", "Coração",
        "Estrela", "Esperança", "Carnaval", "Interior", "Rua",
    ]
    stems_b = [
        "de Verão", "de Dezembro", "de Janeiro", "Carioca", "Nordestina",
        "do Sertão", "da Cidade", "Perdido", "Infinito", "Azul", "Dourado",
        "Sem Fim", "no Mar", "de Agosto", "de Outono",
    ]
    return f"{random.choice(stems_a)} {random.choice(stems_b)}"


def gen_price_brl(era, genre):
    """BRL pricing — modern/global = pricier, deep catalog = premium."""
    base = 80_000
    if "Clássic" in genre or "MPB" in genre:
        base = 150_000
    if era >= 2020:
        base = 210_000
    if era < 1990:
        base = 180_000
    # Add some variance
    jitter = random.randint(-30_000, 70_000)
    return max(40_000, base + jitter)


def gen_track(idx: int, artist_tuple, song_idx: int, is_international: bool):
    artist, genre, moods, era_year = artist_tuple
    title = gen_title(artist, song_idx)
    year = random.randint(max(1975, min(era_year - 6, 2020)), min(2026, max(era_year + 6, 1976)))
    duration = random.randint(170, 260)
    bpm = random.randint(68, 135)
    energy = round(min(0.98, max(0.3, (bpm - 60) / 100 + random.uniform(-0.1, 0.1))), 2)
    key = random.choice(
        ["C maior", "G maior", "D maior", "A maior", "F maior", "E menor",
         "A menor", "D menor", "B menor", "F menor", "G menor"]
    )
    publisher = (
        "Sony Music Publishing (adm. internacional)"
        if is_international
        else "Sony Music Publishing Brasil"
    )
    label = "Sony Music"
    all_moods = pick_moods(moods)
    brand_cats = random.sample(BRAND_CATEGORIES_POOL, random.randint(2, 4))
    tiktok = random.randint(25, 95)
    reels = max(0, min(98, tiktok + random.randint(-15, 15)))
    yt = max(0, min(98, 70 + random.randint(-20, 25)))
    delta = random.choice(["+8%", "+14%", "+22%", "+34%", "+48%", "+62%", "+78%", "+94%"])

    sync_ok = random.random() > (0.15 if is_international else 0.03)
    clearance = "clear" if sync_ok else "pending"
    if is_international:
        territories = ["mundial, exceto Brasil"] if random.random() < 0.3 else ["mundial"]
    else:
        territories = ["mundial"]

    desc_bits = [
        f"{genre} com clima {', '.join(all_moods[:3])}",
        f"faixa de {artist}",
        f"pico aos {random.randint(30, 110)}s",
    ]
    description = ". ".join(desc_bits).capitalize() + "."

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
        "composers": [artist.split("&")[0].strip(), "Co-compositor"],
        "publisher": publisher,
        "label": label,
        "has_samples": False,
        "sample_info": None,
        "clearance_status": clearance,
        "territories_available": territories,
        "artwork_url": random.choice(ARTWORKS),
        "tiktok_score": tiktok,
        "reels_score": reels,
        "youtube_score": yt,
        "trending_delta": delta,
        "peak_moment_sec": random.randint(32, 120),
        "description": description,
        "base_price_brl": gen_price_brl(year, genre),
        "brand_categories": brand_cats,
    }


def main():
    tracks = []
    idx = 1

    # Distribute BR tracks evenly across the BR roster to hit ~250.
    per_br = max(1, 250 // len(BR_ARTISTS))
    extra_br = 250 - per_br * len(BR_ARTISTS)
    for a_i, art in enumerate(BR_ARTISTS):
        n = per_br + (1 if a_i < extra_br else 0)
        for s in range(n):
            tracks.append(gen_track(idx, art, s, is_international=False))
            idx += 1

    # International: ~1 per artist, add a few more from the biggest names
    per_int = max(1, 50 // len(INT_ARTISTS))
    extra_int = 50 - per_int * len(INT_ARTISTS)
    for a_i, art in enumerate(INT_ARTISTS):
        n = per_int + (1 if a_i < extra_int else 0)
        for s in range(n):
            tracks.append(gen_track(idx, art, s, is_international=True))
            idx += 1

    # BRIEFINGS — real BR agencies + BR brands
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
            "territory": "Brasil + LatAm",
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
            "territory": "Brasil + Mundial",
            "duration_months": 6,
            "exclusivity": "não-exclusivo",
            "status": "fechado",
            "matched_tracks": ["trk_045", "trk_090", "trk_100"],
            "created_at": "2026-02-06T10:00:00",
        },
        {
            "id": "brf_006",
            "client": "Suno Agency",
            "project": "Netflix Brasil — Campanha Institucional",
            "brief": "Pop brasileiro, autoral, moderno, diversidade. 60s hero + 15s cuts.",
            "budget_brl": 2_400_000,
            "media": "Streaming + TV + Digital",
            "territory": "Brasil + LatAm",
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
        f.write(f'Contém {len(tracks)} faixas: 250 nacionais + 50 internacionais.\n')
        f.write('Todos os direitos sob Sony Music / Sony Music Publishing (exceto notados).\n"""\n\n')
        f.write("from typing import List, Dict\n\nCATALOG: List[Dict] = ")
        import pprint
        pprint.pprint(tracks, stream=f, width=120, sort_dicts=False)
        f.write("\n\nBRIEFINGS = ")
        pprint.pprint(briefings, stream=f, width=120, sort_dicts=False)
        f.write(multipliers)

    print(f"✓ {out}  {len(tracks)} tracks ({250} BR + {50} int)")


if __name__ == "__main__":
    main()
