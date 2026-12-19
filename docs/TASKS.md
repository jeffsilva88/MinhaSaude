# Backlog executável
Cada sprint deve incluir testes positivos/negativos, migrações quando aplicáveis, revisão de autorização, documentação e evidências.

## Sprint 00 — Ambiente
- [x] Inspecionar dependências e decisões pendentes.
- [x] Verificar Python, Docker, Git; criar lock de dependências, .env.example, CI e lint.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Ambiente reproduzível sem segredos.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 01 — Django/PostgreSQL
- [x] Inspecionar dependências e decisões pendentes.
- [x] Criar config, settings, Compose e CustomUser antes de migrar.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Migração limpa em PostgreSQL e healthcheck.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 02 — Autenticação
- [x] Inspecionar dependências e decisões pendentes.
- [x] Cadastro, login dual, RBAC, reset e grants com flags.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Sem autoelevação ou acesso cruzado.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 03 — Perfil/auditoria
- [x] Inspecionar dependências e decisões pendentes.
- [x] Onboarding, perfil obrigatório, auditoria transacional e solicitação de exclusão.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Correção rastreável; admin sem leitura clínica.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 04 — Layout
- [x] Inspecionar dependências e decisões pendentes.
- [x] Templates base, sidebar, temas, assets locais.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Navegação por teclado e sem CDN.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 05 — Peso
- [x] Inspecionar dependências e decisões pendentes.
- [x] Modelos, medidas, metas, gráficos e cálculos.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Última diária, média móvel e histórico corretos.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 06 — Glicemia
- [x] Inspecionar dependências e decisões pendentes.
- [x] Registro, sintomas, metas e estatísticas; preparar integração futura.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Unicidade proposta testada; sem classificação não validada.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 07 — Pressão
- [x] Inspecionar dependências e decisões pendentes.
- [x] Registro por período, pulso, PP/PAM e integração peso.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Ambas leituras preservadas; alertas não descartam manhã.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 08 — Nutrição
- [x] Inspecionar dependências e decisões pendentes.
- [x] Catálogo, refeições, porções, receitas e vínculo glicêmico.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Snapshots, NULL e conversões corretas.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 09 — Hidratação
- [x] Inspecionar dependências e decisões pendentes.
- [x] Registros, metas e agregações.
- [x] Criar testes específicos e executar suíte de regressão.
- [x] Verificar gate: Soma em mL e histórico.
- [x] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 10 — Atividade
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Registro, intensidade, duração e metas.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Unidades e origem de energia explícitas.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 11 — Sono
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Intervalos, qualidade e histórico.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Duração correta ao cruzar meia-noite.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 12 — Medicamentos
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Agenda e administração; integrar glicemia e PA.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Sem cálculo de dose; registros distintos.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 13 — Exames
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Resultados, anexos privados e HbA1c.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Comparação compatível e download autorizado.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 14 — Metas
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Vigência, histórico e progresso integrado.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Sem duplicar fonte oficial.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 15 — Dashboard
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Cards, filtros, checklist e gráficos integrados.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Dados ausentes e desatualizados identificados.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 16 — Relatórios
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] PDF, XLSX e CSV por domínio e geral.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Totais conferem; sem vazamento ou fórmula injetada.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 17 — Alertas
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Regras versionadas, deduplicação e lembretes.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Regras clínicas desligadas até validação.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 18 — Estatística/IA
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Análises locais e adaptador externo opcional.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Offline funcional; nenhum envio sem autorização.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 19 — Testes/segurança
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] Integração, concorrência, carga, acessibilidade e revisão.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Evidências registradas; bloqueios de produção explícitos.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.

## Sprint 20 — Implantação
- [ ] Inspecionar dependências e decisões pendentes.
- [ ] HTTPS, volumes, backup, restore e runbook.
- [ ] Criar testes específicos e executar suíte de regressão.
- [ ] Verificar gate: Restore comprovado e aprovação de produção.
- [ ] Atualizar PROGRESS.md e solicitar aprovação.
