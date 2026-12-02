# Especificação Técnica — Sync Radar

**Produto:** Sync Radar (Sony Music Brasil)
**Dono do produto:** Diretoria de Sync Licensing — Sony Music Brasil
**Início do projeto:** Janeiro / 2027
**Status:** especificação para aprovação da engenharia Sony
**Ambiente de execução:** AWS Sony (conta corporativa Sony Music Brasil, região `sa-east-1` São Paulo, com fallback multi-AZ em `us-east-1`)

---

## 1. Sumário executivo

O Sync Radar é uma plataforma mobile-first para o time de Sync Licensing da Sony Music Brasil. Ele automatiza o trabalho de prospecção ("qual música da nossa casa cabe no filme de 30s da Natura?"), precificação (cálculo de fees de sync com multiplicadores) e empacotamento (one-pager, resumo do deal e deck de apresentação para o cliente), tudo em um só app que roda dentro do perímetro AWS da Sony.

---

## 2. Arquitetura dentro da AWS Sony

```
+--------------------------------------------------------+
|                    App móvel Expo                      |
|   iOS / Android / Web  →  Amazon CloudFront + S3       |
+--------------------------------------------------------+
                        |  HTTPS
                        v
+--------------------------------------------------------+
|  ALB (Sony VPC) → ECS Fargate (API FastAPI, sa-east-1) |
|  Autoscale: 2-8 tasks · health-check /api/dashboard    |
+--------------------------------------------------------+
         |              |              |             |
         v              v              v             v
   DocumentDB      S3 (docs,       Amazon Bedrock   SQS + Lambda
   (Mongo-compat)  mp3 clips,      (Claude 3.5)     (jobs assíncronos
   catálogo +      PDFs/PPTX)       + Nova          — render PDF/PPTX)
   deals + quotes  Signed URLs
```

**Decisões de arquitetura:**

- **Compute:** ECS Fargate (não EC2) — zero servidor para gerenciar, scale-to-zero fora do horário comercial BR.
- **DB:** Amazon DocumentDB (compatível com MongoDB 5.0). Mantém a mesma camada que o MVP já roda localmente; zero re-escrita de queries.
- **LLM:** Amazon Bedrock dentro da VPC Sony — chama Anthropic Claude 3.5 Sonnet para o Vibe Search e Pitch E-mail sem expor briefings/dados do catálogo fora do perímetro Sony.
- **Áudio dos peak clips (15 s por faixa):** subido para `s3://sony-sync-radar-prod/clips/<track_id>.mp3`; servido via CloudFront com Signed URL válido por 1 hora.
- **Documentos gerados (One-pager PDF, Resumo PDF, Deck PPTX):** worker Lambda consome mensagens da fila SQS, renderiza com WeasyPrint + python-pptx, grava em S3, retorna URL assinada.
- **Autenticação:** login único via Sony Okta (OIDC) — fase 2. MVP atual sem login.
- **Observabilidade:** CloudWatch Logs + X-Ray trace + alarms em PagerDuty.
- **CI/CD:** GitHub Actions do org Sony → push image para ECR → ECS blue/green via CodeDeploy.

---

## 3. Stack técnica

| Camada            | Tecnologia                                             |
|-------------------|--------------------------------------------------------|
| Mobile            | Expo SDK 58 · React Native · TypeScript               |
| Navegação         | expo-router (file-based)                              |
| Estado remoto     | @tanstack/react-query                                 |
| Áudio             | expo-audio (15 s snippet a partir de `peak_moment_sec`)|
| Drag & drop       | react-native-draggable-flatlist + reanimated          |
| Backend           | Python 3.11 · FastAPI · uvicorn                       |
| LLM               | AWS Bedrock (Claude 3.5 Sonnet) via SDK boto3         |
| Banco             | Amazon DocumentDB (Mongo 5.0)                         |
| Documentos        | WeasyPrint (PDF) · python-pptx (PPTX)                 |
| Object storage    | S3 + CloudFront Signed URL                            |
| Filas/jobs        | Amazon SQS + Lambda                                    |
| Infra como código | Terraform (módulos reutilizáveis Sony)                |
| CI/CD             | GitHub Actions org Sony · ECR · CodeDeploy            |

---

## 4. Regras de negócio

### 4.1 Vibe Search — como calculamos o % de match

O Vibe Search recebe um briefing em texto livre do rep (“algo caloroso, brasileiro, sol, otimista, 30 s — cliente Natura, Dia das Mães”) e devolve 6 a 10 faixas do catálogo com um **percentual de compatibilidade de 81 a 98**.

Pipeline da IA:

1. **Pré-processamento:** o backend monta o prompt com o briefing + resumo do catálogo (apenas os campos que importam: artista, título, mood, gênero, BPM, ano, tier, descrição) — nunca envia áudio, royalties ou dados pessoais.
2. **Chamada ao modelo:** Claude 3.5 Sonnet via Bedrock devolve JSON com `track_id`, `confidence` (0-100) e `reasons` (2-3 motivos textuais por faixa).
3. **Validação:** o backend remove matches < 81 (regra de qualidade mínima Sony), ordena em decrescente, descarta duplicadas.
4. **Fallback determinístico:** se o modelo falhar ou devolver < 3 matches válidos, o backend faz um ranking baseado em overlap de palavras-chave entre briefing e campos do catálogo. Os scores do fallback ficam entre 81 e 90 e usam jitter por índice para garantir variação (sem empates).

### 4.2 Fee base e tiers de catálogo

Toda faixa do catálogo tem um `tier` e um `base_price_brl`. O tier é a marcação editorial da curadoria Sony:

| Tier            | Descrição                                               | Faixa base (R$) |
|-----------------|---------------------------------------------------------|-----------------|
| `international` | Artista internacional Sony para uso no Brasil           | 480.000 – 1.150.000 |
| `classic-br`    | Catálogo clássico Sony BR (Roberto Carlos, Djavan, Capital Inicial) | 300.000 – 650.000 |
| `hits-br`       | Hits atuais Sony/Som Livre (Luan Santana, Ludmilla, Marília) | 200.000 – 480.000 |
| `mid`           | Demais faixas do catálogo                               | 120.000 – 240.000 |

**Nota:** o `base_price_brl` já representa a “entrada” do fee — equivalente a uma licença de **6 meses · Brasil · Digital · não-exclusivo**. A partir daí, aplicamos multiplicadores.

### 4.3 Multiplicadores de cotação

Fórmula final do fee central (`mid`):

```
fee_mid = base_price_brl
        × território
        × mídia
        × prazo
        × exclusividade
```

A faixa de negociação (`low` / `high`) usa:

```
low  = fee_mid × 0.82
high = fee_mid × 1.25
```

| Fator           | Valor       | Multiplicador |
|-----------------|-------------|---------------|
| Território      | Brasil      | 1,00× |
|                 | Brasil + Lusofonia | 1,15× |
|                 | LATAM       | 1,35× |
|                 | Mundial     | 1,90× |
|                 | Regional / Estadual | 0,35× |
|                 | Capital única | 0,20× |
| Mídia           | Cinema      | 1,30× |
|                 | TV aberta   | 1,00× |
|                 | Streaming   | 0,90× |
|                 | Game        | 0,70× |
|                 | TV fechada  | 0,70× |
|                 | OOH         | 0,60× |
|                 | Digital     | 0,55× |
|                 | Redes Sociais | 0,40× |
|                 | Rádio       | 0,40× |
| Prazo           | 3 meses     | 0,70× |
|                 | 6 meses     | 1,00× |
|                 | 12 meses    | 1,60× |
|                 | 24 meses    | 2,40× |
|                 | 60 meses    | 4,00× |
| Exclusividade   | Não-exclusivo | 1,00× |
|                 | Exclusivo por categoria | 1,80× |
|                 | Totalmente exclusivo | 3,50× |

### 4.4 Workflow de um deal

```
Faixa escolhida
     │
     ▼
Deal Picker  ─► (a) anexar a deal existente
             └─► (b) criar deal novo (cliente, campanha, briefing, budget, deadline,
                     mídia, território, prazo, exclusividade)
                       │
                       ▼
                 Deal Detail  (persistente em DocumentDB)
                       │
         ┌─────────────┼─────────────────────────────┐
         ▼             ▼                             ▼
   License Quote  Pitch (2 passos)             Editar deal
   (salvar 1..N  1. gera 3 docs:               (status, deadline,
    opções pro    • One-pager PDF              campos livres)
    cliente)      • Resumo do deal PDF
                  • Deck de apresentação PPTX
                  2. gera e-mail IA referenciando
                     os anexos
```

### 4.5 Kanban

- 4 colunas fixas: `urgente`, `em-negociação`, `shortlist`, `fechado`.
- Reordenação dentro da coluna via drag-and-drop (long-press + arrastar).
- Transição entre colunas via botão “Mover” no card (menu de ações nativo).
- Briefings-modelo (não-custom) **não** podem ser movidos nem editados — só servem de template para criar deals custom.
- Card marca com borda vermelha + badge quando o `deadline` cai em ≤ 7 dias.

### 4.6 Documentos executivos

Cada deal mantém uma lista `generated_docs` em DocumentDB. Quando o rep gera um pacote novo para uma faixa, o pacote anterior **daquela faixa** é removido (sobrescrevendo). Pacotes de outras faixas do mesmo deal permanecem.

Cada pacote contém 2 ou 3 documentos:

- `onepager` — PDF detalhado da faixa, com cálculo do fee explicado.
- `deal_brief` — PDF com o resumo do deal e das faixas selecionadas.
- `pitch_deck` — PPTX com capa, briefing, uma faixa por slide (ficha + fee calculado) e slide de próximos passos.

Todos os PDFs usam marca Sony Music (vermelho `#D91627`, tipografia Helvetica Neue). O PPTX tem 13,33 × 7,5 polegadas (16:9 widescreen padrão).

---

## 5. Modelo de dados (DocumentDB)

**`catalog`** (300 faixas · imutável, versionado por releases de curadoria):
```json
{ "id": "trk_010", "title": "Verdinha", "artist": "Ludmilla",
  "tier": "hits-br", "base_price_brl": 213774,
  "mood": ["poderoso", "urbano", "festa"], ... }
```

**`deals`** (custom, criados no app):
```json
{ "id": "deal_6b79a9a30d", "client": "Natura", "project": "Dia das Mães 2027",
  "status": "em-negociação", "deadline": "2027-03-15",
  "budget_brl": 950000, "territory": "Brasil", "media": "TV + Digital",
  "duration_months": 6, "exclusivity": "não-exclusivo",
  "matched_tracks": ["trk_010", "trk_051"],
  "saved_quotes": [ { "id": "quote_...", "track_id": "trk_010",
                      "option_label": "Opção 1", "mid_brl": 342038, ... } ],
  "generated_docs": [ { "id": "pkg_...", "track_id": "trk_010",
                        "documents": [ ... ], "generated_at": "..." } ],
  "created_at": "...", "updated_at": "..." }
```

**`briefings`** (templates built-in, não editáveis): mesma estrutura, sem `saved_quotes` nem `generated_docs`.

---

## 6. Endpoints principais

| Método  | Rota                                           | Uso |
|---------|------------------------------------------------|-----|
| GET     | `/api/dashboard`                               | Métricas gerais do pipeline |
| GET     | `/api/tracks`                                  | Catálogo (com filtros opcionais) |
| GET     | `/api/tracks/{id}`                             | Detalhe da faixa |
| POST    | `/api/vibe-search`                             | Busca semântica → matches ordenados |
| POST    | `/api/license/quote`                           | Cálculo de fee (low/mid/high) |
| GET     | `/api/deals`                                   | Pipeline unificado (deals + briefings) |
| GET     | `/api/deals/{id}`                              | Detalhe do deal com faixas + cotações + docs |
| POST    | `/api/deals`                                   | Criar deal custom |
| PATCH   | `/api/deals/{id}`                              | Editar qualquer campo (status, deadline, etc) |
| POST    | `/api/deals/{id}/tracks`                       | Anexar faixa |
| DELETE  | `/api/deals/{id}/tracks/{track_id}`            | Remover faixa |
| POST    | `/api/deals/{id}/quotes`                       | Salvar opção de cotação |
| GET     | `/api/deals/{id}/docs`                         | Listar pacotes gerados |
| POST    | `/api/pitch-package`                           | Gerar 3 documentos do pitch |
| GET     | `/api/pitch-package/{track_id}/onepager.pdf`   | One-pager PDF |
| GET     | `/api/pitch-package/deal/{deal_id}.pdf`        | Resumo PDF |
| GET     | `/api/pitch-package/deal/{deal_id}.pptx`       | Deck PPTX |
| POST    | `/api/pitch-email`                             | E-mail IA gerado para pitch |

---

## 7. Cronograma

Início: **Janeiro / 2027.** Equipe mínima: 1 PM (Sony), 1 Tech Lead, 2 engenheiros full-stack, 1 designer, 1 engenheiro de dados meio-período.

| Fase   | Período (2027)      | Entregáveis |
|--------|---------------------|-------------|
| Fase 0 | Jan 06 – Jan 24 (3 sem) | Setup VPC Sony, ECR, DocumentDB, pipelines CI/CD, hand-off do MVP para o ambiente AWS Sony |
| Fase 1 | Jan 27 – Fev 28 (5 sem) | Catálogo em DocumentDB, autenticação Okta, portaria de áudio no S3 |
| Fase 2 | Mar 02 – Abr 10 (6 sem) | Vibe Search em Bedrock, kanban DnD, edição de deals, deadline, cotações |
| Fase 3 | Abr 13 – Mai 15 (5 sem) | Pacote de documentos (PDF + PPTX) via Lambda assíncrono, entrega automática por e-mail |
| Fase 4 | Mai 18 – Jun 12 (4 sem) | QA, carga, UAT com time de Sync, launch beta interno |
| Fase 5 | Jun 15 – Jun 30      | Go-live Brasil, hand-off para operação |

Total: **6 meses calendário** até go-live.

---

## 8. Custos de engenharia (6 meses, só pessoal + infra AWS)

Valores em R$, fornecedor Sony Brasil, data-base Jan 2027.

| Item | Mensal | 6 meses |
|------|-------:|--------:|
| 1 PM Sync Licensing (½ tempo)             | 18.000  | 108.000 |
| 1 Tech Lead                                | 38.000  | 228.000 |
| 2 engenheiros full-stack                   | 54.000  | 324.000 |
| 1 designer de produto                      | 24.000  | 144.000 |
| 1 engenheiro de dados (½ tempo)            | 18.000  | 108.000 |
| QA terceirizado (2 sprints)                |  —      |  48.000 |
| Infra AWS Sony (Fargate + DocDB + Bedrock) |  12.000 |  72.000 |
| Licenças SaaS (Sentry, DataDog, Figma)     |   3.500 |  21.000 |
| **CAPEX de build**                         |         | **1.053.000** |
| OPEX pós go-live (mensal, ano 1)           |  32.000 | 384.000 ano cheio |

---

## 9. Segurança e compliance

- **LGPD:** sem dados pessoais sensíveis no app. Metadados de deal armazenam só o nome do cliente/agência, que já é informação comercial pública.
- **Perímetro Sony:** tudo em VPC Sony Music, acesso via Direct Connect ou VPN corporativa. Zero chamada ao Bedrock sai da VPC — `com.amazonaws.sa-east-1.bedrock-runtime` VPC endpoint.
- **Segredos:** AWS Secrets Manager — tokens Bedrock, chaves do SendGrid (e-mail), Okta client secret.
- **Backups:** DocumentDB com snapshots diários; retenção 30 dias; S3 Versioning ativo.
- **Audit:** CloudTrail habilitado no account Sony Music, logs centralizados no SIEM corporativo.
