# Hummm! Meeting Intelligence

Memória corporativa de reuniões da Hummm! Pizzas, módulo do Hummm! Food OS.

A IA participa de todas as reuniões, transcreve o que é falado, separa os assuntos, gera a ata e transforma o que foi combinado em tarefas para os setores responsáveis.

> **Fase atual: protótipo para aprovação.** Tudo aqui usa dados fictícios. Nada se conecta a sistemas reais.

## O que tem neste repositório

| Pasta | O que é |
|---|---|
| `prototipo/index.html` | Protótipo navegável (v0.7). Abra direto no navegador, sem instalar nada. |
| `docs/` | Pacote de definição do produto (v0.4, em PDF e em texto) e capturas das telas. |
| `tests/test_prototipo.py` | Teste automático que clica em todas as funções do protótipo, no computador e no celular. |

## Como abrir o protótipo

Baixe `prototipo/index.html` e abra no Chrome, Edge ou Safari. No celular, abra pelo navegador: a pré-visualização do app Arquivos do iPhone não roda os botões.

O que você muda fica guardado só no seu navegador. Para voltar ao começo, use **Configurações da conta → Dados do protótipo → Restaurar dados de exemplo**.

## Estrutura do protótipo (v0.7)

- **Setores no menu da esquerda**, no estilo do Discord. O setor **Geral** é a Reunião Geral.
- **Em cada setor:**
  - sala de reunião com o número de pessoas dentro;
  - reuniões agendadas;
  - conversa com a IA;
  - Kanban de tarefas e de assuntos;
  - gestão de tarefas por pessoa;
  - memória do setor;
  - lista de assuntos que abre e fecha.
- **Setor trancado:** só os cargos escolhidos nas configurações do setor podem entrar.
- **Reunião Geral:** a IA lê a transcrição e encaminha cada assunto para o setor responsável. Alguém confirma antes de o assunto ir para o setor.
- **Link de convite:** a pessoa entra sem conta, só informando o nome. Convidados não veem a memória nem as tarefas da empresa.
- **A IA não pode ser pausada.** Todos são avisados ao entrar de que a reunião é transcrita.
- **Configurações:** há as configurações da conta e as configurações de cada setor.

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
