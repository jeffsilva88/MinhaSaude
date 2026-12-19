# Progresso
Estado inicial: documentação criada; código, infraestrutura e testes ainda não executados.

| Sprint | Estado | Evidência |
|---|---|---|
| 00 | Concluída | AC-00 verificado localmente em 19-12-2026 |
| 01 | Concluída | AC-01 verificado em 19-12-2026 |
| 02 | Concluída em desenvolvimento | AC-02 em 19-12-2026 |
| 03 | Concluída em desenvolvimento | AC-03 em 19-12-2026 |
| 04 | Concluída em desenvolvimento | AC-04 em 19-12-2026 |
| 05 | Concluída em desenvolvimento | AC-05 em 19-12-2026 |
| 06 | Concluída em simulação | AC-06 em 19-12-2026 |
| 07 | Concluída em simulação | AC-07 em 19-12-2026 |
| 08 | Concluída em simulação | AC-08 em 19-12-2026 |
| 09 | Concluída em simulação | AC-09 em 19-12-2026 |
| 10 | Pendente | — |
| 11 | Pendente | — |
| 12 | Pendente | — |
| 13 | Pendente | — |
| 14 | Pendente | — |
| 15 | Pendente | — |
| 16 | Pendente | — |
| 17 | Pendente | — |
| 18 | Pendente | — |
| 19 | Pendente | — |
| 20 | Pendente | — |

## Sprint 00 — 19/12/2026

Objetivo atingido para desenvolvimento. Ambiente Python reproduzido sem credenciais
e sem dados clínicos. A Sprint 01 aguarda autorização.

### Diagnóstico e decisões

- Extraídos os 19 documentos do ZIP sem sobrescrever arquivos. Leitura integral na ordem solicitada. Não havia código nem testes anteriores.
- Ubuntu 26.04.1 LTS, Python do sistema 3.14.4, Git 2.53.0, uv 0.12.13.
  A raiz Git detectada é a pasta pessoal, acima do projeto. Sem staging, commit ou publicação.
  Antes de integrar a CI, usar repositório exclusivo com a pasta do projeto como raiz.
- Docker CLI 29.10.1, servidor 29.10.0 confirmado com acesso autorizado, Compose v5.8.1 via docker compose. O comando legado via Snap falhou no sandbox.
- psql 18.6, pg_lsclusters mostrou 16/main parado, pg_isready sem resposta em 5432.
  Nenhuma imagem postgres local. Provisionar PostgreSQL 17 isolado no Compose na Sprint 01.
  Nenhuma alteração em bancos existentes.
- Criados .python-version, pyproject.toml, uv.lock, .gitignore, .env.example,
  .github/workflows/ci.yml e tests/test_environment.py. Atualizados README.md,
  docs/TASKS.md e docs/PROGRESS.md. Adotados uv e GitHub Actions para desenvolvimento.
  Cache e interpretador locais contornam a restrição de escrita no diretório pessoal.
  Downloads autorizados após bloqueio de DNS.
- CPython 3.13.15, Django 5.2.20, psycopg com binários 3.3.10, Gunicorn 27.0.1,
  pytest 9.2.0, pytest-django 4.14.0, Ruff 0.17.8. Versões transitivas no lock.
  DRF, Redis e Celery dependem de necessidade. Assets locais na 04 e Nginx na implantação.

### Evidências de AC-00

- Comandos do README aprovados. Segunda instalação com UV_OFFLINE=1 em diretório
  temporário e venv nova, usando o mesmo interpretador e cache. uv sync --locked
  instalou 13 pacotes e uv pip check confirmou compatibilidade.
- pytest -q passou 8 de 8 nas duas execuções. Verificados runtime, carregamento
  do driver, exemplo sem credenciais e inclusão/exclusão de arquivos via Git isolado.
  Na cópia temporária, alterar o intervalo do Django fez uv lock --check retornar 1
  conforme esperado. Lock original preservado.
- ruff check . e ruff format --check . aprovados. YAML da CI lido com PyYAML.
  Workflow remoto não executado. Sem manage.py, migrações, usuários ou rotas nesta etapa.
  Checks Django, testes PostgreSQL e autorização entre titulares ainda não se aplicam.

### Divergências e riscos para as próximas sprints

- README menciona etapas 01–05 aprovadas sem mapear etapas a sprints.
  Preservar o status por domínio em FUNCTIONAL_REQUIREMENTS, inclusive nutrição proposta.
- RF-GLI e RF-PA descrevem frequência diária, mas PD-017 e PD-022 questionam
  limites rígidos. Preservar requisitos e testar unicidade apenas com dados sintéticos
  até homologação. Fuso e períodos dependem de PD-020 e PD-032.
- DATABASE prevê FK de glicemia para refeição antes da existência de MealRecord.
  Seguir IMPLEMENTATION_PLAN com contratos nas 06/07 e vínculo na 08.
  Medicamentos e exames dependem das 12/13.
- Não liberar menores, acesso profissional, classificações, alertas clínicos ou IA externa
  sem as validações correspondentes. Produção depende de revisão jurídica, infraestrutura
  e recuperação testada. Nenhuma decisão clínica ou legal foi alterada.

## Sprint 01 — 19/12/2026

AC-01 atendido em desenvolvimento. Autorização recebida após a Sprint 00.

- Criados manage.py, config/ (settings base, desenvolvimento, testes e produção,
  URLs e WSGI), apps/accounts/ (CustomUser e 0001_initial), core/views.py,
  Dockerfile, .dockerignore, requirements.txt exportado com hashes, compose.yaml,
  compose.test.yaml, infrastructure/init.sh, scripts/create_env.py, scripts/test.sh
  e tests/test_foundation.py. Gerado .env privado, ignorado pelo Git.
- Atualizados .env.example, tests/test_environment.py, workflow de CI, README,
  TASKS e PROGRESS. CI remota ainda não executada.
- docker compose config -q e build web aprovados. Verificação via psql antes
  de migrar confirmou minha_saude_dev, PostgreSQL 17.12 e zero tabelas públicas.
  Conta da aplicação sem SUPERUSER ou CREATEDB. Banco sem porta publicada em desenvolvimento.
- makemigrations accounts no host gerou 0001 com aviso de DNS para db.
  No Compose, migrate --noinput aplicou 16 migrações, incluindo accounts.0001_initial.
  check sem problemas, makemigrations --check --dry-run sem alterações e migrate --check
  aprovado. docker compose ps mostrou db e web saudáveis. GET /healthz/ retornou
  {"status":"ok"} pela porta local 8000.
- bash scripts/test.sh executou checks e pytest em PostgreSQL 17 temporário.
  17 testes aprovados, incluindo falha simulada de conexão (503), POST (405),
  normalização, papel padrão e restrições de integridade. Ruff check e format --check aprovados.
- Sem rotas clínicas ou de contas. Isolamento de titulares nas rotas futuras.
  Ambiente local HTTP restrito a loopback. Produção, configuração de proxy e TLS
  aguardam validação. Pendências da Sprint 00 mantidas, exceto PostgreSQL 17
  e Compose já provisionados. Próxima etapa sob aprovação é a Sprint 02.

## Sprint 02 — 19/12/2026

Objetivo de autenticação e isolamento atendido nas rotas implementadas em ambiente sintético.
Aprovação após Sprint 01. Dependências mantidas.

- Alterados apps/accounts/models.py, config/settings/base.py, config/urls.py,
  README.md, TASKS.md e PROGRESS.md. Criados em accounts os módulos forms,
  services, selectors e views, template accounts/page.html, comando
  create_account_admin e migração 0002. Adicionado tests/test_accounts.py.
- Cadastro limitado ao papel comum, login por nome ou e-mail, saída POST,
  sessão de 30 minutos e expiração ao fechar navegador. Nomes novos sem @
  para distinguir e-mail. Janela PostgreSQL de 15 minutos, 10 tentativas por
  identificador e 50 por endereço, incluindo sucessos. Ajustar para proxy e
  tráfego compartilhado antes da LAN. Recuperação por código de uso único
  com verificação externa, senha anterior invalidada e nova senha obrigatória.
- Titular identificado pela conta até HealthProfile na 03. Uma autorização
  por escopo e prazo, estado derivado de revogação e validade. PD-001/002
  pendentes, flag desligada e escopos vazios. Apenas testes usam escopo
  sintético. Não há leitura clínica nem ativação de menores nesta sprint.
- bash scripts/test.sh antes e depois em PostgreSQL 17 isolado, 17 e 29
  testes aprovados. Casos de CSRF, tentativas, papel forjado, IDOR na revogação,
  flags, escopo, expiração de reset, reuso, sessões antigas e conta inativa.
  Ruff check e format --check aprovados. CI remota não executada.
- Antes de migrate, psql confirmou minha_saude_dev em PostgreSQL 17.12 sem
  usuários. Aviso de DNS do host ao gerar migração, conferência repetida
  no Compose. Build, migrate --noinput (accounts.0002), migrate --check,
  check e makemigrations --check --dry-run aprovados. Serviços saudáveis.
  curl confirmou login, cadastro, recuperação e healthcheck HTTP 200 e
  redirecionamento anônimo ao login em rotas privadas.
- Risco residual da recuperação manual prevista em SECURITY. Quem emite o
  código também pode utilizá-lo. Antes de dados reais, validar salvaguardas
  contra abuso do operador e canal de entrega. Auditoria completa na 03.
  Não foram criadas contas persistentes. Sprint 03 aguarda autorização.

## Sprint 03 — 19/12/2026

AC-03 atendido no ambiente sintético após autorização. Objetivo de rastrear
correções sem conceder leitura clínica ao administrador.

- Criados apps/accounts/profiles.py, apps/audit, apps/body_metrics (somente a
  meta inicial exigida por DATABASE), migrações e tests/test_profiles.py.
  Alterados modelos, serviços, formulários, views e template de accounts,
  config/settings/base.py, config/urls.py, compose.yaml, .env.example, .env
  privado, scripts/test.sh, tests/test_environment.py, pyproject.toml, uv.lock,
  requirements.txt, README, TASKS e PROGRESS.
- Perfil individual com nome, nascimento, altura, peso inicial e desejado,
  objetivos e fuso IANA. America/Manaus configurável conforme proposta PD-032.
  Bloqueio provisório abaixo de 18 anos pela data declarada, sem verificação
  documental. PD-003, PD-005 e PD-008 pendentes. Altura e meta bloqueadas na edição.
  A rota de entrada do dashboard exige perfil e remete à conta até a Sprint 15.
- Correção com motivo, confirmação, controle de versão e bloqueio transacional.
  Auditoria do perfil com ator, instante, valores e motivo em evento protegido
  por Fernet (cryptography 51.0.1, AUDIT_KEY independente), sem exposição
  administrativa. Trigger impede UPDATE e DELETE comuns. Eventos de recuperação
  e autorização separados por perfil nulo. Pedido de exclusão idempotente sem
  remoção, aguardando política PD-004.
- Risco da Sprint 02 mitigado por chave adicional do titular exibida uma vez
  na criação do perfil. Sem ela, o administrador não consegue usar apenas o
  código para redefinir a senha. Perda da chave pode impedir recuperação.
  Antes de produção, validar contingência, custódia das chaves, retenção e
  proteção contra operadores privilegiados. Propostas clínicas continuam bloqueadas.
- bash scripts/test.sh em PostgreSQL 17, 29 testes antes e 46 depois, todos
  aprovados. Inclui IDOR, bloqueio de administrador e profissional, menores,
  falha de auditoria revertendo criação e correção, conflito entre edições,
  histórico, exclusão e recuperação. uv lock --offline --check, ruff check .
  e ruff format --check . aprovados.
- psql confirmou minha_saude_dev, PostgreSQL 17.12 e zero usuários antes de migrar.
  Aviso local de DNS para db na geração das migrações resolvido na verificação
  via Compose. Build e migrate --noinput aplicaram accounts.0003, audit.0001,
  audit.0002 e body_metrics.0001. check, makemigrations --check --dry-run e
  migrate --check aprovados. curl confirmou HTTP 302 para login nas quatro rotas
  privadas novas e HTTP 200 em /healthz/. Sem dados clínicos persistentes.
- CI remota não executada. Próxima sprint de layout aguarda aprovação.

## Sprint 04 — 19/12/2026

AC-04 verificado em desenvolvimento. Layout compartilhado em português,
menu por papel, cabeçalho, caminho de navegação, cards, formulários,
tema persistido, estados de erro e histórico paginado com filtros de período.
A consulta seleciona 25 eventos do titular antes de descriptografar a página.

- Criados templates/base.html, templates/components/, páginas 403, 404 e 500,
  static/ com ilustração própria, CSS, JavaScript e dependências licenciadas,
  tests/test_layout.py. Alterados apps/accounts/{forms.py,views.py,templates/accounts/page.html},
  apps/audit/services.py, config/settings/{base,development}.py, .dockerignore,
  pyproject.toml, uv.lock, requirements.txt, README, TASKS e PROGRESS.
- WhiteNoise usado apenas em desenvolvimento. Versões e licenças no README.
  Chart.js disponível para uso futuro. Notificações indicam indisponibilidade
  até a Sprint 17. Nenhuma nova funcionalidade clínica.
- bash scripts/test.sh com PostgreSQL 17 passou de 46 para 50 testes.
  A simulação de tempo do filtro inicialmente expirou a sessão de teste.
  Correção limitada ao relógio do serviço de histórico, mantendo a asserção.
  Ruff check e format --check, uv lock --check --offline, build web, check,
  makemigrations --check --dry-run e migrate --check aprovados. Sem novas migrações.
  Após recriação do contêiner, healthcheck HTTP 200 e login acessível.
- Verificação local pontual com Playwright 1.66.1 e Chromium sem acesso externo.
  Tab percorreu atalho, seletor de tema e identificação. Tema escuro persistiu
  após recarregar. Fluxo sintético de cadastro, login e criação de perfil em
  banco temporário. Axe 4.14.1 com regras WCAG 2.0 e 2.1 A/AA sem violações
  detectadas em login, cadastro, recuperação, conta, perfil, histórico,
  autorizações e pedido de exclusão nos dois temas. Sem transbordamento horizontal
  do documento nas cinco páginas privadas verificadas a 375 px.
- A avaliação automatizada não certifica WCAG AA. Leitor de tela e CI remota
  não verificados. Servidor local necessário. Sprint 05 aguarda autorização.

## Sprint 05 — 19/12/2026

AC-05 atendido no ambiente sintético. Referência diária, média móvel e
histórico de peso verificados. Autorização recebida após a Sprint 04.

- Criados forms.py, selectors.py, services.py, urls.py, views.py, templates de
  edição e resumo e migração 0002 em apps/body_metrics, static/weight.js e
  tests/test_body_metrics.py. Atualizados models.py do módulo, config/urls.py,
  templates/components/{navigation,form}.html, static/site.css, README,
  TASKS e PROGRESS. Reutilizado Chart.js local, sem dependências novas.
- Pesagens retroativas e múltiplas, medidas e composição opcionais, frequência
  semanal, meta inicial e histórico, IMC numérico, variação, progresso bruto e
  barra limitada, comparações, tabela alternativa, gráfico com lacunas e
  histórico paginado. Correções com motivo, versão, bloqueio de linha e
  auditoria na mesma transação. Sem exclusão comum.
- Convenções documentadas no README. Comparações pelo calendário local, com
  segunda-feira como início da semana. Meta de frequência livre de 1 a 7 dias,
  sem limitar leituras. PD-005 a PD-010 mantidas. Alterar meta de peso,
  prazos, alertas, correção de altura, classificação clínica e lançamento de
  gordura visceral aguardam homologação. Campos de composição com unidades
  explícitas do modelo lógico disponíveis apenas no ambiente de desenvolvimento.
- bash scripts/test.sh com PostgreSQL 17 passou de 50 para 67 testes aprovados.
  Inclui virada do dia, desempate, lacunas, denominador zero, progresso acima
  de 100%, isolamento, dados opcionais, correção desatualizada e rollback.
  ruff check . e ruff format --check . aprovados.
- psql confirmou minha_saude_dev em PostgreSQL 17.12 com zero contas antes
  da migração. Geração no host com aviso sobre DNS de db. Build e migrate
  --noinput aplicaram body_metrics.0002 no Compose. Django check, makemigrations
  --check --dry-run e migrate --check aprovados. Web e banco saudáveis.
  GET anônimo da página redirecionou ao login.
- Chromium em base temporária com requisições externas bloqueadas confirmou
  inclusão e correção refletidas no gráfico. Ajustada largura do canvas após
  transbordamento a 375 px. Segunda execução sem transbordamento e sem
  violações detectadas pelo axe nos dois temas para resumo, medidas,
  composição e frequência. Sem certificação de acessibilidade ou CI remota.
- Sprint 06 aguarda autorização. Vínculo com refeições depende da Sprint 08.

## Sprint 06 — 19/12/2026

AC-06 atendido apenas no ambiente sintético. A duplicidade por titular e
data foi testada e a classificação não validada permanece desligada.

- Criados apps/glucose/ (modelos, migração, formulários, serviços, consultas,
  contratos de integração, contexto, rotas, views e templates), static/glucose.js,
  tests/test_glucose.py e apps/accounts/decorators.py. Atualizados
  apps/body_metrics/views.py para compartilhar a proteção de acesso, settings
  base, development e testing, config/urls.py, menu lateral, README, TASKS e PROGRESS.
  Sem novas dependências.
- Perfil glicêmico, medição manual, jejum obrigatório na condição correspondente,
  histórico paginado, correção auditada sem troca de dia, gráficos e tabela com
  lacunas, médias, mediana, extremos, desvio populacional, CV, tendências e
  regularidade. Convenções de período documentadas no README.
- RF-GLI e PD-017 preservados pela restrição de unicidade na simulação.
  Antes de eventual lançamento clínico, reavaliar a restrição conforme homologação.
  PD-011 a 015 e 017 a 019 pendentes. Sem tipos ou sintomas inventados, sem metas
  universais, alertas ou interpretação clínica. Catálogo e cálculo de cobertura
  por meta testados apenas com parâmetros sintéticos sob flags. Vínculo de
  refeição aguarda Sprint 08, medicamentos 12 e exames 13. Contratos preparados,
  sem integrações ativas nem estimativa de HbA1c.
- bash scripts/test.sh em PostgreSQL 17 passou de 67 para 87 testes aprovados.
  Concorrência em duas conexões produziu uma gravação e uma auditoria.
  Verificados também unicidade no banco, isolamento, CSRF, rollback, versão,
  meia-noite local, jejum e métricas sem dados. Ruff check e format --check aprovados.
- psql confirmou minha_saude_dev, PostgreSQL 17.12 e zero contas antes da migração.
  Aviso de DNS no host ao gerar glucose.0001_initial, verificação repetida
  no Compose. Build, migrate --noinput, check, makemigrations --check --dry-run
  e migrate --check aprovados. Web e banco saudáveis. Acesso anônimo redirecionou
  ao login. Conferidas em settings.production as três flags desligadas.
- Chromium com PostgreSQL temporário e rede externa bloqueada confirmou registro
  e correção no gráfico. Axe sem violações detectadas no resumo, perfil glicêmico
  e formulário de medição em ambos os temas. Sem certificação de acessibilidade
  ou execução remota da CI. Sprint 07 aguarda autorização.

## Sprint 07 — 19/12/2026

AC-07 verificado com dados fictícios. As duas medições são preservadas e
a consulta destinada às futuras regras de alerta inclui a leitura matinal e
seus sintomas mesmo quando há leitura noturna. Não foram gerados alertas.

- Criados apps/blood_pressure/ com modelos, formulários, serviços, consultas,
  contrato de medicamentos, rotas, views, templates e migrações, static/pressure.js
  e tests/test_pressure.py. Formulário comum extraído para core/forms.py e
  contexto compartilhado movido de apps/glucose/context.py para core/context.py.
  Alterados apps/glucose/forms.py, config/settings/{base,development,testing}.py,
  config/urls.py, templates/components/{form,navigation}.html, README, TASKS
  e PROGRESS. Dependências mantidas.
- Perfil, leitura manual nos dois períodos, pulso obrigatório, dez sintomas
  previstos em RF-PA, pressão de pulso, PAM estimada, estatísticas, gráficos
  com tabela alternativa, comparação com peso e correção auditada. Valores
  inconsistentes de PAS/PAD são preservados com pedido de conferência.
  Convenções de regularidade e comparação documentadas no README.
- PD-020 a PD-027 pendentes. Períodos explícitos, limite por turno restrito à
  simulação, regularidade somente em dias completos. Metas por contexto e
  classificação mista verificadas exclusivamente com parâmetros sintéticos.
  Sem emissão clínica, interpretação de sintomas ou ativação de menores.
  Medicamentos dependem da Sprint 12 e notificações da Sprint 17.
- bash scripts/test.sh em PostgreSQL 17 passou de 87 a 109 testes aprovados.
  Casos incluem concorrência, virada do dia, preservação da manhã, ordem
  de lançamento, isolamento, CSRF, correção concorrente por versão e rollback.
  ruff check . e ruff format --check . aprovados.
- Antes de migrar, psql confirmou minha_saude_dev em PostgreSQL 17.12 com zero
  contas. Aviso de DNS para db ao gerar migração no host, conferência repetida
  na rede Compose. Build e migrate --noinput aplicaram blood_pressure.0001_initial
  e 0002_symptom_catalog. check, makemigrations --check --dry-run e migrate --check
  aprovados. Web e banco saudáveis, healthcheck HTTP 200 e acesso anônimo
  redirecionado ao login. Conferidas as duas flags desligadas em produção.
- Chromium com rede externa bloqueada e banco temporário confirmou duas
  medições, correção e atualização do gráfico. Axe sem violações detectadas
  em resumo, perfil e formulário nos dois temas. Avaliação pontual sem
  certificação WCAG ou CI remota. Sprint 08 aguarda autorização.

## Sprint 08 — 19/12/2026

AC-08 atendido em simulação. Versões das refeições e valores nutricionais
preservados. Cobertura parcial, NULL, zero, densidade e porções verificados.

- Criados apps/nutrition/ (modelos, migrations, cálculos, seletores, serviços,
  formulários, views, URLs, templates, processamento de fotos e comando de
  moderação), static/nutrition.js, tests/test_nutrition.py e migração glucose.0002.
  Alterados apps/glucose/{models,forms,services,selectors}.py e seus templates,
  core/context.py, config/urls.py, settings base, development e testing,
  templates/components/{form,navigation}.html, static/site.css, pyproject.toml,
  uv.lock, requirements.txt, README, TASKS e PROGRESS. Pillow 13.0.0 para fotos.
- Catálogo manual privado, favoritos e publicação por cópia após moderação local.
  Oito categorias e 22 nutrientes sem valores alimentares predefinidos. Refeições
  com múltiplos itens, foto privada, revisão auditada e cópia ajustável.
  Receitas, planos, anotações pessoais e metas não terapêuticas. Comparação
  diária com peso e vínculo pós-prandial do próprio titular por instante.
- PD-028 e PD-029 pendentes. Sem importação externa, TMB, GET ou metas
  terapêuticas. Ajuste da parte consumida de uma receita é manual. Limites
  adotados de 100 itens por formulário e foto de 4 MiB e 12 milhões de pixels.
  Operação em produção desativada e conferida nas configurações.
- bash scripts/test.sh em PostgreSQL 17 passou de 109 para 122 testes aprovados.
  Casos de conversões inválidas, total parcial, histórico após atualização,
  vínculo glicêmico, isolamento, fotos, favoritos, planejamento e rollback.
  uv lock --check --offline, ruff check . e ruff format --check . aprovados.
- Chromium com base temporária e rede externa bloqueada identificou formulário
  de criação indevidamente vinculado a arquivos vazios no GET. Corrigido para
  vincular somente em POST e incluídos testes. Uma tentativa coincidiu com
  liberação da porta temporária. Reexecução confirmou dois itens, 120 kcal
  sintéticas e total de 300 kcal após cópia ajustada. Axe sem violações
  detectadas nas cinco telas verificadas nos dois temas. Sem certificação
  WCAG ou CI remota.
- psql confirmou minha_saude_dev em PostgreSQL 17.12. Contagem de uma conta
  antes e depois, sem consultar dados individuais. Aviso de DNS de db no
  host ao gerar migrações, verificação repetida no Compose. Build e revisão de
  migrate --plan antes de migrate --noinput. Aplicadas nutrition.0001_initial,
  nutrition.0002_catalog e glucose.0002_glucoserecord_meal_and_more. check,
  makemigrations --check --dry-run e migrate --check aprovados. Serviços
  saudáveis, healthcheck HTTP 200 e rota privada anônima redirecionada ao login.
- Sprint 09 aguarda aprovação.

## Sprint 09 — 19/12/2026

AC-09 atendido no ambiente sintético. Soma em mL por titular e histórico
validados em PostgreSQL. Sprint 10 aguarda autorização.

- Criados apps/hydration/ (modelos, formulários, consultas, serviços, views,
  rotas, templates e migração), apps/goals/ com a entidade Goal e migração,
  static/hydration.js, static/water-reminder.js e tests/test_hydration.py.
  Alterados config/settings/{base,development,testing}.py, config/urls.py,
  core/context.py, templates/base.html, templates/components/navigation.html,
  README, TASKS e PROGRESS. Dependências mantidas.
- Registros livres em mL, retroativos, correções auditadas, agregações por
  fuso do perfil, filtros históricos até ano, gráfico e tabela. Média apenas
  de dias observados. Meta opcional versionada com vigência e encerramento.
  Goal é a fonte para hidratação conforme DATABASE, sem antecipar a gestão
  geral de metas da Sprint 14. Lembrete diário opcional em página autenticada
  visível, sem execução em segundo plano, push ou dependência da Sprint 17.
- bash scripts/test.sh em PostgreSQL 17 passou de 122 a 138 testes aprovados.
  Casos de soma decimal, ausência de registros, mudança de dia em Manaus,
  ano bissexto, histórico paginado, lembrete, limite visual de progresso,
  isolamento, CSRF, conflito de versão e rollback. Após o primeiro ciclo,
  redirecionamento de retroativos ajustado para exibir a data do registro.
  Ruff check e format --check aprovados.
- Banco minha_saude_dev PostgreSQL 17.12 verificado com uma conta antes
  e depois. Aviso de DNS local de db na geração, verificação repetida no
  Compose. Build, migrate --plan e migrate --noinput com goals.0001_initial
  e hydration.0001_initial. check, makemigrations --check --dry-run e
  migrate --check aprovados. Web e banco saudáveis, healthcheck HTTP 200,
  acesso anônimo redirecionado ao login e flag desligada em produção.
- Chromium com dados temporários e bloqueio de rede externa confirmou
  registro, gráfico, correção, progresso e lembrete dispensável. Axe sem
  violações detectadas em quatro páginas nos dois temas. Sem certificação
  de acessibilidade ou execução remota da CI.
