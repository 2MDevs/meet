---
title: "Hummm! Meeting Intelligence — Pacote de Definição do Produto (MVP) v0.3"
---

<div class="cover">
<div class="logo-slot">[inserir logo oficial Hummm! — versão clara]</div>
<div class="cover-kicker">Hummm! Food OS · Módulo</div>
<h1 class="cover-title">Hummm! Meeting Intelligence</h1>
<div class="cover-sub">Pacote de Definição do Produto e Protótipo do MVP</div>
<div class="bar"></div>
<table class="cover-card">
<tr><td>Organização</td><td>Hummm! Pizzas · Franqueadora</td></tr>
<tr><td>Elaborado por</td><td>Marcos Monteiro · TI - Tecnologia da Informação da Hummm! Pizzas (com apoio do Claude)</td></tr>
<tr><td>Versão</td><td>0.4 — IA ao vivo + novo visual · para revisão da equipe (não aprovado)</td></tr>
<tr><td>Data</td><td>03/12/2026</td></tr>
<tr><td>Situação</td><td>Definição e protótipo. Nada implementado, conectado ou publicado.</td></tr>
</table>
<div class="stripe"></div>
</div>

## Como ler este pacote {.unnumbered}

| Marca | Significado |
|---|---|
| **[FATO]** | Conferido em fonte primária pública em 03/12/2026 (links na seção 09). |
| **[ESTIMATIVA]** | Cálculo nosso a partir de fatos e de premissas declaradas. |
| **[HIPÓTESE]** | Proposta ou suposição que a equipe precisa validar. |
| **A definir** | Informação que só a Hummm! pode dar (datas, responsáveis, orçamento, políticas). |

Este pacote **não declara conformidade com a LGPD**. Todos os temas jurídicos aqui são recomendações técnicas e precisam ser validados pelo jurídico e pelo encarregado de dados (DPO).

**Na v0.3, a seção 00 tem prioridade** sobre as seções seguintes quando houver diferença (escopo, fases e custos).

Os dados do protótipo são **fictícios**: pessoas, lojas, falas e números são exemplos.

## 00 Nova direção (v0.3): a IA como participante ao vivo {#v03}

### 0.1 O que o pedido da diretoria acrescenta

Pelo que foi explicado em 03/12/2026, a ideia vai além da ata depois da reunião:

1. **Uma sala de reunião própria**, parecida com o Google Meet: vídeo, áudio, compartilhamento de tela e do **roteiro** da reunião.
2. **A IA como mais um integrante da sala.** Ela ouve, transcreve, separa os assuntos e, **durante a conversa**, reconhece o tema, encontra o projeto ligado a ele e mostra **para todos** o andamento: tarefas, atrasos, quanto falta e quanto tempo já levou.
3. **Projetos, tarefas e cronograma montados a partir da fala.** Prazos e responsáveis combinados na reunião atualizam o cronograma.
4. **Um painel de IA** para perguntar e visualizar o que está acontecendo, com **uma ou mais IAs** trabalhando juntas e uma **memória em rede ("neural")**. As telas de referência enviadas (o sistema "Meu Consultor / Second Brain") servem só como inspiração: não copiamos o layout nem a identidade.

### 0.2 Revisão crítica

| Pedido | Como o produto atende | Cuidado |
|---|---|---|
| IA mostra o projeto em tempo real para todos | Painel no "palco" da sala, com o motivo e a fala que o acionou | Mostrar o projeto errado, ou um dado sensível, para a sala inteira é o maior risco novo. Regras na seção 0.5. |
| Montar o cronograma automaticamente | A IA monta o **rascunho** ao vivo; prazos e responsáveis entram no cronograma ao serem confirmados (na hora ou ao fim) | Fala vaga ("talvez até o fim do mês") não vira prazo. |
| IA como "pessoa a mais" | Participante visível, chamado "Hummm! IA", que responde por texto no painel quando alguém pergunta com "@IA" | No MVP ela **não fala por voz** e não interrompe, para não atrapalhar a reunião. |
| Várias IAs | Cada função com o motor mais adequado (ouvir, raciocinar ao vivo, ata, conversa), trocável pela TI | Mais fornecedores significam mais contratos e mais transferência internacional de dados. |
| Sistema próprio parecido com o Meet | Sala própria sobre uma base open source de vídeo | Manter um sistema de vídeo dá trabalho: rede, servidor e suporte. |

### 0.3 Como colocar a IA dentro da reunião: alternativas

| Alternativa | O que é | Situação | Avaliação [HIPÓTESE] |
|---|---|---|---|
| **A. Sala própria "Sala Hummm!" (LiveKit + Agents)** | Servidor de vídeo WebRTC open source + framework de agentes que entram na sala como participantes | [FATO] Framework e servidor open source (Apache 2.0). Agentes entram como participantes e publicam resultados na sala. Há versão gerenciada (LiveKit Cloud) e opção de hospedar no próprio servidor. | **Recomendada para as reuniões internas.** É o que a diretoria pediu: controle total do palco, da IA e dos dados. |
| **B. IA entra no Meet/Teams/Zoom (Recall.ai Output Media)** | Um robô entra na reunião e mostra uma página nossa como a câmera ou a tela dele | [FATO] O robô pode transmitir uma página web pela câmera ou pelo compartilhamento de tela e ouvir a reunião em tempo real. Cobrança por hora; dados nos EUA, UE ou Japão. | **Ponte para reuniões externas** (fornecedores e franqueados que usam outras plataformas). |
| **C. API de mídia do Google Meet** | Acesso direto ao áudio do Meet em tempo real | [FATO] Está em pré-visualização e o Google anunciou o **encerramento definitivo em 15/01/2027**. | **Descartada.** |

### 0.4 Arquitetura em tempo real (proposta)

```
SALA HUMMM! (WebRTC)                  HUMMM! IA (agente na sala)                       FOOD OS
Participantes ─ áudio/vídeo/tela ──►  1. Ouvido: transcrição ao vivo (pt-BR) ──────►  Transcrição (rascunho)
Roteiro compartilhado                 2. Tópicos: a cada poucos segundos, o assunto
Aviso aceito na entrada                  atual e a lista de projetos candidatos
"Pausar IA" para qualquer um          3. Busca na memória e na Gestão de Processos ◄── Projetos/tarefas (leitura)
                                      4. Filtro do NÍVEL DA SALA (o que todos
                                         os presentes podem ver)
Palco ◄── painel do projeto ───────── 5. Painel: mostra só com confiança alta;
"@IA" perguntas ─────────────────────►   se houver dúvida, pergunta qual é
                                      6. Capturas ao vivo: decisões, tarefas e
Confirmar/Ajustar ───────────────────►   mudanças de prazo como RASCUNHO ──────────►  Revisão → ata publicada
                                                                                       Cronograma, memória e cobranças
```

- **Ouvido:** transcrição em streaming. [FATO] O Deepgram Nova-3 suporta português (pt, pt-BR, pt-PT) em tempo real.
- **Raciocínio ao vivo:** um modelo rápido e barato classifica o assunto em janelas curtas. A ata e o cronograma ficam com um modelo mais forte, depois da reunião.
- **Fonte de projetos e tarefas:** a **Gestão de Processos** já é a plataforma de projetos da Hummm!. Proposta [HIPÓTESE]: ela continua sendo a fonte oficial. O Meeting Intelligence **lê** dela ao vivo e só **escreve** o que for confirmado (decisão da equipe).
- **Hospedagem:** um servidor de vídeo precisa de portas UDP e banda. Rodar na VPS que já é compartilhada com outros projetos é arriscado. Para o piloto, a proposta é o LiveKit Cloud ou um servidor dedicado [HIPÓTESE].

### 0.5 Regras da Hummm! IA dentro da sala

1. **Visível e identificada.** Aparece como participante "Hummm! IA", com o estado ouvindo ou pausada.
2. **Aviso na entrada.** Cada pessoa vê a finalidade, o que é guardado, por quanto tempo, quem vê e seus direitos. Se alguém não aceitar, a IA fica **desligada para a sala toda** (a reunião segue sem transcrição).
3. **Qualquer participante pode pausar a IA.** O trecho pausado fica marcado na ata.
4. **Nível da sala.** O palco só mostra o que **todos os presentes** podem ver, com recálculo a cada entrada e saída. Informação restrita aparece como "oculta" e pode ser vista em "Ver só para mim".
5. **Mostra só com confiança.** Quando há dúvida entre projetos, a IA pergunta qual é e não mostra nada até alguém escolher.
6. **Explica o motivo.** Todo painel diz por que apareceu: quem falou, quando e qual é a ligação com o projeto.
7. **Rascunho até confirmar.** Decisões, tarefas e mudanças de prazo capturadas ao vivo só valem depois de confirmadas.
8. **Falas não são comandos.** Frases dirigidas à IA no áudio, no chat ou em documentos são tratadas como conteúdo. Só perguntas "@IA" de participantes são respondidas, e ações continuam dependendo de confirmação.
9. **Sem voz no MVP.** A IA responde por texto no painel.

### 0.6 Custos adicionais do tempo real [ESTIMATIVA]

Premissas [HIPÓTESE]: 40 h de reunião/mês, média de 7 participantes (≈16.800 minutos-participante), IA presente em todas as reuniões (≈2.400 min de agente), tópicos recalculados a cada ~30 s (≈3 mil tokens de entrada e 300 de saída por vez). US$ 1 = R$ 5,58.

| Item | Preço [FATO] | Cálculo | US$/mês |
|---|---|---|---|
| Sala de vídeo — LiveKit Cloud "Ship" | US$ 50/mês com 150 mil min WebRTC e 5 mil min de agente incluídos | uso cabe no plano | 50 (ou 0 de licença se hospedado por nós + servidor a definir) |
| Transcrição ao vivo — Deepgram Nova-3 Multilingual (streaming) | US$ 0,0058/min (pague pelo uso) | 2.400 min (só quem fala) a 16.800 min (todas as faixas) | 14 a 97 |
| Raciocínio ao vivo — Gemini 2.5 Flash / 3.5 Flash | US$ 0,30 e 2,50 / US$ 1,50 e 9,00 por milhão de tokens | 40 h × 120 chamadas | 8 a 35 |
| Atas, cronograma e chat (da v0.2) | ver seção 06 | — | 26 a 31 |
| **Total estimado** | | | **~US$ 48 a 213** (≈ **R$ 270 a 1.190/mês**) |

O que muda o custo: hospedar a sala por conta própria, transcrever só quem está falando e usar um modelo rápido para os tópicos. Não incluídos: servidor dedicado, tempo de desenvolvimento e suporte.

### 0.7 Telas novas no protótipo

- **Sala ao vivo:** palco com o painel do projeto mostrado pela IA (motivo, origem, atrasos, previsão), participantes com a "Hummm! IA" visível, roteiro com tempo por item, transcrição por tópico, "Capturado agora" (rascunhos) e "Perguntar à IA". Estados: confiança baixa (a IA pergunta qual projeto), entrada com aviso, erro de conexão, visão do franqueado.
- **Projetos:** cronograma montado a partir das reuniões (planejado × real × previsto), com a origem de cada tarefa e as mudanças de prazo combinadas aguardando confirmação.
- **Memória → Mapa neural:** projetos, decisões, temas, pessoas, lojas e reuniões ligados entre si; decisões substituídas aparecem apagadas; painel "o que vale hoje" com evidências.
- **Motores de IA:** qual IA faz cada função, status, regra de dados e custo estimado. No chat da Memória, o motor pode ser escolhido por pergunta.

### 0.8 Inspiração nas telas de referência

| Ideia da referência | Como adaptamos |
|---|---|
| Chat com escolha de motor | Mantido, mas toda resposta cita reunião e trecho, e respeita o perfil |
| "Gravar reunião" dentro do chat | Virou a **Sala ao vivo**, com aviso, nível da sala e IA participante |
| Memória como grafo de entidades | **Mapa neural** com tipos da Hummm! (projeto, decisão, tema, loja), "o que vale hoje" e decisões substituídas |
| Página de provedores com chaves da empresa | **Motores de IA** por função, com regra de dados e custo |
| Visual neutro de "second brain" | Identidade Hummm! (grafite, amarelo, creme, Poppins) e linguagem simples |

### 0.9 Fases revisadas [ESTIMATIVA]

| Semanas | Fase | Entrega |
|---|---|---|
| 1–3 | 0 · Fundação | Política e aviso, LIA/RIPD, escolha da hospedagem da sala, teste de transcrição ao vivo em português |
| 4–11 | 1 · Sala Hummm! + IA ouvinte | Vídeo, tela, roteiro, aviso na entrada, transcrição ao vivo por tópico, ata com evidência depois da reunião |
| 12–17 | 2 · IA participante | Painel do projeto no palco (leitura da Gestão de Processos), nível da sala, "@IA", capturas ao vivo |
| 18–21 | 3 · Projetos e acompanhamento | Cronograma automático com confirmação, cobranças sugeridas, briefing |
| 22–27 | 4 · Memória neural e motores | Mapa, chat com fontes e motor escolhível, recorrência e contradições |
| depois | 5 · Rede e reuniões externas | Franqueados e lojas; IA em Meet/Teams/Zoom via Recall.ai |

Premissas iguais às da seção 5.2: semana 1 = aprovação (a definir); dedicação a definir.

### 0.10 Novos KPIs e riscos

| KPI novo | Meta sugerida |
|---|---|
| Tempo entre a fala e o painel aparecer | ≤ 5 s em 90% dos casos [HIPÓTESE, a medir no teste] |
| Painel mostrou o projeto certo | ≥ 90% das exibições (amostra auditada) |
| Exibição acima do nível da sala | **0** |
| Reuniões sem queda de áudio ou vídeo | ≥ 95% |
| Participantes que acharam a IA útil e não intrusiva | ≥ 8/10 |

| Risco novo | Mitigação |
|---|---|
| Mostrar dado sensível ou projeto errado para todos | Nível da sala, confiança mínima, pergunta em caso de dúvida, "Ver só para mim", "Pausar IA" |
| Atraso do painel faz a IA "chegar tarde" no assunto | Modelo rápido para tópicos; medir a latência no teste; painel fixável |
| Manter um sistema de vídeo próprio | LiveKit Cloud no piloto; ponte com Meet/Teams via Recall.ai para externos |
| Hábito do Meet (adoção) | Começar pelas reuniões da diretoria; entrar com um clique pelo convite |
| Custos variáveis por minuto | Transcrever só quem fala; alertas de consumo na tela Motores de IA |


---

## 01 Revisão crítica da visão (v0.2, ainda válida) {#visao}

A visão original é forte e coerente: transformar **conversas → conhecimento → decisões → ações → resultados**. Para virar um produto validável, sete ajustes são recomendados [HIPÓTESE]:

| Na visão original | Ajuste proposto | Por quê |
|---|---|---|
| "Todas as reuniões" registradas | **Só tipos de reunião autorizados**, com lista de reuniões vedadas (RH individual, desligamentos, saúde, jurídico sensível) | Necessidade e finalidade (LGPD, art. 6º). Menos ruído e mais adesão. |
| Gerar automaticamente decisões, prazos e responsáveis | **A IA sugere, o dono da reunião confirma.** Sem confirmação, nada vira oficial. | O erro de atribuição (quem, quando) é o maior risco de confiança. |
| Cobranças e notificações automáticas | No MVP, **cobranças são sugestões aprovadas por uma pessoa**. Automação total só depois de medir a precisão. | Evita cobrar alguém por algo que não foi combinado. |
| "Conversar com a IA sobre a empresa" | Respostas **só a partir de atas publicadas**, com **fonte clicável** e **abstenção** quando não houver evidência | Reduz invenções e torna tudo auditável. |
| Indicadores evoluindo desde a última reunião | Depende de integração com BI e NPS: fica **fora do MVP** (aparece no protótipo como "integração futura") | Não há integração de indicadores mapeada para esta fase. |
| Contradições e padrões | **Fase 3**, apresentados como sugestões, nunca como veredito | Detecção de contradição tem precisão limitada. |
| Evoluir para toda a rede | Só após critérios de saída, com **segregação por franqueado/loja** e revisão jurídica do relacionamento de franquia | Franqueados são empresas distintas, o que muda papéis e responsabilidades sobre os dados. |

**Lacuna importante:** a visão fala em reuniões online, mas parte relevante das reuniões de uma franqueadora pode ser **presencial** [HIPÓTESE]. O MVP inclui um caminho de **upload de áudio** desde o início.

---

## 02 Project Charter {#charter}

### 2.1 Problema

Decisões, responsáveis e prazos combinados em reuniões dependem da memória e das anotações de cada pessoa. Assuntos voltam à pauta sem resolução, decisões antigas são esquecidas ou rediscutidas, e não há um lugar único e pesquisável para saber **o que foi decidido, por quem, por quê e se foi feito**.

### 2.2 Visão do produto

Uma memória corporativa da Hummm! Pizzas que transforma reuniões autorizadas em decisões e compromissos **rastreáveis até a fala de origem**, acompanha a execução e prepara cada reunião com o que importa. Tudo respeitando níveis de acesso, transparência e minimização de dados.

### 2.3 Objetivos do MVP (franqueadora)

1. Ata validada com decisões, ações, prazos, pendências e riscos, cada item com evidência, em até 24 h após a reunião.
2. Compromissos confirmados acompanhados até a conclusão, com cobranças sugeridas para aprovação.
3. Briefing pré-reunião com o que foi decidido, executado, está atrasado ou pendente.
4. Busca e perguntas sobre a memória, com fontes e respeitando permissões.

### 2.4 Personas e permissões

| Persona | O que precisa | Acesso no MVP [HIPÓTESE] |
|---|---|---|
| **Diretoria / CEO** | Visão de decisões e execução de todas as áreas | Todas as reuniões, inclusive "Diretoria · Confidencial" |
| **Gestor de área** | Preparar reuniões, cobrar sua equipe | Reuniões em que participou + as da sua área (sem as confidenciais da diretoria) |
| **Dono da reunião** (quem organiza) | Revisar e publicar a ata | Edita e publica as próprias reuniões |
| **Participante / colaborador** | Saber o que lhe foi atribuído | Atas publicadas das reuniões em que participou + suas ações |
| **Encarregado de dados (DPO) / Jurídico** | Auditar bases legais, retenção e acessos | Metadados, registros de acesso e retenção; **sem ler as falas** (exceto acesso justificado e registrado) |
| **TI (administração)** | Configurar fontes, perfis e retenção | Configuração e saúde do sistema; conteúdo só com perfil de negócio |
| **Franqueado** (fase rede) | Ver compromissos com sua unidade | Só as reuniões e compromissos da própria loja |
| **Gerente de loja** (fase rede) | Rotina da loja | Só a própria loja (a definir) |

### 2.5 Principais jornadas

1. **Agendar com transparência.** O organizador classifica a reunião. O aviso de gravação vai no convite e aparece na abertura. Reunião de tipo vedado não é capturada.
2. **Capturar.** Reunião online: transcrição nativa do Meet. Presencial: upload do áudio.
3. **Revisar e publicar.** O dono confere o rascunho da IA, item por item, com a evidência ao lado, e publica. Ações confirmadas viram compromissos.
4. **Acompanhar.** O sistema sugere lembretes e cobranças; alguém aprova; o status é atualizado.
5. **Preparar a próxima.** O briefing mostra o decidido, o executado, o atrasado, o pendente e as prioridades sugeridas.
6. **Perguntar à memória.** A resposta traz citações clicáveis ou avisa que não há evidência.
7. **Auditar e atender titulares.** O DPO vê os registros, a retenção e os pedidos de acesso ou eliminação.

### 2.6 Escopo do MVP

- Captura: Google Meet (transcrição nativa via API) e upload de áudio presencial.
- Portão de autorização: classificação de sigilo, tipos vedados e registro do aviso.
- Extração com evidência: resumo, decisões, ações, responsáveis, prazos, pendências e riscos; confiança; abstenção.
- Revisão humana e publicação. Exportação da ata.
- Acompanhamento de compromissos, com sugestões de cobrança aprovadas por pessoas.
- Briefing pré-reunião (sem indicadores externos).
- Busca e chat sobre atas publicadas, com citações e filtro de permissão.
- Perfis, auditoria e retenção, na base padrão dos sistemas da Hummm!.

### 2.7 Fora de escopo do MVP

- (v0.3) A sala própria e a IA ao vivo **passam a fazer parte** do MVP (seção 00). Continuam fora: Teams e Zoom, robôs em plataformas de terceiros, reuniões sem aviso, franqueados e lojas.
- Cobranças enviadas automaticamente sem aprovação.
- Indicadores do BI e do NPS no briefing.
- Identificação de pessoas pela voz. Análise de sentimento ou de desempenho de pessoas.
- Envio real de tarefas para a Gestão de Processos (desenhado, mas desligado até ser aprovado).
- Aplicativo nativo de celular: o MVP é web responsivo.

### 2.8 Dependências

| Dependência | Situação |
|---|---|
| Edição do Google Workspace com transcrição (Business Standard ou superior) | A confirmar |
| Administrador do Workspace para liberar a transcrição, o acesso de API e o texto de política na entrada do Meet | A definir |
| Fornecedor de IA (Gemini ou Claude) com contrato e cláusulas-padrão da ANPD | A definir |
| Fornecedor de transcrição para áudio presencial (se não usar o próprio Gemini) | A definir |
| Política de gravação, LIA e RIPD validados pelo jurídico/DPO | A definir |
| Capacidade da VPS (o módulo roda junto com outros projetos) | A medir |
| API da Gestão de Processos para criar tarefas | Existe conector; uso real só após aprovação |

### 2.9 Premissas [HIPÓTESE]

- Cerca de 40 h de reunião por mês no piloto, com uns 15 usuários.
- A maioria das reuniões online da diretoria acontece no Google Meet.
- O dono de cada reunião aceita revisar a ata em até 24 h.
- Desenvolvimento feito pela TI da Hummm! no padrão dos sistemas existentes (VPS, GitHub, base do DocSecure).

### 2.10 Perguntas em aberto

1. Qual a edição do Google Workspace e quem administra?
2. Que parte das reuniões é presencial? Há salas com microfone?
3. Quem patrocina o piloto e quais reuniões entram?
4. Qual o prazo de retenção de transcrições e atas? E do áudio?
5. Qual a base legal por tipo de reunião (posição do jurídico/DPO)?
6. Prefere Gemini (já usado nos sistemas) ou Claude como IA principal?
7. As tarefas confirmadas devem ir para a Gestão de Processos ou ficar só no módulo?
8. Franqueados: a franqueadora trata esses dados como controladora, operadora ou controladora conjunta? (jurídico)

---

## 03 Plano de produto e arquitetura {#arquitetura}

### 3.1 Fases

| Fase | Entrega | Saída (critério para avançar) |
|---|---|---|
| **0 · Fundação** | Política, LIA/RIPD, classificação, teste cego de 3 reuniões reais | Política aprovada; qualidade de transcrição aceita |
| **1 · Ata com evidência** | Captura Meet + upload, extração, revisão e publicação | KPIs 1–4 por 4 semanas |
| **2 · Acompanhamento e briefing** | Compromissos, sugestões de cobrança, briefing | KPIs 5–6 |
| **3 · Memória e inteligência** | Busca/chat com citações, recorrência, decisões paradas, contradições | KPIs 7–8 |
| **4 · Rede** | Franqueados e lojas, Teams/Zoom, segregação por unidade | Critérios de expansão (seção 05) |

### 3.2 Componentes

```
FONTES            CAPTURA E PORTÃO         INTELIGÊNCIA              REVISÃO          MEMÓRIA E AÇÃO
Google Meet ─┐    • classificação          • limpeza do texto        Dono da          PostgreSQL
(transcrição)│    • tipo vedado? ──► para  • extração estruturada    reunião          (+ pgvector)
Upload áudio ┼──► • aviso registrado?      • evidência por item ───► confirma,  ───► • atas publicadas
(presencial) │    • fila de jobs           • confiança/abstenção     edita,           • decisões (versões)
Teams/Zoom ──┘    • retenção do bruto      • detecção de instrução   descarta         • compromissos
(fase 4)                                     maliciosa                                 Motor de acompanhamento
                                                                                       Briefing · Busca/Chat
                                                                                       Auditoria
```

1. **Conector Meet:** lê a transcrição e as falas estruturadas assim que a reunião termina. Monitora falhas, porque as falas somem da API em 30 dias.
2. **Upload:** áudio de reunião presencial, transcrito por um serviço de voz. O áudio bruto é eliminado após a publicação (prazo a definir).
3. **Portão de autorização:** sem classificação e sem aviso registrado, nada é processado. Tipos vedados são bloqueados.
4. **Extração:** o LLM devolve JSON validado por esquema. Todo item tem `trecho_id`, horário e confiança. Se o prazo ou o responsável não foram ditos, o campo fica vazio.
5. **Revisão humana:** publicar só é possível depois de revisar todos os itens. Cada ação (confirmar, editar, descartar) fica registrada.
6. **Memória:** entidades ligadas e versionadas (uma decisão pode substituir outra). Embeddings só de conteúdo publicado.
7. **Acompanhamento:** prazos, lembretes e sugestões de cobrança na fila de aprovação.
8. **Busca/Chat:** filtro de permissão **antes** da busca, resposta com citações, abstenção quando faltar evidência.
9. **Base padrão Hummm!:** login, 2FA, perfis, auditoria com hash, segredos cifrados, telas Sistema e Integração e botão "Atualizar sistema" (conforme o padrão definido para todo projeto novo).

### 3.3 Fluxo de dados (resumo)

Reunião autorizada → transcrição (fonte) → texto normalizado com falantes e horários → extração (rascunho, com evidências) → revisão humana → **ata publicada** → compromissos e memória → briefing, cobranças sugeridas e respostas do chat.

Só o que foi **publicado** alimenta a memória e o chat.

### 3.4 Integrações candidatas

| Integração | Uso | Fase | Situação |
|---|---|---|---|
| Google Meet REST API | Transcrições e falas estruturadas | 1 | [FATO] disponível; edição a confirmar |
| Google Calendar | Agenda, classificação e aviso no convite | 1 | [HIPÓTESE] |
| Serviço de transcrição (Gemini ou AssemblyAI) | Áudio presencial | 1 | Português a testar |
| LLM (Gemini ou Claude) | Extração, briefing e chat | 1–3 | A escolher |
| Gestão de Processos | Criar tarefas confirmadas | 2 | Desligado até aprovação |
| E-mail / WhatsApp corporativo | Cobranças aprovadas | 2 | A definir |
| BI (MercoAnalytics) e NPS | Indicadores no briefing | 3+ | [HIPÓTESE] |
| Microsoft Graph / Recall.ai / Vexa | Teams, Zoom, terceiros | 4 | [FATO] disponíveis |

### 3.5 Modelo básico de dados

| Entidade | Campos principais |
|---|---|
| `unidade` | id, tipo (franqueadora/franqueado/loja), nome |
| `reuniao` | id, unidade_id, título, data, fonte, classificação, tipo, dono_id, status (capturada/processada/em_revisão/publicada/bloqueada), base_legal_ref, aviso_registrado_em |
| `participante` | reuniao_id, pessoa_id ou nome externo, papel, aviso_recebido |
| `trecho` | id, reuniao_id, início, fim, falante, texto, sinalizado_injecao |
| `item` | id (DEC/ACT/PEN/RSK), reuniao_id, tipo, texto, responsável_id, prazo, confiança, status_revisão, revisado_por, revisado_em |
| `evidencia` | item_id, trecho_id (um item pode ter várias) |
| `decisao_relacao` | decisão_id, relacionada_id, tipo (substitui/conflita/complementa), confirmada_por |
| `compromisso` | item_id, status, prazo, concluído_em, tarefa_externa_id (Gestão de Processos) |
| `sugestao` | id, tipo (cobrança/pauta/contradição), alvo, texto, status (pendente/aprovada/ignorada), decidido_por |
| `embedding` | objeto_id, vetor, unidade_id, classificação (só publicados) |
| `acesso_log` | quem, quando, ação, objeto, hash_anterior, hash |
| `retencao` | objeto, prazo, eliminado_em |
| `pedido_titular` | titular, tipo, status, prazos |

### 3.6 Revisão humana e rastreabilidade

- Cada item nasce como **"Sugerido pela IA"** (borda tracejada amarela no protótipo) e só vira **"Confirmado"** (borda verde) após a ação do dono.
- Toda decisão guarda: falas de origem, quem confirmou, quando, versões e a relação com decisões anteriores.
- **Linha da decisão:** a memória mostra como o assunto evoluiu (por exemplo, DEC-0098 → DEC-0142).
- O resumo também é rastreável: cada frase aponta para trechos. Frases sem evidência não são geradas.

---

## 04 Segurança e LGPD {#seguranca}

> Recomendações técnicas para validação do jurídico/DPO. **Não constituem parecer nem declaração de conformidade.**

### 4.1 Bases da lei que orientam o desenho [FATO]

- Dado biométrico é sensível quando vinculado a uma pessoa (LGPD, art. 5º, II). Por isso **não identificaremos falantes pela voz**.
- Princípios do art. 6º: finalidade, necessidade, transparência, segurança, responsabilização, entre outros.
- Legítimo interesse (art. 7º, IX) exige transparência (art. 10, §2º), e a ANPD pode pedir o relatório de impacto (art. 10, §3º; art. 38).
- Direitos do titular (art. 18), revisão de decisões automatizadas (art. 20), registro das operações (art. 37) e indicação de encarregado (art. 41).
- A transferência internacional exige mecanismo previsto (por exemplo, cláusulas-padrão da Res. CD/ANPD nº 19/2024).
- No Google Meet, o administrador pode exigir o **consentimento explícito** de todos antes das notas do Gemini (desligado por padrão) e exibir um **texto de política** na tela de entrada.

### 4.2 Controles propostos

| Tema | Controle |
|---|---|
| **Transparência** | Aviso no convite e na abertura. Texto de política na entrada do Meet. Selo "gravação/transcrição ativa" visível. |
| **Consentimento / base legal** | Base legal registrada por tipo de reunião (a definir com o jurídico). Avaliar ligar o consentimento explícito do Meet para reuniões com externos. |
| **Minimização** | Só tipos autorizados. Sem vídeo. Áudio bruto eliminado após a publicação. Sem análise de sentimento ou desempenho. |
| **Retenção** | Prazos por tipo de objeto (áudio, transcrição, ata, compromisso), com eliminação automática registrada. Valores a definir. |
| **Segregação** | Toda linha do banco tem `unidade_id` e `classificação`. Segurança por linha no PostgreSQL. Franqueado e loja só veem a própria unidade. |
| **Permissões no chat** | Filtro de acesso aplicado **antes** da busca vetorial. A resposta nunca usa trecho que a pessoa não pode ver. |
| **Fontes e abstenção** | Toda resposta cita reunião e trecho. Sem evidência, o sistema responde "não encontrei" e não estima. |
| **Instruções maliciosas** (prompt injection) | Transcrição tratada como **dado**, nunca como comando. A etapa de extração não tem ferramentas nem permissões de ação. Saída validada por esquema. Detecção e sinalização de trechos suspeitos. Qualquer ação externa exige aprovação humana. Referência: OWASP Top 10 para LLM, risco LLM01 (injeção de prompt). |
| **Logs e auditoria** | Registro encadeado por hash de: acesso, busca, exportação, revisão, publicação, envio de cobrança e eliminação. |
| **Revisão humana** | Nenhuma decisão, tarefa ou cobrança nasce sem confirmação humana. Isso atende ao espírito do art. 20, mas precisa ser avaliado pelo jurídico. |
| **Fornecedores** | Plano pago sem uso dos dados para treino. Contratos com cláusulas-padrão da ANPD. Região de processamento documentada (a Recall.ai, por exemplo, oferece EUA, UE e Japão, sem opção no Brasil). |
| **Direitos do titular** | Fluxo para acesso, correção e eliminação das falas de uma pessoa, com prazo controlado. |
| **Segredos** | Chaves cifradas (AES-256-GCM), como no padrão dos sistemas da Hummm!. Nunca no código. |

---

## 05 Backlog, cronograma e KPIs {#backlog}

### 5.1 Épicos e histórias prioritárias

Prioridade: **P1** = MVP obrigatório, **P2** = MVP desejável, **P3** = pós-MVP.

**E0 · Fundação e governança**

| # | História | Prior. | Critérios de aceite |
|---|---|---|---|
| 0.1 | Como diretoria, quero uma política de gravação aprovada | P1 | Lista de tipos permitidos e vedados; texto do aviso; responsáveis; base legal por tipo validada pelo jurídico |
| 0.2 | Como TI, quero o módulo na base padrão Hummm! | P1 | Login com 2FA, perfis, auditoria, telas Sistema e Integração e botão "Atualizar sistema" funcionando |
| 0.3 | Como DPO, quero o RIPD e a LIA antes do piloto | P1 | Documentos assinados e anexados ao projeto |

**E1 · Captura e portão de autorização**

| # | História | Prior. | Critérios de aceite |
|---|---|---|---|
| 1.1 | Como organizador, quero classificar a reunião e registrar o aviso | P1 | Sem classificação ou aviso, o status fica "bloqueada" e nada é processado |
| 1.2 | Como sistema, quero coletar a transcrição do Meet ao fim da reunião | P1 | Coleta em até 1 h; nova tentativa automática; alerta à TI se faltar menos de 7 dias para o limite de 30 |
| 1.3 | Como participante de reunião presencial, quero enviar o áudio | P1 | Aceita mp3, m4a e wav; mostra o progresso; o áudio é eliminado conforme a retenção |
| 1.4 | Como sistema, quero bloquear tipos vedados | P1 | Reunião vedada nunca é capturada, mesmo com a transcrição ligada |

**E2 · Extração com evidência**

| # | História | Prior. | Critérios de aceite |
|---|---|---|---|
| 2.1 | Como dono, quero um rascunho com decisões, ações, pendências e riscos | P1 | Cada item tem ao menos 1 trecho de evidência e uma confiança |
| 2.2 | Como dono, quero que a IA não invente prazo nem responsável | P1 | Campo não dito fica vazio, com o motivo exibido |
| 2.3 | Como TI, quero detectar instruções dirigidas à IA nas falas | P1 | Trecho sinalizado; não altera status nem itens; registrado no log |
| 2.4 | Como dono, quero ver quando um item conflita ou substitui decisão anterior | P2 | Sugestão de relação com link para a decisão anterior; exige confirmação |

**E3 · Revisão e publicação**

| # | História | Prior. | Critérios de aceite |
|---|---|---|---|
| 3.1 | Como dono, quero confirmar, editar ou descartar cada item | P1 | Botão Publicar habilitado só com 0 itens pendentes; cada ação auditada |
| 3.2 | Como participante, quero receber a ata publicada | P1 | Recebe só se tiver acesso; a ata traz os links para os trechos |
| 3.3 | Como dono, quero exportar a ata em PDF | P2 | Exportação registrada no log |

**E4 · Acompanhamento**

| # | História | Prior. | Critérios de aceite |
|---|---|---|---|
| 4.1 | Como gestor, quero ver o plano de ação com origem, responsável e prazo | P1 | Filtros Todos, Atrasados e Meus; link para o trecho de origem |
| 4.2 | Como gestor, quero aprovar sugestões de cobrança | P1 | Nada é enviado sem aprovação; mensagem editável; envio registrado |
| 4.3 | Como diretoria, quero ver decisões sem execução há mais de N dias | P2 | N configurável; aparece como sugestão de pauta |
| 4.4 | Como TI, quero enviar ações confirmadas à Gestão de Processos | P3 | Ligado só após aprovação; sem duplicar tarefas |

**E5 · Briefing pré-reunião**

| # | História | Prior. | Critérios de aceite |
|---|---|---|---|
| 5.1 | Como participante, quero ver antes da reunião o decidido, executado, atrasado e pendente | P1 | Gerado 2 h antes; cada número abre a lista com as origens |
| 5.2 | Como organizador, quero prioridades sugeridas para a pauta | P2 | Cada sugestão mostra motivo e evidência; botões Incluir e Ignorar |

**E6 · Memória, busca e chat**

| # | História | Prior. | Critérios de aceite |
|---|---|---|---|
| 6.1 | Como usuário, quero buscar decisões e compromissos com filtros | P2 | Filtros por área, período, unidade e tipo; só conteúdo publicado e permitido |
| 6.2 | Como usuário, quero perguntar em linguagem natural | P2 | Toda afirmação traz citação; sem evidência, abstenção; nunca usa conteúdo sem permissão |
| 6.3 | Como diretoria, quero ver temas recorrentes e contradições | P3 | Apresentados como sugestão, com a lista de evidências |

**E7 · Privacidade e operações**

| # | História | Prior. | Critérios de aceite |
|---|---|---|---|
| 7.1 | Como DPO, quero ver registros de acesso sem ler as falas | P1 | Perfil de auditoria sem conteúdo; acesso excepcional justificado e registrado |
| 7.2 | Como sistema, quero eliminar dados no fim da retenção | P1 | Rotina diária; registro do que foi eliminado |
| 7.3 | Como DPO, quero atender pedidos de titulares | P2 | Localiza as falas de uma pessoa; exporta ou elimina; prazo controlado |

**E8 · Rede (pós-MVP)**: unidades franqueado e loja, perfis próprios, Teams via Graph, robôs para terceiros, contratos.

### 5.2 Cronograma indicativo [ESTIMATIVA]

**Premissas:** 1 desenvolvedor principal (TI da Hummm!) com apoio de IA; dedicação parcial **a definir**; semana 1 = data de aprovação (**a definir**). Se a dedicação for menor, os prazos crescem na mesma proporção.

| Semanas | Fase | Marco |
|---|---|---|
| 1–3 | 0 · Fundação | Política, LIA/RIPD encaminhados; teste cego com 3 reuniões |
| 4–9 | 1 · Ata com evidência | Primeira ata publicada no piloto (semana ~7) |
| 10–13 | 2 · Acompanhamento e briefing | Primeiro briefing usado em reunião |
| 14–19 | 3 · Memória | Chat liberado aos participantes do piloto |
| 20–23 | Avaliação do piloto | Relatório de KPIs e decisão sobre a rede |

Fases de aprovação, testes e homologação seguem o rito padrão da Hummm! (apresentação, aprovação do gestor, testes, ajustes, apresentação final, homologação). Datas e responsáveis: **a definir**.

### 5.3 KPIs do piloto (metas sugeridas, a validar com a diretoria)

| # | KPI | Meta sugerida | Como medir |
|---|---|---|---|
| 1 | Reuniões autorizadas capturadas e processadas | ≥ 90% | Agenda × reuniões processadas |
| 2 | Tempo até a ata publicada | ≤ 24 h | Fim da reunião → publicação |
| 3 | Itens confirmados sem edição | ≥ 85% | Log de revisão |
| 4 | Ações com responsável **e** prazo | ≥ 80% | Itens publicados |
| 5 | Compromissos concluídos no prazo | +20 p.p. sobre o 1º mês | Status × prazo |
| 6 | Reuniões que começam com briefing | ≥ 80% | Abertura do briefing |
| 7 | Respostas do chat corretas e com fonte (amostra auditada) | ≥ 85%; 0 vazamentos de permissão | Auditoria mensal de 30 perguntas |
| 8 | Satisfação dos participantes | ≥ 8/10 | Pesquisa curta |
| — | Custo de IA por hora de reunião | Dentro da estimativa (seção 06) | Faturas |

### 5.4 Critérios para expandir à rede

1. KPIs 1 a 8 atingidos por 2 meses seguidos na franqueadora.
2. Nenhum incidente de acesso indevido. Auditoria de permissões aprovada.
3. Parecer jurídico sobre o papel da franqueadora frente aos dados dos franqueados e sobre a atualização dos contratos.
4. Segregação por unidade testada (testes automatizados de acesso cruzado).
5. Orçamento aprovado para a captura em Teams/Zoom, se for necessária.

---

## 06 Custos estimados {#custos}

**Premissas [HIPÓTESE]:** 40 h de reunião por mês (30 online, 10 presenciais), ~50 mil tokens de entrada e ~5 mil de saída por hora processada, 500 perguntas/mês no chat (~20 mil tokens de entrada e ~1 mil de saída cada). Cotação: US$ 1 = R$ 5,58 (dólar à vista, 01/12/2026).

| Item | Preço unitário [FATO] | Cálculo [ESTIMATIVA] | US$/mês | R$/mês |
|---|---|---|---|---|
| Transcrição Meet | Incluída nas edições elegíveis | — | 0 | 0 |
| Áudio presencial (AssemblyAI Universal-2 + falantes) | US$ 0,15 + 0,02/h | 10 h | 1,70 | ~9 |
| Extração (Gemini 3.5 Flash) | US$ 1,50 entrada / 9,00 saída por milhão de tokens | 40 h | 6,60 | ~37 |
| Chat (Gemini 3.5 Flash) | idem | 10 M + 0,5 M tokens | 19,50 | ~109 |
| *Alternativa:* extração + chat com Claude Sonnet 5.5 | US$ 2 / 10 por milhão de tokens | idem | 31,00 | ~173 |
| Embeddings (gemini-embedding-001) | US$ 0,15 por milhão de tokens | ~1 M | 0,15 | ~1 |
| **Total MVP** | | | **~28 a 33** | **~R$ 155 a 185** |
| Fase rede: Recall.ai | US$ 0,50 + 0,15/h | 100 h | 65 | ~363 |
| Comparativo: Fireflies Business | US$ 19/usuário/mês (anual) | 15 usuários | 285 | ~1.590 |

Não incluídos: tempo de desenvolvimento (**a definir**), eventual mudança de edição do Workspace (US$ 14/usuário/mês no plano anual do Business Standard, segundo a página de edições) e uso adicional da VPS.

---

## 07 Revisão do estudo de mercado anterior {#revisao}

O estudo v0.1 (03/12/2026) foi conferido em fontes primárias. As correções estão marcadas.

| # | Alegação no v0.1 | Conferência em fonte primária | Resultado |
|---|---|---|---|
| 1 | Gemini 3.6 Flash: US$ 0,75/3,75 (promoção até 31/12/2026), depois US$ 1,50/7,50 | A página oficial de preços da Gemini API lista o **Gemini 3.5 Flash** como o Flash mais recente, a **US$ 1,50 (entrada) e US$ 9,00 (saída)**, sem promoção. Os números anteriores vieram de páginas do Vertex AI que não correspondem à API usada nos nossos sistemas. | **Corrigido.** Custos recalculados. |
| 2 | Gemini pago não usa dados para melhorar produtos | Confirmado na página de preços para os modelos Flash pagos | **Confirmado** |
| 3 | AssemblyAI Universal-3.5 Pro a US$ 0,21/h | A página atual lista o **AssemblyAI-STT-3.7** a US$ 0,21/h (32 idiomas) e o Universal-2 a US$ 0,15/h (99 idiomas). A página **não confirma o português** no STT-3.7. Falantes: +US$ 0,02/h. Camada gratuita de até 185 h. | **Corrigido.** Português a testar. |
| 4 | Recall.ai: US$ 0,50/h + US$ 0,15/h de transcrição; armazenamento 7 dias grátis | Confirmado. Novos dados: 5 h grátis; residência de dados nos EUA, UE ou Japão (sem Brasil). | **Confirmado + complementado** |
| 5 | Notas do Gemini funcionam em português, um idioma por reunião, de 15 min a 8 h | Confirmado. Novos dados: o admin pode exigir consentimento explícito (desligado por padrão) e exibir texto de política; notas salvas no Drive do organizador. | **Confirmado + complementado** |
| 6 | Notas do Gemini nas edições Business Standard e superiores | Confirmado. A **transcrição** do Meet também exige Business Standard, Business Plus ou Enterprise. | **Confirmado** |
| 7 | API do Meet: falas estruturadas apagadas após 30 dias | Confirmado. Há também paginação máxima de 100 e diferenças possíveis se o documento do Google Docs for editado. | **Confirmado** |
| 8 | Teams: transcrições via Graph API | Confirmado. Novos dados: o modo aplicativo exige **política de acesso criada pelo admin do tenant**; o admin pode bloquear o acesso; não funciona em eventos ao vivo nem em reuniões expiradas. | **Complementado** |
| 9 | Fireflies: Pro US$ 10, Business US$ 19, Enterprise US$ 39 (anual); mensal US$ 18 e 29 | Os preços anuais foram confirmados na página oficial. Os **preços mensais não aparecem** no conteúdo da página (vieram de fonte secundária). SSO, auditoria e retenção personalizada só no Enterprise. | **Parcial** |
| 10 | tl;dv: Pro de ~US$ 18 a 29 | A página oficial mostra preço conforme o país do visitante. Não confirmado. | **Não confirmado.** Retirado da comparação de custos |
| 11 | "Pergunte ao Gemini" em português a partir de fev/2026 | Comunicado oficial de jan/2026 (previsão de lançamento). Não verificado na nossa conta. | **Fato do anúncio; disponibilidade a conferir** |
| 12 | Vexa: open source, auto-hospedável, Meet/Teams/Zoom | Confirmado no repositório oficial (Apache 2.0) | **Confirmado** |
| 13 | Res. ANPD 19/2024: prazo das cláusulas-padrão terminou em 23/08/2025 | Confirmado (12 meses após a publicação, em 23/08/2024) | **Confirmado** |
| 14 | Custo do MVP: R$ 150 a 310/mês | Recalculado com os preços primários: **~R$ 155 a 185/mês** | **Ajustado** |

**Comparação revisada (avaliação nossa) [HIPÓTESE]:** a recomendação se mantém. No MVP, **captura nativa do Google + um "cérebro" próprio no Food OS**. Na rede, **Recall.ai** (rapidez) ou **Vexa** (dados no próprio servidor). As ferramentas SaaS ficam como referência de qualidade. O novo fato sobre a residência de dados da Recall.ai (sem Brasil) reforça a necessidade de cláusulas-padrão ou a opção pelo Vexa.

---

## 08 Design e protótipo {#design}

### 8.1 Arquivos

- `Hummm Meeting Intelligence - Prototipo.html`: protótipo interativo e responsivo, que abre em qualquer navegador. No menu lateral, **"Ver protótipo como"** troca o perfil (Diretoria, Gestor, Franqueado, DPO). Na faixa amarela do topo, **"Simular estado"** mostra carregando, vazio, erro, confiança baixa e sem autorização.
- 25 capturas de tela no novo visual: desktop, celular, estados, perfis, telas ao vivo (17 a 24) e tema escuro (25).

### 8.2 Escolhas visuais (v0.4 — novo visual pedido pela equipe)

- **Base no modelo de referência enviado pela equipe:** fundo claro e neutro (cinzas), rede de pontos e linhas discreta ao fundo, menu lateral branco, seletor de unidade no topo do menu, barra de caminho ("Food OS / Meeting Intelligence / Tela"), sino de notificações e botão de **tema escuro**. Cabeçalho de cada tela com o ícone em um quadrado preto, título e uma frase explicando a tela.
- **Cores:** grafite/preto para ações principais, **laranja** como destaque da IA (selos "IA", trechos de evidência, painel do palco, linha "hoje"), verde para concluído, vermelho só para atraso e erro. O amarelo da versão anterior saiu.
- **Fonte da interface:** Inter (os documentos em PDF seguem com Poppins, conforme o padrão da Hummm!).
- **Mantido da v0.3:** o selo de trecho em toda afirmação da IA; borda tracejada laranja = sugerido pela IA, verde = confirmado, âmbar = confiança baixa; o mapa neural usa a mesma linguagem visual do modelo (nuvem de pontos com nós maiores coloridos).
- **Logotipo:** não recriamos o logo. O quadrado do topo do menu usa um ícone neutro; o logotipo oficial entra na versão final. **Não copiamos** nome, marca ou textos do sistema de referência, apenas o estilo visual.
- **Acessibilidade:** contraste AA nos textos, foco visível, navegação por teclado, rótulos para leitores de tela, animações desligadas quando o sistema pede menos movimento, tabela que vira cartões e menu inferior no celular, tema claro e escuro.

### 8.3 Conferência final

| Verificação | Onde aparece |
|---|---|
| Evidência em toda decisão, ação, pendência, resumo e resposta | Telas 2, 3 e 4 (selos de trecho e citações numeradas) |
| Revisão humana antes de publicar | Tela 2: etapas, botão Publicar bloqueado, itens tracejados |
| Abstenção sem evidência | Tela 3: pergunta sobre faturamento |
| Confiança baixa e campos não ditos | Tela 2, estado "Confiança baixa" |
| Sem autorização / reunião vedada | Estado "Sem autorização"; Início (próximas reuniões) |
| Níveis de acesso | Perfis Gestor (bloqueio), Franqueado (só a própria loja) e DPO (sem conteúdo) |
| Proteção contra instrução maliciosa | Tela 2: transcrição e aba Pendências e riscos (SEG-004) |
| Sugestões só com aprovação | Telas 1 e 4 |

---

## 09 Decisões que dependem da equipe {#decisoes}

1. Aprovar a abordagem e o escopo do MVP (seções 02 e 03).
2. Confirmar a edição do Google Workspace e indicar o administrador.
3. Indicar o patrocinador, as reuniões do piloto e os donos que vão revisar as atas.
4. Jurídico/DPO: política de gravação, base legal por tipo de reunião, LIA, RIPD, retenção e contratos com fornecedores.
5. Escolher a IA principal (Gemini ou Claude) e o serviço de áudio presencial, após o teste cego.
6. Decidir se as ações confirmadas vão para a Gestão de Processos e por qual canal saem as cobranças.
7. Definir a dedicação da equipe, as datas e o orçamento de desenvolvimento.
8. Confirmar as metas dos KPIs e os critérios de expansão à rede.
9. (v0.3) Sala própria (LiveKit) para reuniões internas: aprovar? Hospedar no LiveKit Cloud ou em servidor próprio dedicado?
10. (v0.3) A Gestão de Processos continua sendo a fonte oficial de projetos e tarefas, com o Meeting Intelligence lendo dela ao vivo e escrevendo só o que for confirmado?
11. (v0.3) Quais IAs entram no piloto (ouvido, raciocínio ao vivo, ata, conversa) e quem administra as chaves?
12. (v0.3) Reuniões com externos: ficam fora do piloto ou usam a ponte com Meet/Teams (Recall.ai)?

## Fontes primárias (consultadas em 03/12/2026) {.unnumbered}

- Google Meet — Take notes for me: https://support.google.com/meet/answer/14754931
- Google Meet — Transcripts (edições e idiomas): https://support.google.com/meet/answer/12849897
- Google Workspace Admin — Turn meeting transcription on or off: https://support.google.com/a/answer/12076932
- Google Meet REST API — Artifacts: https://developers.google.com/meet/api/guides/artifacts
- Google Workspace Updates — Ask Gemini in Meet (jan/2026): https://workspaceupdates.googleblog.com/2026/01/ask-gemini-google-meet-expansion-business-standard.html
- Google Workspace — Edições Business (preços em US$): https://knowledge.workspace.google.com/admin/getting-started/editions/business-editions?hl=pt-BR
- Gemini API — Preços: https://ai.google.dev/gemini-api/docs/pricing
- Anthropic — Preços da API Claude: https://platform.claude.com/docs/en/about-claude/pricing
- Microsoft Graph — Get callTranscript: https://learn.microsoft.com/en-us/graph/api/calltranscript-get
- Recall.ai — Preços: https://recall.ai/pricing
- AssemblyAI — Preços: https://www.assemblyai.com/pricing
- Fireflies — Preços: https://fireflies.ai/pricing
- Vexa — Repositório oficial: https://github.com/vexa-ai/vexa
- LGPD (Lei 13.709/2018): https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm
- ANPD — Transferência internacional (Res. 19/2024): https://www.gov.br/anpd/pt-br/assuntos/assuntos-internacionais/international-affairs
- OWASP — Top 10 for LLM Applications 2025: https://genai.owasp.org/llm-top-10/
- LiveKit — Agents (open source): https://docs.livekit.io/agents
- LiveKit — Preços: https://livekit.com/pricing
- Recall.ai — Output Media: https://docs.recall.ai/docs/stream-media
- Google — Meet Media API (encerramento em 15/01/2027): https://developers.google.com/workspace/meet/release-notes
- Deepgram — Preços: https://deepgram.com/pricing
- Deepgram — Modelos e idiomas (Nova-3 pt-BR): https://developers.deepgram.com/docs/models-languages-overview
- Cotação do dólar (01/12/2026): https://bpmoney.com.br/mercado/cambio/dolar-hoje-sobe-trabuco-febraban-01-12-2026/
