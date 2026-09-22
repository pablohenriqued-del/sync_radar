# Sync Radar — Especificação Técnica

**Produto:** Sync Radar — Marketplace inteligente de sync licensing para o catálogo Sony Music
**Autor:** Time de Produto & Engenharia
**Versão:** 1.0
**Última atualização:** Fevereiro / 2026

---

## 1. Visão Geral

**Problema.** O time de sync licensing da Sony recebe briefings criativos (agências de publicidade, produtoras de filme/série, estúdios de jogos, marcas) por e-mail. Alguém do time vasculha o catálogo "de memória" ou em planilhas, sugere 5-10 músicas e negocia preço. O ciclo leva dias — enquanto o cliente precisa decidir em horas. Grande parte do catálogo (faixas antigas e artistas menores) nunca é considerada porque ninguém lembra que existe.

**Solução.** App mobile B2B que:
1. Recebe briefings em linguagem natural.
2. Usa IA (Claude Sonnet 4.6) para casar o brief com o catálogo inteiro em segundos, com justificativa por match.
3. Gera cortes automáticos de 15s/30s/60s sincronizados ao pico da faixa.
4. Calcula licença em tempo real (território × mídia × duração × exclusividade).
5. Verifica direitos, compositores, samples e clearance automaticamente.
6. Escala o "ouvido" de um curador experiente pra qualquer pessoa do time.
7. Gera Deal Rooms compartilháveis para as agências votarem antes da call.
8. Dispara Pitch Emails prontos por IA.

---

## 2. Arquitetura de Alto Nível

```
┌──────────────────────────────────────────────────────────┐
│                    Mobile Client (Expo)                  │
│   React Native · Expo Router · Reanimated · Skia (v2)    │
└──────────────┬──────────────────────────┬────────────────┘
               │ HTTPS/JSON               │ WebSocket (v2)
               ▼                          ▼
┌──────────────────────────────────────────────────────────┐
│         API Gateway (AWS API Gateway / ALB)              │
└──────────────┬──────────────────────────┬────────────────┘
               │                          │
               ▼                          ▼
     ┌──────────────────┐        ┌────────────────────┐
     │  FastAPI service │        │ AI Orchestrator    │
     │  (ECS Fargate)   │──────▶ │ Emergent LLM Key   │
     │                  │        │ Claude Sonnet 4.6  │
     └──────┬───────────┘        └────────────────────┘
            │
   ┌────────┴──────────┬──────────────┬─────────────────┐
   ▼                   ▼              ▼                 ▼
┌────────┐       ┌──────────┐   ┌───────────┐   ┌────────────────┐
│MongoDB │       │ Postgres │   │ OpenSearch│   │ AWS S3         │
│        │       │  (RDS)   │   │  (Vector) │   │ (audio + art)  │
│rooms,  │       │ rights,  │   │ audio     │   │ auto-cuts,     │
│votes,  │       │ deals,   │   │ embeddings│   │ waveforms      │
│events  │       │ pipeline │   │           │   │                │
└────────┘       └──────────┘   └───────────┘   └────────────────┘
                                        ▲
                                        │
                                  ┌───────────────┐
                                  │ AWS Lambda    │
                                  │ auto-cut +    │
                                  │ audio embed   │
                                  └───────────────┘
```

---

## 3. Stack Tecnológica

### 3.1 Frontend Mobile
| Camada | Tecnologia | Motivo |
|---|---|---|
| Framework | Expo (SDK 57) + React Native 0.86 | Cross-platform iOS + Android + Web; iteração rápida |
| Roteamento | Expo Router (file-based) | Deep linking nativo, deal room compartilhável |
| Estado assíncrono | @tanstack/react-query | Cache automático, refetch inteligente, offline-first |
| Animações | react-native-reanimated 4 + Skia (v2) | 60fps na waveform, transições cinemáticas |
| UI | Componentes nativos + expo-blur (glassmorphism) + expo-linear-gradient | Estética "6 Glass / Luxe DARK" da spec de design |
| Ícones | lucide-react-native (SVG puro) | Sem linking nativo, funciona em Expo Go |
| Áudio (v1) | expo-audio (background playback) | Preview real dos cortes |
| Haptics | expo-haptics | Feedback tátil em ações-chave |
| Segurança | expo-secure-store | Tokens em keychain/keystore |

### 3.2 Backend API
| Camada | Tecnologia |
|---|---|
| Runtime | Python 3.11, FastAPI 0.110 + Uvicorn |
| Orquestração LLM | emergentintegrations (Anthropic Claude Sonnet 4.6) |
| DB principal | MongoDB (Motor async) — deal rooms, votos, eventos |
| DB relacional | PostgreSQL (RDS) — direitos, contratos, pipeline financeiro |
| Busca vetorial | OpenSearch com dimensão 1024 (embeddings de áudio) |
| Filas | Amazon SQS (jobs de auto-cut, embeddings) |
| Storage | Amazon S3 (áudio original, cortes gerados, artworks, waveforms) |
| Processamento áudio | AWS Lambda + MediaConvert / Elastic Transcoder |
| Auth (v1) | JWT curto + refresh; Okta/Azure AD SSO para o time interno |
| Auth (guest v1) | Magic-link com validade de 7 dias, sem senha (Deal Room) |
| Observabilidade | Sentry + CloudWatch + Datadog APM |

### 3.3 CI/CD & Infra
- **GitHub Actions** → build, test, lint, security scan → deploy
- **ECS Fargate** (multi-AZ, autoscaling 2-20 tasks)
- **Terraform** para IaC
- **EAS Build** para binários iOS/Android

---

## 4. Modelo de Dados

### 4.1 MongoDB — `deal_rooms`
```json
{
  "_id": ObjectId,
  "code": "T4TYW4",           // 6 chars, alphabet sem 0/O/1/I
  "briefing_id": "brf_002",
  "track_ids": ["trk_011", "trk_006", "trk_001"],
  "quotes": [
    {
      "track_id": "trk_011",
      "quote_low": 32300, "quote_mid": 38000, "quote_high": 45600,
      "votes_up": 4, "votes_down": 1
    }
  ],
  "created_at": "2026-02-10T09:14:22Z",
  "expires_at": "2026-02-17T09:14:22Z",
  "creator_email": "rep@sonymusic.com",
  "audit_log": [
    { "actor": "guest:abc", "action": "vote_up", "track_id":"trk_011", "at":"..." }
  ]
}
```

### 4.2 PostgreSQL — `tracks` (fonte de verdade dos direitos)
```sql
CREATE TABLE tracks (
  id            VARCHAR(16) PRIMARY KEY,
  title         VARCHAR(200) NOT NULL,
  artist        VARCHAR(200) NOT NULL,
  year          SMALLINT,
  duration_sec  INT,
  genre         VARCHAR(80),
  publisher     VARCHAR(120),
  clearance_status VARCHAR(24), -- clear | pending | blocked
  base_price_usd INT,
  metadata_json JSONB,          -- mood, energy, bpm, composers, samples...
  brand_categories TEXT[],      -- postgres array
  s3_audio_key  VARCHAR(400),
  s3_artwork_key VARCHAR(400),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX idx_tracks_brands ON tracks USING GIN (brand_categories);
CREATE INDEX idx_tracks_meta ON tracks USING GIN (metadata_json);
```

### 4.3 OpenSearch — `catalog_embeddings`
```json
{
  "track_id": "trk_011",
  "audio_embedding": [1024-float array],
  "lyric_embedding": [1024-float array],
  "brand_categories": ["automotive","luxury","film-trailer"],
  "mood_flat": ["nostalgic","romantic","tokyo","80s"]
}
```

### 4.4 PostgreSQL — `deals` (pipeline financeiro)
Colunas: `id, briefing_id, track_id, agency, campaign, quoted_usd, closed_usd, status (open/won/lost), owner, created_at, closed_at`.

---

## 5. Endpoints da API (`/api`)

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Health + tamanho do catálogo |
| GET | `/dashboard` | KPIs (pipeline, urgentes, ganhos) |
| GET | `/tracks?brand=<id>&brands=<a,b>&mode=all\|any&genre=&mood=` | Catálogo filtrado (multi-brand incluído) |
| GET | `/tracks/{id}` | Faixa detalhada |
| GET | `/trends` | Top 12 trending (TikTok/Reels/Shorts) |
| GET | `/brands` | 16 categorias com contagem |
| GET | `/brands/{id}` | Faixas da categoria |
| GET | `/briefings` | Pipeline de briefings |
| GET | `/briefings/{id}` | Briefing enriquecido |
| POST | `/vibe-search` | IA: brief → 6 matches com justificativa |
| POST | `/license/quote` | Preço low/mid/high por parâmetros |
| POST | `/pitch-email` | IA: gera e-mail pronto para agência |
| POST | `/deal-rooms` | Cria sala compartilhável |
| GET | `/deal-rooms/{code}` | Visualização pública da sala |
| POST | `/deal-rooms/{code}/vote` | Voto up/down por faixa |

### 5.1 Contratos-chave

**`POST /api/vibe-search`**
```json
// req
{ "brief": "nostálgico anos 80 comercial de carro 30s", "max_results": 6 }
// res
{
  "brief": "...",
  "summary": "80s nostalgia meets automotive confidence...",
  "matches": [
    { "track_id": "trk_001", "confidence": 94,
      "reasons": ["Synthwave chorus lifts perfectly for a 30s hook", "Auto+luxury brand DNA"],
      "hook_moment_sec": 62 }
  ]
}
```

**`POST /api/license/quote`** — retorna `base_price_usd, low_usd, mid_usd, high_usd, multiplier, breakdown{territory,media,duration,exclusivity}`.

---

## 6. Lógica de IA

### 6.1 Vibe Search (Claude Sonnet 4.6)
1. Construção do system prompt com o catálogo compactado (100 faixas com brand + mood + descrição).
2. Instrução para retornar **apenas JSON**.
3. Ponderação obrigatória de `brand_categories` quando a categoria aparece no brief.
4. Fallback determinístico por keyword scoring caso a chamada LLM falhe (mood +3, gênero +2, brand +4).
5. Validação: descarta track_ids fora do catálogo, trunca reasons, garante `hook_moment_sec` fallback.

### 6.2 Auto Pitch Email
- Contexto injetado: nome da agência, campanha, contato, direitos, mood, brand fit, preço base.
- Prompt limita corpo a 90-140 palavras, sem emojis, sem bullets.
- Retorna JSON `{subject, body, source}`.
- Fallback determinístico com template se o LLM falhar.

### 6.3 Busca Vetorial (v2)
- Modelo `wav2vec2` local ou API (ex. AudioSet) → embedding 1024-d por faixa.
- Também gera embedding do brief via Claude → busca no OpenSearch com `k=50`.
- Re-rank por Claude com contexto de brand.

---

## 7. Requisitos Não-Funcionais

| Categoria | Alvo |
|---|---|
| P95 latência `/vibe-search` | ≤ 6s (LLM é o gargalo) |
| P95 latência endpoints não-IA | ≤ 250ms |
| Uptime SLA | 99.9% (43min/mês) |
| RPO / RTO | 15 min / 1h |
| Escala | 200 usuários internos + 5.000 agências guest concorrentes |
| App start-up | ≤ 2.5s no iPhone 12 |
| Bundle Android | ≤ 25 MB |

---

## 8. Segurança & Compliance

- **JWT curtos + refresh** para o time interno; **magic-link** de 7 dias para guests da agência.
- **RBAC** por papel: `admin`, `sync_rep`, `finance`, `guest`.
- **Audit log imutável** em MongoDB para toda ação de negociação.
- **Watermark de áudio** nas previews compartilhadas (implementação via ffmpeg + código único por sala).
- **GDPR / LGPD** — `guest` vira token opaco, sem PII. E-mails da agência criptografados AES-256.
- **Direitos** — clearance_status validado antes de qualquer quote público; faixas `blocked` ficam invisíveis para guests.
- **PII scrubbing** nos logs.
- **Pen test** anual + SAST no pipeline (Snyk, CodeQL).

---

## 9. Roadmap

### MVP (concluído — Fev/2026)
- 100 faixas, 16 brand categories
- Vibe Search com Claude
- Auto-cut visual (waveform), License Calculator, Deal Rooms com voto
- Auto Pitch Email com Claude
- Radar / Briefings / Trends / Browse by Brand
- Preview web + Expo Go

### v1 — Abr / 2026
- Áudio real com playback + auto-cut sincronizado ao pico
- Auth interna (Okta SSO)
- Guest magic-link
- Deal Room com watermark
- Notificações push (voto recebido, briefing urgente)
- Painel de gestão do catálogo (upload de faixas, edição de rights)

### v2 — Jul / 2026
- Busca vetorial (OpenSearch + audio embeddings)
- Auto-cut real usando MediaConvert + detecção de refrão
- Radar de tendências ligado direto às APIs de TikTok/Reels/YouTube Shorts
- Voice Briefing (rep grava briefing → Whisper → matches)
- Multi-track batch pitch para uma agência
- iPad + Web app

### v3 — 2027
- Marketplace público para editoras parceiras
- Contratos gerados automaticamente e assinados no app
- Recomendação por artista/composer específico

---

## 10. Equipe & Cronograma

### 10.1 Composição da equipe (regime CLT/PJ Brasil)

| Papel | Nº | Responsabilidade |
|---|---|---|
| Tech Lead / Arquiteto | 1 | Arquitetura, integrações, code review, hiring |
| Engenheiro Mobile Sênior (RN/Expo) | 2 | Frontend nativo iOS/Android + Web |
| Engenheiro Backend Sênior (Python) | 2 | FastAPI, integrações LLM, processamento áudio |
| Engenheiro de Dados / MLE | 1 | Busca vetorial, pipelines de embedding, tuning de IA |
| Engenheiro DevOps / SRE | 1 | Infra AWS, CI/CD, observabilidade |
| Product Manager | 1 | Roadmap, priorização, entrevistas com o time de sync |
| Product Designer (UX/UI) | 1 | Fluxos, protótipos, design system |
| QA / SDET | 1 | Testes automatizados, testes de aceitação |
| Analista de Direitos (part-time) | 0.5 | Validação legal da modelagem de clearance |

**Total core:** 10.5 FTE.

### 10.2 Cronograma (36 semanas até GA)

| Fase | Sprints | Semanas | Entregas |
|---|---|---|---|
| **Discovery & UX** | S1-S2 | 1-4 | Entrevistas com o time de sync, design system, protótipo Figma navegável |
| **MVP construção** | S3-S8 | 5-16 | Catálogo, Vibe Search, License Calc, Deal Room, Pitch Email, Trends, Brand grid |
| **Beta interno** | S9-S10 | 17-20 | 20 usuários Sony validam fluxos, correções priorizadas |
| **v1: áudio real + auth** | S11-S14 | 21-28 | Playback nativo, SSO, watermark, notifications |
| **v2: vetorial + externo** | S15-S18 | 29-36 | Embeddings, TikTok integration, guest portal completo |
| **GA + rollout** | S19 | 37-38 | Go-live global, treinamento, suporte |

### 10.3 Custo mensal da equipe (Brasil — carga total: salário + encargos ~ 1.7× salário base)

| Papel | Salário base mensal (BRL) | Custo total mensal (BRL) |
|---|---|---|
| Tech Lead | 28.000 | 47.600 |
| Mobile Sênior × 2 | 22.000 | 74.800 |
| Backend Sênior × 2 | 22.000 | 74.800 |
| MLE | 24.000 | 40.800 |
| DevOps/SRE | 22.000 | 37.400 |
| PM | 20.000 | 34.000 |
| Product Designer | 18.000 | 30.600 |
| QA/SDET | 15.000 | 25.500 |
| Analista de Direitos (0.5) | 12.000 | 10.200 |
| **Total mensal (BRL)** | | **~ R$ 375.700** |
| **Total mensal (USD @ 5.0)** | | **~ US$ 75.100** |

### 10.4 Custos de infra (mensal, previsto para 200 internos + 5k agências guest)

| Item | USD/mês |
|---|---|
| AWS ECS Fargate + RDS + S3 + Lambda | 3.500 |
| OpenSearch (v2) | 1.200 |
| MongoDB Atlas (M30 prod + M10 stage) | 800 |
| Emergent LLM Key (Claude Sonnet — ~300k queries/mês) | 4.200 |
| Sentry + Datadog + Snyk | 900 |
| Domain, TLS, CDN (CloudFront) | 200 |
| **Total infra** | **~ US$ 10.800** |

### 10.5 Custo total mensal do projeto durante desenvolvimento

**Time (US$ 75.1k) + Infra (US$ 10.8k) = ~ US$ 85.900 / mês**

### 10.6 Custo total até GA (9 meses)

`85.900 × 9 = US$ 773.100`

+ **Buffer 15% (imprevistos, hardware, licenças, contratos jurídicos)** = **US$ 130.000**

**Investimento total até GA: ~ US$ 900.000 (~ R$ 4,5 milhões)**

---

## 11. Riscos Técnicos

| Risco | Prob. | Impacto | Mitigação |
|---|---|---|---|
| Custo do LLM escalar | Média | Alto | Cache de respostas por hash do brief; usar Claude Haiku para pré-filtro |
| Qualidade do auto-cut real | Alta | Alto | Curador humano valida cortes na v1; MediaConvert + heurística de refrão na v2 |
| Migração de metadados legados da Sony | Alta | Médio | Pipeline dedicada de ETL nas primeiras 6 semanas; validação por sample |
| Vazamento de faixa não-clearada | Baixa | Muito alto | Feature flag por track, watermark obrigatória, audit trail |
| Guest portal — spam de votos | Média | Baixo | Rate limit + magic link + IP throttling |
| API TikTok/Reels rate limit | Alta | Médio | Fila de scraping distribuída + fallback com dados diários |

---

## 12. Métricas de Sucesso Técnico

- ≤ 5s para primeiro match após submit do brief
- ≥ 95% dos briefs geram pelo menos 3 matches com confiança ≥ 70
- ≥ 99.5% uptime na API
- ≤ 1s para gerar quote
- 0 vazamentos de faixa blocked/pending para guests
- ≥ 80% dos deal rooms recebem pelo menos um voto em 24h
