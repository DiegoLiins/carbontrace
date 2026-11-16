# Autenticação e permissões

Como a API identifica o usuário e decide o que cada perfil pode fazer. Tudo é verificado no backend; a interface só esconde botões.

## Perfis

Os perfis vêm da tabela `perfil` do banco oficial (`usuario.id_perfil`). A aplicação usa cinco:

| Perfil | Quem é | Como é criado |
|---|---|---|
| `ADMINISTRADOR` | Gestão da plataforma | Somente por outro administrador (o primeiro é criado na inicialização a partir de `ADMIN_EMAIL`/`ADMIN_SENHA`) |
| `VENDEDOR` | Empresa dona de projetos e créditos | Autocadastro (empresa nasce `PENDENTE`) ou administrador |
| `COMPRADOR` | Empresa que compra créditos | Autocadastro (empresa nasce `PENDENTE`) ou administrador |
| `AUDITOR` | Aprova ou reprova transações | Somente administrador |
| `CERTIFICADORA` | Avalia projetos e monitoramentos (ligado por `usuario.id_certificadora`) | Somente administrador |

O quinto perfil (`CERTIFICADORA`) foi uma decisão aprovada na integração com o banco oficial.

## Cadastro e login

1. `POST /api/auth/registrar` aceita apenas `VENDEDOR` ou `COMPRADOR`. Campos extras (`id_perfil`, `id_certificadora`, `status` da empresa) são ignorados; a empresa sempre nasce `PENDENTE`.
2. A senha passa pela política de força e é gravada com **bcrypt** (`usuario.senha_hash`). Nunca é registrada em texto puro nem nos logs.
3. `POST /api/auth/login` confere e-mail e senha (tempo constante mesmo quando o e-mail não existe), aplica limite de tentativas e grava `LOGIN` ou `LOGIN_FALHA` em `log_auditoria`.
4. O token JWT (HS256, algoritmo fixo) traz `sub` (id do usuário), `sid` (id do registro `LOGIN` em `log_auditoria`), `iat` e `exp`. Os três `sub`, `sid` e `exp` são obrigatórios.

## Identidade do usuário (`usuario_atual`)

A cada requisição autenticada, `app/auth/deps.py`:

1. valida assinatura, algoritmo e expiração do token;
2. carrega o usuário do banco: se não existir ou estiver inativo → 401;
3. confere se houve `LOGOUT` posterior ao `sid` do token → 401 `SESSAO_ENCERRADA`;
4. usa o **perfil do banco**, nunca o do token. Mudar o perfil ou desativar o usuário vale na requisição seguinte.

`GET /api/auth/me` devolve esse usuário.

## Logout

`POST /api/auth/logout` grava `LOGOUT` em `log_auditoria`. Como os ids de `log_auditoria` só crescem, todo token com `sid` menor que esse registro passa a ser recusado. Na prática, o logout encerra a sessão em todos os aparelhos daquele usuário; um novo login gera um `sid` maior e volta a funcionar. Não foi criada nenhuma tabela ou coluna.

## Matriz de permissões

Legenda: ✔ permitido, — negado (403). Sem token, todas as rotas abaixo respondem 401.

| Área | Rota | ADM | VEN | COM | AUD | CER |
|---|---|---|---|---|---|---|
| Identidade, dashboard, relatórios | `GET /auth/me`, `/dashboard`, `/relatorios/co2` | ✔ | ✔ | ✔ | ✔ | ✔ |
| Consultas gerais | `GET /projetos`, `/creditos`, `/creditos/{id}/resumo`, `/creditos/{id}/movimentacoes` (transações filtradas por empresa), `/ofertas`, `/certificadoras`, `/metodologias`, `/empresas/ativas` | ✔ | ✔ | ✔ | ✔ | ✔ |
| Usuários | `GET/POST /usuarios`, `PATCH /usuarios/{id}` | ✔ | — | — | — | — |
| Empresas | `GET /empresas` | ✔ | — | — | ✔ | — |
| Empresas | `POST /empresas` | ✔ | — | — | — | — |
| Empresas | `PATCH /empresas/{id}` (só a própria; `status` só o administrador) | ✔ | ✔ | ✔ | — | — |
| Cadastros | `POST/PATCH /certificadoras`, `/metodologias` | ✔ | — | — | — | — |
| Carteiras | `GET /creditos/{id}/carteiras`, `/empresas/{id}/carteira` | ✔ | — | — | ✔ | — |
| Carteiras | `GET /carteira`, `/ofertas/minhas` | — | ✔ | ✔ | — | — |
| Créditos | `POST /creditos/{id}/cancelar` | ✔ | — | — | — | — |
| Anúncios | `POST /ofertas` (só quem tem o crédito validado em carteira) | — | ✔ | — | — | — |
| Anúncios | `POST /ofertas/{id}/cancelar` (dono do anúncio) | ✔ | ✔ | — | — | — |
| Projetos | `POST /projetos` | — | ✔ | — | — | — |
| Projetos | `GET /projetos/{id}/historico` (linha do tempo a partir do `log_auditoria`) | ✔ | ✔ | ✔ | ✔ | ✔ |
| Projetos | `GET /projetos/{id}/responsaveis`, troca de `id_usuario_responsavel` no `PATCH` (empresa responsável) | ✔ | ✔ | — | — | — |
| Projetos | `PATCH /projetos/{id}`, enviar, monitoramentos, evidências (empresa responsável) | ✔ | ✔ | — | — | — |
| Projetos | `POST /projetos/{id}/situacao` | ✔ | — | — | — | — |
| Certificação | `POST /projetos/{id}/certificacao`, `/monitoramentos/{id}/decisao`, `GET /monitoramentos/para-certificar` (só a certificadora designada) | — | — | — | — | ✔ |
| Transações | `POST /transacoes/compras`, `/transferencias` | — | ✔ | ✔ | — | — |
| Transações | `POST /transacoes/{id}/cancelar` (quem pediu) | ✔ | ✔ | ✔ | — | — |
| Auditoria | `POST /transacoes/{id}/auditoria` | — | — | — | ✔ | — |
| Validação de créditos (decidir) | `POST /creditos/{id}/validacao` | — | — | — | ✔ | — |
| Validação de créditos (consultar) | `GET /validacoes/pendentes`, `GET /validacoes` | ✔ | — | — | ✔ | — |
| Decisões de um crédito | `GET /creditos/{id}/validacoes` | ✔ | empresa emissora | empresa emissora | ✔ | — |
| Ledger e logs | `GET /ledger`, `POST /ledger/verificar`, `GET /ledger/auditorias`, `GET /logs` (`GET /monitoramento`: só Administrador) | ✔ | — | — | ✔ | — |
| Saúde | `GET /health/banco` | ✔ | — | — | — | — |

**Visibilidade de projetos** (vale para `GET /projetos`, detalhe, monitoramentos, evidências, histórico e `/relatorios/co2`):

| Perfil | Vê |
|---|---|
| Administrador, Auditor | Todos os projetos |
| Vendedor, Comprador | Os da própria empresa + os `APROVADO`/`SUSPENSO` de todas |
| Certificadora | Os designados a ela + os `APROVADO`/`SUSPENSO` |

Projeto fora da visão do usuário responde `404`, sem revelar que existe. O dashboard mostra apenas totais agregados.

Além do perfil, os serviços conferem a **posse** do registro: uma empresa só altera os próprios projetos, anúncios e transações, e uma certificadora só avalia os projetos designados a ela.

## Proteções contra escalonamento de privilégio

| Tentativa | Resultado |
|---|---|
| Autocadastro com perfil `ADMINISTRADOR`, `AUDITOR` ou `CERTIFICADORA` | 403 |
| Enviar `id_perfil`, `id_certificadora` ou `status` da empresa no autocadastro | Ignorado |
| Usuário comum alterar o próprio perfil (`PATCH /usuarios/{id}`) | 403 |
| Membro da empresa alterar o `status` da própria empresa | 403 |
| Token com `"perfil": "ADMINISTRADOR"` | Ignorado (perfil vem do banco) |
| Token assinado com outra chave, sem `sid` ou com `alg=none` | 401 |
| Administrador remover o próprio perfil ou se desativar | 400 |

## Testes

`backend/tests/test_perfis.py` percorre a matriz acima: para cada rota, os perfis negados recebem 403, os permitidos não recebem 401/403 e a chamada sem token recebe 401. Também cobre o logout e as tentativas de escalonamento. `backend/tests/test_auth_seguranca.py` cobre cadastro, política de senha, limite de tentativas e usuário desativado.


## Validação de créditos (Prompt 08)

- O crédito emitido pela certificadora nasce com todo o saldo em `carteira_credito.quantidade_bloqueada`. Saldo bloqueado não pode ser anunciado nem transferido (`CREDITO_NAO_VALIDADO`).
- Só o perfil Auditor decide, sempre com justificativa (10 a 2000 caracteres). O Administrador apenas consulta.
- Aprovar move o saldo para `quantidade_disponivel`. Reprovar zera o bloqueio e cancela o crédito (`status = CANCELADO`).
- Um auditor vinculado à empresa do projeto é recusado (`CONFLITO_DE_INTERESSE`). Projeto suspenso não tem crédito aprovado (`PROJETO_NAO_APROVADO`).
- Cada crédito recebe uma única decisão (a segunda responde 409 `VALIDACAO_ENCERRADA`). A decisão é gravada em `log_auditoria` (`APROVAR_CREDITO` / `REPROVAR_CREDITO`, com justificativa, quantidade, projeto e código de rastreabilidade); os triggers do banco impedem alterar ou apagar esse registro.
