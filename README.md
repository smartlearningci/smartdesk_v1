# SmartDesk — Sistema de Gestão de Pedidos de Suporte

Projeto pedagógico da NexaServ: aplicação FastAPI, HTML simples e PostgreSQL local. Nesta sessão utiliza-se **Docker e Docker Compose**; não é necessário instalar Python, FastAPI ou PostgreSQL no computador.

A [especificação aprovada](docs/produto/03_mvp_backlog_e_aceitacao.md), os [testes e a rastreabilidade](docs/qualidade/01_testes_e_rastreabilidade.md) e os [cenários Gherkin](features/tickets.feature) permanecem como referência.

## Funcionalidades do MVP

- **Ana**, colaboradora: cria e consulta os próprios tickets; comunica quando um problema Resolvido persiste.
- **Miguel**, técnico: consulta tickets atribuídos, inicia o tratamento e regista a resolução.
- **Sofia**, responsável de TI: consulta todos os tickets, atribui ou reatribui técnicos e fecha os Resolvidos depois de verificar a solução (sem confirmação formal obrigatória de Ana).
- Estados: **Aberto → Em tratamento → Resolvido → Fechado**; **Resolvido → Em tratamento** é permitido; **Fechado** não reabre.
- Categorias: **Equipamento, Software, Acessos**. Título, descrição e categoria são obrigatórios.

## Preparar e executar — apenas Docker Compose

**Pré-requisito:** Docker com Docker Compose disponível e a funcionar (contentores Linux). Os comandos seguintes são executados na pasta do projeto. Não é necessário Python local.

### 1. Obter o repositório

```bash
git clone https://github.com/smartlearningci/smartdesk_v1.git
cd smartdesk_v1
```

Se já tiver o repositório clonado, entre na pasta e execute `git pull`.

### 2. Preparar a configuração local

```bash
cp .env.example .env
```

No **Windows PowerShell**, o comando equivalente é `Copy-Item .env.example .env`. Confirme que o ficheiro `.env.example` existe na raiz antes de copiar.

O exemplo contém `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` e `SMARTDESK_SESSION_SECRET`, com valores **exclusivamente fictícios** para laboratório. Edite as credenciais de demonstração no `.env` antes de iniciar. A chave de sessão assina os cookies da aplicação; **não é uma palavra-passe de utilizador**. O ficheiro `.env` é ignorado pelo Git e pelo build Docker.

O mesmo exemplo inclui `OLLAMA_URL=http://ollama-primeit:11434` e `OLLAMA_MODEL=gemma3:270m` para o **Notebook 18**. Essas duas variáveis são utilizadas na demonstração independente `compose.ia.yaml` apresentada nesse notebook; o SmartDesk original continua a funcionar sem Ollama. **Não definir `DATABASE_URL` manualmente:** o `compose.yaml` gera-o com o hostname `db` da rede Docker.

### 3. Construir a imagem

```bash
docker compose build
```

O `Dockerfile` instala as dependências Python **dentro da imagem**, incluindo Jinja2 para os templates HTML.

### 4. Criar os utilizadores de demonstração dentro do Docker

**Executar antes do primeiro login:**

```bash
docker compose up -d db
docker compose run --rm web python -m scripts.create_demo_users
```

O script solicita interativamente uma palavra-passe para cada conta. Escolha uma palavra-passe simples **com pelo menos oito caracteres**, apenas para o laboratório. O terminal não apresenta os caracteres enquanto escreve; prima Enter após cada palavra-passe. Pode usar a mesma palavra-passe nas três contas de teste, se preferir, mas não utilize palavras-passe reais.

| Perfil | Email de login |
|---|---|
| Ana Martins — colaboradora | `ana@nexaserv.test` |
| Miguel Costa — técnico | `miguel@nexaserv.test` |
| Sofia Almeida — responsável TI | `sofia@nexaserv.test` |

As palavras-passe de login são guardadas como hashes na base de dados PostgreSQL do volume Docker, **não** no `.env`, no `Dockerfile` ou no GitHub. Se as contas já existirem, o script não as recria.

### 5. Iniciar a aplicação

```bash
docker compose up -d
```

Abrir **http://localhost:8080/login**. A porta está publicada apenas em `127.0.0.1:8080`, pelo que o acesso se destina ao próprio computador.

### 6. Consultar logs

```bash
docker compose logs -f web
```

Prima Ctrl+C para sair da visualização dos logs sem parar a aplicação.

### 7. Executar os testes dentro do Docker

```bash
docker compose run --rm --no-deps web python -m scripts.run_validation
```

O comando executa separadamente testes unitários, integração HTTP, cenários Gherkin e integração PostgreSQL com `pytest-bdd`, gerando `reports/index.html` e ficheiros JUnit XML/HTML por conjunto. **A existência dos testes não significa que tenham sido executados ou aprovados.** T-11 (desempenho) e T-12 (Chrome/Edge) permanecem explicitamente ignorados até à validação real. Consulte `docs/qualidade/03_plano_validacao.md` para condições iniciais, ações e resultados esperados.

### 8. Parar

```bash
docker compose down
```

Este comando remove os contentores e a rede, mas **preserva o volume** `smartdesk_data` com os utilizadores e tickets. Não use `docker compose down -v` se quiser manter os dados.

## Ficheiros e responsabilidades

| Caminho | Função |
|---|---|
| `Dockerfile` | Imagem Python 3.12-slim, dependências e arranque Uvicorn |
| `compose.yaml` | Serviço `web`, porta local 8080 e volume PostgreSQL |
| `.dockerignore` | Exclui ficheiros locais e segredos do contexto de build |
| `.env.example` | Credenciais fictícias de PostgreSQL, chave de sessão e parâmetros locais do Ollama para o Notebook 18 |
| `requirements.txt` | Dependências Python, incluindo Jinja2 |
| `src/main.py` | Interface HTTP e rotas FastAPI |
| `src/services.py` | Regras de negócio e permissões |
| `src/auth.py` | Autenticação e hashes de palavras-passe |
| `src/database.py` | Ligação PostgreSQL por `DATABASE_URL`; SQLite apenas em testes isolados |
| `src/templates/`, `src/static/` | Interface HTML e CSS |
| `scripts/create_demo_users.py` | Criação interativa de contas fictícias |
| `tests/` | Testes unitários, integração e BDD |
| `scripts/run_validation.py` | Executa os conjuntos e gera relatórios JUnit/HTML |
| `scripts/generate_report.py` | Consolida os resultados sem considerar não executados como aprovados |
| `reports/` | Resultados locais, excluídos do Git |
| `docs/`, `features/` | Requisitos, critérios e cenários aprovados |

## Limites da demonstração

Um único serviço web, sem novos endpoints ou funcionalidades de negócio. A base PostgreSQL é persistida no volume `postgres_data` do Docker. O volume SQLite anterior não é importado automaticamente. Não foi acrescentado `/health` porque ainda não foi aprovado. A aplicação **não está preparada para exposição pública**: faltam proteção CSRF e configuração HTTPS/cookies seguros. A chave de sessão de exemplo é deliberadamente fictícia e exclusiva deste laboratório.

**Validação:** estes comandos são o procedimento previsto; a publicação do código, por si só, não comprova que Docker ou os testes tenham sido executados.

## Balanço da demonstração local

A sessão de demonstração local foi dada como terminada, mas **não foram fornecidos logs, relatórios de testes ou resultados observados**. Assim, não é possível afirmar que o arranque, o login ou qualquer teste tenha passado. Os procedimentos acima são instruções de execução, não evidência de sucesso.

**Falhas observadas:** nenhuma foi comunicada; isto não significa ausência de falhas. **Limitações conhecidas:** T-11 exige medição real de desempenho; T-12 exige Chrome e Edge reais; a aplicação não está preparada para exposição pública (CSRF/HTTPS).

**Próximos passos da formação:** recolher e analisar os relatórios reais (`reports/index.html` e JUnit XML), corrigir eventuais falhas comprovadas e prosseguir para as etapas de CI/CD e cloud sem alterar o MVP aprovado. Consultar [estado da validação](docs/qualidade/02_estado_implementacao.md).

## Evolução V2 — PostgreSQL

A base operacional utiliza o serviço `db` (PostgreSQL 16), acessível apenas na rede interna Compose. O serviço `web` aguarda o healthcheck de `db`. O esquema `users`/`tickets` é inicializado sem apagar registos. O volume `postgres_data` preserva utilizadores e tickets entre reinícios. Os testes SQLite antigos mantêm-se isolados, e os testes PostgreSQL utilizam esquemas temporários. Consulte [a arquitetura PostgreSQL](docs/arquitetura/04_persistencia_postgresql.md). **Não foi executada nem comprovada a migração dos dados SQLite anteriores.**

## Notebook 20 — Monitorização com Grafana

Este repositório inclui uma extensão de demonstração **opcional** em `compose.monitor.yaml`, sem alterar o Jenkinsfile, as permissões dos utilizadores ou o volume PostgreSQL. Acrescenta Blackbox Exporter, Prometheus e Grafana e inclui um pequeno endpoint `/metrics` no SmartDesk. As métricas são **agregadas**, sem nomes, emails, títulos de tickets ou identificadores individuais. O ficheiro `requirements.txt` inclui `prometheus-client`, instalado automaticamente **dentro do contentor**.

1. Na pasta `smartdesk_v1`, conservar o `.env` existente (ou copiar `.env.example` apenas numa instalação nova).
2. Acrescentar ao `.env` uma variável `GRAFANA_PASSWORD` com uma palavra-passe própria.
3. Validar: `docker compose -f compose.yaml -f compose.monitor.yaml config --quiet`.
4. Iniciar: `docker compose -f compose.yaml -f compose.monitor.yaml up -d --build`.
5. Abrir SmartDesk em `http://127.0.0.1:8080`, Prometheus em `http://127.0.0.1:9090/targets` e Grafana em `http://127.0.0.1:3000`.
6. Se for a primeira utilização do SmartDesk, criar as contas fictícias de Ana, Miguel e Sofia com `docker compose -f compose.yaml -f compose.monitor.yaml exec web python -m scripts.create_demo_users` (introduzir palavras-passe de pelo menos oito caracteres). Se já existirem, o script não as substitui.
7. No Grafana, entrar com `admin` e a palavra-passe definida; abrir **Dashboards → SmartDesk → SmartDesk - Operações em tempo real**.

Este segundo dashboard mostra **tickets totais, tickets abertos, tickets por estado, pedidos HTTP, erros 4xx/5xx, latência HTTP e disponibilidade**. Para uma demonstração interativa:

- Entrar como Ana no SmartDesk, criar um ticket e aguardar 10–20 segundos: o total e os abertos aumentam no Grafana.
- Entrar como Sofia, atribuir o ticket a Miguel; entrar como Miguel, iniciar e resolver o ticket: o painel de estados muda de **Aberto** para **Em tratamento** e **Resolvido**.
- Como Sofia, visitar `/tickets/987654321` para produzir uma resposta 404 controlada: o painel de erros aumenta. Esta ação não altera tickets.
- Parar e voltar a iniciar apenas `web` com `docker compose -f compose.yaml -f compose.monitor.yaml stop web` e `start web`: o histórico de disponibilidade regista **1 → 0 → 1**.

O dashboard anterior **SmartDesk - Disponibilidade HTTP** continua disponível. O Prometheus recolhe dois jobs distintos: `smartdesk_http` (sonda externa via Blackbox) e `smartdesk_app` (métricas internas em `/metrics`). Não mede CPU, memória nem pedidos à IA.

**Conservar os dados:** utilizar `down` sem `-v`. O Notebook 20 descreve os passos completos desde `git clone/pull`, a operação real do SmartDesk, a exploração dos gráficos e a criação manual de um painel no Grafana. Os testes FastAPI/SQLite das métricas passaram; a execução real com Docker e Grafana deverá ser confirmada no ensaio.
