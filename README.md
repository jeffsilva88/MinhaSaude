# Minha Saúde

Monitoramento pessoal de saúde em desenvolvimento. Use apenas dados fictícios. Consulte AGENTS.md e docs/PENDING_DECISIONS.md. O produto não substitui acompanhamento médico.

## Ambiente de desenvolvimento

Na raiz do projeto, com Docker Compose, OpenSSL, Git e uv 0.12.13 em Linux, execute em Bash

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
export UV_PYTHON_INSTALL_DIR="$PWD/.python"
uv python install 3.13.15 --no-bin
uv sync --locked
uv pip check
.venv/bin/ruff check .
.venv/bin/ruff format --check .
bash scripts/test.sh
```

A primeira instalação requer rede. Com o interpretador e os pacotes em cache,
use `uv sync --locked --offline`. Mantenha o uv.lock junto ao pyproject.toml.
O workflow pressupõe a pasta do projeto como raiz do repositório GitHub.
Consulte [o relatório](docs/PROGRESS.md) antes de iniciar outra sprint.

A suíte inicia PostgreSQL 17 em memória em 127.0.0.1:55432 com credenciais
temporárias e encerra a instância ao terminar. Não requer .env.

## Desenvolvimento local com Docker Compose

Na primeira instalação, execute `.venv/bin/python scripts/create_env.py` uma vez.
O script cria .env com permissões 0600 e recusa sobrescrita. Preserve o arquivo
junto ao ambiente local. As credenciais iniciais do volume persistem entre reinícios.

```bash
docker compose config -q
docker compose build web
docker compose up -d --wait db
docker compose exec db psql -U postgres -d minha_saude_dev -c 'SELECT current_database(), version()'
```

Confirme o destino de desenvolvimento PostgreSQL 17 antes de migrar.

```bash
docker compose run --rm web python manage.py migrate
docker compose up -d --wait web
curl -fsS http://127.0.0.1:8000/healthz/
```

A raiz direciona para a conta ou o login. O banco usa db:5432 na rede interna.
Para parar preservando o volume, execute `docker compose stop`.
Após alterar o código, reconstrua a imagem. Para atualizar as dependências
do Docker após sincronizar o lock, execute
`uv export --locked --offline --no-dev --no-emit-project -o requirements.txt`.

## Contas de desenvolvimento

Abra http://127.0.0.1:8000/accounts/register/ e use dados fictícios.
Entre com o usuário (sem @) ou e-mail. A página de conta é provisória.
O primeiro login de usuário comum leva ao perfil obrigatório antes do dashboard.
Não há contas predefinidas. Para criar um administrador de contas fictício
em terminal privado, use `docker compose exec web python manage.py create_account_admin`.

Em Recuperar conta, confira a identidade fora do sistema antes de emitir o código.
A emissão invalida a senha e sessões anteriores de uma conta comum. Entregue o
código diretamente ao titular por canal privado. Em Esqueci minha senha, o
titular define a senha definitiva dentro de 15 minutos. Reemita em caso de
expiração. Não copie códigos para logs, chamados ou arquivos.
Autorizações profissionais permanecem bloqueadas até PD-001 e PD-002.

## Perfil e recuperação

Em /profile/, use somente dados sintéticos de adultos. Confira a altura e o peso
desejado antes de salvar. A edição comum desses campos aguarda homologação.
Guarde a chave individual exibida uma única vez ao criar o perfil. Antes de
solicitar o código administrativo, confirme que tem essa chave. Contas com
perfil precisam de ambos para redefinir a senha. Perder a chave pode impedir a
recuperação. Não compartilhe a chave com o administrador.

O histórico em /profile/history/ mostra correções do próprio titular.
O pedido em /accounts/deletion/ fica pendente, sem apagar registros.
O acesso a /dashboard/ exige perfil e retorna à conta até a Sprint 15.

Em novas instalações, scripts/create_env.py gera AUDIT_KEY. Em instalações
anteriores, preserve o .env e acrescente a variável apenas se ausente, usando
um segredo aleatório independente. Preserve AUDIT_KEY e DJANGO_SECRET_KEY em
backup protegido. A primeira permite ler o histórico e a segunda é necessária
para verificar as chaves de recuperação. Não substitua sem plano de rotação.

## Interface local

O tema claro ou escuro é salvo apenas no navegador. O menu contém as áreas
disponíveis para cada papel. Em Histórico, os filtros cobrem as últimas 24 horas
multiplicadas pelo número de dias escolhido. A tabela mostra datas em UTC e
até 25 eventos por página.

O desenvolvimento usa WhiteNoise 6.12.0 para servir static/ pelo Gunicorn.
A implantação com Nginx permanece na Sprint 20. O navegador precisa acessar o
servidor local, mas não precisa de internet. Não há instalação de Node no servidor.

Os arquivos em static/vendor foram obtidos dos pacotes npm abaixo. Cada
licença acompanha o respectivo arquivo nessa pasta.

| Pacote | Versão | Licença | Uso |
|---|---|---|---|
| bootstrap | 5.3.9 | MIT | CSS, tabelas e utilitários |
| lucide | 0.468.0 | ISC e MIT | Ícones |
| @fontsource-variable/inter | 5.3.2 | SIL OFL 1.1 | Inter latino variável |
| chart.js | 4.6.3 | MIT | Reservado para gráficos futuros, sem carregamento atual |
| @kurkle/color | 0.6.6 | MIT | Componente do pacote de gráficos |

## Peso e medidas

Após completar o perfil, acesse http://127.0.0.1:8000/health/weight/.
Use dados fictícios. Registre data, hora no fuso do perfil, peso em kg e
condição da pesagem. Em Todos os registros, escolha Medidas ou Composição
para registrar valores independentes, sem exigir nova pesagem.
Para corrigir, selecione o registro, informe o motivo e confirme.

O peso atual é a leitura mais recente de todo o histórico. O filtro afeta
o gráfico e as estatísticas do período. A última pesagem por dia local
representa o dia, com desempate pelo maior identificador. A média móvel
inclui a data observada e os seis dias anteriores, inclusive antes do filtro.
Dias sem leitura ficam em branco. Semana, mês e ano em andamento são comparados
ao período anterior completo pela diferença das médias de referências diárias.
A frequência conta dias distintos desde segunda-feira.

A meta de peso vem do perfil. Quando inicial e meta coincidem, o progresso
percentual fica indisponível. O IMC é numérico e não recebe classificação.

## Glicemia em simulação

Em desenvolvimento, abra http://127.0.0.1:8000/health/glucose/ com uma conta
comum e perfil preenchido. Confirme que os dados são fictícios. O módulo
fica desativado nas configurações de produção.

A simulação aceita uma medição por data local do perfil. Informe o valor
em mg/dL, a condição, a origem e, apenas em jejum, a duração em horas.
Não há lançamento retroativo. Para corrigir uma leitura existente, preserve
o dia e informe o motivo. A correção fica no histórico de auditoria.

O filtro usa o dia, a semana iniciada na segunda-feira ou o mês em andamento.
A última medição e o histórico completo independem do filtro. A regularidade
considera os dias decorridos no período desde o primeiro registro ou a criação
do perfil glicêmico, o que ocorrer antes. As variações comparam as médias
parciais da semana e do mês com os períodos anteriores completos. Valores
ausentes aparecem como traços. Não há alertas nem interpretação clínica.

O catálogo de sintomas, os tipos de diabetes e as metas clínicas aguardam
validação. A condição pós-prandial depende do módulo de alimentação.
Medicamentos e HbA1c laboratorial serão integrados nas sprints próprias.

## Pressão arterial em simulação

Em desenvolvimento, acesse http://127.0.0.1:8000/health/blood-pressure/
com uma conta comum e perfil preenchido. Use apenas dados fictícios.
Informe data e hora locais, período, pressão sistólica e diastólica em mmHg,
pulso em bpm, braço, posição, condição e origem. Os sintomas são opcionais.
A simulação aceita uma leitura de manhã e outra à noite, com seleção manual
do período. Não há horários de corte definidos. Novas leituras são restritas
ao dia local corrente. Correções exigem motivo e preservam a data.

A leitura mais recente por horário e, em caso de empate, por identificador,
é a referência diária. O histórico preserva ambas. A tabela diária apresenta
também a última pesagem do mesmo titular naquele dia. O filtro seleciona
hoje, a semana desde segunda ou o mês atual. O histórico completo e a última
medição independem do filtro. A média geral usa todas as leituras do filtro.
As variações comparam todas as leituras do período atual com as do anterior
completo. O desvio padrão é populacional.

Enquanto os horários não forem homologados, a regularidade considera somente
dias completos, com dois períodos por dia, a partir da primeira medição ou
da criação do perfil de pressão, o que ocorrer antes, dentro do filtro.
Sem períodos completos, o indicador permanece indisponível.

O módulo está desligado em produção. Não há emissão de alertas clínicos,
avaliação de sintomas, metas universais ou recomendações de tratamento.

## Alimentação em simulação

Abra http://127.0.0.1:8000/health/nutrition/ com uma conta comum e perfil.
O catálogo começa sem alimentos. Cadastre apenas exemplos fictícios, com
fonte, versão e valores por 100 g ou por 100 mL. Os 22 nutrientes são
opcionais. Deixe em branco valores desconhecidos. Zero é um valor informado.

- Cadastre porções no alimento e use o nome da porção nas refeições. Para
  converter entre g e mL, informe a densidade específica em g/mL.
- Adicione até 100 itens por refeição, receita ou plano. A cópia cria outra
  refeição e permite ajustar as quantidades. A receita preenche a composição
  inteira para ajuste manual. Planos não contabilizam consumo.
- A correção registra uma versão nova. O histórico dos itens anteriores é
  preservado. As somas usam apenas a versão vigente. A comparação diária
  mostra a última pesagem no fuso do perfil. Filtros usam períodos de calendário.
- Fotos JPEG/PNG até 4 MiB e 12 milhões de pixels são recodificadas em JPEG
  e armazenadas no PostgreSQL. O titular acessa a foto com sessão autenticada.
- Para uma glicemia pós-prandial simulada, escolha uma refeição anterior
  da mesma conta. O intervalo em minutos é calculado pelos horários registrados.
- A publicação é voluntária. O operador local pode revisar os alimentos
  enviados com `docker compose exec web python manage.py moderate_food`.
  Confirme a licença e retire da fila propostas com informações pessoais.
  A aprovação cria uma cópia compartilhada sem vínculo com o titular.
- Alergias e restrições são anotações. Não há avaliação de segurança de
  ingredientes, metas terapêuticas, TMB ou GET. Importação externa pendente.

## Hidratação em simulação

Abra http://127.0.0.1:8000/health/hydration/ com uma conta comum e perfil
completo. Registre volumes fictícios em mL no horário local do perfil.
Há suporte a várias entradas por dia e a datas anteriores. Ao salvar um
registro retroativo, a aplicação abre o dia correspondente. Correções exigem
motivo e preservam os valores anteriores na auditoria.

A meta diária é opcional e não tem valor predefinido. Alterar ou encerrar a
meta preserva o histórico. O indicador de hoje compara o total do dia com
a meta ativa. Se passar de 100%, apenas a barra é limitada.

Escolha dia, semana (a partir de segunda-feira), mês ou ano e a data de
referência. O painel compara o total do intervalo escolhido com o do período
anterior completo. O intervalo atual vai até hoje. Dias ausentes ficam sem
valor e não entram na média. A visualização anual agrupa os volumes por mês.

Em Configurar lembrete, marque a opção de exibição, escolha um horário
diário e salve. A página autenticada visível consulta o servidor local a
cada minuto e ao voltar à aba. Dispensar por hoje vale até a próxima data
local. Recarregue abas que já estavam abertas quando ativou o lembrete.
É necessário manter a sessão ativa. Não há notificações com o navegador
fechado ou envio a terceiros.
