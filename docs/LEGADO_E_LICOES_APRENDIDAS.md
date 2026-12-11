# Zenvix Connect 2.0 — legado e lições aprendidas

**Documento de transferência de conhecimento — fonte:** `ZENVIXTOTAL` antigo
**Data da análise:** 10/12/2026
**Escopo:** análise documental, leitura de código, rotas, templates, banco, testes disponíveis e auditorias existentes.
**Fora do escopo:** migração, alteração funcional, alteração de banco, alteração de `.env`, cópia de arquivos, commit, push e deploy.

> Este documento descreve o comportamento observado no legado. A existência de uma rota, botão, tabela ou teste não é considerada prova suficiente de que o fluxo esteja completo em produção.

## 1. Contexto do projeto antigo

O sistema antigo é uma aplicação Flask predominantemente centralizada em [app.py](../app.py), com acesso SQL direto por [utils/db.py](../utils/db.py), templates Jinja, SQLite local e suporte parcial a PostgreSQL. Há três tipos principais de conta: `cliente`, `profissional` e `empresa`, além de `admin`.

O legado combina duas gerações de estrutura visual: templates atuais em `auth/`, `public/`, `cliente/`, `profissional/` e `empresa/`, e wrappers de compatibilidade na raiz de [templates/](../templates/). A autenticação tradicional e os novos fluxos OIDC estão distribuídos entre [routes/auth.py](../routes/auth.py), [routes/oidc.py](../routes/oidc.py), [services/oidc_service.py](../services/oidc_service.py) e [utils/app_init.py](../utils/app_init.py).

As auditorias antigas ([AUDITORIA_COMPLETA.md](../AUDITORIA_COMPLETA.md) e [AUDITORIA_RESULTADO_FINAL.md](../AUDITORIA_RESULTADO_FINAL.md)) declararam o sistema “100% funcional”, mas foram principalmente auditorias estruturais de existência de arquivos, imports, templates e rotas. Os testes atuais, documentos de limitações e alterações recentes mostram que essa conclusão não deve ser transportada para o 2.0 sem testes de comportamento, autorização, integração e banco PostgreSQL.

## 2. Inventário funcional

Legenda: **Aproveitar** = aproveitar a ideia; **Reprojetar** = manter o objetivo, redesenhar a solução; **Não incorporar** = conflito direto ou complexidade sem lugar no 2.0; **Decidir** = exige decisão humana/produto antes de construir.

| Funcionalidade | Como funciona atualmente / evidência | Estado observado | Recomendação 2.0 |
|---|---|---|---|
| Landing page e busca pública | Home em `routes/public.py`; listagem em `/profissionais` e perfis em `/profissional/<id>` e `/empresa/<id>`. A busca combina nome, cidade, categoria e filtros no código de [app.py](../app.py). | Parcial: há implementação, mas a regra de publicação precisa ser formalizada e testada. | **Aproveitar a ideia** |
| Cadastro de cliente | `/cadastro`, tipo `cliente`, valida telefone/localidade, aceite legal e cria conta ativa. | Implementada no legado, com validações e UX em evolução. | **Aproveitar a ideia** |
| Cadastro de profissional | Campos de especialidade, bio, CPF e documento; inicia pendente e depende de aprovação administrativa. | Parcial: fluxo existe, mas validação de upload, duplicidade e publicação devem ser especificadas. | **Reprojetar** |
| Cadastro de empresa | Nome, CNPJ, documento e serviços da empresa; inicia pendente. | Parcial: regras empresariais não equivalem ao modelo aprovado de Owner/Admin/Member. | **Reprojetar** |
| Login e logout tradicionais | `/login`, `/logout`, sessão Flask assinada, `auth_version`, checagem de status e CSRF. | Implementada em escopo local; recuperação de senha é incompleta. | **Aproveitar a ideia** |
| OIDC Google/Microsoft | `/auth/oidc/<provider>`, callbacks, state/nonce/PKCE e identidades externas. Google ganhou onboarding novo com senha local e aceite legal; Microsoft permanece sem cadastro novo. | Parcial e dependente de credenciais/validação externa. | **Reprojetar** |
| MFA | Não foi localizada implementação funcional de MFA no legado; há decisões aprovadas para o 2.0. | Não implementada no legado. | **Aproveitar a decisão do 2.0, não a implementação** |
| Perfis e disponibilidade | Dashboards por tipo, perfil público, heartbeat de presença e tabela `disponibilidade`. | Parcial: disponibilidade é principalmente agenda/presença simples; cobertura de regras e autorização é insuficiente. | **Reprojetar** |
| Favoritos | Cliente alterna `/favorito/<provider_id>/toggle`; consulta favoritos no dashboard. | Defeituosa/parcial: a rota precisa validar rigorosamente alvo, tipo, status público e duplicidade. | **Reprojetar** |
| Categorias e serviços | Categorias administráveis; empresa pode adicionar/remover serviços; profissional tem especialidade. | Parcial: conceitos de catálogo e serviço estão misturados e precisam de modelo de domínio explícito. | **Reprojetar** |
| Solicitações, propostas e status | `/solicitar-servico/<provider_id>`, proposta de valor, aceite/recusa, cancelamento, conclusão bilateral e avaliação. | Parcial: há regras de transição e testes, mas o fluxo é acoplado a chat, preço e SQL direto. | **Reprojetar** |
| Avaliações | `/avaliar/<service_id>` após conclusão; tabela `avaliacoes`, nota/comentário e agregações em perfis. | Parcial: é necessário garantir uma avaliação por serviço, elegibilidade e moderação. | **Aproveitar a ideia** |
| Chat interno | Conversas gerais e por serviço, mensagens, Socket.IO, presença e leitura. Rotas em `/chat`, `/conversa/<id>` e `/servico/<id>/chat`. | Implementada tecnicamente, mas conflitante com a decisão do 2.0. | **Não incorporar** |
| Contato externo | Telefones aparecem em consultas e conversas; não há um fluxo canônico de WhatsApp com consentimento e proteção. | Incompleta. | **Aproveitar a ideia, reprojetando para WhatsApp externo** |
| Administração | Aprovação/recusa/remoção, visualização de documentos privados, categorias, métricas e processamento de exclusão em `/admin`. | Parcial: autorização centralizada e trilha de auditoria precisam ser fortalecidas. | **Reprojetar** |
| Documentos e privacidade | Upload privado de documentos, entrega protegida por rota administrativa, termos e privacidade em templates legais. | Parcial: retenção, acesso, auditoria e publicação jurídica não estão fechados. | **Reprojetar** |
| Recuperação e exclusão de conta | `/forgot-password` informa que a recuperação está em preparação; alteração de senha exige senha atual; exclusão passa por solicitação/aprovação e anonimização. | Recuperação incompleta; exclusão parcial, dependente de regra operacional. | **Reprojetar** |
| Integrações externas | OIDC, configuração por variáveis de ambiente e deploy Render/Neon documentado. | Parcial; conexão real PostgreSQL e provedores não foram comprovadas pela suíte local. | **Investigar antes de decidir** |
| PWA e presença | Service worker, manifest, assets e heartbeat. | Implementação auxiliar, sem evidência suficiente de requisitos 2.0. | **Investigar antes de decidir** |

### Contagem das recomendações

Considerando os 18 itens da matriz: **6 aproveitar ideias/decisões**, **9 reprojetar**, **1 não incorporar** e **2 investigar antes de decidir**. “Aproveitar” não significa copiar código ou schema; significa preservar o aprendizado e o objetivo funcional após especificação no 2.0.

## 3. Regras de negócio identificadas

### Contas, papéis e aprovação

- O legado usa `cliente`, `profissional`, `empresa` e `admin`; somente contas com `approval_status == 'Ativo'` entram na área autenticada.
- Clientes são criados ativos; profissionais e empresas passam por análise e começam pendentes.
- O administrador pode aprovar, recusar, remover e processar solicitações de exclusão.
- A sessão guarda tipo, estado e versão de autenticação; mudanças sensíveis incrementam `auth_version`.
- No 2.0, a empresa deve ser uma organização com **Owner, Admin e Member**. O tipo legado `empresa` não deve ser tratado como substituto desses papéis.

### Cadastro, identidade e legal

- O cadastro tradicional exige dados de perfil, contato, localização e regras específicas por tipo.
- A implementação atual limita o cadastro a São Gabriel da Palha ([routes/auth.py](../routes/auth.py)). Isso é uma regra operacional do legado, não uma regra automaticamente válida para o 2.0.
- Termos e privacidade são exibidos em [templates/legal/](../templates/legal/) e o aceite é persistido com versão, horário, IP e agente em `legal_acceptances`.
- OIDC identifica a pessoa por `issuer + subject`, não por igualdade de e-mail. Novo cadastro Google exige e-mail, nome, `email_verified`, senha local, dados complementares e aceite legal.
- Conta local com o mesmo e-mail não é vinculada automaticamente ao provedor.

### Serviços e jornada

- Cliente solicita serviço a um profissional/empresa.
- O prestador pode propor valor; há transições de serviço, cancelamento e confirmação de conclusão por cliente e profissional.
- Avaliação ocorre após conclusão e é associada ao serviço.
- O legado usa chat como parte da comunicação da jornada; isso conflita com o 2.0, que aprovou WhatsApp externo.

### Dados pessoais e documentos

- CPF/CNPJ, telefone, documentos comprobatórios e imagens de perfil aparecem no modelo legado.
- Documentos de comprovação são tratados como privados e entregues por rota administrativa.
- Exclusão não remove necessariamente a linha do usuário: o fluxo existente anonimiza/preserva histórico relacional. Essa retenção precisa de decisão LGPD, prazo e base legal no 2.0.

## 4. Funcionalidades recomendadas para o 2.0

1. **Marketplace público de profissionais publicados:** aproveitar a busca e perfis, mas publicar somente prestadores aprovados e explicitamente publicados, com consultas SQLAlchemy testadas.
2. **Cadastro separado por pessoa e organização:** manter as necessidades observadas no legado, mas modelar empresa, membros, convites e papéis com Owner/Admin/Member.
3. **Autenticação em camadas:** login tradicional, provedores de identidade, Flask-Login, MFA conforme as decisões já aprovadas, rotação/revogação de sessão e autorização por recurso.
4. **Serviços sem pagamento interno:** aproveitar solicitação, proposta, status, conclusão e avaliação, removendo dependência de cobrança, carteira ou comissão.
5. **Contato via WhatsApp externo:** exibir contato somente quando permitido pela política de privacidade e pelo estado publicado do prestador; não transportar chat ou mensagens para dentro do produto.
6. **Administração auditável:** aprovação, publicação, denúncias, documentos e exclusões devem ter permissões, auditoria e testes de autorização explícitos.
7. **Aceite legal versionado:** manter a ideia de versões e evidência do aceite, com conteúdo jurídico aprovado e política de retenção definida.
8. **Testes de contrato e fluxo:** cada rota mutável deve ter testes de autenticação, autorização, CSRF, validação, estados inválidos, concorrência e banco PostgreSQL de teste.

## 5. Funcionalidades que exigem reprojeto

### 5.1 Autorização administrativa

O legado frequentemente decide acesso por valores de sessão e verificações locais em [app.py](../app.py). Para o 2.0, separar autenticação de autorização: decorators/policies por capacidade, escopo de organização e recurso; negar por padrão; testar usuário não autenticado, usuário de outro papel, membro de outra organização e recurso inexistente.

### 5.2 Fluxo de serviço

As regras de status e confirmação são úteis, mas devem virar uma máquina de estados documentada, com transições transacionais, ator permitido, idempotência, timestamps e histórico. Não transportar SQL ou flags semânticas diretamente.

### 5.3 Disponibilidade e favoritos

Disponibilidade deve distinguir perfil publicado, disponibilidade declarada, agenda e presença online. Favoritos devem aceitar somente prestadores elegíveis, possuir constraint única `(cliente, profissional)` e não depender apenas do botão/redirect para validar o alvo.

### 5.4 OIDC e MFA

O legado contém uma base útil de state/nonce/PKCE, mas onboarding externo, senha local, vinculação e recuperação precisam ser alinhados ao desenho aprovado do 2.0. OIDC não concede papel empresarial, aprovação ou acesso administrativo. MFA deve ser especificado como requisito de risco, recuperação, dispositivos, rate limit e revogação antes da implementação.

### 5.5 Documentos, privacidade e exclusão

Definir classificação do documento, armazenamento, criptografia, autorização, logs sem dados sensíveis, retenção, exclusão e resposta a direitos do titular. A rota administrativa do legado é apenas referência de fluxo, não solução de segurança ou compliance.

## 6. Funcionalidades que não devem ser transportadas

- **Chat interno, Socket.IO, conversas e mensagens:** conflito direto com a decisão aprovada de não haver chat interno; substituição por contato externo via WhatsApp.
- **Carteira digital, pagamentos internos e comissão por serviço:** não fazem parte do modelo aprovado; não criar tabelas ou estados equivalentes por herança do legado.
- **Modelo de empresa como usuário único:** não transportar como solução para Owner/Admin/Member.
- **SQLite, SQL direto espalhado e reconstruções ad hoc de schema:** o 2.0 deve usar PostgreSQL, SQLAlchemy e Flask-Migrate.
- **Wrappers de templates de compatibilidade e duplicação de telas:** não carregar a árvore visual antiga como arquitetura do novo projeto.
- **Regras locais rígidas sem decisão de produto**, como cidade única, estados de aprovação legados e nomes de status com grafia histórica.
- **Qualquer fluxo “planejado” nos documentos antigos:** só entra depois de requisito aprovado e teste que prove o comportamento.

## 7. Problemas técnicos identificados e prevenção

| Problema observado no legado | Evidência | Prevenção no 2.0 |
|---|---|---|
| Auditoria estrutural declarou sucesso sem comprovar jornadas | [AUDITORIA_RESULTADO_FINAL.md](../AUDITORIA_RESULTADO_FINAL.md) afirma 100% apesar de limitações e testes posteriores | Critérios de aceite por fluxo; testes de integração e E2E; relatório deve separar “arquivo existe” de “regra funciona”. |
| Rotas mutáveis e autorização concentradas em arquivo grande | Muitas rotas em [app.py](../app.py) | Blueprints por domínio, services/use cases e policies testáveis. |
| Validações podem divergir entre frontend e backend | Formulários em [templates/auth/](../templates/auth/) e validação em [routes/auth.py](../routes/auth.py) | Schema único no backend; frontend apenas melhora UX; testes para cada regra e payload inválido. |
| Código morto, wrappers e assets órfãos | Auditoria aponta wrappers e CSS não referenciado | Lint/coverage/import graph; remover apenas no projeto novo após evidência de não uso. |
| Botões/integrações não comprovam operação externa | OIDC depende de credenciais e docs locais | Contract tests com mocks, testes sandbox e checklist operacional separado. |
| Recuperação de senha incompleta | `/forgot-password` não conclui reset | Não exibir promessa de recuperação antes de implementar token hash, expiração, rate limit, confirmação e revogação. |
| Disponibilidade e favoritos com cobertura insuficiente | Rotas `/disponibilidade/*` e `/favorito/*`; testes recentes destacam validação | Testar ownership, alvo, duplicidade, status público, concorrência e CSRF. |
| Autorização administrativa frágil se tratada só por sessão | Rotas `/admin/*` em [app.py](../app.py) | Policy por permissão, organização e recurso; testes negativos obrigatórios. |
| Banco e migrações não equivalem a produção | [utils/db.py](../utils/db.py), `database.db`, docs Render/Neon | PostgreSQL CI/staging, Flask-Migrate versionado, migrations forward/backward testadas e backup/restore ensaiado. |
| Dados sensíveis misturados a fluxo geral | CPF/CNPJ, documentos e IP/aceite | Minimização, criptografia, segregação, logs redigidos, retenção e revisão LGPD. |
| Sessão e identidade têm regras distribuídas | [routes/oidc.py](../routes/oidc.py), [services/oidc_service.py](../services/oidc_service.py), [app.py](../app.py) | Serviço de identidade único, Flask-Login, sessão server-side ou política formal de cookie, MFA e revogação centralizadas. |

## 8. Lições de segurança

- Nunca confiar no frontend, no tipo enviado pelo formulário, no e-mail do provedor ou em claims de domínio para conceder papel.
- Toda mudança mutável deve exigir CSRF quando aplicável, autenticação, autorização por objeto e validação de estado.
- Identidade externa deve ser vinculada por issuer/subject validados; e-mail não é chave de merge.
- Segredos do `.env` não devem ser impressos, versionados, copiados para documentação ou incluídos em relatórios.
- Uploads devem ter validação de tamanho, tipo real, nome seguro, armazenamento privado, autorização de leitura, retenção e auditoria.
- Mensagens de erro de login/OIDC e recuperação devem evitar enumeração de contas.
- Alterações de senha, MFA, vínculo externo, aprovação, exclusão e encerramento devem revogar sessões quando necessário e gerar auditoria mínima sem tokens, claims completas ou documentos.
- SQLAlchemy parametrizado, constraints de banco e transações não substituem testes de autorização nem validação de regras.

## 9. Lições de UX/UI

- O login antigo exibe “E-mail ou CPF”, embora a implementação consulte e-mail; o rótulo precisa corresponder ao comportamento real.
- Fluxos de autenticação, cadastro por etapas, provedor externo e documentos legais devem explicar claramente estado, próximo passo, erros e requisitos.
- Termos e privacidade devem ser acessíveis antes do aceite, com versão e links persistentes; não usar checkbox genérico sem indicar os dois documentos.
- Estados pendente, recusado, removido, sessão expirada e erro do provedor precisam de mensagens acionáveis e neutras.
- Botões sem endpoint comprovado, placeholders “em preparação” e links mortos não devem aparentar disponibilidade.
- Busca pública deve deixar claro por que um profissional aparece ou não aparece; filtros e disponibilidade precisam ter semântica compreensível.
- Em vez de acoplar o usuário a uma conversa interna, o 2.0 deve explicar quando e como o contato WhatsApp externo será revelado.

## 10. Conflitos com decisões aprovadas do 2.0

| Legado | Decisão 2.0 | Tratamento |
|---|---|---|
| Chat interno e Socket.IO | Sem chat interno; contato externo por WhatsApp | Conflito direto: não incorporar. |
| Usuário `empresa` único | Owner, Admin e Member | Reprojetar como organização e associação de membros. |
| SQLite/SQL direto | PostgreSQL + SQLAlchemy + Flask-Migrate | Não transportar arquitetura de persistência. |
| Fluxos de serviço com proposta de valor | Sem pagamentos internos, carteira ou comissão | Manter solicitação/proposta apenas como domínio operacional, sem cobrança interna. |
| Busca de prestadores e empresas | Busca pública somente de profissionais publicados | Revisar escopo e visibilidade; empresa não deve aparecer automaticamente como “profissional publicado”. |
| Login local/OIDC sem MFA implementado | MFA conforme regras aprovadas | Implementar a decisão nova; não inferir MFA a partir do legado. |
| Aprovação manual e status legados | Benefícios pagos opcionais para profissionais/empresas | Separar aprovação/publicação de assinatura/benefício; não criar comissão nem bloquear cliente gratuito. |
| Exclusão/anonymização histórica | LGPD e política formal de retenção | Decidir base legal, retenção e anonimização antes de modelar. |

## 11. Recomendações de implementação para o 2.0

1. Criar um catálogo de requisitos e uma matriz de rastreabilidade: regra → caso de uso → permissão → entidade → rota → teste.
2. Modelar primeiro identidade, organização, papéis, publicação e consentimento; somente depois construir a jornada de serviço.
3. Definir diagramas de estados para conta, publicação, solicitação, proposta, conclusão, avaliação e exclusão.
4. Adotar camadas Flask modular, SQLAlchemy models, services/use cases, repositories somente quando necessários e policies de autorização.
5. Usar Flask-Migrate para toda alteração de schema; testar migrations em PostgreSQL limpo e com dados representativos.
6. Criar uma matriz de autorização negativa para cada rota: anônimo, cliente, profissional, Owner, Admin, Member, admin global, organização diferente e recurso inexistente.
7. Implementar observabilidade sem dados sensíveis: correlation id, eventos de autenticação, auditoria administrativa e métricas de falha.
8. Fazer revisão de segurança antes de qualquer integração real com Google/Microsoft, WhatsApp ou provedor de pagamento externo.
9. Fazer revisão jurídica dos textos legais, base legal, direitos do titular, retenção, fornecedores e transferência internacional.
10. Usar o legado como fonte de cenários e linguagem de negócio; nunca como fonte de código, arquitetura, banco ou migração automática.

## 12. Pontos que precisam de decisão humana

- Quais regiões/cidades estarão disponíveis no lançamento do 2.0; a limitação a São Gabriel da Palha deve ser confirmada ou descartada.
- Se empresas também terão página pública, quais serviços podem publicar e qual entidade será contatada pelo WhatsApp.
- Critérios de publicação, aprovação, suspensão, recusa e reativação de profissionais e organizações.
- Regras de Owner/Admin/Member, convite, saída, transferência de ownership e acesso a documentos.
- Escopo exato de disponibilidade: agenda, horários, presença online ou somente indicador editorial.
- Se propostas de valor permanecem no produto sem pagamentos internos e qual é o significado contratual de “aceitar”.
- Política de avaliações: edição, exclusão, resposta, moderação, denúncia e visibilidade.
- Nível e métodos de MFA, recuperação de conta e contatos de emergência.
- Prazo de retenção e eliminação/anonymização de documentos, aceite legal, logs e dados de conta.
- Provedores de identidade aceitos, tenants Microsoft, domínio Google, ambientes e responsáveis pelas credenciais.
- Benefícios pagos opcionais: catálogo, cobrança externa/integrada, entitlement, cancelamento e suporte — sem introduzir carteira ou comissão.
- Conteúdo final dos Termos de Uso e Política de Privacidade e responsável pela aprovação jurídica.

## Arquivos e fontes consultados

- [app.py](../app.py), [routes/auth.py](../routes/auth.py), [routes/oidc.py](../routes/oidc.py), [routes/public.py](../routes/public.py), [services/oidc_service.py](../services/oidc_service.py), [utils/db.py](../utils/db.py), [utils/app_init.py](../utils/app_init.py), [utils/security.py](../utils/security.py), [utils/legal.py](../utils/legal.py).
- Templates em [templates/](../templates/), especialmente [templates/auth/](../templates/auth/), [templates/legal/](../templates/legal/), dashboards e [templates/public/](../templates/public/).
- Testes em [tests/](../tests/), incluindo autenticação, OIDC, cadastro, legal, migrações, disponibilidade/localidade, segurança, uploads, sessão e auditoria funcional.
- [README.md](../README.md), [LEIA_PRIMEIRO.txt](../LEIA_PRIMEIRO.txt), [DOCUMENTACAO_MANUTENCAO_SOFTWARE.md](../DOCUMENTACAO_MANUTENCAO_SOFTWARE.md), [docs/](./), [AUDITORIA_COMPLETA.md](../AUDITORIA_COMPLETA.md) e [AUDITORIA_RESULTADO_FINAL.md](../AUDITORIA_RESULTADO_FINAL.md).
- O arquivo [.env](../.env) foi considerado somente para identificar a existência das categorias de configuração; seus valores não foram expostos nem alterados.

## Resultado da transferência

- Funcionalidades analisadas: **18** na matriz principal, além de segurança, UX, persistência, documentos e integrações.
- Recomendadas para aproveitar: **6**.
- Necessitam reprojeto: **9**.
- Não devem ser incorporadas: **1**.
- Dependem de investigação/decisão antes de incorporar: **2**.
- Conflitos diretos com o planejamento 2.0: **chat interno/Socket.IO**, modelo de empresa sem papéis, persistência SQLite/SQL direto, pagamentos/carteira/comissão, escopo de busca e MFA ausente.

Este documento conclui a análise de referência. A próxima etapa somente deve começar após autorização explícita para transformar as decisões acima em requisitos e incorporá-las ao projeto **Zenvix Connect 2.0**.
