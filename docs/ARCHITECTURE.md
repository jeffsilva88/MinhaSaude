# Arquitetura
Monólito modular Django 5.2 LTS, Python 3.13, PostgreSQL 17, versões patch fixadas após teste de compatibilidade. Django templates + Bootstrap 5 + Chart.js + Lucide + Inter locais. DRF somente para endpoints necessários. Linux, Gunicorn, Nginx HTTPS, Docker Compose como proposta; Redis/Celery opcionais após necessidade demonstrada. Sem CDN. Estrutura: config/settings/{base,development,testing,production}.py; apps/<domínio>/{models,services,selectors,forms,views,validators,templates,tests}; core/{permissions,exceptions,middleware,utils}; static, templates, infrastructure, scripts. CustomUser antes da primeira migração. Dependências entre domínios por serviços explícitos; evitar ciclos; accounts e audit primeiro; nutrição antes de ativar associação glicêmica; medicamentos/exames antes de habilitar suas integrações. Transações para escrita e auditoria; tarefas idempotentes; exportações autorizadas no início e entrega. Não usar sinais como única implementação de regra crítica.

## Aplicações
- `accounts`: Contas, perfis e autorização
- `audit`: Auditoria
- `body_metrics`: Peso e composição
- `glucose`: Glicemia
- `blood_pressure`: Pressão arterial
- `nutrition`: Alimentação
- `hydration`: Hidratação
- `physical_activity`: Atividade física
- `sleep`: Sono
- `medications`: Medicamentos
- `exams`: Exames
- `goals`: Metas
- `dashboard`: Dashboard
- `reports`: Relatórios
- `notifications`: Alertas
- `insights`: Análise estatística e IA
