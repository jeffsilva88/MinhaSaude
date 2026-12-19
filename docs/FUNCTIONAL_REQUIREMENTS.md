# Requisitos funcionais
IDs abaixo são consolidados por domínio; preservar as decisões explícitas do levantamento.

## RF-USR — contas (aprovado)
- 001 cadastro livre como usuário comum; 002 login usuário/e-mail; 003 três papéis; 004 administrador sem acesso clínico; 005 correções auditadas; 006 reset pelo administrador; 007 perfil obrigatório; 008 todas as idades (ativação de menores bloqueada até validação); 009 PDF/XLSX/CSV; 010 solicitação de exclusão pelo titular.
- Perfil: nome, nascimento, altura, peso inicial, peso desejado, objetivos. Profissional somente com autorização revogável e validação pendente.
## RF-PES — peso (aprovado)
- Objetivo escolhido pelo usuário; frequência livre com meta de regularidade; última pesagem diária como referência; retroativos permitidos; altura imutável no fluxo comum; correção auditada sem exclusão; data/hora/peso/condição; comparação semanal, mensal e anual; gráfico e média móvel.
- Indicadores: inicial, atual, desejado, máximo, mínimo, média, IMC por faixa etária, variação absoluta e percentual, progresso, tendências semanal/mensal, frequência e histórico de metas.
- Medidas: abdômen, cintura, quadril, braço, tórax, coxa; gordura percentual, massa magra, gordura visceral, massa muscular e água corporal percentual. Campos independentes opcionais.
## RF-GLI — glicemia (aprovado)
- Diabetes; mg/dL; uma medição diária; data/hora/valor/condição/origem; jejum em horas; pós-refeição calculado pelo horário da refeição vinculada; sem retroativos; correção auditada sem exclusão comum.
- Condições: jejum, pré-prandial, pós-prandial, casual, ao acordar, antes de dormir. Origem: glicosímetro, sensor (leitura manual), laboratório. Sintomas predefinidos; medicamentos nome/dose/horário; HbA1c laboratorial real. Metas e alertas individualizados; referências por perfil; indicadores e gráficos somente; períodos diário/semanal/mensal.
- Indicadores: última, médias geral/jejum/pré/pós, máximo, mínimo, mediana, desvio padrão, CV, quantidade, percentuais dentro/acima/abaixo da meta, tendências semanal/mensal, regularidade.
## RF-PA — pressão (aprovado)
- Todos os perfis; manhã e noite; data/hora, PAS/PAD em mmHg, pulso obrigatório em bpm; braço esquerdo/direito; sentado/em pé/deitado; origem digital/manual/profissional; condições repouso/ao acordar/antes de dormir; sem tempo de repouso; sem retroativos; correção auditada sem exclusão comum.
- Última medição como referência diária; preservar ambas; referências por perfil/contexto; metas e alertas individualizados; medicamentos nome/dose/horário; integração com peso; comparações diária/semanal/mensal; apenas gráficos e indicadores.
- Sintomas: cefaleia, tontura, visão turva, palpitações, falta de ar, dor no peito, fraqueza, náusea, desmaio, cansaço.
- Indicadores: última PA, médias/máximos/mínimos/medianas PAS e PAD, desvio padrão, CV, pulso atual/médio/máximo/mínimo, PP, PAM estimada, quantidade, percentuais dentro/acima/abaixo, tendências semanal/mensal e regularidade.
## RF-NUT — alimentação (proposta delegada)
- Catálogo brasileiro local e alimentos privados manuais; publicação moderada; fonte e versão; g/mL/unidades/medidas caseiras com conversão específica; refeições livres com múltiplos itens; retroativos; correção auditada; sem exclusão comum; favoritos, cópia ajustável, receitas e planos diário/semanal/mensal; alergias/restrições, fome/saciedade opcionais, foto privada opcional.
- Tipos: café da manhã, lanche manhã, almoço, lanche tarde, jantar, ceia e outros. Energia, carboidratos, proteínas, gorduras totais/saturadas/trans/mono/poli, fibras, açúcares totais/adicionados, sódio, potássio, cálcio, ferro, magnésio, zinco, colesterol, vitaminas A/C/D/B12. Metas individualizadas; TMB/GET somente após validação; integração refeição-glicemia e comparação peso-consumo; períodos diário/semanal/mensal/anual.
## RF-HID / RF-ATV / RF-SON (propostas)
- Hidratação: mL, livre, retroativa, meta configurável, lembretes, histórico até anual.
- Atividade: tipo, duração min, distância km opcional, intensidade, energia informada/estimada com origem; retroativos, metas frequência/duração, histórico até anual.
- Sono: início/fim, duração, qualidade 1–5, despertares, cochilos, observações, retroativos, metas, histórico diário/semanal/mensal.
## RF-MED / RF-EXA (parcialmente aprovados; expansão proposta)
- Medicamentos: nome, dose, unidade, horário, finalidade, início/fim, agenda, registro realizado/não realizado/atrasado; lembretes; nenhuma prescrição.
- Exames: tipo, resultado numérico ou textual, unidade, coleta, laboratório, referência do laudo, anexos PDF/imagem, histórico, comparação compatível. HbA1c em %. Perfil lipídico, renal, hepático, hemograma, tireoide e vitaminas extensíveis.
## RF-GOL / RF-DASH / RF-REP / RF-NOT / RF-INS (propostas)
- Metas versionadas; prazo opcional; alteração de peso com histórico; dashboard por módulo, filtros, checklist diário, datas de atualização; exportação geral e por módulo PDF/XLSX/CSV; alertas informativos, lembretes, atenção e clínicos validados; regras e estatística locais; IA externa opcional, consentida, sem diagnóstico ou prescrição.
