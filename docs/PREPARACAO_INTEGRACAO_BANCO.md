# Preparação para a integração com o banco de dados oficial

> **Situação:** o DER, o modelo lógico, o dicionário de dados, os scripts SQL e o `CONTRATO_BANCO_DE_DADOS.md` **ainda não foram entregues** pelo responsável pelo banco. Este documento descreve como a aplicação está preparada para recebê-los. Nada aqui define tabelas, colunas, chaves ou relacionamentos oficiais.

## 1. Situação atual da arquitetura

```
React (frontend) ──HTTP/JSON──▶ FastAPI (backend) ──SQLAlchemy/PyMySQL──▶ MySQL
```

- O frontend nunca acessa o MySQL. Toda leitura e escrita passa pela API (`/api`).
- O backend está organizado em camadas: `routes → services → repositories → models`.
- O banco usado hoje em desenvolvimento e nos testes é o **schema provisório** `database/init.sql`. Ele foi criado só para o protótipo e **não é o banco oficial**, e os dados de demonstração são marcados como `[FICTÍCIO]`.
- As funcionalidades RF01 a RF09 estão implementadas **no protótipo** sobre o schema provisório. Nenhuma delas é considerada concluída antes da integração.

## 2. Estrutura preparada para a conexão MySQL

| Camada (`backend/app/`) | Papel na integração | O que muda quando o banco oficial chegar |
|---|---|---|
| `config/settings.py` | Lê a conexão de variáveis de ambiente e monta a URL do driver | Nada (só os valores do `.env`) |
| `core/database.py` | Engine e sessões SQLAlchemy (`pool_pre_ping`, `pool_recycle`) | Ajustes de pool conforme o ambiente OCI |
| `models/` | Mapeamento ORM, **isolado por domínio** (hoje do schema provisório) | **Principal ponto de mudança:** nomes de tabelas, colunas, tipos e chaves do DER oficial |
| `repositories/` | Consultas reutilizáveis (buscar, listar, bloquear com `FOR UPDATE`) | Consultas adaptadas a views/procedures oficiais, se houver |
| `services/` | Regras de negócio, transações, concorrência e cadeia de HASH | Ajustes pontuais se o banco assumir regras (triggers e procedures) |
| `routes/` | Contrato HTTP com o frontend | Nenhuma mudança esperada |
| `core/erros.py` + handlers em `main.py` | Tradução de erros para HTTP | Mapear códigos de erro das triggers e procedures oficiais |
| `core/hashing.py`, `services/ledger.py` | Auditoria por HASH em código (**padrão provisório**) | Algoritmo, campos e formato acordados com o responsável |

Tratamento de falhas do banco, já implementado:

| Situação | Resposta da API |
|---|---|
| Trigger com `SIGNAL SQLSTATE '45000'` (erro 1644) | `409` `REGISTRO_IMUTAVEL` |
| Violação de unicidade em venda (`IntegrityError`) | `409` `VENDA_DUPLICADA` |
| Banco fora do ar / conexão perdida (erros 2002, 2003, 2005, 2006, 2013, 2055) | `503` `BANCO_INDISPONIVEL` |
| Outros erros de banco | `500` `ERRO_BANCO` (detalhe só no log) |
| `GET /health` | Informa se o banco responde (`"banco": "ok"` ou `"indisponivel"`) |

## 3. Configurações necessárias para conexão

| Variável | Uso | Observação |
|---|---|---|
| `APP_ENV` | `development` ou `production` | Em `production`, a API recusa segredos e senhas padrão |
| `SECRET_KEY` | Assinatura dos tokens JWT | No mínimo 32 caracteres fora de `development` |
| `DATABASE_HOST` / `DATABASE_PORT` | Endereço do MySQL | Na OCI, IP privado na mesma VCN |
| `DATABASE_NAME` | Nome do schema | Definido pelo responsável pelo banco |
| `DATABASE_USER` / `DATABASE_PASSWORD` | Usuário **de aplicação** | `root` é recusado pela API; privilégios mínimos |

Os valores ficam no `.env` local (ignorado pelo Git) ou nas variáveis do ambiente de implantação. Veja `.env.example`.

## 4. Funcionalidades que podem avançar sem o banco

- Interface (telas, navegação por perfil, responsividade) e dashboard, apoiados em dados **fictícios** identificados.
- Autenticação JWT, controle de tentativas de login e autorização por perfil no backend.
- Padronização de erros, validação de entrada (Pydantic) e cabeçalhos de segurança.
- Observabilidade da API: logs estruturados, tempo de resposta e métricas (regra 13), na parte que cabe à aplicação.
- Preparação para indisponibilidade do banco: respostas 503 e verificação de reconexão (regra 12).
- Docker e preparação da API para a OCI (sem implantar).
- Testes de integração e segurança sobre o schema provisório, para servir de rede de proteção.

## 5. Funcionalidades que dependem do banco

| Funcionalidade | Depende de |
|---|---|
| RF01 Usuários e perfis | Tabela de usuários, forma de armazenar o perfil e regras de unicidade de e-mail |
| RF02 Projetos | Estrutura de projetos e se haverá **validação de projeto** (hoje só os créditos são validados) |
| RF03 Geração de créditos | Estrutura de créditos, formato do código serial e unidade (crédito × tCO₂e) |
| RF04 Transações | Estrutura de transações e campos financeiros |
| RF05 Validação | Estrutura de validação/pareceres e restrição de validação única |
| RF06 Venda única | Restrição de unicidade ou procedure oficial que impede a venda duplicada |
| RF07 Auditoria por HASH | Tabela/campos de HASH, algoritmo, campos de entrada, formato e encadeamento |
| RF08 Relatórios de CO₂ | Critério oficial de CO₂ evitado e views de relatório, se houver |
| RF09 Dashboard | Views ou consultas agregadas oficiais |
| RNF01 Imutabilidade | Triggers oficiais e mensagens/códigos de erro |
| RNF03 OCI | Endereço, rede e credenciais do MySQL na OCI |
| RNF04 Backup e recuperação | Estratégia de backup e procedimento de validação após recuperação |
| RNF05 Monitoramento | Informações de desempenho das consultas fornecidas pelo responsável |

## 6. Informações que precisamos receber do responsável pelo banco

1. **DER e modelo lógico** (normalizado até a 3FN).
2. **Dicionário de dados:** tabelas, colunas, tipos, tamanhos, nulidade, valores padrão e domínios (enums e status).
3. **Scripts SQL** de criação, na ordem de execução.
4. **Chaves e restrições:** primárias, estrangeiras, únicas e checks, em especial a que impede a venda duplicada.
5. **Triggers:** quais registros são imutáveis, em quais operações, e o `SQLSTATE` e a mensagem de erro de cada uma.
6. **Views e procedures:** nome, parâmetros, retorno e quais operações devem obrigatoriamente usá-las.
7. **HASH:** algoritmo, campos e ordem de serialização, formato (hex/base64), encadeamento e onde o HASH é armazenado.
8. **Transações e concorrência:** nível de isolamento esperado e se o bloqueio fica na aplicação (`FOR UPDATE`) ou em procedure.
9. **Usuário de aplicação e privilégios** (`SELECT`, `INSERT`, `UPDATE`, `EXECUTE`…), sem `root`.
10. **Charset e collation**, fuso horário das datas e precisão decimal de toneladas e valores.
11. **Ambiente na OCI:** host, porta, nome do schema, rede/VCN e TLS.
12. **Backup e recuperação:** periodicidade, procedimento e como validar a aplicação após uma restauração.
13. **Monitoramento:** quais métricas de consulta serão disponibilizadas e em que formato.
14. **Dados iniciais:** se haverá carga inicial (usuário administrador, domínios) e como ela será feita.
15. **`CONTRATO_BANCO_DE_DADOS.md`** consolidando os itens acima.

## 7. Etapas previstas para a integração futura

1. Receber os documentos do item 6 e registrar a versão recebida.
2. Elaborar o `MAPEAMENTO_INTEGRACAO.md`: funcionalidade → tabelas, colunas, views, procedures, transações e campos de HASH, com as incompatibilidades encontradas.
3. Alinhar as incompatibilidades com o responsável pelo banco (regra 17) e obter a aprovação do mapeamento.
4. Ajustar `models/` e `repositories/` à estrutura oficial, sem criar estruturas próprias.
5. Ajustar `core/hashing.py` ao padrão de HASH acordado.
6. Mapear os erros das triggers e procedures oficiais em `core/erros.py` e nos handlers.
7. Executar a suíte de testes contra uma cópia do banco oficial e rever os testes ligados ao schema provisório.
8. Substituir os dados fictícios por dados reais e remover o seed e o aviso de demonstração.
9. Retirar `database/init.sql` provisório do fluxo de desenvolvimento, após autorização.
10. Conectar a API ao MySQL da OCI com usuário de aplicação, validar o `/health` e a reconexão, e só então implantar.
