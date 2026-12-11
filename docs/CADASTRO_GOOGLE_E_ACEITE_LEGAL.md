# Cadastro Google e aceite legal

## Comportamento implementado

- O cadastro tradicional continua disponível e exige aceite explícito dos dois documentos.
- O botão Google inicia o fluxo OIDC existente. Contas com vínculo `issuer + subject` fazem login normalmente.
- Para identidade Google nova, o callback exige e-mail e nome presentes e `email_verified=true`. O perfil complementar não é guardado no cookie: fica cifrado na transação OIDC de uso único.
- Uma conta local com o mesmo e-mail não é vinculada automaticamente. A pessoa deve entrar pela conta existente e vincular Google pela área autenticada.
- O cadastro Google exige uma senha local de contingência enquanto o produto não tem recuperação independente do provedor.
- Cliente novo fica Ativo; profissional e empresa permanecem Pendentes e precisam dos documentos de comprovação. Os campos atuais do modelo e as regras do cadastro são mantidos.
- `legal_acceptances` registra usuário, versões dos Termos e da Política, horário UTC, IP e agente do navegador, na mesma transação da criação de conta e vínculo.

## Configuração e teste local Google

1. Em Google Cloud, crie credenciais OAuth para um cliente Web de desenvolvimento e cadastre exatamente `http://localhost:5000/auth/oidc/google/callback` como URI de redirecionamento.
2. Gere uma chave Fernet local sem exibi-la no terminal: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Guarde-a fora do repositório.
3. No ambiente do processo local, configure `APP_ENV=development`, `OIDC_ENABLED=true`, `GOOGLE_OIDC_CLIENT_ID`, `GOOGLE_OIDC_CLIENT_SECRET`, `OIDC_PUBLIC_BASE_URL=http://localhost:5000` e `OIDC_TRANSACTION_ENCRYPTION_KEY` com a chave gerada. Não use credenciais de produção.
4. Inicie a aplicação local com `python app.py` e abra `http://localhost:5000/cadastro`.
5. Escolha **Continuar com Google**, autorize uma conta de teste e complete tipo de conta, telefone, estado, senha local e aceite dos documentos. Para cliente, o cadastro deve abrir o dashboard; profissional/empresa devem receber confirmação de análise pendente.
6. Repita com a mesma conta Google para verificar login; teste também um e-mail Google igual a uma conta local e confirme que não há vinculação automática.

O teste real com o provedor depende das credenciais Google e do URI cadastrado. Os testes automatizados usam banco SQLite isolado e mocks; não acessam a conta Google nem o banco local de desenvolvimento.

## Pendências

Os documentos publicados descrevem o funcionamento verificado no código e mantêm explícitos os dados operacionais que ainda precisam de confirmação pelo responsável do serviço, incluindo retenção, fornecedores e eventuais transferências internacionais. O texto não afirma conformidade jurídica. A base legal aplicável a cada finalidade, o canal de direitos do titular e a versão final dos documentos precisam de validação do responsável antes de publicação como política jurídica definitiva. O cadastro OIDC Microsoft segue disponível para login/vínculo, sem onboarding novo neste fluxo.
