# Índice e governança documental — Zenvix Connect 2.0

Este índice separa a especificação do Zenvix Connect 2.0 das descrições e recomendações herdadas do ZENVIXTOTAL. Ele organiza as fontes existentes; não aprova requisitos, resolve conflitos de produto nem certifica funcionalidades implementadas.

## Hierarquia e termos

- **Decisão aprovada:** decisão de produto explicitamente identificada como aprovada na especificação do 2.0 ou registrada em ADR com estado `Aprovada`. A aprovação deve ter evidência e responsável identificados; não se presume aprovação pelo fato de uma regra aparecer em código, documento ou proposta.
- **Especificação:** descreve comportamento ou arquitetura pretendidos. Uma especificação pode conter decisões aprovadas, propostas e itens pendentes; leia os rótulos da seção correspondente.
- **Proposta:** alternativa para consideração, ainda sem aprovação. Não é requisito obrigatório nem autorização para implementar.
- **Pendência:** questão, critério ou trabalho ainda não decidido ou concluído. Deve permanecer pendente até haver decisão explícita.
- **Evidência de implementação:** código, configuração e testes identificados que demonstram um comportamento em um escopo e revisão determinados. Essa evidência não demonstra, por si só, aprovação de produto, funcionamento em produção ou ausência de falhas.
- **Informação histórica:** descrição do sistema antigo ou de uma revisão anterior. Serve para contexto e aprendizado, não como regra atual do 2.0.

Quando houver divergência, **decisões aprovadas do Zenvix Connect 2.0 prevalecem sobre recomendações, regras observadas e documentos do legado**. A especificação prioritária indicada abaixo é `ARQUITETURA.md`, nas partes marcadas como decisões de produto aprovadas. Se ela não cobrir a questão, trate-a como pendente; não deduza uma decisão a partir do legado. Registre e encaminhe o conflito para decisão, sem alterá-lo automaticamente.

Documentação não comprova implementação. Para afirmar que algo existe, confira o código e os testes relevantes na revisão atual; para afirmar que opera em ambiente implantado, é necessária evidência daquele ambiente. A presença de rota, tabela, botão, plano ou teste isolado não basta.

## Documentos oficiais do Zenvix Connect 2.0

| Documento | Papel e limite |
|---|---|
| [`ARQUITETURA.md`](ARQUITETURA.md) | Especificação de arquitetura e produto do 2.0. É a referência normativa para decisões que identifica expressamente como aprovadas. Propostas, itens pendentes e requisitos futuros não devem ser tratados como aprovados ou implementados. |
| [`../README.md`](../README.md) | README do projeto novo: tecnologias, estrutura e estado descrito do esqueleto da aplicação. É referência de orientação técnica, não registro de aprovação de produto nem prova independente de estado operacional. |

Entre os documentos existentes, somente `ARQUITETURA.md` identifica explicitamente decisões de produto aprovadas para o 2.0. Este índice não eleva outros textos a fonte de aprovação.

## Documento de transferência de conhecimento e referência comparativa

| Documento | Papel e limite |
|---|---|
| [`LEGADO_E_LICOES_APRENDIDAS.md`](LEGADO_E_LICOES_APRENDIDAS.md) | Analisa o ZENVIXTOTAL antigo e compara comportamentos, conflitos e recomendações com o 2.0. É transferência de conhecimento e referência comparativa, não documento normativo nem registro de aprovação. Recomendações e afirmações de aprovação ali relatadas só podem ser tratadas como aprovadas quando houver referência explícita à seção aplicável de `ARQUITETURA.md` ou a um ADR aprovado. Sem essa referência, classifique como pendente de confirmação. |

## Documentos históricos do ZENVIXTOTAL antigo

Os documentos abaixo descrevem a aplicação legada, suas decisões observadas, auditorias, operação ou histórico. Não são especificações normativas do 2.0.

- [`README.md`](README.md) — índice da documentação e evidências do legado.
- [`VISAO_GERAL.md`](VISAO_GERAL.md) — objetivo, usuários e tecnologias observados no legado.
- [`ARQUITETURA (2).md`](<ARQUITETURA (2).md>) — estrutura e arquitetura observadas no legado.
- [`AMBIENTE_E_REPRODUCAO.md`](AMBIENTE_E_REPRODUCAO.md) — ambiente e reprodução do sistema antigo.
- [`API_E_ROTAS.md`](API_E_ROTAS.md) — rotas HTTP e eventos do legado.
- [`ARQUIVOS_E_UPLOADS.md`](ARQUIVOS_E_UPLOADS.md) — armazenamento e acesso a uploads antigos.
- [`AUDITORIA_SEGURANCA.md`](AUDITORIA_SEGURANCA.md) — achados e hipóteses de auditoria do legado.
- [`AUTENTICACAO_E_AUTORIZACAO.md`](AUTENTICACAO_E_AUTORIZACAO.md) — autenticação e autorização antigas.
- [`BANCO_DE_DADOS.md`](BANCO_DE_DADOS.md) — configuração e evolução do banco antigo.
- [`CADASTRO_GOOGLE_E_ACEITE_LEGAL.md`](CADASTRO_GOOGLE_E_ACEITE_LEGAL.md) — cadastro Google e aceite legal no legado.
- [`CHAT_E_COMUNICACAO.md`](CHAT_E_COMUNICACAO.md) — chat, mensagens e presença antigos.
- [`CONFIGURACAO.md`](CONFIGURACAO.md) — configuração do sistema antigo.
- [`CONTAS_E_PERFIS.md`](CONTAS_E_PERFIS.md) — contas e perfis observados no legado.
- [`DECISOES_ARQUITETURAIS.md`](DECISOES_ARQUITETURAIS.md) — decisões observadas e propostas técnicas do legado; não é o registro de ADRs aprovadas do 2.0.
- [`DEPLOY.md`](DEPLOY.md) — orientação de deploy com ressalvas para o legado.
- [`DEPLOY_RENDER.md`](DEPLOY_RENDER.md) — roteiro histórico de Render; não usar como procedimento atual sem verificação independente.
- [`FLUXOS_DO_SISTEMA.md`](FLUXOS_DO_SISTEMA.md) — fluxos observados no legado.
- [`FRONTEND.md`](FRONTEND.md) — interface e estrutura frontend antigas.
- [`FUNCIONALIDADES.md`](FUNCIONALIDADES.md) — funcionalidades e limites de evidência do legado.
- [`HISTORICO_DE_ALTERACOES.md`](HISTORICO_DE_ALTERACOES.md) — histórico documental e técnico da aplicação antiga.
- [`INFRAESTRUTURA.md`](INFRAESTRUTURA.md) — execução, CI/CD e escala do legado.
- [`INTEGRACAO_OIDC_GOOGLE_MICROSOFT.md`](INTEGRACAO_OIDC_GOOGLE_MICROSOFT.md) — especificação/estado parcial de OIDC no contexto antigo; requer confronto com a especificação do 2.0.
- [`LIMITACOES_E_PROBLEMAS.md`](LIMITACOES_E_PROBLEMAS.md) — limitações e pendências observadas no legado.
- [`MANUTENCAO.md`](MANUTENCAO.md) — manutenção do sistema antigo.
- [`MODELO_DE_DADOS.md`](MODELO_DE_DADOS.md) — schema observado no legado.
- [`REGRAS_DE_NEGOCIO.md`](REGRAS_DE_NEGOCIO.md) — regras observadas na implementação antiga, sem aprovação automática para o 2.0.
- [`SEGURANCA.md`](SEGURANCA.md) — controles e riscos observados no legado.
- [`TESTES.md`](TESTES.md) — testes e limites de evidência da aplicação antiga.

## Qual documento consultar

| Assunto | Fonte a consultar primeiro | Observação |
|---|---|---|
| Decisões de produto e arquitetura do 2.0 | [`ARQUITETURA.md`](ARQUITETURA.md) | Respeite os rótulos de aprovado, proposta e pendência. |
| Estado e estrutura descritos do esqueleto novo | [`../README.md`](../README.md) | Confirme no código/testes antes de afirmar implementação. |
| Comparação com o legado e lições | [`LEGADO_E_LICOES_APRENDIDAS.md`](LEGADO_E_LICOES_APRENDIDAS.md) | Recomendações não são decisões aprovadas. |
| Contas e perfis | [`ARQUITETURA.md`](ARQUITETURA.md), seção “Decisões de produto aprovadas — Contas e perfis” | Não aplicar os tipos/status antigos de `CONTAS_E_PERFIS.md`. |
| Empresas, papéis e permissões | [`ARQUITETURA.md`](ARQUITETURA.md), seção “Decisões de produto aprovadas — Empresas” e “Matriz formal de autorização empresarial” | Não aplicar o tipo de usuário `empresa` do legado. |
| Login, provedores de identidade e MFA | [`ARQUITETURA.md`](ARQUITETURA.md), seção “Decisões de produto aprovadas — Autenticação” | `INTEGRACAO_OIDC_GOOGLE_MICROSOFT.md` é legado e tem pontos divergentes. |
| Estados de conta, perfil e publicação | [`ARQUITETURA.md`](ARQUITETURA.md), seção “Estados de conta, perfil e publicação” | A própria seção distingue estados aprovados dos ainda pendentes/propostos. |
| Busca e publicação | [`ARQUITETURA.md`](ARQUITETURA.md), seção “Página inicial e pesquisa” e seção de estados | Critérios que a arquitetura deixa pendentes não devem ser inferidos dos fluxos antigos. |
| Serviços, contato e pagamentos | [`ARQUITETURA.md`](ARQUITETURA.md) para decisões que nela estejam explicitamente aprovadas | Não foi localizada nela uma referência explícita de aprovação para “sem chat interno/WhatsApp externo” ou para “sem pagamentos internos/carteira/comissão”; esses pontos permanecem pendentes de confirmação. Não use `LEGADO_E_LICOES_APRENDIDAS.md` como aprovação. |
| Privacidade, encerramento e retenção | [`ARQUITETURA.md`](ARQUITETURA.md), seções “Decisões de produto aprovadas — Privacidade e LGPD” e “Suspensão, encerramento, retenção e exclusão” | Lacunas de retenção continuam pendentes; não inferir prazos ou base legal. |
| Implementação, schema e testes do legado | Documentos temáticos históricos e código da revisão examinada | Não usar como prova do 2.0 ou do ambiente de produção. |
| Deploy/infraestrutura do novo projeto | [`../README.md`](../README.md), depois configuração real aprovada | Os guias Render são históricos e não verificados para o 2.0. |

## Conflitos a manter visíveis

Estes conflitos são sinalizados para revisão humana; este índice não os resolve nem muda decisões:

- **Chat:** `CHAT_E_COMUNICACAO.md` e documentos de rotas/arquitetura descrevem chat interno e Socket.IO. `LEGADO_E_LICOES_APRENDIDAS.md` afirma que o 2.0 aprovou não ter chat interno e usar WhatsApp externo, mas não aponta seção de `ARQUITETURA.md` ou ADR aprovado que sustente a aprovação. **Classificação: pendente de confirmação.**
- **Empresas:** `CONTAS_E_PERFIS.md`, `MODELO_DE_DADOS.md` e outros documentos antigos tratam `empresa` como tipo de usuário; a decisão do 2.0 sobre perfis e empresas está em `ARQUITETURA.md`, seção “Decisões de produto aprovadas — Empresas”.
- **Persistência:** documentação antiga descreve SQLite, SQL direto e schema legado; para o 2.0, a especificação e o README apontam PostgreSQL, SQLAlchemy e Flask-Migrate.
- **OIDC e senha local:** `INTEGRACAO_OIDC_GOOGLE_MICROSOFT.md` e `CADASTRO_GOOGLE_E_ACEITE_LEGAL.md` impõem limitações herdadas, incluindo senha local; a decisão do 2.0 sobre contas exclusivamente externas consta em `ARQUITETURA.md`, seção “Decisões de produto aprovadas — Autenticação”.
- **Pagamento e propostas:** propostas de valor e fluxos antigos não aprovam carteira, pagamento interno ou comissão no 2.0. `LEGADO_E_LICOES_APRENDIDAS.md` recomenda não incorporar cobrança interna, mas não referencia aprovação normativa/ADR. **Classificação da alegação de aprovação: pendente de confirmação.** O escopo de propostas deve seguir apenas o que estiver explicitamente decidido na especificação vigente.
- **Deploy Render:** `DEPLOY_RENDER.md` declara ser roteiro histórico e relata divergência com workflow/branch. Não é fonte operacional atual.
- **Aprovação/publicação:** estados e aprovações manuais do legado não substituem os estados e critérios do 2.0; critérios ainda marcados como pendentes continuam pendentes.

## Registro de decisões por ADR

Para uma decisão importante que não esteja coberta por decisão aprovada vigente:

1. Abra um ADR numerado e imutável, por exemplo `docs/adr/ADR-0001-titulo.md`, após autorização para criar esse arquivo/diretório. Não reutilize `DECISOES_ARQUITETURAIS.md` como se fosse um ADR do 2.0: ele registra decisões observadas do legado.
2. Registre título, data, contexto, problema, opções consideradas, decisão proposta, consequências, riscos, evidências e responsáveis pela decisão.
3. Marque o estado como `Proposta`, `Aprovada`, `Rejeitada` ou `Substituída`. Só use `Aprovada` após aprovação explícita do responsável competente; registre quem aprovou e quando. Até lá, a decisão permanece pendente.
4. Ao aprovar, vincule o ADR à seção pertinente de `ARQUITETURA.md` e atualize referências/índices numa alteração autorizada. Não reescreva ADRs substituídos; registre a relação com o ADR que os substitui.
5. Mantenha decisão de produto separada de evidência de implementação. Registre revisão de código/testes e ambiente em que o comportamento foi verificado, sem usar isso como aprovação implícita.

Este procedimento orienta governança documental; não aprova nenhuma proposta ou decisão de produto por si só.

## Documentos que precisam de revisão futura

- `INTEGRACAO_OIDC_GOOGLE_MICROSOFT.md` e `CADASTRO_GOOGLE_E_ACEITE_LEGAL.md`: alinhar terminologia e escopo com a identidade aprovada para o 2.0, preservando o registro histórico.
- `DEPLOY_RENDER.md`, `DEPLOY.md`, `INFRAESTRUTURA.md`, `AMBIENTE_E_REPRODUCAO.md` e `CONFIGURACAO.md`: identificar claramente o que é legado e produzir orientação do 2.0 somente após verificação da configuração real.
- `BANCO_DE_DADOS.md`, `MODELO_DE_DADOS.md` e `ARQUIVOS_E_UPLOADS.md`: manter como referência histórica e evitar que schema/armazenamento do legado sejam confundidos com o modelo novo.
- `SEGURANCA.md`, `AUDITORIA_SEGURANCA.md` e `AUTENTICACAO_E_AUTORIZACAO.md`: datar evidências, separar hipótese de achado confirmado e conferir relevância para o novo sistema.
- `README.md` dentro de `docs/` e `ARQUITETURA (2).md`: tornar a indicação de origem legível para evitar confusão com a especificação oficial de 2.0.
- `DECISOES_ARQUITETURAIS.md`: conservar como histórico legado; criar e manter ADRs do 2.0 em local próprio quando houver decisões aprovadas e autorização documental.
- `LEGADO_E_LICOES_APRENDIDAS.md`: manter como transferência de conhecimento e referência comparativa, fora dos documentos normativos; converter recomendações em requisitos apenas por decisão explícita e rastreável, mantendo propostas e aprovações não comprovadas identificadas como tais.

## Limites deste índice

Este arquivo não certifica a implementação, não aprova propostas, não determina questões pendentes, não substitui revisão de código e não altera a hierarquia das decisões aprovadas do Zenvix Connect 2.0. Os documentos legados permanecem preservados como histórico.
