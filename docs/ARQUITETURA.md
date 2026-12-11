# Arquitetura

## Status e escopo

Este documento descreve a arquitetura proposta para o Zenvix Connect 2.0. As entidades,
fluxos de autenticação, perfis, empresas e interface descritos abaixo ainda não
representam funcionalidades implementadas nem tabelas existentes. A criação de
tabelas, migrações e funcionalidades depende de aprovação e implementação futuras.

O projeto atual utiliza um monólito modular em Flask. A aplicação é preparada em
pacotes Python separados e será integrada em etapas futuras.

## Estado da especificação

As decisões de produto enumeradas como aprovadas nesta seção são requisitos da
implementação futura. As propostas técnicas, o estado atual do código e o escopo ainda
pendente estão identificados separadamente. Este documento não declara implementada
nenhuma funcionalidade que ainda não exista.

### Decisões de produto aprovadas

#### Contas e perfis

- Uma pessoa possui uma conta central (`user_accounts`).
- Estados oficiais de `user_accounts.status`: `active`, `suspended` e `closed`.
  O campo é obrigatório e sem valor padrão no banco; a criação deve atribuir
  `active` explicitamente a toda conta nova.
- O estado da conta é independente do estado de cada identidade de autenticação.
  Conta `active` com identidade local ou e-mail pendente não pode fazer login local
  antes de cumprir os requisitos de confirmação e credencial. Conta `suspended` não
  pode realizar autenticação normal. Conta `closed` segue o fluxo aplicável de
  encerramento, retenção e exclusão. Conta ativa não implica identidade local ativa.
- Distinguir conceitualmente `account_status` (estado da conta, mantido em
  `user_accounts.status`), `identity_status` (estado de cada identidade em
  `auth_identities`) e `security_lock_status` (bloqueio temporário de segurança,
  separado do estado da conta). Uma conta suspensa não realiza autenticação normal por
  senha, Google ou Microsoft. Um bloqueio temporário não altera `account_status` e sua
  liberação segue política própria, distinta da reativação administrativa.
- Somente administradores globais autorizados podem suspender ou reativar contas.
  Toda suspensão exige justificativa não vazia, auditoria e revogação de todas as
  sessões ativas;
  reativação exige análise do motivo da suspensão. Bloqueios automáticos temporários
  de autenticação podem ocorrer somente conforme regras previamente definidas e não
  encerram a conta. Falhas de login, senha incorreta ou esquecimento de senha, por si
  só, não justificam suspensão ou encerramento.
- Suspender uma conta preserva seus perfis, empresas e memberships. Se ela for a conta
  do único Owner de uma empresa, a suspensão ainda pode ocorrer e não transfere
  automaticamente a propriedade; as operações administrativas da empresa ficam
  bloqueadas até regularização.
- O titular pode solicitar o encerramento da própria conta nas configurações;
  administradores globais autorizados também podem iniciar encerramento administrativo
  mediante justificativa e fluxo controlado. `closed` não pode voltar a `active` por
  login; eventual reversão exige procedimento administrativo específico. Encerramento
  não implica exclusão imediata: exclusão ou anonimização respeita obrigações legais e
  regras de retenção.
- Toda mudança de estado da conta registra estado anterior e novo, data, responsável
  e justificativa em auditoria.
- Cada conta pode ter zero ou um perfil cliente e zero ou um perfil profissional.
- Os dois perfis podem coexistir; são opcionais, independentes da criação da conta e
  podem ser adicionados em momentos diferentes. A conta pode ser usada sem perfil
  comercial.
- Perfis incompletos ficam em rascunho. A publicação profissional exige os requisitos
  definidos pelo produto; salvar ou completar um formulário não publica o perfil por si.
- Alternar o contexto não concede permissão. Toda autorização é validada no servidor.

#### Empresas

- Uma conta pode participar de várias empresas, e uma empresa pode ter vários membros.
- Quem cria a empresa começa como seu primeiro proprietário.
- Toda empresa recém-criada começa com status `pending_setup`. O criador e primeiro
  Owner pode completar os dados de configuração e convidar membros enquanto a empresa
  estiver nesse estado; criação e associação inicial do Owner ocorrem atomicamente.
- Cadastro ou conclusão da configuração não publica a empresa nem aprova documentos.
  A empresa só aparece publicamente depois de cumprir os requisitos de ativação; quando
  houver verificação documental exigida, ela é uma etapa independente da configuração.
  Os critérios detalhados de ativação e eventual verificação permanecem pendentes.
- Durante `pending_setup`, operações de cada membro continuam limitadas por sua função
  e permissões, validadas pelo servidor; o estado/contexto da empresa não concede
  autorização por si só.
- Um proprietário pode convidar usuários. Convite só estabelece participação após
  aceitação explícita, pela conta adequada.
- Os papéis empresariais iniciais são proprietário, administrador e membro. As
  permissões são independentes em cada empresa.
- `owner` tem a autoridade máxima dentro da própria empresa e executa todas as
  operações permitidas ao Admin, além de atribuir/retirar funções Admin e Member,
  conceder/revogar permissões operacionais, transferir a propriedade e iniciar o
  fluxo de exclusão definitiva, sempre respeitando segurança, integridade e
  titularidade. `admin` administra operações sem poderes de propriedade/titularidade;
  `member` possui permissões operacionais básicas, sem poderes administrativos por
  padrão. As permissões adicionais de cada Member são explícitas e independentes por
  empresa.
- Admin pode editar informações operacionais da empresa, gerenciar serviços e
  portfólio, convidar Members, remover Members (nunca Owner ou outros Admins), conceder
  e revogar permissões operacionais de Members e consultar auditoria. Também pode
  executar operações administrativas para as quais esteja autorizado, dentro dos
  limites do próprio papel.
- Owner gerencia membros e funções; somente Owner atribui ou retira funções Admin e
  Member. Admin não pode alterar o Owner, outros Admins ou os próprios limites de
  autoridade; não pode conceder a si mesmo permissões que não possui nem permissões
  reservadas exclusivamente ao Owner. Member não gerencia pessoas.
- Owner ou Admin pode conceder permissões operacionais adicionais individualmente a
  Members, dentro do escopo de sua autoridade; concessões e revogações são explícitas,
  por empresa e auditadas. Não há autodelegação, delegação por Members ou elevação
  acima da autoridade do concedente.
- A propriedade pode ser transferida somente pelo Owner, com destino válido e sem
  deixar a empresa sem proprietário ativo; essa regra cobre transferências e saídas
  voluntárias e não impede a suspensão global da conta do único Owner.
- Remover a participação de uma pessoa não exclui sua conta pessoal.
- Member pode visualizar informações da empresa, consultar membros, visualizar serviços
  e portfólio, e consultar suas próprias atividades. Criar/editar serviços e atualizar
  informações operacionais exige autorização para a operação. O Member não convida ou
  remove membros, altera funções/permissões, transfere propriedade, exclui ou suspende
  a empresa nem altera configurações administrativas.
- Owner/Admin podem gerenciar serviços empresariais; Members só executam operações
  autorizadas, sem publicar, suspender ou excluir serviços sem autorização explícita.
- Somente Owner pode iniciar o fluxo de exclusão definitiva da empresa, com confirmação
  explícita e sujeito a segurança, retenção de dados e obrigações legais; a exclusão
  não apaga automaticamente dados que precisem ser preservados. Não há limite artificial
  de membros no lançamento; limites por plano pertencem à política de assinaturas.
- Convites exigem aceitação explícita, expiram em sete dias, não concedem propriedade
  e obedecem às atribuições permitidas por função. Reenvios, cancelamentos e demais
  operações administrativas relevantes são auditados.
- Owner inicia transferência somente para Member ativo, com aceite explícito do
  destinatário e mudança atômica; após concluir, o antigo Owner passa a Admin. Owner
  único precisa transferir antes de sair.
- Transferências, concessões/revogações de permissões e demais operações administrativas
  relevantes do Owner são auditadas. A consulta à auditoria não permite editar ou
  excluir registros.
- Owner e Admin têm consulta de auditoria conforme escopos definidos; Member não
  consulta histórico administrativo e nenhum usuário empresarial pode editar ou
  excluir registros. Ações críticas devem identificar responsável, ação, empresa,
  data e resultado.
- Suspensão de uma `company_membership` bloqueia o acesso daquela empresa, sem
  suspender a conta pessoal. Suspensão global da conta é independente: bloqueia
  autenticação por qualquer provedor, preserva a membership e, se a conta for o único
  Owner, bloqueia as operações administrativas da empresa até regularização. Saídas
  voluntárias e transferências continuam sujeitas à invariante de Owner ativo.

#### Autenticação

- Provedores disponíveis desde o lançamento: Google OAuth 2.0 / OpenID Connect,
  Microsoft OpenID Connect (contas pessoais e organizacionais) e e-mail/senha.
- Cada identidade externa é identificada por `(issuer, subject)` e esse par só pode
  pertencer a uma conta Zenvix. Inicialmente, cada conta pode vincular no máximo uma
  identidade Google e uma Microsoft. O e-mail e outros atributos retornados pelo
  provedor não substituem o identificador estável da identidade.
- Identidade externa, credencial local e endereço da conta são conceitos distintos.
  Uma conta pode existir e autenticar exclusivamente por provedor externo sem
  identidade local ou senha; pode adicionar senha local posteriormente por fluxo
  seguro. Senha local é opcional e armazenada exclusivamente como hash Argon2id,
  nunca em texto puro.
- E-mail retornado por Google ou Microsoft não se torna automaticamente endereço
  confirmado da conta Zenvix nem credencial de login ou recuperação local. A confiança
  é avaliada conforme o provedor e as garantias disponíveis para aquela identidade;
  não presumir garantias equivalentes entre Google e Microsoft ou entre tipos de conta.
- Cada endereço de e-mail confirmado pode pertencer a somente uma conta central em
  toda a plataforma. Comparar e armazenar endereços em forma normalizada; pendentes não
  contam como confirmados e não podem ser usados para login ou recuperação.
- Somente o endereço confirmado marcado como principal pode ser credencial de login
  local ou destino de recuperação. Outros endereços confirmados permanecem associados
  à conta, mas não são credenciais de acesso.
- Contas exclusivamente externas não precisam de senha local.
- Senha local deve ter no mínimo 12 caracteres; permitir frases-senha e espaços.
  Bloquear senhas conhecidas por vazamentos ou extremamente comuns, sem regras
  artificiais de composição (como exigir números, símbolos ou maiúsculas). Exigir
  confirmação da senha no cadastro e em alterações. Não exigir troca periódica sem
  motivo de segurança. Alterar senha exige autenticação recente e gera notificação ao
  endereço principal da conta.
- MFA é obrigatório para todos os administradores globais da plataforma e para Owners
  e Admins empresariais; é opcional para clientes e profissionais. O método principal
  é aplicativo autenticador compatível com TOTP. Disponibilizar códigos de recuperação
  de uso único para perda de acesso ao autenticador. Ativar, desativar ou substituir
  MFA exige autenticação recente. Autenticação Google ou Microsoft não substitui, por
  si só, a verificação MFA exigida pelo Zenvix.
- Proteção contra abuso de autenticação usa limitação progressiva de tentativas,
  considerando conta, origem e sinais de abuso, sem depender exclusivamente de um
  identificador. Bloqueios temporários não alteram automaticamente o estado permanente
  da conta. Mensagens de falha são genéricas e não revelam a existência de contas,
  e-mails ou identidades externas. Diante de sinais de automação abusiva, podem ser
  apresentados desafios adicionais adaptativos.
- Ações administrativas críticas, incluindo suspensão de contas, alteração de
  privilégios e transferência de propriedade, exigem autenticação recente e MFA quando
  aplicável ao papel. Alterações de MFA, ações administrativas relevantes e eventos de
  segurança são auditados; usuários recebem notificação de alterações importantes sem
  detalhes internos sensíveis.
- Cadastro com e-mail e senha exige verificação do endereço; alteração de e-mail só
  efetiva após confirmação do novo endereço. Nunca alterar diretamente um registro
  confirmado: criar o novo endereço como pendente e, ao confirmá-lo, torná-lo
  confirmado e principal, retirando atomicamente a condição de principal do anterior.
  O anterior permanece confirmado e associado à conta, mas deixa de ser credencial de
  login local ou recuperação.
  Se a operação falhar, o principal anterior permanece inalterado.
- Verificação de e-mail usa token aleatório, armazenado somente como hash, de uso único
  e válido por 30 minutos. Reenviar a verificação invalida tokens anteriores ainda
  válidos para o mesmo endereço. O token de verificação é distinto do token de
  recuperação de senha.
- Contas com credencial local recuperam a senha por link enviado a um endereço
  principal e confirmado da própria conta. O token é de uso único, válido por 30
  minutos, e novo pedido invalida tokens de recuperação anteriores ainda válidos
  daquela conta.
- Redefinir a senha revoga todas as sessões da conta. Contas exclusivamente Google ou
  Microsoft recuperam acesso diretamente no respectivo provedor; o sistema não cria
  senha local automaticamente. A resposta ao pedido de recuperação não revela se o
  endereço está cadastrado.
- Se a pessoa não tiver acesso a nenhum método de autenticação ou ao endereço principal
  confirmado,
  não há recuperação automática. Pode solicitar análise excepcional pelo canal de
  suporte; qualquer alteração da conta exige verificação de identidade prévia. Suporte
  não pode alterar e-mail ou senha somente com base nas informações declaradas pelo
  solicitante, e todas as ações administrativas desse fluxo são registradas em auditoria.
- Vincular provedor exige que o usuário esteja autenticado na conta existente e faça
  reautenticação recente. Desvincular exige reautenticação e outro método de acesso
  ou recuperação viável; não se pode remover o último método sem substituição viável.
  Alterações e exclusões/desvinculações de identidades externas são auditadas.
- Coincidência de e-mails nunca associa contas automaticamente.
- Senhas locais são armazenadas exclusivamente como hash Argon2id, nunca em texto puro.
- Proteger tokens e implementar `state`, `nonce` e PKCE com método `S256` nos fluxos
  OIDC de autorização utilizados pelo sistema; validar assinatura, emissor, audiência,
  validade e demais requisitos dos tokens recebidos. Segredos OAuth ficam somente em
  variáveis de ambiente. Não armazenar tokens de acesso ou atualização do provedor
  quando não forem necessários à aplicação.
- Mensagens de falha de autenticação não revelam a existência de contas, e-mails ou
  identidades externas. Proteger os fluxos por limitação progressiva de tentativas,
  considerando conta, origem e sinais de abuso, e por desafios adicionais adaptativos
  diante de automação abusiva; bloqueio temporário permanece distinto da suspensão da
  conta e não altera automaticamente seu estado.
- Administradores globais e Owners/Admins empresariais exigem MFA verificado; clientes
  e profissionais podem habilitá-lo opcionalmente.

#### Sessões

- Sessões são controladas pelo servidor, com identificadores aleatórios e imprevisíveis;
  armazenar no banco somente o hash do identificador. O servidor valida o estado
  revogado/expirado em cada requisição autenticada; não depender exclusivamente de JWT
  para manter autorização ou validade de sessão.
- Renovar o identificador após autenticação bem-sucedida e após alterações relevantes
  de autenticação ou privilégio. Cookies de sessão usam `HttpOnly`, `Secure` e
  `SameSite` configurados adequadamente. Não armazenar identificadores em `localStorage`
  ou `sessionStorage`.
- Uma sessão dura no máximo oito horas desde sua criação e encerra após 30 minutos de
  inatividade. Não oferecer sessão permanente que ultrapasse o limite absoluto.
  Múltiplos dispositivos são permitidos.
- Disponibilizar logout, que encerra imediatamente a sessão atual no servidor; opção
  para encerrar todas as outras sessões mantendo a atual; e opção para revogar todas as
  sessões, incluindo a atual. Usuário pode consultar sessões e revogá-las
  individualmente. Revogar impede imediatamente novas requisições autenticadas; sessão
  revogada não pode ser renovada nem restaurada automaticamente.
- Exibir para cada sessão navegador, sistema operacional, data de criação e última
  atividade. Não armazenar localização precisa apenas para identificar dispositivos.
- Troca de senha revoga todas as sessões existentes; suspensão e encerramento da conta
  revogam todas elas. Distinguir essas revogações globais do logout da sessão atual e
  do encerramento das outras sessões.
- Efetivar suspensão, reativação e revogação das sessões de forma consistente diante
  de operações concorrentes. Serializar ou sincronizar por conta a mudança de estado,
  a verificação de elegibilidade para autenticar e a criação/revogação de sessões, para
  que uma sessão não permaneça ativa nem seja criada com base em estado desatualizado
  após a suspensão ser efetivada. O bloqueio temporário de segurança tem estado e
  liberação independentes e não executa a reativação administrativa da conta.
- Permissões e estado da sessão são sempre revalidados no servidor.

#### Privacidade e LGPD

- Minimizar a coleta e separar dados privados da conta de dados públicos dos perfis.
- Controlar acesso a documentos e informações empresariais, usar HTTPS em produção e
  registrar eventos administrativos importantes.
- Termos de Uso, Aviso de Privacidade e consentimentos específicos são separados;
  registrar versões dos documentos e ações correspondentes. Ciência/aceite contratual
  não é consentimento genérico.
- Oferecer mecanismos para acesso, correção, exclusão, informação e portabilidade,
  conforme aplicabilidade legal.
- Desativação, exclusão e retenção seguem processo controlado, finalidade e obrigação
  legal aplicável.
- Excluir uma conta não apaga automaticamente dados pertencentes à empresa. Tratar
  especialmente contas que sejam o único proprietário de uma empresa.

### Propostas técnicas deste documento

As entidades de suporte, as restrições de banco, os estados detalhados, os controles
de retenção, os fluxos técnicos e os limites entre módulos abaixo são propostas de
arquitetura para atender às decisões aprovadas; não são tabelas nem funcionalidades
existentes. Regras de negócio e permissões marcadas como aprovadas são requisitos do
produto, não propostas pendentes.

## Visão geral e limites dos módulos

Manter o monólito modular em Flask, com PostgreSQL, SQLAlchemy/Flask-SQLAlchemy,
Flask-Migrate e Flask-Login. Módulos comunicam por serviços de aplicação e regras de
domínio; não devem consultar ou alterar diretamente os dados privados de outro módulo
fora de interfaces explícitas. Restrições críticas de integridade também devem ser
garantidas no banco, não somente na interface.

Responsabilidades propostas:

- `core`: páginas públicas, saúde da aplicação, layout compartilhado e composição
  transversal; não é dono de identidade ou permissões.
- `auth`: fluxos OIDC, login local, verificação de tokens, sessões, recuperação,
  vinculação/desvinculação de provedores e eventos de autenticação.
- `accounts` (novo módulo proposto): conta central, endereços de e-mail, preferências,
  consentimentos, solicitações de privacidade e ciclo de vida da conta. `auth` usa os
  serviços de conta e não mantém um segundo cadastro paralelo.
- `profiles` (novo módulo proposto; pode substituir ou organizar o escopo atual de
  `providers`): perfis cliente e profissional, rascunho, requisitos de publicação e
  dados de apresentação. O catálogo público lê somente profissionais publicáveis.
- `companies` (novo módulo proposto, ou evolução explícita de `providers`): empresas,
  convites, memberships, papéis, permissões e transferências de propriedade.
- `services` / solicitações de serviços: catálogo de serviços, solicitações e seus
  ciclos de vida; propriedade dos dados da solicitação e relação com cliente,
  profissional ou empresa devem ser definidas por caso de uso.
- `search`: consulta pública validada sobre perfis profissionais publicáveis, catálogo
  e ofertas de empresas ativadas; não retorna empresas em `pending_setup`, não concede
  permissões nem expõe rascunhos.
- `subscriptions`: planos, assinaturas, faturamento e estado de cobrança; não autentica
  usuário nem administra memberships.
- `reviews`: avaliações e regras de elegibilidade associadas a serviços concluídos.
- `admin`: operações administrativas globais com autorização explícita e auditoria;
  não confundir esses papéis com papéis empresariais.
- `support`: solicitações de suporte e atendimento, com acesso restrito aos dados
  necessários. Inclui canal para análise excepcional de recuperação de acesso; não
  autoriza alteração de conta baseada somente em declarações do solicitante.

`accounts`, `profiles` e `companies` são módulos propostos; os diretórios atuais
`auth`, `providers`, `services`, `admin` e os demais módulos preparados não implicam que
essas responsabilidades estejam implementadas. A organização final de `providers`
entre `profiles` e `companies` é decisão de estrutura de código, não duplicidade de
entidade.

`create_app()` cria e configura a aplicação para os ambientes `development`,
`testing` ou `production`. Nomes de ambiente desconhecidos são rejeitados. Em
produção, `SECRET_KEY` e `DATABASE_URL` são obrigatórios e validados antes da
inicialização. Variáveis locais são carregadas de `.env` com precedência menor que
as variáveis já existentes no ambiente do processo. `app/extensions.py` centraliza
SQLAlchemy, Flask-Migrate e Flask-Login.

## Fluxo de cadastro, autenticação e onboarding

Fluxo principal:

**Criar conta → autenticar → acessar a plataforma → adicionar perfil quando desejar
→ completar dados → utilizar o contexto correspondente.**

1. **Criar conta:** criar a conta central (`user_accounts`) junto com o registro da
   identidade de autenticação usada no cadastro e atribuir explicitamente
   `user_accounts.status=active`. No cadastro com e-mail/senha, a
   identidade local pode permanecer pendente e não utilizável para autenticação até a
   confirmação do endereço; contas exclusivamente Google ou Microsoft não precisam
   criar identidade local. Não criar automaticamente perfil cliente, profissional ou
   empresa.
2. **Autenticar:** permitir login por provedor externo vinculado somente se a conta
   estiver `active`, não houver bloqueio temporário de segurança e a identidade externa
   estiver habilitada. Login local por e-mail e senha exige conta `active`, ausência de
   bloqueio temporário, identidade local habilitada, endereço associado confirmado e
   principal, e credencial válida em `local_credentials`; identidade local ativa,
   isoladamente, não autoriza login por senha. Todo método também exige os requisitos
   próprios da identidade.
3. **Acessar a plataforma:** a conta autenticada pode entrar mesmo sem perfil comercial.
   Mostrar uma experiência inicial com opções para continuar sem perfil ou adicionar
   um contexto.
4. **Adicionar perfil cliente ou profissional:** o usuário escolhe o tipo desejado.
   A criação pode ser interrompida e retomada; dados incompletos permanecem em rascunho.
5. **Criar ou ingressar em empresa:** um usuário autenticado pode criar uma empresa e
   passa a ser seu primeiro proprietário, ou pode aceitar um convite. Convites exigem
   aceitação explícita. A criação não cria outra conta.
6. **Completar e ativar:** validar os campos e requisitos próprios do tipo de perfil.
   Salvar rascunho não o torna público nem concede automaticamente acesso a
   funcionalidades de um contexto ativo.
7. **Alternar contexto:** disponibilizar somente contextos aos quais a conta tem acesso
   vigente. Se não houver contexto comercial ativo, a conta continua acessível e pode
   adicionar um perfil ou sair da área de contexto.

Um perfil cliente e um profissional podem ser criados em qualquer ordem e em sessões
diferentes. A identidade, sessão e preferências globais continuam pertencendo à mesma
conta. O contexto ativo é uma escolha de navegação, não uma credencial ou concessão de
permissão.

Para alterar e-mail, adicionar o novo endereço como pendente e enviar confirmação.
Nunca alterar um registro confirmado. Após validar a prova de controle e a unicidade
global, confirmar o novo endereço e, na mesma transação, torná-lo principal e marcar o
principal anterior como não principal. O endereço anterior permanece confirmado e
associado à conta, mas deixa de ser credencial de login local/recuperação. Se a
confirmação ou a promoção falhar, a transação mantém o principal anterior inalterado.

## Entidades propostas e propriedade dos dados

| Entidade | Cardinalidade e responsabilidade |
|---|---|
| `user_accounts` | Identidade central. Uma conta pode existir sem perfil. Guarda `account_status` (`user_accounts.status`: `active`, `suspended` ou `closed`), nome de exibição e datas, não senha nem dados profissionais ou empresariais. `status` é obrigatório e sem valor padrão no banco; novas contas recebem `active` explicitamente. O estado é independente de `identity_status` e de `security_lock_status`. |
| `account_emails` | Uma conta pode ter zero ou vários endereços normalizados confirmados ou pendentes. Não pode repetir o mesmo endereço normalizado na própria conta nem ter mais de um principal, e o principal deve estar confirmado. Cada endereço confirmado pertence a no máximo uma conta globalmente; pendentes não reservam essa unicidade. Só o endereço confirmado principal é credencial de login local/recuperação. Um e-mail retornado por provedor externo não é automaticamente importado como confirmado nem habilitado para login/recuperação local; a avaliação de confiança é específica do provedor e da identidade. Na troca, criar outro registro pendente; ao confirmar, promovê-lo atomicamente e despromover o principal anterior, que permanece confirmado no histórico. |
| `auth_identities` | Uma conta tem no máximo uma identidade local, uma Google e uma Microsoft inicialmente. Identidades externas são identificadas por `(issuer, subject)`, cuja unicidade é global; e-mail ou nome de usuário retornado pelo provedor não identifica a identidade. Cada identidade tem seu próprio `identity_status`, independente do `account_status` e do `security_lock_status`. Para identidade local, `pending_verification`, `active` e `revoked` são estados técnicos propostos; ela pode referenciar o e-mail pendente durante a verificação, mas não autentica até que o endereço esteja confirmado e seja principal, a identidade habilitada, a conta ativa e não haja bloqueio de segurança. Criação, alteração e exclusão/desvinculação de identidades externas são auditadas. |
| `local_credentials` | Zero ou uma credencial por identidade local; guarda exclusivamente hash Argon2id e metadados, nunca senha em texto puro. Login por senha exige conta `active`, identidade local habilitada, endereço principal confirmado e credencial válida. Está ausente em contas exclusivamente externas; pode ser adicionada posteriormente por fluxo seguro. |
| `auth_sessions` | Uma conta pode ter várias sessões controladas pelo servidor, incluindo uma por dispositivo autenticado. Guarda somente o hash do identificador aleatório e imprevisível, dados de navegador/sistema operacional para exibição, criação, última atividade, expiração absoluta e revogação. Não requer localização precisa para identificar dispositivo. A verificação da sessão ativa ocorre no servidor; identificadores revogados não são renovados nem restaurados automaticamente. |
| `client_profiles` | Zero ou um perfil cliente por conta, conforme decisão aprovada. Contém somente dados específicos de contratação e pode ser criado depois do cadastro. |
| `professional_profiles` | Zero ou um perfil profissional por conta, conforme decisão aprovada. Contém apresentação, especialidades, área de atendimento e estado de publicação. |
| `companies` | Organização independente da autenticação. Contém informações legais/comerciais e seu estado; toda nova empresa inicia em `pending_setup`. A verificação documental, quando exigida, é acompanhada separadamente do status de configuração/ativação. |
| `company_memberships` | Associação entre uma conta e uma empresa; uma conta pode ter memberships em várias empresas. Guarda estado e ciclo de vida do vínculo, não dados pessoais da conta. |
| `company_invitations` | Convite emitido por Owner ou Admin autorizado, endereçado a uma conta ou e-mail, válido por sete dias. Aceitação explícita cria/ativa membership; reenvio/cancelamento segue a função emissora e é auditado; convite não é acesso nem concede propriedade. |
| `company_roles` | Papéis por empresa; criar `owner`, `admin` e `member`. `admin` tem as responsabilidades operacionais e limites aprovados; `member` recebe as permissões operacionais básicas, sem poderes administrativos por padrão. Responsabilidades e limites constam na matriz formal. |
| `permissions` | Catálogo estável exclusivamente de ações autorizáveis no contexto empresarial, incluindo permissões básicas dos papéis e operações adicionais delegáveis. Não contém permissões administrativas globais. O catálogo detalhado das permissões operacionais delegáveis a Members permanece pendente. |
| `company_membership_roles` | A função empresarial única (`owner`, `admin` ou `member`) concedida à membership específica; trocar função não cria outra conta nem afeta funções em outras empresas. |
| `company_membership_permissions` | Permissões operacionais adicionais delegadas individualmente a uma membership Member, específicas da empresa, com responsável e estado de concessão/revogação. Admin só delega dentro da própria autoridade; não concede privilégios reservados ao Owner nem permite delegação pelo próprio Member. |
| `company_role_permissions` | Permissões básicas do papel aplicáveis às memberships daquele papel na empresa, distintas das permissões adicionais concedidas individualmente. |
| `platform_role_assignments` | Atribuições explícitas de papéis administrativos globais, separadas de perfis e memberships empresariais. Permissões globais não são definidas por `company_roles`, `company_role_permissions` ou permissões delegadas a memberships. |
| `platform_permissions` | Catálogo de permissões administrativas globais, separado do catálogo de permissões empresariais. |
| `platform_role_permissions` | Associação entre papéis administrativos globais e `platform_permissions`; não compartilha atribuições ou concessões empresariais. |
| `security_lock_status` | Estado lógico de bloqueio temporário de autenticação, independente de `user_accounts.status` e do estado de cada identidade. Quando ativo, bloqueia autenticação normal local e externa; entidade/tabela, transições, gatilhos e política de liberação permanecem detalhes técnicos a definir. |
| `account_mfa_methods` | Métodos MFA verificados e protegidos da conta. O autenticador compatível com TOTP é o método principal; códigos de recuperação de uso único permitem recuperar acesso quando o autenticador não está disponível. MFA é obrigatório para administradores globais e para Owners/Admins empresariais, e opcional para clientes/profissionais. Ativar, desativar ou substituir MFA exige autenticação recente. A representação técnica e o ciclo de vida detalhado dos códigos de recuperação ainda precisam ser especificados. |
| `account_security_tokens` | Tokens aleatórios de uso único para verificação de e-mail (`purpose=email_verification`) e recuperação de senha (`purpose=password_reset`), armazenados somente como hash. Os tokens chamados logicamente de `password_reset_tokens` são registros desta entidade, não uma tabela duplicada. Token de verificação expira em 30 minutos; reenviar verificação invalida tokens anteriores ainda válidos para aquele endereço. Recuperação local exige endereço principal confirmado, expira em 30 minutos e novo pedido invalida tokens de recuperação anteriores ainda válidos da conta. Cada finalidade tem validação própria, consumo e invalidação explícitos. |
| `legal_documents` | Versões imutáveis dos Termos de Uso, Aviso de Privacidade e demais documentos. |
| `document_acknowledgements` | Registro de ciência/aceite contratual por conta, documento e versão, com ação e instante; não representa consentimento genérico. |
| `account_consents` | Registro somente de consentimentos específicos, com finalidade, versão de documento, concessão e eventual retirada. |
| `privacy_requests` | Solicitações de acesso, correção, exclusão, informação ou portabilidade, com estado, prazo e conclusão. |
| `admin_audit_events` | Registro append-only de responsável, ação, empresa ou conta-alvo quando aplicável, estado anterior e novo em transições de estado da conta, data, justificativa não vazia para suspensão e resultado para operações administrativas relevantes, incluindo suspensões, reativações, encerramentos, recuperação excepcional de acesso, alterações de privilégios, transferências de propriedade, alterações de MFA, alterações/exclusões/desvinculações de identidades externas e eventos de segurança; sem senhas, tokens, códigos de recuperação ou dados sensíveis desnecessários. Eventos automáticos identificam o sistema como responsável. Administradores comuns não podem alterar ou apagar registros; Owner consulta todo o histórico da empresa, Admin consulta todo o histórico operacional, inclusive ações de outros Admins, e Member não consulta registros de auditoria. |
| `company_ownership_transfers` | Histórico de cada transferência de propriedade, com empresa, memberships de origem/destino, iniciador e conclusão. Necessário para auditoria e prevenção de perda de proprietário. |
| `security_notifications` | Registro de notificações de segurança enviadas ou pendentes por conta, como troca de senha, vínculo de provedor, alterações de MFA, ações administrativas relevantes ou eventos de segurança, suspensão ou encerramento. Após alteração de senha, notificar o endereço principal da conta. Informar o usuário sem expor justificativas ou detalhes internos sensíveis; não substitui auditoria nem tokens de ação. |

### Propriedade dos dados

- **Conta:** identidade central, estado, e-mails, métodos de autenticação, sessões e
  preferências globais.
- **Identidade externa e credencial local:** `auth_identities` identifica o método/
  identidade de autenticação; identidades externas usam `(issuer, subject)`.
  `local_credentials` contém somente hash e metadados da senha local. Claims de e-mail
  dos provedores não são, por si sós, `account_emails` confirmados nem credenciais
  locais.
- **Perfil cliente:** preferências de contratação e dados exclusivos desse contexto.
- **Perfil profissional:** apresentação, serviços, especialidades e dados exclusivos
  desse contexto.
- **Empresa:** informações da organização.
- **Membership:** vínculo da conta com uma empresa, estado e papéis aplicáveis somente
  àquela associação.
- **Plataforma:** catálogo de permissões e atribuições administrativas globais.
- **Documentos empresariais:** pertencem à empresa; o acesso é limitado por permissões
  atuais e não é removido automaticamente ao desativar uma conta membro.
- **Consentimentos e solicitações de privacidade:** pertencem à conta e mantêm o
  histórico necessário para demonstrar tratamento, atendimento e versão aplicável.
- **Ciência/aceite documental:** `document_acknowledgements` prova a ação relativa a
  uma versão de documento; não substitui consentimento específico em `account_consents`.
- **Auditoria:** contém somente os dados necessários para rastrear ações, com acesso e
  retenção restritos. Não deve duplicar o conteúdo completo de documentos ou credenciais.

Não duplicar informações pessoais entre conta e perfis sem necessidade definida.
Informações de contato pessoais globais pertencem à conta; canais de trabalho próprios
de um perfil ou empresa pertencem ao respectivo contexto.

## Estados de conta, perfil e publicação

Os estados de conta abaixo foram aprovados. Os estados de perfil e empresa permanecem
especificações de ciclo de vida, não estados já implementados.

| Tipo | Estados | Regras |
|---|---|---|
| `user_accounts` | `active`, `suspended`, `closed` | `status` é obrigatório e sem valor padrão no banco; novas contas começam explicitamente em `active`. Suspensão e reativação cabem somente a administradores globais autorizados; suspensão exige justificativa, auditoria e revogação de todas as sessões ativas, e reativação exige análise do motivo. O titular pode solicitar encerramento; administradores globais autorizados podem iniciá-lo administrativamente com justificativa e fluxo controlado. `closed` não volta a `active` por login; reversão depende de procedimento administrativo específico. |
| `client_profiles` | `draft`, `active`, `suspended`, `archived` | `draft` é privado e editável pelo titular. `active` permite usar funcionalidades de cliente após validação dos requisitos aplicáveis. Não é um perfil público de prestador. `suspended` bloqueia as ações definidas pela política; `archived` é encerrado e não deve ser selecionável como contexto ativo. |
| `professional_profiles` | `draft`, `pending_review` (se houver revisão), `published`, `suspended`, `archived` | `draft` é privado e não aparece em busca. `published` só pode ocorrer após todos os campos obrigatórios, verificações e requisitos de conformidade aprovados. Se existir revisão manual, a publicação também exige aprovação e transição explícita de `pending_review`. Nunca publicar automaticamente ao salvar ou completar um rascunho. `suspended` remove o perfil de descoberta e restringe ações conforme política; `archived` encerra o perfil. |
| `company_memberships` | `active`, `suspended`, `revoked` | Convites são registrados em `company_invitations`, não como memberships. `active` permite somente as permissões da empresa; `suspended` e `revoked` não dão acesso. |
| `company_invitations` | `pending`, `accepted`, `declined`, `expired`, `revoked` | Só `accepted` estabelece vínculo, pela conta autenticada correspondente. Convites pendentes/expirados/revogados não concedem acesso. |
| `companies` | `pending_setup`, `active`, `suspended`, `closed` | `pending_setup` é o estado inicial aprovado e permanece enquanto a configuração estiver incompleta. O Owner pode completar dados e convidar membros; as operações de todos os membros continuam sujeitas às permissões e à validação do servidor. Só transita para `active` após cumprir os requisitos de ativação ainda a definir; cadastro ou configuração concluída não publica nem aprova documentação automaticamente. Estados `suspended` e `closed` e suas transições são propostas técnicas, não estados aprovados neste registro. |

O estado da configuração/ativação e a verificação documental são dimensões distintas.
Se a verificação for exigida, deve ter ciclo independente e não ser inferida do estado
`pending_setup` ou `active`. Critérios para exigir verificação, documentos aceitos,
responsável e efeitos de aprovação/reprovação permanecem pendentes. Uma empresa só
pode aparecer publicamente quando estiver `active` e cumprir os requisitos de
verificação documental, caso sejam definidos como obrigatórios.

Uma conta sem perfil, uma conta com rascunhos ou uma conta sem membership ativo continua
autenticável. O servidor deve controlar quais operações ficam disponíveis em cada
estado. A publicação de perfil profissional não implica que a conta inteira seja
pública.

## Relacionamentos e cardinalidades

- `user_accounts` 1 — 0..N `account_emails`.
- Cada endereço normalizado aparece no máximo uma vez por conta, independentemente do
  estado; cada conta tem zero ou um endereço principal, e um endereço principal deve
  estar confirmado. Entre contas, no máximo um registro confirmado pode existir para cada
  endereço normalizado. Registros pendentes podem coexistir entre contas, mas nenhum
  pode ser confirmado se outra conta já possui o endereço confirmado. Outros endereços
  confirmados permanecem associados, mas não são credenciais de acesso.
- `user_accounts` 1 — 0..N `auth_identities`.
- Cada identidade externa pertence a uma única conta e o par `(issuer, subject)` é
  globalmente único; cada conta pode ter no máximo uma identidade Google e uma
  Microsoft. A identidade externa não é determinada pelo e-mail retornado pelo provedor.
- Cada credencial local referencia uma identidade com `provider=local`; a FK composta
  e a restrição de provedor impedem credenciais em identidades Google/Microsoft. A chave
  `auth_identity_id` permite no máximo uma credencial por identidade. Toda identidade
  exige uma conta existente; uma identidade local também referencia um e-mail da mesma
  conta. Contas podem existir sem identidade ou credencial local.
- A identidade local referencia no máximo um `account_emails` da mesma conta. Esse
  endereço pode estar pendente durante o cadastro, mas a identidade só fica habilitada
  para autenticação quando o endereço estiver confirmado e for o principal da conta.
- `user_accounts` 1 — 0..N `auth_sessions`. Cada sessão é independente e revogável;
  o banco guarda somente o hash do identificador, junto dos metadados de dispositivo
  aprovados, criação, última atividade, expiração absoluta e revogação. Revogar a
  sessão impede imediatamente novas requisições autenticadas por ela.
- `user_accounts` 1 — 0..N `account_security_tokens`; cada token de recuperação
  (`purpose=password_reset`) referencia a conta e um `account_emails` confirmado da
  mesma conta, além de ser aplicável somente quando houver credencial local.
- Tokens de verificação referenciam o endereço específico que verificam; reenvio
  invalida tokens de verificação ainda válidos desse endereço, sem invalidar tokens de
  recuperação, que têm finalidade e política próprias.
- `user_accounts` 1 — 0..1 `client_profiles`.
- `user_accounts` 1 — 0..1 `professional_profiles`.
- `auth_identities` 1 — 0..1 `local_credentials` para a identidade local; cada conta
  pode ter no máximo uma identidade local, uma Google e uma Microsoft.
- A elegibilidade local exige conta ativa, identidade local habilitada, e-mail
  associado confirmado e principal, além de credencial válida. A autenticação futura
  deve consultar os estados vigentes no servidor dentro da transação aplicável; uma
  consulta isolada não elimina condições de corrida com mudanças concorrentes.
- `user_accounts` 1 — 0..N `account_mfa_methods`; MFA é obrigatório para atribuições
  administrativas globais e para memberships com papel Owner/Admin, e opcional para
  clientes/profissionais. O servidor valida a presença de MFA verificado antes de
  habilitar ou exercer privilégios que o exigem.
- `user_accounts` N — N `companies`, resolvido por `company_memberships`.
- Toda empresa recém-criada tem `status=pending_setup`; sua criação e a membership do
  primeiro Owner são atômicas.
- Uma `company` 1 — 0..N `company_memberships`, `company_invitations` e `company_roles`.
- Cada convite pertence a uma empresa e é emitido por uma membership dessa empresa;
  pode referenciar uma conta destinatária ou um e-mail verificado após aceite.
- A FK da membership emissora do convite deve compartilhar `company_id` com o convite.
- Uma `company_role` pode ser o papel pretendido de vários convites, mas cada convite
  aponta para no máximo um papel da própria empresa.
- Os papéis `owner`, `admin` e `member` obedecem à matriz formal de autorização
  empresarial abaixo. As permissões básicas de Member estão aprovadas; permanece
  pendente o catálogo detalhado das permissões operacionais adicionais delegáveis e
  os limites técnicos de abuso de convites.
- `platform_role_assignments`, `platform_permissions` e
  `platform_role_permissions` formam o domínio de autorização administrativa global,
  separado dos papéis, permissões e memberships empresariais.
- Um convite aceito pode originar no máximo uma membership; memberships criadas pelo
  proprietário ao criar a empresa não têm convite de origem.
- Cada membership ativa possui exatamente uma função empresarial (`owner`, `admin` ou
  `member`); impor unicidade de `membership_id` em `company_membership_roles`. A função
  é independente para cada empresa em que a conta participa.
- Suspensão global da conta não remove nem suspende memberships. Se tornar suspensa a
  conta do único Owner, a empresa fica sem Owner ativo e suas operações administrativas
  são bloqueadas até regularização, sem transferência automática. Essa exceção não
  altera as regras de transferência ou saída voluntária.
- Um papel empresarial pode conceder 0..N permissões, por meio de
  `company_role_permissions`, incluindo as permissões básicas de Member e as
  capacidades operacionais aprovadas para Admin, aplicáveis apenas àquela empresa.
- `company_membership_permissions` associa permissões operacionais adicionais
  delegáveis a uma membership Member específica. Owner ou Admin concede/revoga cada
  permissão explicitamente, por empresa, e a ação é registrada em auditoria. Owner
  pode conceder/revogar permissões operacionais aprovadas; Admin só pode delegar
  permissões que estejam dentro da autoridade concedida a seu papel, não pode ampliar
  os próprios limites, conceder a si mesmo permissões que não possui nem permissões
  reservadas exclusivamente ao Owner. Member não pode conceder permissões a si próprio
  nem a outros membros.
- `account_security_tokens`, `document_acknowledgements`, `account_consents`,
  `privacy_requests`, `account_mfa_methods` e `security_notifications` pertencem a uma
  conta. Token pode referenciar opcionalmente o endereço que está sendo verificado.
- `user_accounts` 1 — 0..N tokens de segurança, consentimentos, solicitações de
  privacidade e notificações de segurança.
- `legal_documents` 1 — 0..N `document_acknowledgements` e `account_consents`; cada
  registro referencia uma versão específica e imutável. Ciência/aceite e consentimento
  são registros distintos.
- `companies` 1 — 0..N transferências de propriedade; cada transferência referencia
  memberships de origem e destino da mesma empresa.
- `admin_audit_events` pode referenciar ator, conta alvo e empresa alvo; o ator pode ser
  nulo somente para eventos automatizados identificados como sistema. Mudanças de
  `user_accounts.status` registram nessa entidade estado anterior, estado novo, data,
  responsável e justificativa. Um valor de justificativa vazio não é válido para
  suspensão. Suspensão, reativação e revogação das sessões devem ser consistentes sob
  concorrência. Administradores comuns não podem alterar nem apagar os registros.
- `platform_role_assignments` liga contas a papéis administrativos globais; esses papéis
  usam `platform_permissions` e `platform_role_permissions`, sem relação com
  `company_roles`, `company_role_permissions` ou `company_membership_permissions`.
- `security_lock_status` é conceitualmente independente do estado da conta e das
  identidades. Seu estado não pode ser interpretado como suspensão administrativa nem
  sua liberação como reativação da conta.
- A conta pode receber atribuições administrativas globais, sem relação implícita com
  os tipos de perfil ou papéis empresariais.

## Diagrama ER proposto

```mermaid
erDiagram
    USER_ACCOUNTS {
        uuid id PK
        string account_status
        string display_name
        datetime created_at
        datetime updated_at
    }
    ACCOUNT_EMAILS {
        uuid id PK
        uuid account_id FK
        string email_normalized
        string status
        datetime verified_at
        boolean is_primary
    }
    AUTH_IDENTITIES {
        uuid id PK
        uuid account_id FK
        uuid account_email_id FK
        string provider
        string identity_status
        string issuer
        string subject
        string tenant_id
        datetime linked_at
        datetime revoked_at
    }
    LOCAL_CREDENTIALS {
        uuid auth_identity_id PK, FK
        string provider
        string password_hash_argon2id
        datetime password_changed_at
    }
    AUTH_SESSIONS {
        uuid id PK
        uuid account_id FK
        string session_id_hash
        string browser
        string operating_system
        datetime created_at
        datetime last_activity_at
        datetime absolute_expires_at
        datetime revoked_at
    }
    CLIENT_PROFILES {
        uuid id PK
        uuid account_id FK
        string status
        datetime created_at
    }
    PROFESSIONAL_PROFILES {
        uuid id PK
        uuid account_id FK
        string status
        datetime created_at
    }
    COMPANIES {
        uuid id PK
        string legal_name
        string status
        datetime created_at
    }
    COMPANY_INVITATIONS {
        uuid id PK
        uuid company_id FK
        uuid inviter_membership_id FK
        uuid invited_account_id FK
        string invited_email_normalized
        uuid intended_role_id FK
        string status
        datetime expires_at
    }
    COMPANY_MEMBERSHIPS {
        uuid id PK
        uuid company_id FK
        uuid account_id FK
        uuid source_invitation_id FK
        string status
        datetime joined_at
    }
    COMPANY_ROLES {
        uuid id PK
        uuid company_id FK
        string name
    }
    PERMISSIONS {
        uuid id PK
        string permission_key
        boolean delegable_to_member
    }
    PLATFORM_PERMISSIONS {
        uuid id PK
        string permission_key
    }
    PLATFORM_ROLE_PERMISSIONS {
        string role_key PK
        uuid permission_id PK, FK
    }
    COMPANY_MEMBERSHIP_ROLES {
        uuid membership_id PK, FK
        uuid role_id FK
        uuid company_id FK
    }
    COMPANY_ROLE_PERMISSIONS {
        uuid role_id PK, FK
        uuid permission_id PK, FK
        uuid company_id FK
    }
    COMPANY_MEMBERSHIP_PERMISSIONS {
        uuid membership_id PK, FK
        uuid permission_id PK, FK
        uuid company_id FK
        uuid granted_by_membership_id FK
        datetime granted_at
        datetime revoked_at
    }
    PLATFORM_ROLE_ASSIGNMENTS {
        uuid id PK
        uuid account_id FK
        string role_key
        datetime assigned_at
    }
    ACCOUNT_MFA_METHODS {
        uuid id PK
        uuid account_id FK
        string method_type
        string protected_material
        datetime verified_at
        datetime revoked_at
    }
    ACCOUNT_SECURITY_TOKENS {
        uuid id PK
        uuid account_id FK
        uuid account_email_id FK
        string purpose
        string token_hash
        datetime expires_at
        datetime consumed_at
        datetime invalidated_at
    }
    LEGAL_DOCUMENTS {
        uuid id PK
        string document_type
        string version
        string content_digest
        datetime published_at
    }
    DOCUMENT_ACKNOWLEDGEMENTS {
        uuid id PK
        uuid account_id FK
        uuid legal_document_id FK
        string action
        datetime occurred_at
    }
    ACCOUNT_CONSENTS {
        uuid id PK
        uuid account_id FK
        uuid legal_document_id FK
        string purpose
        datetime granted_at
        datetime withdrawn_at
    }
    PRIVACY_REQUESTS {
        uuid id PK
        uuid account_id FK
        string request_type
        string status
        datetime requested_at
        datetime completed_at
    }
    ADMIN_AUDIT_EVENTS {
        uuid id PK
        uuid actor_account_id FK
        uuid actor_membership_id FK
        uuid target_account_id FK
        uuid company_id FK
        string action
        string target_type
        string target_id
        string previous_state
        string new_state
        string reason
        string result
        datetime occurred_at
    }
    COMPANY_OWNERSHIP_TRANSFERS {
        uuid id PK
        uuid company_id FK
        uuid from_membership_id FK
        uuid to_membership_id FK
        uuid initiated_by_membership_id FK
        string status
        datetime initiated_at
        datetime confirmed_at
        datetime completed_at
    }
    SECURITY_NOTIFICATIONS {
        uuid id PK
        uuid account_id FK
        string event_type
        string channel
        string delivery_status
        datetime created_at
        datetime delivered_at
    }
    USER_ACCOUNTS ||--o{ ACCOUNT_EMAILS : possui
    USER_ACCOUNTS ||--o{ AUTH_IDENTITIES : autentica_por
    ACCOUNT_EMAILS o|--o| AUTH_IDENTITIES : login_local
    AUTH_IDENTITIES ||--o| LOCAL_CREDENTIALS : credencial_local
    USER_ACCOUNTS ||--o{ AUTH_SESSIONS : inicia
    USER_ACCOUNTS ||--o| CLIENT_PROFILES : pode_criar
    USER_ACCOUNTS ||--o| PROFESSIONAL_PROFILES : pode_criar
    USER_ACCOUNTS ||--o{ COMPANY_MEMBERSHIPS : participa
    USER_ACCOUNTS o|--o{ COMPANY_INVITATIONS : convidado
    COMPANY_MEMBERSHIPS ||--o{ COMPANY_INVITATIONS : emissor
    COMPANIES ||--o{ COMPANY_MEMBERSHIPS : possui_membros
    COMPANIES ||--o{ COMPANY_INVITATIONS : emite
    COMPANIES ||--o{ COMPANY_ROLES : define
    COMPANY_ROLES ||--o{ COMPANY_INVITATIONS : papel_convidado
    COMPANY_INVITATIONS o|--o| COMPANY_MEMBERSHIPS : origem_do_vinculo
    COMPANY_MEMBERSHIPS ||--|| COMPANY_MEMBERSHIP_ROLES : recebe_funcao
    COMPANY_ROLES ||--o{ COMPANY_MEMBERSHIP_ROLES : atribuido
    COMPANIES ||--o{ COMPANY_MEMBERSHIP_ROLES : escopo
    COMPANY_ROLES ||--o{ COMPANY_ROLE_PERMISSIONS : concede
    PERMISSIONS ||--o{ COMPANY_ROLE_PERMISSIONS : incluida
    COMPANIES ||--o{ COMPANY_ROLE_PERMISSIONS : escopo
    COMPANY_MEMBERSHIPS ||--o{ COMPANY_MEMBERSHIP_PERMISSIONS : recebe_delegacao
    PERMISSIONS ||--o{ COMPANY_MEMBERSHIP_PERMISSIONS : delegada
    COMPANY_MEMBERSHIPS ||--o{ COMPANY_MEMBERSHIP_PERMISSIONS : concede_delegacao
    USER_ACCOUNTS ||--o{ PLATFORM_ROLE_ASSIGNMENTS : pode_receber
    PLATFORM_PERMISSIONS ||--o{ PLATFORM_ROLE_PERMISSIONS : vinculada
    USER_ACCOUNTS ||--o{ ACCOUNT_MFA_METHODS : protege
    USER_ACCOUNTS ||--o{ ACCOUNT_SECURITY_TOKENS : solicita
    ACCOUNT_EMAILS o|--o{ ACCOUNT_SECURITY_TOKENS : verifica
    USER_ACCOUNTS ||--o{ DOCUMENT_ACKNOWLEDGEMENTS : registra_ciencia
    LEGAL_DOCUMENTS ||--o{ DOCUMENT_ACKNOWLEDGEMENTS : versao_documentada
    USER_ACCOUNTS ||--o{ ACCOUNT_CONSENTS : registra
    LEGAL_DOCUMENTS ||--o{ ACCOUNT_CONSENTS : versao_consentida
    USER_ACCOUNTS ||--o{ PRIVACY_REQUESTS : solicita
    USER_ACCOUNTS o|--o{ ADMIN_AUDIT_EVENTS : ator
    USER_ACCOUNTS o|--o{ ADMIN_AUDIT_EVENTS : alvo_conta
    COMPANY_MEMBERSHIPS o|--o{ ADMIN_AUDIT_EVENTS : membership_atuante
    COMPANIES o|--o{ ADMIN_AUDIT_EVENTS : alvo
    COMPANIES ||--o{ COMPANY_OWNERSHIP_TRANSFERS : historico
    COMPANY_MEMBERSHIPS ||--o{ COMPANY_OWNERSHIP_TRANSFERS : origem
    COMPANY_MEMBERSHIPS ||--o{ COMPANY_OWNERSHIP_TRANSFERS : destino
    COMPANY_MEMBERSHIPS ||--o{ COMPANY_OWNERSHIP_TRANSFERS : iniciador
    USER_ACCOUNTS ||--o{ SECURITY_NOTIFICATIONS : recebe
    %% account_status = USER_ACCOUNTS.status; identity_status = AUTH_IDENTITIES.status.
    %% security_lock_status e estado separado; mecanismo de persistencia permanece a definir.
    %% AUTH_IDENTITIES externos: unicidade global (issuer, subject); no maximo uma identidade por provedor/conta.
    %% E-mail do provedor nao confirma automaticamente ACCOUNT_EMAILS nem habilita login/recuperacao local.
    %% LOCAL_CREDENTIALS guarda somente hash Argon2id; tokens de acao sao hasheados e tem finalidade distinta.
    %% AUTH_SESSIONS armazena somente hash do identificador; server-side valida revogacao/expiracao a cada requisicao.
    %% Permissoes globais usam PLATFORM_PERMISSIONS, separadas de PERMISSIONS empresariais.
    %% Suspensao/re-ativacao: somente admin global autorizado; toda transicao e auditada.
    %% Bloqueio automatico e temporario nao encerra conta; closed nao reabre por login.
    %% ACCOUNT_EMAILS: somente o principal confirmado e credencial local/de recuperacao.
    %% COMPANIES.status inicia em pending_setup; verificacao documental e independente.
```

## Restrições e autorização

### Identidades e duplicidade

- `user_accounts.id` é identificador interno estável, não derivado do e-mail ou do
  identificador do provedor.
- Restringir `user_accounts.status` como obrigatório (`NOT NULL`) aos estados aprovados
  `active`, `suspended` e `closed`, sem default no banco. A aplicação deve atribuir
  `active` explicitamente ao criar uma conta. A autorização de
  login verifica separadamente o estado da conta e o estado/requisitos da identidade;
  `active` na conta não habilita uma identidade local pendente. `suspended` bloqueia
  autenticação normal; `closed` segue o fluxo de encerramento, retenção e exclusão.
- Somente administradores globais autorizados podem transicionar a conta para
  `suspended` ou reativá-la para `active`. Suspensão exige justificativa não vazia,
  evento de auditoria e revogação de todas as sessões ativas na mesma operação
  consistente; reativação requer análise do motivo registrado. Não suspender nem
  encerrar uma conta por falhas de login, senha incorreta ou esquecimento de senha. Um
  bloqueio automático temporário de autenticação, quando previsto por regra de segurança
  definida, é representado por `security_lock_status`, distinto de `user_accounts.status`,
  tem política própria de liberação e não pode encerrar definitivamente a conta.
- A validação de autenticação diferencia `account_status`, `identity_status` e
  `security_lock_status`: conta suspensa ou fechada, identidade não habilitada ou
  bloqueio temporário ativo impedem autenticação normal por senha, Google e Microsoft.
  Liberar um bloqueio temporário não altera o estado da conta nem equivale à reativação
  administrativa.
- O titular pode solicitar encerramento nas configurações; administradores globais
  autorizados podem iniciar encerramento administrativo mediante justificativa e fluxo
  controlado. Toda transição de estado registra estado anterior e novo, data,
  responsável e justificativa em `admin_audit_events`. Conta `closed` não volta a
  `active` por login; eventual reversão depende de procedimento administrativo
  específico. Encerramento não apaga imediatamente todos os dados: exclusão ou
  anonimização segue obrigações legais e regras de retenção.
- Suspensão preserva perfis, empresas e memberships. Se a conta suspensa pertencer ao
  único Owner de uma empresa, permitir a suspensão sem transferência automática;
  bloquear as operações administrativas da empresa até regularização, sem apagar ou
  reatribuir automaticamente dados ou vínculos.
- Normalizar e-mails para comparação. Endereços pendentes não podem ser usados como
  prova de controle, login ou destino de recuperação. Não inferir identidade a partir
  do endereço de e-mail. A mesma forma normalizada deve ser usada em verificações,
  armazenamento e restrições; não aplicar transformações específicas de provedores
  como remoção de pontos ou sufixos.
- Em `account_emails`, impor unicidade de `(account_id, email_normalized)` e no máximo
  um endereço principal por conta (índice único parcial em `account_id` quando
  `is_primary=true`, ou mecanismo equivalente), além de impedir que um endereço
  pendente seja principal. A conta pode temporariamente não ter endereço principal;
  não permitir mais de um. Aplicar essas garantias no banco e
  serializar, dentro de uma transação por conta, mudanças concorrentes de endereço ou
  principal para que a validação e a atualização sejam atômicas.
- A unicidade global aprovada aplica-se aos endereços confirmados: criar no banco uma
  restrição única sobre `email_normalized` somente para linhas confirmadas, por exemplo
  um índice único parcial `WHERE verified_at IS NOT NULL`, usando `verified_at` como
  indicador da confirmação e mantendo-o coerente com `status`. A restrição é global,
  sem escopo por perfil, empresa ou método de autenticação. Linhas pendentes ficam fora
  desse índice e não contam como endereço confirmado; a confirmação que colidir com
  endereço confirmado de outra conta deve falhar.
- Toda confirmação deve atualizar o estado/`verified_at` dentro de transação e contar
  com a restrição única do banco como garantia final contra confirmações simultâneas.
  Uma verificação prévia na aplicação não basta. Se duas contas tentarem confirmar
  simultaneamente o mesmo endereço normalizado, no máximo uma confirmação pode
  persistir; a outra deve ser rejeitada sem mesclar contas. A mesma regra vale para
  cadastro e alteração de endereço.
- Endereço pendente não pode ser usado para login ou recuperação; a confirmação requer
  prova de controle por token. Login local e recuperação usam somente o endereço
  principal confirmado da conta. Endereços confirmados não principais permanecem
  associados, mas não são credenciais. Para trocar o principal, criar um novo registro
  pendente; nunca alterar o registro confirmado anterior. Ao confirmar o novo, validar
  unicidade global e, na mesma transação, promovê-lo e despromover o principal anterior.
  O anterior continua confirmado no histórico. Se qualquer passo falhar, rollback deve
  preservar o principal anterior. Se o novo endereço já estiver confirmado em outra
  conta, rejeitar a confirmação e manter o principal anterior.
- Impor unicidade global da identidade externa por `(issuer, subject)` e no máximo uma
  identidade por `(account_id, provider)` para `google`, `microsoft` e `local`.
  Identificadores Microsoft devem preservar o escopo/emissor correto para contas
  pessoais e organizacionais; não tratar e-mail, `preferred_username` ou domínio como
  subject. Alterar ou desvincular uma identidade externa deve gerar evento de auditoria.
- `local_credentials.auth_identity_id` é chave primária e participa, com `provider`,
  de uma FK composta para `auth_identities(id, provider)`; `provider` deve ser `local`.
  Assim, uma identidade local tem no máximo uma credencial, e identidades Google ou
  Microsoft não podem recebê-la. Login por senha exige uma credencial local válida
  associada à identidade; identidade local ativa sem `local_credentials` não autoriza
  login por senha. A identidade local sem credencial é válida para contas que não usam
  login local, e contas exclusivamente externas não precisam de identidade local nem
  de credencial local.
- Para `provider=local`, `auth_identities.account_email_id` referencia um endereço da
  mesma conta, inclusive enquanto estiver pendente de verificação; identidades
  Google/Microsoft usam `issuer` + `subject` e não dependem desse vínculo de e-mail.
  Expor chave única `(id, account_id)` em `account_emails` e garantir que o endereço
  pertença à mesma conta com FK composta `(account_email_id, account_id)`. A identidade
  local deve permanecer em `pending_verification` (ou estado inativo equivalente) e
  não utilizável para autenticação enquanto o endereço estiver pendente; após confirmar
  endereço, marcar a identidade como `active`. Para login local, exigir conta
  `active`, identidade ativa, endereço associado confirmado e principal, e credencial
  válida em `local_credentials`. Identidades de provedor externo continuam sendo
  localizadas pelo par estável `(issuer, subject)`, não pelo e-mail.
- Não localizar nem vincular automaticamente uma conta existente por coincidência de
  e-mail de provedor. Exigir autenticação da conta existente e confirmação explícita
  para vincular uma identidade.
- Vinculação exige autenticação da conta existente e reautenticação recente; não
  aceitar uma sessão iniciada somente pela identidade que está sendo vinculada como
  prova independente de controle da conta preexistente.
- Para desvincular provedor ou método local, exigir reautenticação e outro método de
  acesso ou recuperação viável. Não permitir remover o último método antes de
  estabelecer uma alternativa viável.
- Atributos de e-mail retornados por Google ou Microsoft não confirmam automaticamente
  um registro de `account_emails` e não o habilitam para login ou recuperação local.
  Avaliar confiança conforme o provedor e as garantias específicas disponíveis para
  aquela identidade; não presumir equivalência entre Google e Microsoft nem entre
  contas pessoais e organizacionais. Critérios técnicos específicos ainda não foram
  definidos.
- Cadastro local cria a identidade local vinculada ao e-mail pendente, em estado
  `pending_verification` (ou inativo equivalente), não utilizável para autenticação.
  Ao confirmar, validar atomicamente a unicidade global do endereço normalizado e
  gravar sua confirmação; se outra conta já o possuir confirmado, rejeitar a
  confirmação, não mesclar contas e manter a identidade inativa. Após confirmação
  válida, habilitar a identidade; login por senha só fica disponível com conta
  `active`, identidade ativa, endereço principal confirmado e credencial válida em
  `local_credentials`. Conta `suspended` não pode autenticar normalmente; conta
  `closed` segue o fluxo de encerramento. Para alteração de e-mail, adicionar novo
  registro pendente; após confirmação bem-sucedida, torná-lo principal e despromover o
  principal anterior atomicamente. O endereço anterior permanece confirmado, mas deixa
  de ser credencial de login local/recuperação.
- Segredos OAuth ficam somente em variáveis de ambiente, nunca no banco, repositório,
  logs ou documentação.
- Não persistir tokens de acesso ou atualização dos provedores quando não forem
  necessários à aplicação.
- Respostas de falha de autenticação não revelam a existência de contas, e-mails ou
  identidades externas. Aplicar limitação progressiva de tentativas considerando conta,
  origem e sinais de abuso, sem depender de um único identificador, além de desafios
  adicionais adaptativos diante de sinais de automação abusiva. Bloqueios temporários
  são distintos da suspensão administrativa e não alteram automaticamente o estado da
  conta; limites e regras operacionais específicas permanecem a definir.
- Administradores globais e Owners/Admins empresariais devem ter MFA configurado e
  verificado para receber/exercer privilégios; clientes e profissionais podem habilitá-lo
  opcionalmente. TOTP é o método principal. Ativar, desativar ou substituir MFA exige
  autenticação recente; códigos de recuperação são de uso único. Não permitir que a
  remoção do último método verificado deixe um papel obrigatório sem MFA.
- Verificação por e-mail usa token aleatório, de uso único, armazenado como hash e
  válido por 30 minutos. `account_security_tokens.purpose` usa
  `email_verification` para verificação e `password_reset` para recuperação; quando
  houver `account_email_id`, garantir por FK
  composta que o endereço pertence à mesma conta. Reenvio de verificação invalida
  tokens anteriores ainda válidos daquele endereço. Para `password_reset`, o endereço
  deve ser o principal confirmado da conta com credencial local; o token tem validade
  de 30 minutos e novo pedido invalida tokens de recuperação anteriores ainda válidos
  daquela conta. Marcar consumo e invalidação explicitamente e impedir reutilização
  após expiração, consumo ou invalidação. Aplicar validação própria a cada finalidade.

### Perfis, empresas e permissões

- Impor unicidade de perfil cliente e de perfil profissional por conta na cardinalidade
  aprovada (zero ou um de cada), com restrição única em `account_id` em cada tabela de
  perfil. Os dois perfis podem coexistir; criar um não impede o outro. Um rascunho
  continua vinculado à conta e é privado.
- Impedir memberships duplicadas ativas para o mesmo par conta–empresa; preservar o
  histórico conforme política de retenção.
- Convite só vira membership ativa após aceitação autenticada pela conta convidada. Se
  foi emitido para e-mail, exigir que a conta tenha comprovado controle desse e-mail.
- Cada convite identifica uma conta, um e-mail, ou ambos; quando ambos forem informados,
  devem corresponder. Exigir pelo menos um destinatário e nunca aceitar por mera
  coincidência não verificada.
- Ao criar empresa, criar o criador como primeiro membro e proprietário em uma operação
  atômica. Cada empresa recebe os papéis iniciais `owner`, `admin` e `member`.
- Owner pode convidar Admins ou Members; Admin pode convidar somente Members; Member
  não convida. A atribuição inicial deve respeitar a função emissora e convite pendente
  não cria acesso. Toda aceitação exige ação explícita da pessoa convidada.
- Admin pode remover Members, mas não Owner ou outros Admins. Alterações de Owner,
  Admins e funções permanecem reservadas ao Owner conforme as regras abaixo.
- Convite vale sete dias. Reenvio por Owner pode ocorrer para qualquer convite pendente;
  Admin só pode reenviar o próprio. Reenvio de convite ainda válido reutiliza o registro
  existente e não cria duplicata; ao emitir novo convite para o mesmo fluxo/destinatário,
  invalidar o anterior. Owner pode cancelar qualquer convite pendente; Admin só pode
  cancelar convite que emitiu. Registrar emissões, reenvios, cancelamentos, aceitações
  e expirações para auditoria.
- Não impor limite artificial de memberships no lançamento. Controles técnicos contra
  abuso de convites são necessários, mas seus limites permanecem pendentes; limites por
  plano dependem da política de assinaturas.
- A membership que emite convite e o papel pretendido devem pertencer à mesma empresa
  do convite, garantido por chaves estrangeiras compostas. A conta convidada e o
  endereço, quando ambos estiverem preenchidos, devem corresponder.
- `company_memberships` deve ter chave única `(id, company_id)` e `company_roles`,
  `(id, company_id)`. Cada convite referencia `(inviter_membership_id, company_id)` e
  `(intended_role_id, company_id)` por FKs compostas, impedindo convite entre empresas.
- `company_memberships.source_invitation_id` deve ser nullable, único quando informado
  e ter FK `(source_invitation_id, company_id)` para a mesma empresa; exigir que
  consumo do convite e ativação da membership ocorram na mesma transação. Convite
  pendente/revogado/expirado não pode ser origem de membership ativa.
- Convites devem expirar sete dias após a emissão e não podem ser aceitos depois disso.
  Owner só emite como Admin/Member; Admin somente como Member; Member não emite.
  Reenvio válido reutiliza o convite; nova emissão invalida o anterior. Autorizar
  cancelamento/reenvio conforme a função emissora e a matriz.
- `company_membership_roles` deve conter exatamente uma função por membership, com
  unicidade de `membership_id` e FKs compostas `(membership_id, company_id)` e
  `(role_id, company_id)`. Uma membership tem função independente em cada empresa.
  Somente Owner atribui ou retira funções Admin e Member; somente transferência
  aprovada altera titularidade. Remoção/saída voluntária não pode deixar a empresa sem
  Owner ativo. A suspensão global da conta do único Owner é permitida, preserva a
  membership e não transfere a propriedade; nessa situação, operações administrativas
  da empresa ficam bloqueadas até regularização. Owners e Admins só podem exercer
  operações privilegiadas enquanto a conta tiver MFA verificado; essa exigência também
  se aplica à atribuição e transferência para um papel que exige MFA.
- Em `company_role_permissions`, garantir que `(role_id, company_id)` pertença ao papel
  correspondente; `permission_id` referencia o catálogo global.
  `company_membership_permissions` registra delegações operacionais por Member, com FKs
  compostas para membership, empresa, permission e membership concedente. Só permissões
  operacionais marcadas delegáveis podem ser concedidas; o ator deve ser Owner ou Admin
  da mesma empresa. Admin pode conceder/revogar permissões operacionais de Members
  somente dentro dos limites de autoridade do próprio papel: não pode ampliar seus
  próprios poderes, conceder a si mesmo permissões que não possui nem conceder
  permissões reservadas exclusivamente ao Owner. Membership concedente e destinatária
  devem ser da mesma empresa; validar que o destinatário exerce função Member e
  registrar cada concessão/revogação em auditoria. Bloquear concessão feita por Member,
  inclusive para si mesmo ou para outros.
- Separar permissões básicas do papel Member, concedidas por `company_role_permissions`,
  de permissões adicionais individualmente delegadas por `company_membership_permissions`.
  Cada avaliação usa a empresa da membership; autorização em uma empresa não se propaga
  às demais. O contexto selecionado não concede autorização.
- Owner executa todas as operações permitidas ao Admin e, além disso, exerce as
  atribuições, concessões/revogações, transferências e início do fluxo de exclusão
  reservados ao Owner. Admin pode editar informações operacionais e gerenciar serviços
  e portfólio dentro da autoridade do papel, sem alterar configurações administrativas
  reservadas ao Owner. Member pode visualizar serviços e portfólio;
  criar/editar serviços e atualizar informações operacionais atribuídas exige
  autorização. Publicar, suspender ou excluir serviços não é permissão básica e só pode
  ser delegada quando a operação não for reservada exclusivamente a Owner/Admin.
- `company_ownership_transfers` referencia `(from_membership_id, company_id)`,
  `(to_membership_id, company_id)` e `(initiated_by_membership_id, company_id)`.
  Iniciar somente por Owner atual, para destinatário com membership Member ativa e
  mediante aceite explícito. Promover o destinatário a Owner e o Owner de origem a
  Admin na mesma transação. A invariante de proprietário ativo é validada na transação
  serializada, não depende apenas de consulta anterior ou da interface.
- `platform_role_assignments` permite vários papéis por conta com unicidade
  `(account_id, role_key)`. Administradores globais devem manter MFA verificado para
  habilitar e exercer seus papéis; ações críticas também exigem autenticação recente e
  MFA verificado.
- Papéis são registros específicos por empresa, com chaves limitadas a `owner`, `admin`
  e `member`; `permissions` é catálogo global de ações. Restringir chaves de papel e
  unicidade `(company_id, name)`.
- Em cada requisição empresarial, verificar conta autenticada, membership ativa, estado
  atual da empresa, empresa solicitada e permissões atuais daquela membership.
  Quando a operação depender de papel Owner/Admin, verificar também MFA verificado da
  conta; ações críticas exigem autenticação recente e MFA conforme o papel.
  `pending_setup` permite ao Owner completar a configuração e convidar membros; demais
  operações continuam limitadas pela matriz, pelas permissões da membership e pelas
  restrições do estado. Não inferir autorização do status nem do contexto selecionado.
  Operações que exijam empresa ativada devem ser negadas até `active`. Verificação
  documental, se exigida, é validada separadamente e não se presume aprovada pela
  configuração ou ativação.
- Se não houver Owner ativo por suspensão global da conta do único Owner, negar as
  operações administrativas da empresa até regularização. Não executar transferência
  automática nem remover ou alterar a membership suspensa. A suspensão global continua
  permitida e bloqueia a autenticação normal da conta por qualquer provedor.
- Papéis/permissões de administração global são um domínio de autorização separado:
  vincular atribuições globais a `platform_permissions` por `platform_role_permissions`;
  não reutilizar papéis ou permissões de `companies`, `company_roles`,
  `company_role_permissions` ou `company_membership_permissions`. A conta precisa
  continuar `active`, possuir identidade elegível e não ter `security_lock_status`
  bloqueante para autenticar por senha, Google ou Microsoft.
- A transferência de propriedade deve ocorrer de forma transacional e auditável, com
  proprietário de destino ativo e papel atualizado. Garantir que a empresa nunca fique
  sem pelo menos um proprietário ativo em operação normal; bloquear remoção,
  suspensão de membership ou saída voluntária da última membership Owner enquanto não
  houver transferência válida. A suspensão global da conta do único Owner é permitida,
  não transfere propriedade automaticamente e bloqueia as operações administrativas
  da empresa até regularização. Essa exceção não remove nem altera a membership,
  empresa, perfis ou outros vínculos da conta suspensa.
- Serializar mudanças de membership/papel que afetem proprietários por empresa e
  verificar a invariante dentro da transação para impedir que operações concorrentes
  removam simultaneamente todos os proprietários.
- Cada transferência registra separadamente membership de origem, membership de
  destino e membership iniciadora, todas na mesma empresa, além de estado e datas.
  Restringir as três referências com FKs compostas para a empresa.
- Se `admin_audit_events.actor_membership_id` for informado, garantir por FK composta
  que pertence à mesma empresa do evento e que sua conta corresponde a
  `actor_account_id`. Eventos automatizados podem não ter membership/conta atuante,
  desde que sejam identificados como sistema.
- A auditoria empresarial registra ator, membership atuante quando aplicável, empresa,
  ação/alvo, instante, resultado e motivo quando pertinente. Inclui alterações de
  dados/configurações, ciclo de convites, entrada/saída/suspensão/reativação,
  funções/permissões, transferências, ciclo de serviços e pedidos de exclusão. Não
  registra segredos ou dados privados desnecessários. Owner consulta todo o histórico;
  Admin consulta todo o histórico operacional, inclusive ações de outros Admins;
  Member não consulta o histórico administrativo. Nenhum usuário da empresa edita ou
  exclui registros. De forma geral, administradores comuns também não podem alterar ou
  apagar registros de `admin_audit_events`.
- Aplicar a matriz formal de autorização empresarial abaixo em cada operação. Nenhum
  papel pode exceder seus limites de propriedade, titularidade e integridade; ações
  operacionais adicionais de Member exigem permissão explícita delegada por Owner ou
  Admin, no escopo da empresa e dentro dos limites de autoridade do concedente. As
  permissões básicas de Member permanecem disponíveis conforme o estado ativo da
  membership. Admin só executa operações administrativas permitidas ao papel e não
  pode conceder poderes reservados exclusivamente ao Owner.
- A interface não é fonte de autorização: não confiar no contexto selecionado,
  identificadores enviados pelo cliente ou permissões previamente exibidas.
- Perfis cliente/profissional e memberships não conferem permissões administrativas
  globais. Papéis administrativos exigem atribuição explícita.
- Registrar operações sensíveis e alterações de vínculo/permissão em
  `admin_audit_events`, com acesso restrito, integridade e retenção controlada.
- Registrar eventos relevantes de ciclo de vida e revogação de sessões para auditoria
  de segurança, sem incluir identificadores de sessão nem segredos nos registros.
- `document_acknowledgements` registra ciência/aceite contratual por documento e
  versão; `account_consents` registra somente concessões/retiradas de consentimentos
  específicos. Auditoria administrativa registra ações privilegiadas, e
  `security_notifications` registra entrega de alertas; nenhum desses registros
  substitui os outros.
- Aplicar FK e exclusões restritivas a conta/empresa em vínculos e histórico. Exclusão
  de dados deve ser um fluxo explícito de desativação/desidentificação, não cascata
  incidental. Sessões revogadas não podem continuar autorizando requisições.

## Autenticação, e-mails e sessões

### Google OAuth 2.0 / OpenID Connect

- Usar fluxo OIDC adequado à aplicação web e PKCE com `code_challenge_method=S256` em
  todos os fluxos de autorização utilizados pelo sistema. Validar `state`, `nonce`,
  assinatura, emissor, audiência, validade e demais claims requeridas; manter códigos,
  verifier e tokens fora de logs e minimizar armazenamento de tokens do provedor.
- E-mail retornado pelo Google não se torna automaticamente e-mail confirmado de
  `account_emails` nem credencial de login/recuperação local. Avaliar a confiança pelas
  garantias disponíveis para aquela identidade; os critérios técnicos específicos
  permanecem pendentes. Não presumir equivalência com as garantias da Microsoft.
  Mesmo um e-mail que o provedor indique como verificado não autoriza, por si só,
  vinculação a uma conta existente.
- Identificar a identidade pela combinação estável `(issuer, subject)` (`sub`), nunca
  pelo e-mail isoladamente.
- Aceitar no máximo uma identidade Google por conta. Coincidência de e-mail não funde
  contas; vinculação a conta existente exige autenticação da conta-alvo e
  reautenticação recente. Desvinculação também exige reautenticação e outro método
  viável de acesso ou recuperação. Auditar alterações e desvinculações.

### Microsoft Identity Platform / OpenID Connect

- Usar PKCE com `code_challenge_method=S256` em todos os fluxos de autorização
  utilizados pelo sistema. Validar `state`, `nonce`, assinatura, emissor, audiência,
  expiração e demais claims requeridas. Aceitar contas pessoais e organizacionais.
- Validar corretamente autoridades, emissores e tenants para os tipos de conta
  aceitos; usar identificadores estáveis apropriados ao tipo de conta e não e-mail,
  nome de usuário ou domínio isoladamente.
- E-mail retornado pela Microsoft não se torna automaticamente e-mail confirmado de
  `account_emails` nem credencial de login/recuperação local. Avaliar a confiança pelas
  garantias disponíveis para aquela identidade; os critérios técnicos específicos
  permanecem pendentes. Não presumir equivalência com Google nem entre contas pessoais
  e organizacionais. Mesmo um e-mail que o provedor indique como verificado não
  autoriza, por si só, vinculação a uma conta existente.
- Aceitar no máximo uma identidade Microsoft por conta. Vinculação a conta existente
  exige autenticação da conta-alvo e reautenticação recente; desvinculação exige
  reautenticação e outro método viável de acesso ou recuperação. Auditar alterações e
  desvinculações.

### E-mail e senha, verificação e recuperação

- E-mail e senha está disponível desde o lançamento, como método independente dos
  provedores externos.
- Para contas exclusivamente externas, não exigir nem gerar senha local.
- Permitir adicionar senha local posteriormente por fluxo seguro; não confundir a
  credencial local com a identidade externa nem com e-mails retornados pelo provedor.
- Exigir senha com no mínimo 12 caracteres, permitir frases-senha e espaços, e bloquear
  senhas conhecidas por vazamentos ou extremamente comuns. Não exigir classes
  específicas de caracteres, troca periódica sem motivo de segurança ou outras regras
  artificiais de composição. Exigir confirmação da senha no cadastro e em toda
  alteração; alteração autenticada exige autenticação recente.
- Armazenar senha exclusivamente como hash Argon2id, com parâmetros mantidos e
  atualizáveis. Nunca armazenar senha em texto puro nem registrar senha, token ou segredo
  em logs.
- Após alteração de senha, enviar notificação ao e-mail principal da conta.
- No cadastro local, permitir que a identidade local referencie o endereço pendente,
  mantendo-a em `pending_verification` (ou inativa equivalente) e não utilizável para
  autenticação até confirmar o endereço. O login local exige conta `active`, endereço
  principal confirmado, identidade ativa e credencial válida associada em
  `local_credentials`. Uma identidade local ativa sem credencial não permite login por
  senha; contas exclusivamente externas não precisam de `local_credentials`. Para
  alteração, confirmar o endereço novo antes de efetivar o vínculo, usá-lo para login
  ou recuperação; o endereço principal vigente permanece utilizável até então.
- Verificação de e-mail e recuperação usam registros de `account_security_tokens`,
  tokens aleatórios, de uso único; armazenar somente hash. Token de verificação expira
  em 30 minutos; reenviar a verificação invalida tokens anteriores ainda válidos para
  aquele endereço. Token de recuperação de senha também expira em 30 minutos, mas
  possui `purpose` distinto; novo pedido invalida tokens de recuperação anteriores
  ainda válidos daquela conta. Tokens expirados, consumidos ou invalidados não podem
  ser reutilizados.
- Respostas de recuperação não devem revelar se um endereço está cadastrado. Para
  contas elegíveis, enviar link somente ao endereço principal confirmado da conta.
  Aplicar os controles de tentativas/envios já previstos sem alterar esse
  comportamento uniforme.
- Mensagens de falha de autenticação não revelam a existência de contas, e-mails ou
  identidades externas. Aplicar limitação progressiva de tentativas considerando conta,
  origem e sinais de abuso, sem depender exclusivamente de um identificador. Diante de
  sinais de automação abusiva, aplicar desafios adicionais adaptativos. Bloqueios
  temporários de segurança são independentes de `user_accounts.status` e não alteram
  automaticamente o estado permanente da conta; falhas de login, senha incorreta ou
  esquecimento de senha não justificam suspensão ou encerramento.
- Recuperação de senha aplica-se somente a contas com `local_credentials`. Contas
  exclusivamente Google ou Microsoft recuperam acesso diretamente no respectivo
  provedor; o sistema não cria senha local automaticamente nem redefine credenciais
  externas.
- Para consumir o link, validar o hash do token, sua finalidade (`password_reset`),
  conta/endereço associado e estado não expirado, não consumido e não invalidado.
  Requerer que o endereço associado continue sendo o principal confirmado e que haja
  credencial local; não habilitar identidade local pendente nem contornar requisitos
  de confirmação de e-mail.
  Atualizar a credencial e marcar o token como consumido na mesma transação; falha de
  qualquer etapa não deve produzir uma redefinição parcial.
- Redefinição de senha por recuperação revoga todas as sessões da conta na mesma
  operação consistente, exigindo novo login. Troca de senha autenticada também revoga
  todas as sessões existentes.
- Não há recuperação automática se a pessoa não tiver acesso a nenhum método de
  autenticação ou ao endereço principal confirmado. Disponibilizar canal de solicitação
  ao suporte para análise excepcional. Antes de alterar a conta, deve ocorrer verificação de
  identidade; declarações do solicitante, isoladamente, não autorizam suporte a mudar
  e-mail ou senha. Registrar em auditoria todas as ações administrativas relacionadas
  ao caso. Métodos de verificação, procedimento, controles operacionais, responsáveis
  autorizados e prazos permanecem pendentes de definição; até essa definição, não
  presumir método ou alteração automática.

### Fluxo de autenticação e gestão de métodos

1. **Login externo:** validar integralmente a resposta OIDC, incluindo `state`,
   `nonce`, PKCE `S256`, assinatura, emissor, audiência e validade; localizar a conta
   somente pela identidade estável `(issuer, subject)` e exigir conta `active`,
   identidade habilitada e ausência de bloqueio temporário. Validar qualquer indicação
   de e-mail conforme as garantias específicas disponíveis para aquele provedor e tipo
   de identidade; não assumir garantias equivalentes entre Google e Microsoft ou entre
   contas pessoais e organizacionais. E-mail retornado pelo provedor não se torna
   automaticamente e-mail confirmado da conta Zenvix nem credencial de login ou
   recuperação local. Se não houver vínculo, criar uma nova conta com essa identidade e
   atribuir `user_accounts.status=active`; nunca procurar nem mesclar por e-mail, mesmo
   quando o provedor indicar que o e-mail está verificado.
2. **Cadastro local:** criar a conta central, o endereço pendente e a identidade local
   inativa/não utilizável para autenticação associada a esse endereço, atribuindo
   `user_accounts.status=active` explicitamente. Exigir senha com pelo menos 12
   caracteres e confirmação; permitir frases-senha e espaços, bloquear senhas
   extremamente comuns ou conhecidas por vazamentos e não impor regras artificiais de
   composição. Armazenar somente hash Argon2id. Emitir token de verificação aleatório,
   guardar somente seu hash e torná-lo válido por 30 minutos. Ao confirmar, validar e
   gravar em uma transação a unicidade global do endereço normalizado. Se outra conta
   já o tiver confirmado, impedir a confirmação, manter a identidade inativa e não
   associar/mesclar contas. Após confirmação válida, habilitar a identidade. Reenvio
   invalida tokens de verificação anteriores ainda válidos para aquele endereço, sem
   invalidar tokens de recuperação de senha. O login por senha só pode ocorrer se a
   conta permanecer `active`, o endereço associado estiver confirmado e principal, e
   houver credencial local válida em `local_credentials`; enquanto qualquer requisito
   faltar, rejeitar autenticação local.
3. **Adicionar senha local:** uma conta que usa somente provedores externos pode
   adicionar autenticação local posteriormente por fluxo seguro na própria conta.
   Manter identidade externa, identidade local, credencial e e-mail como registros
   distintos; aplicar os requisitos de elegibilidade do login local e a política
   aprovada de senha, incluindo confirmação da senha. Persistir somente hash Argon2id,
   nunca senha em texto puro. O detalhe operacional do fluxo ainda não especificado
   não pode ser presumido.
4. **Vincular provedor:** usuário já autenticado na conta-alvo inicia o provedor,
   reautentica-se recentemente na conta existente e confirma a vinculação. Verificar
   unicidade do emissor/subject e limite de uma identidade por provedor antes de salvar.
   A prova de e-mail do provedor, mesmo verificado, não substitui autenticação da conta
   existente nem autoriza associação automática. Auditar alterações da identidade.
5. **Desvincular método:** reautenticar e confirmar que outro método de acesso ou
   recuperação viável permanece disponível; só então desvincular a identidade. Auditar
   a exclusão/desvinculação.
6. **Alterar e-mail:** nunca modificar um registro confirmado. Adicionar um novo
   registro pendente e comprovar seu controle. Na confirmação, validar a unicidade
   global e, na mesma transação, confirmar o novo endereço, torná-lo principal,
   despromover o principal anterior e atualizar o vínculo da identidade local ao novo
   endereço. O anterior permanece confirmado e associado à conta, mas não pode ser
   usado para login local ou recuperação. Se já estiver confirmado em outra conta,
   rejeitar a operação. Falha em qualquer etapa deve reverter a transação e preservar
   inalterado o principal anterior. Até a confirmação, o principal anterior continua
   sendo o endereço de login local/recuperação. O token de verificação do novo
   endereço é aleatório, armazenado somente como hash, de uso único e válido por
   30 minutos; reenviar invalida tokens anteriores ainda válidos para esse endereço.
   Proteger a unicidade por conta e o máximo de um principal contra alterações e
   confirmações concorrentes.
7. **Alterar senha autenticada:** exigir autenticação recente e confirmação da nova
   senha, aplicando a política aprovada sem exigir troca periódica sem motivo de
   segurança. Persistir somente hash Argon2id, revogar todas as sessões existentes e
   notificar o endereço principal da conta.
8. **Solicitar recuperação de senha:** aceitar o endereço informado sem revelar se está
   cadastrado. Para conta `active` com credencial local e endereço principal
   confirmado, invalidar os
   tokens `password_reset` anteriores ainda válidos daquela conta, emitir um novo
   token de uso único com validade de 30 minutos e enviar o link ao endereço principal
   confirmado.
   Não emitir senha local para conta exclusivamente externa; a recuperação dessa conta
   ocorre no Google ou Microsoft. Endereço pendente não pode receber nem autorizar
   recuperação local.
9. **Validar token e redefinir senha:** verificar finalidade, hash, expiração e ausência
   de consumo/invalidação; exigir que a conta esteja `active`, o endereço principal
   associado permaneça confirmado e que a conta ainda possua credencial local. Em uma
   operação consistente, exigir confirmação da nova senha e aplicar a política de
   senha aprovada, definir o novo
   hash Argon2id, consumir o token e revogar todas as sessões existentes. Token
   expirado, consumido ou invalidado é recusado; após a redefinição, notificar o
   endereço principal da conta e exigir novo login.
10. **Recuperação excepcional:** se a pessoa não tem acesso a método de autenticação ou
   ao endereço principal confirmado, não realizar recuperação automática.
   Disponibilizar solicitação para análise pelo suporte. Não alterar e-mail ou senha
   com base apenas nas informações declaradas; qualquer alteração exige verificação de identidade anterior
   e todas as ações administrativas do caso devem ser auditadas. O método de
   verificação, procedimento e demais detalhes operacionais ainda serão definidos.
11. **MFA:** exigir MFA verificado para todos os administradores globais e para Owners
   e Admins empresariais; MFA é opcional para clientes e profissionais. Aplicativo
   autenticador compatível com TOTP é o método principal. Disponibilizar códigos de
   recuperação de uso único para perda de acesso ao autenticador. Ativar, desativar
   ou substituir MFA exige autenticação recente. Antes de habilitar/exercer privilégio
   obrigatório, exigir a verificação MFA do Zenvix após a autenticação primária,
   inclusive quando ela ocorreu por Google ou Microsoft; a sessão é renovada conforme
   a regra de rotação após a autenticação relevante. Registrar alterações de MFA em
   auditoria e notificar alterações importantes sem expor detalhes internos sensíveis.
12. **Ações administrativas críticas:** exigir autenticação recente e MFA quando
   aplicável ao papel em ações como suspensão de conta, alteração de privilégios e
   transferência de propriedade; autorizar cada operação no escopo correto, registrar
   o evento e notificar alterações importantes sem revelar detalhes internos sensíveis.
13. **Criar e renovar sessão:** somente após autenticação e validação de elegibilidade,
   estabelecer a sessão controlada pelo servidor. Gerar identificador aleatório e
   imprevisível, armazenar somente seu hash e renovar o identificador após autenticação
   bem-sucedida e alterações relevantes de autenticação ou privilégio. Rejeitar em
   cada requisição sessões expiradas ou revogadas.

### Sessões

- Manter sessões no servidor, cada uma com identificador aleatório e imprevisível cujo
  hash, e não o identificador em claro, é armazenado. A validade, expiração e revogação
  são verificadas no servidor em cada requisição autenticada; não depender
  exclusivamente de JWT para manter acesso.
- Renovar o identificador após autenticação bem-sucedida e após alterações relevantes
  de autenticação ou privilégio. Usar cookies com `HttpOnly`, `Secure` e `SameSite`
  adequadamente configurados; não armazenar identificadores em `localStorage` ou
  `sessionStorage`.
- Aplicar limite absoluto de oito horas desde a criação e inatividade máxima de 30
  minutos, sem que a atividade prorrogue o limite absoluto. Não disponibilizar sessão
  permanente acima de oito horas. Permitir sessões simultâneas em vários dispositivos.
- Disponibilizar logout para encerrar imediatamente a sessão atual; encerramento de
  todas as outras sessões mantendo a atual; revogação de todas as sessões, incluindo
  a atual; e revogação individual. A interface de sessões exibe navegador, sistema
  operacional, data de criação e última atividade, sem localização precisa usada
  somente para identificação do dispositivo.
- Revogação impede imediatamente novas requisições autenticadas da sessão e não pode
  ser revertida por renovação ou restauração automática. Troca ou redefinição de senha,
  suspensão e encerramento da conta revogam todas as sessões; a sessão que executa uma
  operação de revogação global também deixa de autenticar e requer novo login quando
  aplicável.
- Na recuperação de senha, atualizar a credencial, consumir o token e revogar as
  sessões de forma consistente. Toda suspensão revoga todas as sessões ativas; ao
  encerrar a conta, revogar sessões e invalidar tokens de segurança ativos. Revalidar
  estado da conta, estado da sessão, associação e permissões atuais em cada requisição.
  Conta `suspended` não autentica normalmente; conta `closed` segue o fluxo de
  encerramento. Sessão ou contexto escolhido não carrega autorização empresarial
  duradoura.
- Coordenar, diante de operações concorrentes, a mudança de estado da conta, a
  elegibilidade para autenticar e a criação/revogação de sessões, para que nenhuma
  sessão seja criada ou permaneça válida com base em estado desatualizado após a
  suspensão efetivada. O bloqueio temporário de segurança tem estado e liberação
  independentes e não executa reativação administrativa da conta.
- Exigir MFA verificado para administradores globais e para Owners/Admins empresariais.
  Ações críticas exigem autenticação recente e MFA quando aplicável ao papel.
- O código/configuração atual não implementa autenticação, sessões server-side,
  renovação de identificadores, limite de inatividade ou gestão/revogação de sessões;
  esses requisitos não devem ser considerados implementados.

## Interface e experiência

- **Login:** opções de Google, Microsoft e e-mail/senha; recuperação apenas para
  credenciais locais, por link enviado somente ao endereço principal confirmado e
  resposta que não revela se o endereço está cadastrado. Contas exclusivamente externas são
  encaminhadas ao respectivo provedor.
- **Cadastro:** criar primeiro a conta central. Não incluir criação obrigatória de
  perfil como etapa necessária para concluir o cadastro.
- **Onboarding:** após autenticação, permitir acesso imediato sem perfil, oferecer
  criação de perfil como opção e permitir retomada posterior de rascunhos.
- **Configurações da conta:** disponibilizar solicitação de encerramento voluntário
  pelo titular; o pedido inicia o fluxo controlado e não representa exclusão imediata
  dos dados.
- **Criação de perfis:** fluxos separados para cliente e profissional, disponíveis em
  qualquer ordem. Informar progresso e salvar como rascunho sem publicação automática.
- **Empresas:** permitir aceitar convites depois do cadastro e criar empresa conforme
  o fluxo empresarial abaixo.
- **Proteção administrativa:** exigir MFA verificado para administradores globais e
  Owners/Admins empresariais; oferecer gerenciamento de MFA com aplicativo autenticador
  compatível com TOTP, códigos de recuperação de uso único e autenticação recente para
  ativar, desativar ou substituir o método. MFA permanece opcional para clientes e
  profissionais.
- **Alternância:** seletor de contextos cliente, profissional e empresas acessíveis.
  Ocultar ou desabilitar contextos sem acesso vigente e explicar como adicionar um
  contexto quando a conta ainda não tem nenhum.
- **Sessões e dispositivos:** nas configurações de segurança, listar navegador, sistema
  operacional, data de criação e última atividade; permitir revogar uma sessão,
  encerrar todas as outras mantendo a atual ou encerrar todas. O logout encerra somente
  a sessão atual. Não exibir localização precisa usada apenas para identificar
  dispositivos.
- **Painéis:** apresentar ações e dados pertinentes ao contexto, com permissões
  empresariais atualizadas para cada empresa. No contexto empresarial, Member pode
  consultar informações da empresa, membros conforme limites de privacidade, serviços,
  portfólio e suas próprias atividades; ações adicionais só aparecem quando autorizadas.
- **Design system:** responsivo, com componentes consistentes para navegação,
  formulários, feedback, carregamento e erros; manter controles essenciais acessíveis
  também em telas pequenas.
- **Tipografia:** Inter é recomendação inicial, sujeita à validação de legibilidade,
  disponibilidade e licenciamento/forma de distribuição.

## Fluxos empresariais

### Matriz formal de autorização empresarial

Cada autorização é avaliada no servidor para a membership e a empresa específicas.
Uma conta pode ter função e permissões diferentes em cada empresa; selecionar um
contexto não concede permissões. "Owner" abaixo significa Owner atual da empresa e
inclui todas as operações permitidas ao Admin, além das capacidades exclusivas
explicitadas na matriz.

| Operação | Owner | Admin | Member |
|---|---|---|---|
| Operações permitidas ao Admin | Executa todas as operações permitidas ao Admin, respeitando as salvaguardas de integridade, titularidade e retenção. | Executa operações administrativas para as quais esteja autorizado, dentro dos limites do papel. | Não recebe poderes administrativos por padrão; usa somente permissões básicas e adicionais concedidas. |
| Dados e configurações da empresa | Visualiza e altera todos os dados e configurações, respeitando integridade, titularidade e fluxo controlado de exclusão. | Edita informações operacionais da empresa e executa operações administrativas para as quais esteja autorizado; não altera configurações administrativas ou limites de autoridade reservados ao Owner. | Visualiza informações da empresa; não altera configurações administrativas. |
| Gerenciar membros | Convida, adiciona somente mediante aceitação, remove, suspende, reativa e altera as funções de membros. Não remove, suspende ou altera a própria titularidade; mudança de Owner ocorre somente por transferência. Se for o único Owner, transfere antes de sair. | Convida, remove, suspende e reativa somente Members; não remove, rebaixa nem suspende Owner ou Admin. | Não gerencia outros membros. |
| Atribuir funções `Admin`/`Member` | Atribui ou retira ambas as funções. | Não promove a Admin, não rebaixa Admin nem altera a função do Owner. | Não altera funções. |
| Permissões operacionais de Members | Concede ou revoga permissões operacionais conforme o catálogo aprovado, dentro do escopo da empresa. | Concede ou revoga permissões operacionais de Members somente dentro da própria autoridade; não pode ampliar seus próprios poderes nem conceder permissões reservadas exclusivamente ao Owner. | Usa permissões básicas e adicionais concedidas; não concede permissões a si ou a terceiros, nem altera suas permissões. |
| Convidar pessoas | Convida como Admin ou Member. | Convida somente como Member. | Não envia convites. Todos os convites exigem aceitação explícita e não concedem propriedade. |
| Cancelar/re-enviar convite | Cancela ou reenvia qualquer convite pendente. | Cancela ou reenvia somente convite que enviou. | Não cancela nem reenvia. |
| Serviços e portfólio | Visualiza e gerencia serviços, incluindo criar, editar, publicar, suspender e excluir. | Gerencia serviços e portfólio dentro da autoridade do papel. | Visualiza serviços e portfólio; pode criar/editar somente quando autorizado. Publicar, suspender ou excluir não são permissões básicas e não podem ser delegadas se reservadas a Owner/Admin. |
| Informações operacionais | Acessa e altera todas as informações operacionais da empresa. | Consulta informações operacionais e atualiza as operações para as quais esteja autorizado. | Atualiza somente informações operacionais que lhe forem atribuídas e quando autorizada; consulta as informações necessárias às suas atividades. |
| Dados dos membros | Consulta somente os dados necessários à administração, respeitando a privacidade individual. | Consulta somente os dados necessários à administração, respeitando a privacidade individual. | Consulta informações básicas dos colegas, como nome e função; não acessa dados privados. |
| Credenciais e dados privados | Não acessa credenciais, dados de autenticação ou informações pessoais privadas de outros membros. | Não acessa credenciais, dados de autenticação ou informações pessoais privadas de outros membros. | Não acessa credenciais, dados de autenticação ou informações pessoais privadas de outros membros. |
| Próprias atividades | Consulta conforme o escopo administrativo. | Consulta conforme o escopo administrativo. | Consulta suas próprias atividades operacionais; isso não concede acesso ao histórico administrativo ou às atividades privadas de outros membros. |
| Consultar auditoria | Consulta todo o histórico da empresa. | Consulta todo o histórico operacional, inclusive ações de outros administradores; a consulta não permite editar ou excluir registros. | Consulta somente suas próprias atividades operacionais; não consulta registros de auditoria nem histórico administrativo. |
| Editar ou excluir auditoria | Não permitido. | Não permitido. | Não permitido. |
| Iniciar exclusão definitiva da empresa | Inicia o fluxo com confirmação explícita, sujeito a segurança, retenção de dados e obrigações legais; a solicitação não apaga automaticamente dados que devam ser preservados. | Não permitido. | Não permitido. |
| Suspender a empresa | Regras dependem do ciclo de vida da empresa; suspensão não substitui o fluxo de exclusão definitiva acima. | Regras dependem do ciclo de vida da empresa; suspensão não concede poder de exclusão definitiva. | Não pode suspender a empresa. |
| Sair da empresa | Se for o único Owner, transfere a propriedade antes de sair; nunca deixa a empresa sem Owner ativo. | Pode sair voluntariamente. | Pode sair voluntariamente. |
| Transferir propriedade | Inicia para Member ativo, com aceite explícito e mudança atômica que assegura um novo Owner válido e nenhum intervalo sem Owner ativo; o antigo Owner passa a Admin e pode então sair. | Não permitido. | Não permitido como iniciador; pode aceitar quando for o destinatário elegível. |
| Limite de membros | Sem limite artificial no lançamento; sujeito a controles contra abuso e a eventual política de assinaturas. | Idem. | Idem. |

**Regras complementares**

- Adicionar pessoa não contorna convites: criação/ativação da membership exige
  aceitação explícita do convite pela conta correspondente.
- Suspender uma membership bloqueia o acesso à empresa, mas não desativa a conta
  pessoal. Owner pode suspender/reativar qualquer membro, exceto a própria titularidade;
  Admin só pode suspender/reativar Members. Cada suspensão de membership registra
  responsável, motivo e data; reativação e saída também geram auditoria. Isso é distinto
  da suspensão global da conta, que bloqueia autenticação normal por senha, Google e
  Microsoft, preserva as memberships e revoga todas as sessões.
- Convite vale sete dias. Reenviar convite ainda válido não cria duplicata; ao emitir
  novo convite para o mesmo fluxo/destinatário, invalidar o anterior. Convites
  expirados não podem ser aceitos. Owner pode cancelar/re-enviar qualquer convite
  pendente; Admin somente os que enviou.
- Operações importantes de empresa, membros, convites, funções/permissões, serviços,
  transferência e início do fluxo de exclusão definitiva geram auditoria. Registros
  são imutáveis para todos os usuários da empresa e não contêm senhas, tokens ou dados
  sensíveis desnecessários.
- As permissões básicas de Member estão disponíveis pela função e não incluem poderes
  administrativos. Permissões adicionais são individuais, específicas da empresa,
  explicitamente concedidas por Owner ou Admin dentro da própria autoridade e
  registradas em auditoria.
  O catálogo detalhado das operações delegáveis ainda depende de definição.
- Member não pode conceder permissões a si próprio nem a outros membros. A delegação
  não altera funções, não concede gerenciamento de membros, configurações
  administrativas, transferência de propriedade, suspensão/exclusão da empresa ou
  qualquer poder reservado a Owner/Admin. O contexto selecionado não substitui a
  autorização; o servidor verifica membership e permissão em cada operação.
- Admin pode consultar auditoria, mas não editar nem excluir seus registros. Pode
  convidar Members e remover/suspender/reativar somente Members; não pode remover,
  substituir ou suspender Owner ou outros Admins, transferir propriedade, iniciar a
  exclusão definitiva, alterar os próprios limites de autoridade, conceder a si mesmo
  permissões que não possui ou conceder poderes reservados exclusivamente ao Owner.
- Owner tem a autoridade máxima empresarial, mas não pode violar a invariante de Owner
  ativo. Toda transferência deve estabelecer um novo Owner válido antes de concluir.
- Iniciar a exclusão definitiva não apaga automaticamente dados: o fluxo exige
  confirmação explícita, considera serviços, membros, retenção de dados e obrigações
  legais, e preserva o que precisar ser mantido.

### Criar empresa

1. Conta autenticada solicita criar empresa e informa os dados mínimos definidos pelo
   produto.
2. Em uma única transação, criar a empresa com status `pending_setup`, a membership do
   criador e os papéis iniciais `owner`, `admin` e `member`; atribuir `owner` ao
   criador. A empresa e sua associação como primeiro Owner são atômicas: não pode
   existir empresa recém-criada sem o respectivo Owner, nem membership inicial sem
   empresa.
3. Registrar a criação e a atribuição do primeiro proprietário em auditoria.
4. Enquanto estiver em `pending_setup`, o Owner pode completar os dados da empresa e
   convidar membros. Toda operação continua sujeita à função, às permissões e à
   validação server-side; o estado não concede permissões por si só.
5. Ao concluir a configuração, avaliar os requisitos de ativação definidos pelo
   produto. A configuração concluída não ativa nem publica automaticamente a empresa.
   A ativação só ocorre após o cumprimento desses requisitos; a empresa não aparece em
   buscas públicas antes disso. Registrar em auditoria as mudanças de estado relevantes,
   incluindo a transição de ativação, com responsável, data e resultado.
6. Se houver verificação documental obrigatória, executá-la em fluxo independente da
   configuração inicial. Não presumir aprovação documental pelo cadastro, conclusão
   da configuração ou ativação; requisitos documentais e seus efeitos detalhados
   permanecem pendentes.
7. A empresa e seus dados pertencem à organização; a membership não substitui nem
   transforma a conta pessoal do criador.

### Convidar e aceitar membro

1. Owner autenticado escolhe uma conta ou e-mail e o papel inicial: Admin ou Member.
   Admin autenticado só pode convidar como Member; Member não pode convidar. Validar a
   função do emissor no escopo daquela empresa.
2. Criar convite pendente, de uso único, válido por sete dias e com token armazenado de
   forma protegida. Enviar notificação sem incluir dados empresariais desnecessários.
3. Destinatário autentica-se ou cria sua própria conta e aceita explicitamente. Se o
   convite foi enviado a e-mail, a conta deve comprovar controle desse endereço; nunca
   vincular automaticamente a uma conta por mera coincidência de e-mail.
4. Em operação atômica, consumir o convite e criar/ativar membership e papel na empresa
   correspondente. A membership Member recebe as permissões básicas do papel; nenhuma
   permissão adicional é concedida sem ação explícita e auditada. Repetir a aceitação
   não cria memberships duplicadas.
5. Owner pode cancelar ou reenviar qualquer convite pendente; Admin só pode cancelar ou
   reenviar convite que enviou. Reenvio válido não duplica convites; nova emissão
   invalida o anterior. Rejeição, expiração após sete dias ou cancelamento não concede
   acesso. Registrar convite, aceitação, reenvio, cancelamento e expiração em auditoria.

### Administrar membros e transferir propriedade

- Aplicar a matriz formal acima. Owner administra todas as memberships, funções e
  permissões dentro das salvaguardas de titularidade; Admin pode gerir/remover/suspender/
  reativar somente Members; Member não gerencia outros membros. Apenas Owner atribui ou
  retira funções Admin e Member.
- **Delegar permissões operacionais:** Owner ou Admin seleciona um Member e
  concede/revoga permissões operacionais adicionais individualmente no escopo daquela
  empresa. Owner exerce essa autoridade conforme o catálogo aprovado; Admin só atua
  dentro dos poderes concedidos ao próprio papel, sem ampliar seus limites, conceder a
  si mesmo permissões que não possui ou conceder permissões reservadas exclusivamente
  ao Owner. Registrar ator, destinatário, operação e resultado em auditoria. Negar
  tentativas de Member de conceder a si mesmo ou a outros. Em cada operação, o servidor
  revalida o estado da membership, a empresa-alvo e as permissões básicas ou adicionais
  aplicáveis. O catálogo detalhado das operações delegáveis permanece pendente.
- Remover uma membership revoga imediatamente o acesso àquela empresa, mas não exclui
  nem desativa a conta pessoal. Admin e Member podem sair voluntariamente. Owner único
  transfere propriedade antes de sair; suspensão, remoção, rebaixamento ou saída
  voluntária de membership não podem deixar a empresa sem Owner ativo. Esta regra não
  bloqueia a suspensão global da conta do único Owner: nesse caso, preserva-se a
  membership e bloqueiam-se as operações administrativas da empresa até regularização.
- Suspensão de membership exige registro de responsável, motivo e data; reativação e
  saída também devem gerar registros de auditoria. Suspensão global da conta segue o
  fluxo administrativo de conta, revoga todas as sessões e não altera as memberships.
- Somente Owner atual inicia a transferência para Member ativo. O destinatário aceita
  explicitamente. Em uma transação atômica, promover o destinatário a Owner e o antigo
  Owner a Admin, atualizar as funções e registrar a transferência e auditoria, sem
  qualquer período sem Owner e garantindo a existência de novo Owner válido. O antigo
  Owner pode então optar por sair. Admin e Member não iniciam a transferência.
- Somente Owner pode iniciar o fluxo de exclusão definitiva da empresa após confirmação
  explícita; Admin e Member não podem. A execução deve respeitar segurança, retenção de
  dados e obrigações legais, sem apagar automaticamente dados que precisem ser
  preservados. Os detalhes operacionais do fluxo controlado ainda precisam ser definidos.
- Não impor limite artificial de membros no lançamento. Aplicar controles contra abuso
  de convites; limites por plano, se houver, são definidos separadamente na política
  de assinaturas.

## Alternância de contexto

1. Após autenticação, carregar contextos atuais da conta: perfil cliente utilizável,
   perfil profissional publicável/permitido e memberships ativas em empresas. Uma
   membership em empresa `pending_setup` permite apresentar o contexto necessário à
   configuração somente conforme a função e as permissões daquela membership.
2. Exibir somente contextos aos quais a conta tem acesso; oferecer ações de criação de
   perfil, criação de empresa ou aceitação de convite em vez de bloquear uma conta vazia.
3. Ao selecionar um contexto, usar sua referência somente para navegação e apresentação.
4. Em toda requisição, o servidor revalida que a conta está `active`, o estado do perfil ou membership,
   escopo da empresa e permissão necessária. Contexto armazenado no browser, cookie ou
   sessão não concede acesso.
5. Se o acesso tiver sido suspenso/revogado, rejeitar a operação e atualizar os
   contextos apresentados.

## Segurança, privacidade e LGPD

- Aplicar minimização de dados, finalidade explícita e separação entre dados privados
  da conta, dados de perfis públicos e dados comerciais da empresa.
- Dados de perfil profissional só são disponibilizados publicamente quando o estado e
  os requisitos de publicação permitirem. Dados de conta, rascunhos, documentos e
  informações empresariais não se tornam públicos por associação.
- Aplicar menor privilégio, validação de autorização no servidor, proteção contra
  CSRF nas ações autenticadas e limites de tentativa em autenticação, tokens e convites.
- Usar HTTPS em produção; manter segredos OAuth fora do código e proteger credenciais,
  tokens de sessão, tokens de ação e dados sensíveis em repouso conforme avaliação de
  risco.
- `legal_documents` mantém versões imutáveis e identificáveis dos Termos de Uso, Aviso
  de Privacidade e demais textos. `document_acknowledgements` registra a ciência/aceite
  documental; `account_consents` registra documento/versão, finalidade, data e retirada
  de consentimentos específicos. Não tratar todo aceite legal como consentimento
  genérico nem condicionar serviços a consentimentos desnecessários.
- `privacy_requests` rastreia pedidos de acesso, correção, informação, portabilidade e
  exclusão, com autenticação do solicitante, estado, prazo, resultado e auditoria.
  Autenticar o solicitante antes de revelar ou exportar dados.
- `admin_audit_events` registra ator, membership atuante quando aplicável, ação,
  empresa, escopo/alvo, instante, resultado e motivo quando pertinente, para alterações
  de dados/configurações, membros, convites, funções/permissões, propriedade, serviços
  e solicitações de exclusão, bem como ações administrativas em recuperação
  excepcional de acesso. Proteger contra alteração/remoção; registrar responsável,
  ação, conta afetada, data e resultado sem guardar senhas, tokens, materiais de
  verificação ou payloads pessoais completos. Owner consulta todo o histórico
  empresarial; Admin consulta todo o histórico operacional, inclusive ações de outros
  Admins; Member não consulta o histórico administrativo. Registros são append-only:
  administradores comuns não podem alterá-los nem apagá-los.
- O suporte pode receber pedidos de análise excepcional quando os métodos normais não
  estão disponíveis, mas não pode alterar e-mail ou senha somente com base nos dados
  declarados. Qualquer alteração exige verificação de identidade anterior; a política
  de acesso ao caso e os meios de verificação ainda serão definidos. Preservar a
  privacidade, coletando e expondo apenas os dados necessários à análise e à auditoria.
- `security_notifications` registra notificações pertinentes (por exemplo, alteração
  de senha, vínculo/desvinculação, suspensão ou encerramento da conta). Informar o
  usuário sobre suspensão/encerramento sem revelar detalhes internos sensíveis;
  entrega e histórico não substituem eventos de auditoria nem tokens de verificação.
- Definir avaliação de impacto, bases legais, prazos e resposta a incidentes com
  assessoria responsável, conforme aplicabilidade; a arquitetura não substitui decisão
  jurídica.

## Suspensão, encerramento, retenção e exclusão

- Reter cada dado somente pelo tempo necessário à finalidade ou obrigação legal
  aplicável; definir prazos por categoria antes da implementação. Expurgar tokens
  expirados/consumidos/invalidados e sessões revogadas após prazo operacional aprovado.
- **Suspensão:** somente administradores globais autorizados suspendem uma conta por
  motivo administrativo ou de segurança. Exigir justificativa e evento auditável;
  revogar todas as sessões ativas. Reativar exige administrador global autorizado e
  análise do motivo. Falhas de login, senha incorreta e esquecimento de senha não são
  justificativa para suspensão ou encerramento.
- **Bloqueio automático temporário:** o sistema pode bloquear temporariamente a
  autenticação diante de eventos de segurança apenas conforme regras previamente
  definidas. Esse bloqueio não equivale a `suspended` ou `closed` e nunca encerra a
  conta definitivamente.
- **Encerramento:** o titular pode solicitar encerrar a própria conta nas configurações;
  administradores globais autorizados podem iniciar encerramento administrativo com
  justificativa e fluxo controlado. Registrar toda mudança de estado com estado
  anterior, novo estado, data, responsável e justificativa em `admin_audit_events`.
  Ao concluir o encerramento, impedir autenticação normal, revogar sessões e invalidar
  tokens de segurança ativos. Uma conta `closed` não pode voltar a `active` por login;
  eventual reversão exige procedimento administrativo específico.
- Acompanhar solicitações voluntárias de encerramento em `privacy_requests`. Encerrar
  não significa apagar imediatamente todos os dados; exclusão ou anonimização respeita
  obrigações legais, finalidades e regras de retenção aplicáveis.
- Antes de concluir exclusão/desidentificação, localizar memberships e transferir
  propriedade de toda empresa em que a pessoa seja o único proprietário ativo. Não
  deixar empresa sem proprietário; bloquear a conclusão enquanto houver transferência
  pendente ou requisito legal aplicável.
- A exclusão da conta não apaga dados pertencentes à empresa. Revogar/remover a
  membership pessoal conforme o caso, preservar documentos e registros empresariais
  necessários, e substituir dados pessoais por referência desidentificada quando
  legalmente permitido e tecnicamente adequado.
- Não usar cascata de exclusão de `user_accounts` para apagar empresas, memberships,
  documentos empresariais, auditoria ou transações. Definir regras explícitas de
  retenção, anonimização e integridade referencial por entidade.
- Excluir ou anonimizar dados pessoais e perfis quando não houver finalidade ou dever
  de retenção; manter somente evidências mínimas legalmente necessárias e acesso
  restrito. Documentar exceções e informar o solicitante.
- Exclusão física da conta pode ser incompatível com trilhas e vínculos retidos; a
  estratégia de pseudonimização/tombstone e os prazos exatos precisam de validação
  jurídica e técnica.

## Página inicial e pesquisa

`core` apresenta a página pública e o estado de funcionamento. `search` fornece
`GET /buscar`, valida serviço, localização, categoria e tipo de perfil, e retorna um
estado explícito sem resultados enquanto o catálogo e o PostgreSQL não estiverem
integrados. Não há dados simulados. A pesquisa é uma interface navegável e validada,
mas ainda não consulta prestadores reais. Quando integrada, deve consultar somente
perfis profissionais publicados e empresas/ofertas ativadas. Empresas `pending_setup`
ou em qualquer estado não ativado não podem aparecer publicamente. Quando a política
exigir verificação documental, a publicação também respeita seu resultado; sua
exigência e seus critérios permanecem pendentes.

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Usuário impedido de entrar por não ter perfil | Criar e autenticar a conta sem exigir perfil; permitir uso da plataforma e onboarding posterior. |
| Rascunho exposto ou publicado cedo demais | Rascunhos privados; publicação profissional exige validação e transição explícita, nunca simples salvamento. |
| Tomada de conta por associação automática de e-mails | Vincular por emissor e subject; exigir prova de controle da conta existente e confirmação explícita. |
| Confusão entre identidade externa e e-mail da conta | Identificar a identidade somente por `(issuer, subject)`; não promover e-mail do provedor automaticamente a e-mail confirmado ou credencial local. |
| Confiança excessiva em e-mail afirmado por provedor | Avaliar as garantias específicas por provedor e tipo de identidade; não presumir equivalência entre Google/Microsoft ou contas pessoais/organizacionais. |
| Enumeração de contas ou abuso de autenticação | Mensagens genéricas não revelam contas, e-mails ou identidades externas; limitar progressivamente tentativas por conta, origem e sinais de abuso e aplicar desafios adicionais adaptativos diante de automação. Bloqueios temporários não alteram estado permanente da conta. |
| Comprometimento de conta privilegiada ou perda do autenticador MFA | Exigir MFA TOTP para administradores globais e Owners/Admins empresariais, autenticação recente para alterar MFA e códigos de recuperação de uso único; auditar e notificar alterações importantes. |
| Ação administrativa crítica tomada com sessão comprometida | Exigir autenticação recente e MFA quando aplicável para suspensão, alterações de privilégios e transferência de propriedade; registrar e notificar a ação sem divulgar detalhes internos sensíveis. |
| Sessão roubada ou revogação não efetiva | Guardar somente hash do identificador, verificar validade e revogação no servidor em cada requisição e rejeitar imediatamente sessões revogadas; limitar duração absoluta a oito horas e inatividade a 30 minutos. |
| Exposição de credenciais ou tokens de provedor | Armazenar senha local somente como hash Argon2id; não persistir tokens de acesso/atualização quando desnecessários e nunca registrar segredos em logs. |
| Senhas fracas ou mudanças de senha sem autorização | Mínimo de 12 caracteres, bloqueio de senhas comuns/vazadas, confirmação e autenticação recente para alteração; notificar o endereço principal. |
| Reutilização ou confusão de tokens de ação | Separar finalidade de verificação de e-mail e recuperação, armazenar somente hashes, limitar validade e invalidar tokens anteriores conforme o endereço/finalidade. |
| Acesso cruzado entre empresas | Autorizar por membership e permissões atuais em cada requisição e para cada empresa. |
| Elevação de privilégio ao alternar contexto | Contexto é navegação; servidor recalcula autorização e valida os identificadores recebidos. |
| Bloqueio de usuário externo por senha local | Credencial local opcional e ausente para contas exclusivamente externas. |
| Perda de acesso após desvincular provedor | Reautenticar e exigir outro método viável de acesso ou recuperação antes de remover o último método disponível. |
| Permissões obsoletas após mudança de membro | Consultar permissões atuais a cada requisição e renovar o identificador da sessão após alterações relevantes de privilégio ou autenticação. |
| Empresa sem proprietário por remoções concorrentes | Serializar operações por empresa, verificar invariante na transação e testar concorrência. |
| Conta suspensa é o único Owner de uma empresa | Permitir a suspensão sem transferência automática; preservar a membership e bloquear operações administrativas da empresa até regularização. |
| Empresa incompleta exposta publicamente | Toda empresa inicia em `pending_setup`; busca pública retorna somente empresas ativadas e, se exigida, documentalmente verificadas. |
| Convite encaminhado ou aceito por conta errada | Expiração, uso único, associação ao destinatário e confirmação do e-mail quando aplicável. |
| Confusão entre tipo de perfil e administrador | Atribuições globais separadas e explícitas; perfil não implica papel administrativo. |
| Exposição de dados entre conta, perfil e empresa | Propriedade explícita, consultas com escopo e testes de autorização em cada endpoint. |
| Exclusão de membro apagar dados da empresa | FK restritiva e desativação/desidentificação explícita sem cascata para ativos empresariais. |
| Retenção excessiva de dados e eventos | Política por finalidade/categoria, acesso restrito, prazos definidos e revisão jurídica. |
| Suspensão ou encerramento indevido de conta | Restringir suspensão/reativação a administradores globais autorizados, exigir justificativa e auditoria, distinguir bloqueio temporário de autenticação dos estados da conta e vedar suspensão por falhas de login ou esquecimento de senha. |

## Ordem de implementação proposta

1. Resolver questões abertas de implementação/jurídicas listadas abaixo, sem reabrir
   decisões de produto já aprovadas.
2. Especificar contratos de API, campos mínimos, estados, índices, chaves compostas,
   regras de retenção e transições; revisar ameaças e modelo de autorização.
3. Implementar `user_accounts`, e-mails, `auth_identities`, senha Argon2id opcional e
   sua política aprovada, verificação de e-mail e confirmação de alteração de e-mail,
   sessões server-side com hash de identificador, renovação, expiração, inatividade,
   listagem e revogação, recuperação, MFA TOTP e códigos de recuperação de uso único,
   autenticação recente para alterações de MFA, limitação progressiva e desafios
   adaptativos contra abuso; incluir suspensão, reativação,
   encerramento, auditoria de transições e revogação das sessões em suspensão; permitir
   conta sem perfis. Incluir notificações ao usuário sobre suspensão/encerramento sem
   expor detalhes internos e bloquear operações administrativas de empresa cujo único
   Owner tenha a conta suspensa, sem transferência automática. Permitir adicionar
   credencial local a conta externa pelo fluxo seguro e aplicar proteção contra abuso e
   enumeração de contas. Habilitar privilégios globais somente com MFA verificado e
   limitar operações administrativas de Owner/Admin empresarial até que sua conta
   tenha MFA verificado.
4. Implementar OIDC Google e Microsoft com identidade única por `(issuer, subject)`,
   fluxo seguro de vinculação/desvinculação auditável e avaliação não equivalente da
   confiança em e-mails por provedor/tipo de identidade. Não promover e-mail de provedor
   automaticamente a e-mail confirmado da conta Zenvix nem persistir tokens externos
   quando desnecessários; suportar desde o lançamento também e-mail/senha.
5. Implementar onboarding sem bloqueio e perfis opcionais `client_profiles` e
   `professional_profiles`, com rascunho, validação e publicação controlada.
6. Implementar empresas, papéis iniciais, criação atômica com criador proprietário,
   convites e aceitação; aplicar MFA verificado como requisito para habilitar/exercer
   privilégios de Owner/Admin e para transferências de propriedade.
7. Implementar autorização empresarial, administração de membros, transferência de
   propriedade, invariante de proprietário ativo, autenticação recente e MFA em ações
   críticas, e auditoria.
8. Implementar alternância de contexto e painéis, revalidando permissões no servidor.
9. Implementar documentos/consentimentos, solicitações LGPD, notificações de segurança
   e fluxos de desativação/exclusão com tratamento das memberships empresariais.
10. Integrar perfis publicados e empresas ativadas ao catálogo, solicitações de serviços,
    assinaturas e demais módulos conforme os respectivos limites.
11. Executar a matriz de testes abaixo e lançar gradualmente, monitorando erros de
    autenticação, vínculo, autorização e fluxos de privacidade.

## Critérios de aceitação da arquitetura

- Uma pessoa consegue criar conta, autenticar e acessar a plataforma sem criar perfil
  cliente, profissional ou empresa.
- Uma conta sem perfis comerciais permanece válida; autenticação depende do estado da
  conta e dos requisitos do método utilizado. Não há redirecionamento obrigatório para
  criação de perfil.
- A mesma conta pode criar perfil cliente e profissional em momentos diferentes, sem
  criar contas adicionais.
- Perfil incompleto pode ser salvo como rascunho, retomado pelo titular e não aparece
  como publicado nem em resultados públicos.
- A publicação profissional exige os campos, verificações e aprovações definidos pela
  política; salvar ou completar rascunho não publica por si só.
- Login suporta Google, Microsoft pessoal e organizacional e e-mail/senha; conta
  exclusivamente externa não tem obrigação de credencial local.
- Novas contas começam em `active`; conta `suspended` não pode realizar autenticação
  normal por senha, Google ou Microsoft e `closed` segue o fluxo de encerramento.
  Estado da conta, estado de identidade e bloqueio temporário de segurança são
  verificados separadamente; um bloqueio temporário impede autenticação conforme a
  política de segurança, sem alterar o estado da conta. Cadastro local não permite login por senha antes de
  verificar o endereço; somente o endereço principal confirmado serve para login local
  ou recuperação.
- **Ciclo de vida da conta:** aceitar suspensão e reativação somente por administrador
  global autorizado; suspensão registra justificativa não vazia e evento com estado
  anterior, estado novo, data e responsável, revoga todas as sessões ativas e bloqueia
  autenticação. Reativação exige análise do motivo. Demonstrar que falhas de login,
  senha incorreta e esquecimento de senha não suspendem nem encerram contas. Bloqueio
  automático temporário segue regras de segurança previamente definidas, não equivale
  a suspensão administrativa ou encerramento e não pode encerrar definitivamente uma
  conta. Verificar que bloqueio temporário e estado de identidade são independentes do
  estado da conta e que sua liberação não reativa a conta. Usuário suspenso não autentica
  por senha, Google ou Microsoft; deve receber notificação sem detalhes internos
  sensíveis. Registros de auditoria não podem ser alterados ou apagados por
  administradores comuns.
- **Notificação de conta:** informar o usuário sobre suspensão ou encerramento sem
  expor detalhes internos sensíveis; a notificação não substitui a auditoria.
- **Encerramento da conta:** permitir ao titular solicitar encerramento nas
  configurações e a administrador global autorizado iniciar encerramento administrativo
  justificado e controlado. Registrar todas as transições com estado anterior e novo,
  data, responsável e justificativa. Rejeitar tentativa de reabrir `closed` por login;
  qualquer reversão requer procedimento administrativo específico. Verificar que
  encerramento não apaga imediatamente dados e que exclusão/anonimização respeita
  obrigações legais e retenção.
- Troca de endereço cria um registro pendente. Após confirmar, promove o novo endereço
  a principal e despromove o anterior atomicamente, mantendo o anterior confirmado no
  histórico. Falha preserva o principal anterior. E-mails confirmados não principais
  não são credenciais de acesso.
- A conta pode vincular no máximo uma identidade Google e uma Microsoft; vincular a
  conta existente exige autenticação da conta-alvo e reautenticação recente; nunca usa
  coincidência de e-mail como prova.
- Desvincular um método exige reautenticação e outro método viável de acesso ou
  recuperação; o último método não pode ser removido sem alternativa viável.
- **Sessões e dispositivos:** permitir várias sessões server-side por conta; gerar
  identificadores aleatórios e imprevisíveis, armazenando somente o hash; renovar o
  identificador após autenticação bem-sucedida e alterações relevantes de autenticação
  ou privilégio; verificar estado e revogação em cada requisição. Cookies têm
  `HttpOnly`, `Secure` e `SameSite` adequadamente configurados; não guardar
  identificadores em `localStorage` ou `sessionStorage` nem depender exclusivamente de
  JWT para manter acesso. Exibir navegador, sistema operacional, data de criação e
  última atividade sem coletar localização precisa para identificar dispositivos.
  Validar duração absoluta máxima de oito horas e inatividade máxima de 30 minutos.
  Logout encerra imediatamente a sessão atual; "encerrar outras sessões" mantém a
  atual; "revogar todas" inclui a atual. Revogação individual ou global impede
  imediatamente novas requisições e não permite renovar/restaurar sessão revogada.
  Troca/redefinição de senha, suspensão e encerramento revogam todas as sessões.
  Testar consistência concorrente entre elegibilidade da conta e criação/revogação,
  incluindo que suspensão efetivada não deixa sessão ativa nem permite criar sessão
  com estado desatualizado; encerramento também invalida tokens de segurança e impede
  autenticação. Registrar eventos relevantes de ciclo de vida/revogação para auditoria
  de segurança sem registrar identificadores nem segredos.
- Recuperação de conta com credencial local envia link somente ao endereço principal
  confirmado associado à conta. O token `password_reset` é de uso único, dura
  30 minutos e novo pedido invalida tokens de recuperação anteriores ainda válidos
  daquela conta. A resposta é uniforme e não revela se o endereço está cadastrado.
- Consumir token expirado, usado ou invalidado é sempre recusado. Redefinir a senha
  atualiza a credencial e revoga todas as sessões na mesma operação consistente;
  sessões anteriores deixam de autenticar e é necessário novo login.
- Contas exclusivamente Google ou Microsoft são recuperadas diretamente no provedor;
  o sistema não cria senha local nem redefine a credencial externa.
- Identidades externas são únicas por `(issuer, subject)` e a conta tem no máximo uma
  identidade local, Google e Microsoft.
- Contas com papel administrativo global e memberships com papel empresarial Owner/Admin
  não habilitam nem exercem esses privilégios sem MFA configurado e verificado.
- Criar empresa estabelece criador como primeiro proprietário e papéis
  `owner`/`admin`/`member` no escopo daquela empresa em uma operação atômica; toda
  empresa começa em `pending_setup`.
- Em `pending_setup`, o Owner pode completar a configuração e convidar membros, sem
  contornar a matriz de autorização. A empresa não aparece na busca pública antes de
  cumprir os requisitos de ativação.
- Concluir a configuração não ativa/publica automaticamente a empresa nem aprova
  documentos. Se exigida, a verificação documental percorre etapa independente e seu
  resultado é validado separadamente.
- Convite só estabelece membership após aceitação explícita da conta correspondente.
- Uma conta pode ter memberships ativas em várias empresas com permissões diferentes.
- Remoção, suspensão de membership ou saída voluntária do Owner segue a transferência
  necessária para preservar um Owner ativo. Suspensão global da conta do único Owner é
  permitida sem transferência automática; a membership e os dados permanecem, e as
  operações administrativas da empresa ficam bloqueadas até regularização.
- Remover membro não exclui a conta pessoal nem apaga automaticamente os dados da
  empresa.
- A alternância mostra somente contextos acessíveis. Alterar manualmente o contexto ou
  enviar outro ID não concede acesso.
- Cada requisição empresarial confirma no servidor que a conta está `active`, a
  membership está ativa e a conta possui as permissões necessárias para a empresa
  específica.
- Validar que sessões server-side expiram após no máximo oito horas ou 30 minutos de
  inatividade; usuário pode consultar e revogar sessões individualmente, encerrar as outras
  mantendo a atual ou revogar todas, incluindo a atual. Logout encerra somente a sessão
  atual. Troca/redefinição de senha, suspensão e encerramento revogam todas; encerramento
  também invalida tokens de segurança ativos e impede autenticação. Revogação deve
  bloquear imediatamente novas requisições e não permitir renovação/restauração.
- Perfis e memberships não atribuem privilégios administrativos globais.
- Tokens de verificação/recuperação são de uso único, expirados e não persistidos em
  claro; o token de redefinição tem validade aprovada de 30 minutos. Senha local usa
  Argon2id.
- Consentimentos registram versão de documento; solicitações de privacidade têm estado
  e desfecho auditáveis.
- Ciência/aceite de documento não é armazenada como consentimento genérico; registros
  de ciência, consentimento específico, auditoria administrativa e notificações têm
  responsabilidades distintas.
- Suspender ou encerrar uma conta não apaga dados empresariais; o tratamento de
  memberships e de empresas deve respeitar titularidade e retenção. Na suspensão
  global, memberships, perfis e empresas são preservados; se a conta suspensa for do
  único Owner, não há transferência automática e as operações administrativas da
  empresa ficam bloqueadas até regularização. O tratamento associado ao encerramento
  continua sujeito ao fluxo de retenção e exclusão aprovado.

### Testes necessários para aceitação

- **Conta/onboarding:** criação e login sem perfis; criação gradual dos dois perfis;
  permitir coexistência de ambos; impedir segundo perfil do mesmo tipo por conta;
  rascunho privado e retomável. Toda conta recém-criada recebe `active`; testar que
  `suspended` bloqueia autenticação normal e que `closed` segue o fluxo de encerramento.
  Validar o estado da conta separadamente do estado da identidade, inclusive conta
  `active` com identidade local ou endereço pendente. Garantir que `status` seja
  NOT NULL, sem default no banco, que aceite somente `active`, `suspended` ou `closed`,
  e que a criação atribua `active` explicitamente.
- **Ciclo de vida da conta:** negar suspensão/reativação a quem não seja administrador
  global autorizado; testar que suspensão justificada grava estado anterior/novo,
  data, responsável e justificativa e revoga todas as sessões ativas. Permitir
  reativação administrativa somente após análise do motivo. Demonstrar que falhas de
  login, senha incorreta e esquecimento de senha não suspendem nem encerram contas.
  Bloqueio automático temporário não altera a conta para `closed` nem encerra a conta.
  Testar solicitação voluntária de encerramento nas configurações e início
  administrativo justificado/controlado, impedir autenticação por login em `closed`,
  e exigir procedimento administrativo específico para eventual reversão. Confirmar
  que encerramento não apaga imediatamente dados e que exclusão/anonimização respeita
  obrigações legais e retenção.
- **Publicação:** campos/requisitos incompletos não publicam; somente transição válida
  publica; busca não retorna rascunhos nem perfis suspensos.
- **Identidade:** unicidade de issuer/subject e limite um por provedor; contas
  exclusivamente externas sem identidade local ou credencial local, podendo adicionar
  senha local depois pelo fluxo seguro; mesma identidade externa não pode pertencer a
  duas contas. E-mail retornado pelo provedor não é automaticamente e-mail confirmado
  da conta Zenvix. E-mails iguais nunca fundem contas. Identidade local ativa sem credencial válida, credencial
  ausente/inválida e endereço pendente ou confirmado não principal devem impedir login
  por senha; conta que não esteja `active` também não pode autenticar normalmente.
- **E-mail:** endereço normalizado duplicado na mesma conta é rejeitado; no máximo uma
  conta em toda a plataforma pode ter cada endereço normalizado confirmado. Endereços
  pendentes não contam como confirmados e não reservam a unicidade global; podem
  coexistir em contas diferentes, mas no máximo uma confirmação pode prevalecer.
  Testar rejeição de confirmação quando outra conta já possui o endereço, inclusive em
  tentativas concorrentes; a restrição do banco deve impedir duas confirmações
  simultâneas e manter a identidade/endereço perdedor não confirmado. Não aplicar
  normalização específica de provedor. Confirmar e trocar endereços de forma atômica:
  somente o principal confirmado pode servir para login local/recuperação; o principal
  anterior permanece confirmado e associado, mas deixa de ser credencial quando o novo
  for promovido. Falha deve preservar o principal anterior e não pode deixar mais de um
  principal. Identidade local recém-criada pode
  referenciar endereço pendente, mas permanece inativa e login é bloqueado até
  confirmação única válida; login por senha também exige credencial válida em
  `local_credentials` e conta `active`. Endereços pendentes ou confirmados não
  principais não servem para login ou recuperação.
  Tokens de verificação devem ser aleatórios, armazenados somente como hash, de uso
  único e válidos por 30 minutos; reenviar invalida os tokens anteriores ainda válidos
  para aquele endereço. A alteração do principal só se efetiva depois da confirmação do
  novo endereço.
  Verificar a cardinalidade máxima de uma credencial local por identidade.
- **OIDC:** usar e testar PKCE `S256` em todos os fluxos de autorização do sistema;
  rejeitar respostas inválidas de `state`, `nonce`, verifier/challenge, issuer,
  audience, assinatura ou validade, além de cobrir contas Microsoft pessoais e
  organizacionais. Impor unicidade global de `(issuer, subject)` e no máximo uma
  identidade de cada provedor por conta. Testar e-mail presente sem indicação confiável
  de verificação e e-mail verificado sem promoção automática a endereço confirmado
  Zenvix nem associação automática à conta existente. Avaliar a confiança pelo
  provedor e pelas garantias disponíveis para aquela identidade, sem presumir
  equivalência. Confirmar que tokens de acesso/atualização não são persistidos quando
  desnecessários e que segredos OAuth não aparecem em logs/respostas.
- **Vínculo:** vincular exige sessão autenticada e reautenticação recente da conta
  existente; coincidência de e-mail não vincula contas. Desvincular exige
  reautenticação, outro método viável de acesso ou recuperação, e evento de auditoria.
  Testar que alteração e exclusão/desvinculação de identidade externa são auditadas.
- **Senha local:** adicionar senha posteriormente a uma conta exclusivamente externa
  pelo fluxo seguro; autenticação local continua sujeita a conta/identidade habilitadas,
  e-mail principal confirmado e credencial válida. Senha nunca é armazenada em texto
  puro; somente hash Argon2id. Testar mínimo de 12 caracteres, aceitação de espaços e
  frases-senha, bloqueio de senhas extremamente comuns/conhecidas por vazamentos e
  ausência de exigências artificiais de composição ou troca periódica sem motivo de
  segurança. Cadastro e alteração exigem confirmação da senha; alteração exige
  autenticação recente e notifica o endereço principal.
- **Abuso e enumeração:** respostas de falha de autenticação não revelam a existência
  de contas, e-mails ou identidades externas. Aplicar limitação progressiva de tentativas
  considerando conta, origem e sinais de abuso, sem depender exclusivamente de um
  identificador, e desafios adicionais adaptativos diante de sinais de automação abusiva.
  Senhas conhecidamente comprometidas ou extremamente comuns são rejeitadas no cadastro
  e na alteração. Bloqueios temporários não alteram automaticamente o estado permanente
  da conta; falhas de login, senha incorreta e esquecimento não suspendem nem encerram
  contas.
- **MFA:** exigir TOTP verificado para todos os administradores globais e para Owners
  e Admins empresariais; manter MFA opcional para clientes/profissionais. A autenticação
  Google/Microsoft não substitui automaticamente o MFA exigido pelo Zenvix. Exigir
  autenticação recente para ativar, desativar ou substituir MFA; oferecer códigos de
  recuperação de uso único. Rejeitar exercício de papel privilegiado sem MFA verificado
  e impedir a remoção do último método verificado enquanto esse papel permanecer ativo.
  Verificar autenticação recente e MFA quando aplicável nas ações críticas de suspensão,
  alteração de privilégios e transferência de propriedade.
- **Auditoria e notificações de segurança:** registrar alterações de MFA, ações
  administrativas relevantes e eventos de segurança sem guardar senhas, tokens ou
  códigos de recuperação. Notificar usuários sobre alterações importantes sem expor
  justificativas ou detalhes internos sensíveis; notificações não substituem auditoria.
- **Tokens/sessões:** distinguir tokens de verificação de e-mail (`purpose` próprio) e
  recuperação (`password_reset`). Ambos são aleatórios, armazenados somente como hash,
  de uso único e válidos por 30 minutos; expiração, consumo concorrente e invalidação
  devem ser testados. Reenvio de verificação invalida tokens anteriores ainda válidos
  para aquele endereço e não invalida tokens de recuperação. Novo pedido de recuperação
  invalida tokens anteriores ainda válidos daquela conta e não invalida tokens de
  verificação. Para recuperação, testar envio somente ao endereço principal confirmado
  associado à conta com credencial local; pedidos para e-mails confirmados não
  principais não enviam link. A resposta é idêntica para endereço existente/inexistente;
  rejeitar token expirado/usado/invalidado e testar consumo único sob concorrência,
  confirmação da nova senha e redefinição da credencial mais revogação de todas as
  sessões de forma consistente. Confirmar que contas exclusivamente externas são
  encaminhadas ao provedor e não recebem credencial local. Também testar idle timeout
  de 30 minutos, máximo absoluto de oito horas, listagem, revogação individual/global
  e revogações por troca de senha/suspensão da conta.
- **Notificação de senha:** após alteração ou redefinição de senha, enviar notificação
  ao endereço principal da conta; verificar que a notificação não expõe segredos e não
  substitui a revogação das sessões.
- **Recuperação excepcional:** confirmar que a falta de acesso a qualquer método de
  autenticação ou ao endereço principal confirmado não permite recuperação automática; há canal de
  solicitação ao suporte. Negar alteração de e-mail/senha com base somente em
  declarações do solicitante e exigir verificação de identidade anterior a qualquer
  alteração. Registrar todas as ações administrativas relacionadas em auditoria com
  responsável, conta afetada, ação, data e resultado, sem guardar credenciais, tokens ou
  materiais de verificação. Validar acesso restrito aos dados estritamente necessários;
  os procedimentos concretos só serão testados após definição técnica e operacional.
- **Empresas e configuração:** verificar que toda empresa é criada em `pending_setup`
  na mesma transação que estabelece a membership e a função Owner do criador; falha
  em qualquer parte não deixa empresa ou associação órfã. Confirmar que Owner consegue
  completar dados e convidar membros nesse estado, respeitando a matriz e validação
  server-side, e que o status/contexto não concede permissões.
- **Ativação e publicação empresarial:** configuração incompleta mantém `pending_setup`;
  cumprir os requisitos de ativação ainda a definir é necessário antes de `active` e
  da aparição pública. Cadastro e configuração concluída não ativam/publicam
  automaticamente. Busca nunca retorna empresa não ativada. Se verificação documental
  for obrigatória, testar que é independente e que sua aprovação não é presumida por
  criação, configuração ou ativação; validar separadamente seus efeitos conforme a
  política aprovada. Mudanças de estado relevantes, incluindo ativação, ficam
  registradas em auditoria com responsável, data e resultado.
- **Autorização empresarial:** conta participante em duas ou mais empresas tem
  funções/permissões independentes; cada requisição valida no servidor membership,
  função, permissões e empresa-alvo. Testar IDs/contextos adulterados e isolamento
  cruzado entre empresas. Confirmar que o contexto selecionado não concede autorização.
- **Permissões de Member:** validar acesso básico a informações da empresa, membros
  dentro dos limites de privacidade, serviços/portfólio e próprias atividades.
  Uma nova membership Member recebe as permissões básicas, mas nenhuma permissão
  adicional por padrão. Criação/edição de serviços e atualização de informações
  operacionais só são aceitas quando autorizadas. Permissões adicionais devem ser
  concedidas individualmente, explicitamente, registradas e limitadas à empresa
  correta; não devem valer em outra empresa. Verificar que Admin concede/revoga
  permissões operacionais dentro dos próprios poderes, não pode ampliar a própria
  autoridade, conceder a si permissões que não possui ou conceder poderes reservados ao
  Owner. Negar concessões feitas por Member para si ou terceiros e permissões que
  permitam gerenciar membros, funções/permissões, configurações administrativas,
  titularidade ou ciclo de vida empresarial reservado a Owner.
- **Funções e membros:** Owner pode convidar, adicionar somente após aceite, remover,
  suspender, reativar e mudar funções de Members/Admins conforme limites; somente Owner
  atribui/retira Admin e Member. Admin convida, remove, suspende e reativa Members, não
  altera Admin/Owner. Member não gerencia membros. Testar também a regra contra alterar
  titularidade ou remover/suspender a última membership Owner. Essas restrições de
  membership não substituem as regras de suspensão global da conta.
- **Autoridade Admin:** testar edição de informações operacionais, gerenciamento de
  serviços/portfólio, convites de Members, remoção somente de Members, concessão e
  revogação de permissões operacionais de Members e consulta à auditoria. Negar
  alteração dos próprios limites, autoconcessão de permissões não possuídas, concessão
  de poderes reservados ao Owner, transferência, remoção/substituição do Owner e
  exclusão definitiva da empresa. Confirmar que consulta à auditoria não permite
  editar ou excluir registros.
- **Autoridade e integridade do Owner:** confirmar que Owner pode executar todas as
  operações permitidas ao Admin, atribuir/retirar funções Admin e Member,
  conceder/revogar permissões operacionais, transferir propriedade e iniciar o fluxo
  de exclusão definitiva. Negar qualquer transferência que não deixe um novo Owner
  válido e ativo; impedir que a empresa fique sem Owner ativo. Verificar confirmação
  explícita e que exclusão não apaga automaticamente dados sujeitos a retenção ou
  obrigações legais. Auditar operações administrativas relevantes do Owner.
- **Suspensão global e Owner único:** permitir que administradores globais autorizados
  suspendam a conta do único Owner com justificativa não vazia, registro de estado
  anterior/novo, responsável e data, e revogação consistente de todas as sessões.
  Não transferir a propriedade automaticamente nem remover/suspender a membership;
  bloquear as operações administrativas da empresa até regularização. Confirmar que
  a suspensão global bloqueia autenticação por senha, Google e Microsoft, preserva os
  perfis, a empresa e os vínculos, e notifica o usuário sem expor detalhes sensíveis.
- **Convites:** Owner envia Admin/Member e pode cancelar/re-enviar qualquer convite;
  Admin envia somente Member e só cancela/re-envia os próprios; Member não envia.
  Aceitação explícita, validade de sete dias, recusa/expiração/cancelamento sem acesso,
  reenvio sem duplicata e invalidação do anterior em nova emissão. Concorrência de
  aceitação/revogação não pode criar memberships duplicadas nem aceitar convite vencido.
- **Suspensão de membership e saída:** suspensão de membership bloqueia imediatamente
  somente acesso empresarial, preserva a conta pessoal e registra responsável/
  justificativa/data. Testar reativação e auditoria; Admin e Member podem sair, e
  Owner único deve transferir antes. Testar separadamente suspensão global da conta e
  sua interação aprovada com a empresa cujo único Owner foi suspenso.
- **Transferência:** somente Owner inicia para Member ativo; aceite explícito;
  transferência atômica sem intervalo sem Owner; destinatário passa a Owner e antigo
  Owner a Admin; validar que o destinatário será um novo Owner válido antes de concluir;
  antigo Owner pode sair depois. Recusa/erro preserva a titularidade; registrar origem,
  destino, iniciador, resultado e auditoria.
- **Serviços da empresa:** Owner/Admin podem criar, editar, publicar, suspender e
  excluir; Member visualiza serviços e portfólio, e só cria/edita ou atualiza
  informações operacionais atribuídas quando autorizado. Verificar bloqueio de ações
  sem permissão e impedir que delegações ultrapassem poderes reservados a Owner/Admin.
- **Exclusão empresarial:** somente Owner pode iniciar o fluxo, com confirmação
  explícita; Admin/Member são negados. A solicitação não executa exclusão imediata;
  comprovar que o processo considera segurança, retenção de dados, serviços, membros e
  obrigações legais/pendentes, sem apagar automaticamente dados que devam ser
  preservados.
- **Membros e privacidade:** Owner/Admin acessam apenas dados de membros necessários à
  administração; Member vê somente nome/função dos colegas e dados necessários às
  atividades. Nenhum papel pode consultar credenciais, dados de autenticação ou dados
  pessoais privados de outros membros.
- **Auditoria empresarial:** ações de dados/configurações, convites/aceites/
  cancelamentos/expirações, entrada/saída/suspensão/reativação, funções/permissões,
  transferências, serviços e solicitações de exclusão registram responsável, ação,
  empresa, data e resultado (e motivo para suspensão). Owner vê todo o histórico;
  Admin vê todo o histórico operacional, inclusive ações de outros Admins; Member não
  vê histórico administrativo. Nenhum usuário pode editar/apagar os registros; testar
  ausência de segredos e dados sensíveis desnecessários.
- **Limite de membros:** permitir crescimento sem limite artificial no lançamento;
  testar que controles contra abuso de convites não impõem silenciosamente um limite de
  membros. Limites por plano são separados pela política de assinaturas.
- **Privacidade/exclusão:** acesso e correção autenticados, exportação sem dados de
  terceiros, solicitação acompanhada, retenção justificada, remoção/pseudonimização
  pessoal sem cascata para dados da empresa e tratamento do único proprietário.
- **Consentimento/auditoria/notificações:** validar que ciência/aceite e consentimento
  específico são registros distintos; versão e ação documental são preservadas;
  consentimento pode ser retirado; ator/ação/alvo administrativos são auditados; logs
  não expõem segredos; notificações não substituem auditoria.

## Decisões ainda pendentes de aprovação

As decisões abaixo não alteram as decisões de produto já aprovadas; detalham escolhas
operacionais, técnicas ou jurídicas ainda necessárias:

1. Catálogo detalhado de permissões operacionais adicionais delegáveis aos Members;
   as permissões básicas de Member, a responsabilidade do Admin de conceder/revogar
   permissões operacionais dentro da própria autoridade e os limites contra poderes
   reservados já estão aprovados e descritos na matriz.
2. Limites técnicos contra abuso de convites, sem limite artificial de membros no
   lançamento.
3. Política e prazo de retenção dos registros de auditoria.
4. Detalhes operacionais do fluxo de exclusão definitiva da empresa; está aprovado que
   somente Owner o inicia com confirmação explícita, respeitando segurança, retenção
   de dados e obrigações legais, sem apagar automaticamente dados que devam ser
   preservados. A execução permanece controlada.
5. Canais, entrega e regras técnicas de notificação para convites, transferências,
   suspensões e encerramentos. Já está aprovado informar o usuário sobre suspensão ou
   encerramento sem expor detalhes internos sensíveis.
6. Requisitos detalhados de ativação da empresa, incluindo dados necessários para
   concluir a configuração e transição para `active`; o estado inicial `pending_setup`
   e a não publicação automática já estão aprovados.
7. Se haverá verificação documental obrigatória, quais documentos/garantias serão
   aceitos, como será avaliada e quais efeitos terá sobre ativação e publicação.
8. Requisitos obrigatórios para ativação do perfil cliente.
9. Requisitos e critérios de publicação do perfil profissional.
10. Detalhes técnicos e operacionais da recuperação excepcional já aprovada: método(s)
    de verificação de identidade, responsáveis autorizados, controles de acesso,
    registro do caso, procedimento de alteração após verificação e prazos. Permanecem
    aprovados a ausência de recuperação automática quando não houver acesso a qualquer
    método de autenticação ou ao endereço principal confirmado, o canal de suporte, a proibição de
    alteração baseada somente em declarações e a auditoria de todas as ações
    administrativas. O fluxo padrão por link para contas com credencial local e
    recuperação externa diretamente no provedor também estão aprovados.
11. Detalhes operacionais do MFA: parâmetros/configuração do autenticador TOTP,
    representação e ciclo de vida dos códigos de recuperação, janela que define
    autenticação recente e fluxos para configuração/substituição/recuperação. Está
    aprovado que MFA é obrigatório para administradores globais e Owners/Admins
    empresariais, opcional para clientes/profissionais, que TOTP é o método principal,
    que os códigos de recuperação são de uso único e que alterações de MFA exigem
    autenticação recente.
12. Critérios técnicos para avaliar as garantias de e-mail de cada provedor e tipo de
    identidade (Google, Microsoft pessoal e Microsoft organizacional), e determinar
    quando uma evidência pode sustentar confirmação de `account_emails`. Está aprovado
    que claims do provedor não confirmam automaticamente e-mail Zenvix nem autorizam
    vinculação automática; não presumir garantias equivalentes entre provedores ou
    tipos de conta.
13. Prazos de validade de tokens de ação ainda não aprovados. Estão aprovadas a validade
    de 30 minutos e uso único do token de verificação de e-mail e do token de recuperação
    de senha, assim como as respectivas regras distintas de reenvio/invalidação.
14. Serviço de entrega de e-mail e notificações em geral.
15. Prazos de retenção e política de backups para dados não abrangidos pela política
    específica de auditoria.
16. Quaisquer metadados adicionais de sessões exibidos ao usuário além de navegador,
    sistema operacional, data de criação e última atividade, que já estão aprovados.
17. Prazos operacionais de atendimento às solicitações LGPD.
18. Detalhes operacionais ainda não especificados: entidade/transições, limites e
    progressão da limitação de tentativas, sinais de abuso considerados, desafios
    adaptativos e regras/eventos de segurança que acionam o bloqueio temporário;
    política própria de liberação desse bloqueio; procedimento para regularizar empresa
    cujo único Owner teve a conta suspensa; procedimento administrativo específico para
    eventual reversão de uma conta `closed`; e tradução dos administradores globais
    autorizados em permissões técnicas. Essas pendências não alteram as regras
    aprovadas: proteção progressiva considera conta, origem e sinais de abuso sem
    depender de um único identificador; bloqueios temporários não alteram o estado da
    conta; a suspensão global do único Owner não é
    impedida, não transfere propriedade automaticamente e bloqueia as operações
    administrativas da empresa até regularização. As regras de produto para `active`,
    `suspended` e `closed`, responsáveis autorizados para suspensão/reativação/
    encerramento, requisitos de justificativa e auditoria, revogação das sessões em
    suspensão, início de contas novas em `active` e proibição de encerramento automático
    estão aprovados. `status` é obrigatório, sem valor padrão no banco, e a aplicação
    atribui `active` explicitamente na criação.
19. Detalhes operacionais do fluxo seguro para adicionar uma credencial local a uma
    conta existente que utiliza somente provedores externos. Está aprovado que senha
    local é opcional, pode ser adicionada posteriormente e será armazenada somente
    como hash Argon2id; não presumir etapas adicionais ainda não definidas.

## Estado da implementação

**Existente:** monólito Flask com application factory; extensões SQLAlchemy,
Flask-Migrate e Flask-Login inicializadas; rotas `/` e `/health`; página pública e
`GET /buscar` com validação e estado sem resultados reais; configuração de cookie
`HttpOnly`, `SameSite=Lax`, `Secure` em produção e duração máxima configurada em oito
horas. A aplicação ainda não consulta o catálogo nem cria tabelas nesta etapa.

**Fundação técnica implementada nesta etapa:** serviço de cadastro local que cria
conta ativa, endereço pendente, identidade local inativa, credencial Argon2id e token
de verificação armazenado somente como hash, com validade de 30 minutos e transação
atômica. O token bruto é devolvido à camada chamadora para futura entrega; nenhum
envio ou registro de segredo em log é realizado.

**Futuro, ainda não implementado:** rotas e telas de cadastro, entrega e confirmação
de e-mail, autenticação e autorização, perfis, empresas, memberships, convites,
painel/contextos, OIDC, alteração de e-mail, recuperação, MFA, timeout de inatividade
de 30 minutos, gestão/revogação de sessões, consentimentos, solicitações LGPD,
auditoria, notificações e exclusão controlada.

O documento é uma especificação para revisão final; não implica alteração de código,
criação de estrutura no banco ou execução de migrações.

## Interface compartilhada atual

Templates ficam em `app/templates`. O template `base.html` define o cabeçalho, a logo
com destino para a página inicial e o favicon. CSS fica em `app/static/css`; imagens
ficam em `app/static/images`; a identidade visual fica em `app/static/images/brand`.
