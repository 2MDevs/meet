# Hummm! Meeting Intelligence

Memória corporativa de reuniões da Hummm! Pizzas, módulo do Hummm! Food OS.

A IA participa de todas as reuniões, transcreve o que é falado, separa os assuntos, gera a ata e transforma o que foi combinado em tarefas para os setores responsáveis.

> **Fase atual: protótipo para aprovação.** Tudo aqui usa dados fictícios. Nada se conecta a sistemas reais.

## O que tem neste repositório

| Pasta | O que é |
|---|---|
| `prototipo/index.html` | Protótipo navegável (v0.7). Abra direto no navegador, sem instalar nada. |
| `prototipo/teste-transcricao.html` | Teste real da sala: câmera, microfone e transcrição ao vivo, com rascunho de ata. |
| `prototipo/aura.js` | AURA, a IA que responde por voz quando alguém fala o nome dela na reunião. Usada pela sala e pelo teste de transcrição. |
| `prototipo/aura/videos/` | Clipes mudos da câmera da AURA (ouvindo, pensando, falando, rindo e distrações leves), em 640x480. |
| `deploy/` | Instalação na VPS com atualização automática pelo GitHub. |
| `docs/` | Pacote de definição do produto (v0.4, em PDF e em texto) e capturas das telas. |
| `tests/` | Testes automáticos do protótipo e da página de transcrição. |

## Como abrir o protótipo

Baixe `prototipo/index.html` e abra no Chrome, Edge ou Safari. No celular, abra pelo navegador: a pré-visualização do app Arquivos do iPhone não roda os botões.

O que você muda fica guardado só no seu navegador. Para voltar ao começo, use **Configurações da conta → Dados do protótipo → Restaurar dados de exemplo**.

## Estrutura do protótipo (v0.8)

- **Login, cadastro e recuperação de senha.** O site abre na tela de login. Dá para criar conta (nome, e-mail, setor, senha e ciência da transcrição), recuperar a senha por código e entrar com a conta de exemplo (Diretoria). No protótipo as contas ficam só no navegador; o login real precisa de servidor antes de ir para produção.
- **Setores no menu da esquerda**, no estilo do Discord. O setor **Geral** é a Reunião Geral.
- **Em cada setor:**
  - sala de reunião com o número de pessoas dentro. A sala tem o palco (tela compartilhada), a faixa com quem fala ou levanta a mão, o painel da AURA (Agora, Transcrição, Assunto) e o modo Galeria;
  - reuniões agendadas;
  - conversa com a IA;
  - Kanban de tarefas e de assuntos;
  - gestão de tarefas por pessoa;
  - memória do setor;
  - lista de assuntos que abre e fecha.
- **Setor trancado:** só os cargos escolhidos nas configurações do setor podem entrar.
- **Chamados entre setores:** no Kanban tem a aba **Chamados**. Qualquer setor abre um chamado para outro (botão *Solicitar chamado*). O Geral vê todos; o setor marcado vê no Kanban dele e precisa **aceitar**. Se tiver dúvida, abre uma conversa e o chamado fica **parado** até a dúvida ser resolvida. Depois o setor finaliza.
- **Reunião Geral:** a IA lê a transcrição e encaminha cada assunto para o setor responsável. Alguém confirma antes de o assunto ir para o setor.
- **Link de convite:** a pessoa entra sem conta, só informando o nome. Convidados não veem a memória nem as tarefas da empresa.
- **AURA, como a Alexa.** Ela ouve a reunião o tempo todo enquanto o microfone da pessoa estiver ligado (sem precisar clicar em nada), e tudo o que é falado entra na transcrição de todos da sala. Quando alguém fala o nome dela, ela responde em voz alta e **todos da sala ouvem**: cumprimenta de volta (“Bom dia, AURA!”), agradece, conta piada, ri junto quando o pessoal ri (no máximo uma vez a cada 45 s), diz o que foi decidido ou falado na reunião (lendo a transcrição) e responde sobre tarefas, prazos e responsáveis, mostrando as tarefas usadas. Convidados não recebem dados das tarefas. No protótipo as respostas vêm de regras simples; no produto quem responde é o Claude.
- **Câmera da AURA.** Ela aparece na faixa como participante, com microfone fechado enquanto ouve e aberto só quando fala. Quando a câmera dela liga (sozinha quando ela vai falar, pelo menu ao clicar no quadro dela ou falando “AURA, liga a câmera”), ela se comporta como uma pessoa na sala, com vídeos humanoides de `prototipo/aura/videos/`: ouve com atenção, concorda, anota, se distrai de leve (mexe no cabelo, olha para o lado), pensa/escreve enquanto procura a resposta, fala e explica quando desmuta e ri junto quando o pessoal ri. Os clipes são mudos e trocam com transição suave; a voz continua sendo a do servidor/navegador. Se um vídeo não carregar, a foto animada antiga (`prototipo/aura/`, boca acompanhando a voz e piscando) fica como reserva. Ligar ou desligar vale para todos da sala (`POST /api/sala/camera`). Se alguém desliga, ela não liga sozinha de novo até religarem.
- **A IA não pode ser pausada.** Todos são avisados ao entrar de que a reunião é transcrita.
- **Configurações:** há as configurações da conta e as configurações de cada setor.

## Colocar no ar (VPS)

Precisa de um subdomínio com registro **A** apontando para o IP da VPS. A câmera e o microfone só funcionam com HTTPS.

```bash
git clone --depth 20 https://github.com/2MDevs/meet.git /opt/meet
sudo bash /opt/meet/deploy/instalar.sh meet.seudominio.com.br seu@email.com
```

O instalador:
- instala o que faltar (git, nginx, python3, certbot);
- cria o site no nginx sem mexer nos outros sites;
- emite o HTTPS;
- liga a atualização automática.

## Voz da AURA

A voz é gerada no servidor e tocada para todos da sala. Por padrão é **grátis e sem chave**:

1. **edge-tts** (voz principal): vozes neurais do Microsoft Edge, naturais, em português do Brasil (`pt-BR-ThalitaNeural`). Precisa de internet na VPS.
2. **Piper** (reserva): voz que roda na própria VPS, sem internet (`pt_BR-faber-medium`). Entra se o edge-tts falhar.
3. Se nenhuma das duas funcionar, cada navegador usa a voz do próprio sistema.

As duas são instaladas sozinhas: o `atualizar.sh` roda `deploy/instalar-voz.sh` uma vez (o registro fica em `/var/lib/meet/voz-instalacao.log`). Para instalar na hora: `sudo bash /opt/meet/deploy/instalar-voz.sh`.

A voz padrão é a Thalita, em tom natural e ritmo um pouco mais calmo (`EDGE_TOM=+0Hz`, `EDGE_RITMO=-2%`), para combinar com a personagem em vídeo. Para ajustar, crie `/etc/meet/aura.env` com, por exemplo, `EDGE_VOZ=pt-BR-FranciscaNeural` (outra voz feminina), `EDGE_TOM=+4Hz` (mais doce), `EDGE_RITMO=-5%` (mais calma) ou `EDGE_VOZ=pt-BR-AntonioNeural` (voz masculina). Não precisa reiniciar nada.

Opcional e pago: com `GEMINI_API_KEY=sua-chave` no mesmo arquivo, a AURA usa a voz do Gemini primeiro (`GEMINI_TTS_VOZ=Kore`).

## Atualização automática

- A cada 1 minuto a VPS confere a branch `main` do GitHub. Se houver mudança aprovada, ela baixa e o site já fica com a versão nova. Ninguém precisa entrar no terminal.
- O GitHub não guarda nenhuma senha ou chave da VPS: é a VPS que busca.
- **Tela Integrações** (só para administradores, cargo Diretoria) mostra:
  - a versão no ar;
  - a última verificação;
  - o histórico de atualizações;
  - o botão **Verificar agora**.
- No terminal, se precisar: `journalctl -u meet-update.service -n 20` (histórico) e `systemctl status meet-update.timer meet-api` (serviços).

| Arquivo | O que faz |
|---|---|
| `deploy/atualizar.sh` | Busca a `main`, atualiza e grava o estado em `/var/lib/meet/versao.json`. |
| `deploy/meet-update.timer` / `.service` | Roda o `atualizar.sh` a cada 1 minuto. |
| `deploy/meet-api.py` / `meet-api.service` | API mínima (só Python) da tela Integrações: `GET /api/versao` e `POST /api/atualizar`. |
| `deploy/nginx-meet.conf` | Site no nginx. Publica só a pasta `prototipo/`. |
| `deploy/instalar.sh` | Instala tudo de uma vez. |

## Rodar os testes

```bash
pip install playwright
playwright install chromium
python tests/test_prototipo.py
```

## Pendências

- O PDF do pacote de definição ainda é da v0.4 e será atualizado para o visual da v0.7 depois da aprovação.
- Os setores e cargos do protótipo são exemplos e serão trocados pelos reais da Hummm!.
- **Decisões em aberto:**
  - quem sai da mesa quando ela enche;
  - se o convidado pode falar ou só assistir;
  - quem pode trancar um setor (só a Diretoria ou também o responsável do setor).
- **LGPD:** a IA estar sempre presente e os links de convite para pessoas de fora precisam ser validados com o DPO ou o jurídico antes de ir ao ar.
