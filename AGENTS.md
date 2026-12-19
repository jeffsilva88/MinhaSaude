# Instruções obrigatórias ao agente
Leia README.md e todos os arquivos de docs/ antes de alterar código. Prioridade: segurança e privacidade, requisitos aprovados, regras de negócio, arquitetura, tarefas. Não resolva silenciosamente conflitos: registre decisão e solicite aprovação quando houver bloqueio clínico, legal ou de infraestrutura. Implemente somente a sprint autorizada. Não habilite funcionalidades clínicas não validadas; use feature flags desligadas por padrão. Não use dados reais, segredos, CDN ou serviços externos sem autorização. Não execute operações destrutivas nem altere produção.

## Fluxo por sprint
1. Inspecione repositório, dependências e estado dos testes; apresente plano e arquivos afetados.
2. Implemente migrações, modelos, serviços, formulários, permissões, templates e testes pertinentes.
3. Execute lint, testes PostgreSQL, check e verificação de migrações; registre comandos e resultados reais.
4. Compare critérios de aceitação, documente limitações e atualize docs/PROGRESS.md.
5. Pare e solicite aprovação antes da próxima sprint. Nunca declare testes executados sem evidência.

## Padrões
Código e identificadores em inglês; interface pt-BR. PEP 8, Ruff, type hints em serviços, transações atômicas, Decimal para medidas, timezone-aware, validação no servidor. Views finas; serviços para escrita e regras; selectors para consultas autorizadas. ORM sem repository genérico. Não exponha registros clínicos no Django admin. Não registre dados sensíveis em logs. Teste isolamento entre usuários em toda rota, exportação e tarefa. Não crie superusuário de aplicação com acesso clínico implícito.
