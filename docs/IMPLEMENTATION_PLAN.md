# Plano de implementação
Sprints 00–20, uma por autorização. Dependências futuras: criar contratos e flags nas sprints 06/07; ativar refeição na 08, medicamentos na 12 e exames na 13. Não simular integração concluída antes disso.

| Sprint | Entrega | Gate |
|---|---|---|
| 00 | Ambiente | Ambiente reproduzível sem segredos |
| 01 | Django/PostgreSQL | Migração limpa em PostgreSQL e healthcheck |
| 02 | Autenticação | Sem autoelevação ou acesso cruzado |
| 03 | Perfil/auditoria | Correção rastreável; admin sem leitura clínica |
| 04 | Layout | Navegação por teclado e sem CDN |
| 05 | Peso | Última diária, média móvel e histórico corretos |
| 06 | Glicemia | Unicidade proposta testada; sem classificação não validada |
| 07 | Pressão | Ambas leituras preservadas; alertas não descartam manhã |
| 08 | Nutrição | Snapshots, NULL e conversões corretas |
| 09 | Hidratação | Soma em mL e histórico |
| 10 | Atividade | Unidades e origem de energia explícitas |
| 11 | Sono | Duração correta ao cruzar meia-noite |
| 12 | Medicamentos | Sem cálculo de dose; registros distintos |
| 13 | Exames | Comparação compatível e download autorizado |
| 14 | Metas | Sem duplicar fonte oficial |
| 15 | Dashboard | Dados ausentes e desatualizados identificados |
| 16 | Relatórios | Totais conferem; sem vazamento ou fórmula injetada |
| 17 | Alertas | Regras clínicas desligadas até validação |
| 18 | Estatística/IA | Offline funcional; nenhum envio sem autorização |
| 19 | Testes/segurança | Evidências registradas; bloqueios de produção explícitos |
| 20 | Implantação | Restore comprovado e aprovação de produção |
