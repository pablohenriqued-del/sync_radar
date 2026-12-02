# Especificação Comercial — Sync Radar

**Produto:** Sync Radar (Sony Music Brasil)
**Patrocinador:** Diretoria de Sync Licensing + CFO Sony Music Brasil
**Início do projeto:** Janeiro / 2027 · **Go-live:** Junho / 2027
**Ambiente de execução:** AWS Sony (conta Sony Music Brasil, região `sa-east-1`)
**Pipeline atual (dez/2026 — baseline):** {{LIVE_PIPELINE_BRL}} em {{LIVE_BRIEFINGS}} deals ativos (catálogo de {{LIVE_CATALOG_SIZE}} faixas)

---

## 1. Problema de negócio

Hoje a equipe de Sync Licensing da Sony Music Brasil trabalha em uma salada de Excel + WhatsApp + inbox compartilhado + reuniões presenciais. Cada briefing recebido de uma agência (ex.: “preciso de uma trilha otimista, brasileira, até sexta — Natura”) consome em média **9 h de curadoria manual** até o rep entregar uma shortlist de 3 faixas, uma cotação por escrito e um deck de apresentação.

O Sync Radar automatiza esse ciclo. O rep recebe um briefing e em 20 minutos entrega:

- **Vibe Search:** shortlist filtrada por IA, 81-98% de match, com motivos.
- **License Quote:** fee low/mid/high calculado com multiplicadores do mercado BR (território, mídia, prazo, exclusividade). Pode salvar até N opções por faixa.
- **Pitch package:** one-pager PDF, resumo do deal PDF e deck PPTX prontos para o cliente, todos com marca Sony Music.
- **E-mail de pitch:** redigido pela IA com os anexos.

Ganho esperado: **-85 % no tempo de resposta por briefing** e **+28 % na conversão**, porque o rep consegue atender mais briefings na semana e entregar propostas mais rápidas e cuidadosas que a concorrência (Warner, Universal, BMG).

---

## 2. Go-to-market

O Sync Radar é uma ferramenta **interna** da Sony Music Brasil — não é um SaaS vendido para terceiros, não há client-portal externo. O cliente (agência, anunciante) recebe apenas e-mail + anexos (PDF + PPTX) assinados pelo rep.

Fases de rollout em 2027:

| Fase | Mês        | Público-alvo                                           |
|------|------------|--------------------------------------------------------|
| Beta | Junho 2027 | 5 reps sênior do núcleo de Sync Licensing SP           |
| Rollout | Julho 2027 | 100 % do time de Sync Sony Music BR (≈ 18 reps) + Som Livre |
| Expansão | Set 2027 | Núcleos Rio e Recife + time jurídico (dash de clearance) |

---

## 3. Receita incremental projetada

Base de cálculo:

- Hoje o time fecha em média **42 deals de sync licensing / ano** com ticket médio de **R$ 420.000**. Receita atual: **R$ 17,6 M / ano**.
- Com o Sync Radar, o modelo conservador projeta +28 % em deals fechados (melhor conversão + mais briefings atendidos). Ticket médio permanece.

| Métrica                               | 2026 (base) | 2027 (go-live Jul) | 2028 (ano cheio) |
|---------------------------------------|------------:|-------------------:|-----------------:|
| Deals fechados / ano                  |          42 |                 48 |               54 |
| Ticket médio (R$)                     |     420.000 |            440.000 |          460.000 |
| Receita bruta de sync                 | R$ 17,64 M |         R$ 21,12 M |       R$ 24,84 M |
| **Receita incremental vs base**       |        —    |         R$ 3,48 M  |        R$ 7,20 M |

**Margem contributiva (85 %):** R$ 2,96 M em 2027, R$ 6,12 M em 2028.

---

## 4. CAPEX de build (6 meses · Jan – Jun 2027)

Valores em R$, fornecedor Sony Brasil.

| Item                                                    | Mensal   | 6 meses  |
|---------------------------------------------------------|---------:|---------:|
| 1 PM Sync Licensing (½ tempo)                            |   18.000 |  108.000 |
| 1 Tech Lead                                              |   38.000 |  228.000 |
| 2 engenheiros full-stack                                 |   54.000 |  324.000 |
| 1 designer de produto                                    |   24.000 |  144.000 |
| 1 engenheiro de dados (½ tempo)                          |   18.000 |  108.000 |
| QA terceirizado (2 sprints)                              |        — |   48.000 |
| Infra AWS Sony (Fargate + DocDB + Bedrock + S3 + CloudFront) | 12.000 |   72.000 |
| Licenças SaaS (Sentry, DataDog, Figma Enterprise)        |    3.500 |   21.000 |
| **CAPEX total**                                          |          | **1.053.000** |

---

## 5. OPEX pós go-live (ano 1 — Julho 2027 em diante)

| Item                                                        | Mensal  | Anual   |
|-------------------------------------------------------------|--------:|--------:|
| 1 engenheiro de sustentação (full-time)                     |  27.000 | 324.000 |
| 1 engenheiro de dados (½ tempo, curadoria do catálogo)      |   9.000 | 108.000 |
| Infra AWS Sony (ambiente prod + staging)                    |   8.500 | 102.000 |
| Licenças SaaS (observabilidade, design, repositórios)       |   3.000 |  36.000 |
| Suporte jurídico on-demand (clearance avançado)             |   2.500 |  30.000 |
| **OPEX ano 1**                                              |         | **600.000** |

---

## 6. Payback e ROI

Fluxo consolidado (R$):

| Período              | Receita incremental | CAPEX / OPEX  | Resultado | Acumulado |
|----------------------|--------------------:|--------------:|----------:|----------:|
| Jan – Jun 2027 (build) |                   0 |   (1.053.000) | (1.053.000) | (1.053.000) |
| Jul – Dez 2027 (6 meses) |         3.480.000 |     (300.000) |  3.180.000 |   2.127.000 |
| Ano 2028                 |         7.200.000 |     (600.000) |  6.600.000 |   8.727.000 |

**Payback: 4,1 meses após go-live** (Nov 2027).
**ROI 18 meses (Jul/27 – Dez/28): 8,3× sobre CAPEX de build.**

---

## 7. Unit economics

| Item                                                     | Valor |
|----------------------------------------------------------|------:|
| Custo marginal por deal processado no app (compute + LLM + storage) | R$ 42 |
| Fee médio por deal                                       | R$ 440.000 |
| **Margem bruta do app por deal**                         | **99,99 %** |

O custo marginal fica baixo porque:
- Bedrock Claude 3.5 Sonnet via VPC endpoint custa cerca de R$ 0,19 por chamada de Vibe Search.
- Geração de PDF/PPTX em Lambda custa fração de centavo por documento.
- DocumentDB e S3 têm custo quase fixo mensal.

---

## 8. Métricas de sucesso (targets Jun-Dez / 2027)

| KPI                                                 | Baseline hoje | Meta Dez/27 |
|-----------------------------------------------------|--------------:|------------:|
| Tempo médio briefing → shortlist                    |          9 h  |       20 min |
| Briefings atendidos por rep / semana                |             4 |            9 |
| Conversão briefing → deal fechado                   |          32 % |         41 % |
| NPS interno do time de Sync                         |          42   |         70+  |
| % dos deals com pitch deck PPTX enviado             |         20 %  |         90 % |

---

## 9. Riscos

1. **Dependência de Bedrock/Claude:** fallback determinístico no backend garante continuidade se o modelo falhar; qualidade cai mas o fluxo não trava.
2. **Qualidade do catálogo:** o Sync Radar só é tão bom quanto os metadados. Plano Fase 2 inclui curadoria dedicada de tags de mood por 2 analistas Sony.
3. **Adoção interna:** mitigado com rollout faseado (beta → time SP → nacional) e treinamento em 2 oficinas antes do go-live.
4. **Licenciamento de áudio:** os peak clips oficiais Sony precisam ser subidos ao S3 Sony — projeto paralelo com o time de A&R para liberar 300 trechos de 15 s a partir de Fev/27.

---

## 10. Próximos passos

- **Dez/26:** apresentação do Business Case para CFO Sony Music BR (este documento).
- **Jan/27, S1:** aprovação formal · abertura do PO · time alocado · setup da conta AWS Sony dedicada.
- **Jan/27, S3:** kick-off técnico + primeiro sprint no ambiente Sony.
- **Jun/27:** go-live beta com 5 reps.
- **Jul/27:** rollout nacional time de Sync.
