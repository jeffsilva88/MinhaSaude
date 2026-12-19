# Critérios de aceitação
Todos os gates abaixo exigem evidência real. Bloqueios clínicos podem ser aceitos apenas como funcionalidade desativada, nunca como lançamento clínico.

## AC-00 — Ambiente
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Ambiente reproduzível sem segredos. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-01 — Django/PostgreSQL
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Migração limpa em PostgreSQL e healthcheck. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-02 — Autenticação
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Sem autoelevação ou acesso cruzado. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-03 — Perfil/auditoria
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Correção rastreável; admin sem leitura clínica. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-04 — Layout
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Navegação por teclado e sem CDN. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-05 — Peso
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Última diária, média móvel e histórico corretos. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-06 — Glicemia
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Unicidade proposta testada; sem classificação não validada. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-07 — Pressão
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Ambas leituras preservadas; alertas não descartam manhã. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-08 — Nutrição
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Snapshots, NULL e conversões corretas. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-09 — Hidratação
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Soma em mL e histórico. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-10 — Atividade
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Unidades e origem de energia explícitas. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-11 — Sono
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Duração correta ao cruzar meia-noite. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-12 — Medicamentos
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Sem cálculo de dose; registros distintos. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-13 — Exames
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Comparação compatível e download autorizado. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-14 — Metas
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Sem duplicar fonte oficial. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-15 — Dashboard
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Dados ausentes e desatualizados identificados. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-16 — Relatórios
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Totais conferem; sem vazamento ou fórmula injetada. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-17 — Alertas
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Regras clínicas desligadas até validação. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-18 — Estatística/IA
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Offline funcional; nenhum envio sem autorização. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-19 — Testes/segurança
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Evidências registradas; bloqueios de produção explícitos. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.

## AC-20 — Implantação
Dado ambiente de teste isolado e dados sintéticos, quando a entrega for executada, então: Restore comprovado e aprovação de produção. Verificar caso positivo, negativo e acesso de outro titular quando aplicável.
## Casos transversais
- Usuário A não consegue ler, corrigir ou exportar B por URL, formulário ou API; admin não lê dados clínicos; revogação profissional tem efeito imediato.
- Duas requisições concorrentes não burlam restrições; falha na auditoria reverte correção.
- Sem internet, autenticação, registros, gráficos e exportação local funcionam.
- Sem referência válida, classificação indisponível; ausência não vira zero; alerta não depende de IA.
- Backup restaurado em ambiente separado com contagens e integridade verificadas.
