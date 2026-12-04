# CarbonTrace

*Rastreabilidade e Auditoria de Créditos de Carbono*

Projeto da A3 de Banco de Dados. A ideia é ter um sistema onde dá para acompanhar um crédito de carbono do começo ao fim: o projeto ambiental é cadastrado, passa pela certificadora, gera créditos, o auditor valida, e depois esses créditos podem ser vendidos para outra empresa. Cada compra fica registrada em um histórico com HASH encadeado e o banco não deixa apagar nem alterar as transações já fechadas.

*Grupo:* Diego Santana Lins e Gustavo Amorim Cerqueira

## Links

| O quê | Link |
|---|---|
| Site | https://carbontrace-m04h.onrender.com |
| API (health check) | https://carbontrace-api-flqf.onrender.com/api/health |
| Repositório | https://github.com/DiegoLiins/carbontrace |

O site e a API estão no plano gratuito do Render. Se ficarem um tempo sem acesso, o primeiro carregamento pode demorar cerca de 1 minuto.

## O que o sistema faz

- Cadastro de usuários, empresas e certificadoras, com 5 perfis de acesso.
- Cadastro de projetos ambientais e monitoramentos (com registros de emissão e evidências).
- Certificação dos projetos e geração de créditos em tCO₂e.
- Validação dos créditos pelo Auditor.
- *Marketplace:* o vendedor anuncia parte do saldo com preço por tCO₂e e o comprador faz o pedido.
- Aprovação das compras pelo Auditor. O saldo só muda de carteira quando a compra é aprovada.
- Histórico com HASH SHA-256 encadeado (ledger) e tela para verificar a integridade.
- Relatórios de CO₂ com filtros e exportação em CSV.
- Painel (dashboard) diferente para cada perfil.

Não tem pagamento de verdade (cartão, Pix etc.). A compra é só o registro da negociação.

## Perfis

| Perfil | O que pode fazer |
|---|---|
| Administrador | Aprova empresas, gerencia usuários e vê tudo |
| Vendedor | Cadastra projetos e monitoramentos, anuncia créditos no Marketplace |
| Comprador | Compra créditos e acompanha as compras e os comprovantes |
| Certificadora | Aprova ou rejeita projetos e monitoramentos |
| Auditor | Valida créditos, aprova ou reprova compras e verifica o HASH |

## Tecnologias

- *Frontend:* React, TypeScript, Vite, Tailwind CSS e Recharts
- *Backend:* Python, FastAPI, SQLAlchemy, PyMySQL, Pydantic, JWT e bcrypt
- *Banco:* MySQL 8
- *Hospedagem:* Render (site e API) e Aiven (MySQL, com conexão TLS)


Navegador → Frontend (React, Render) → API (FastAPI, Render) → MySQL (Aiven)


O frontend nunca acessa o banco direto. Tudo passa pela API.

## Banco de dados

O modelo tem *20 tabelas*, separadas em quatro partes:

| Parte | Tabelas |
|---|---|
| Pessoas e organizações | perfil, usuario, empresa, certificadora, endereco, telefone |
| Projetos e monitoramento | projeto, metodologia, projeto_metodologia, monitoramento, registro_emissao, evidencia |
| Créditos e mercado | credito, carteira_credito, oferta, transacao, item_transacao |
| Auditoria | auditoria_transacao, historico_ledger, log_auditoria |

Os scripts ficam em [database/oficial/](database/oficial/):

| Arquivo | Para que serve |
|---|---|
| carbontrace.sql | Script original do banco (19 tabelas), mantido sem alteração |
| 01_schema_consolidado.sql | Mesmo modelo do original, organizado para rodar de uma vez |
| 02_ajustes_aplicacao.sql | O que acrescentamos depois: tabela oferta, perfil CERTIFICADORA, usuario.id_certificadora, transacao.id_oferta, item_transacao.preco_unitario e 10 triggers |

As 10 triggers impedem DELETE e UPDATE em transacao, item_transacao, auditoria_transacao, historico_ledger e log_auditoria. A única exceção é a transacao, que pode mudar de status enquanto está PENDENTE.

O HASH de cada registro do ledger é SHA-256(hash_anterior + dados do registro em JSON). Se alguém mexer em um registro antigo direto no banco, a verificação acusa onde a cadeia quebrou.

## Dados de demonstração

Os dados carregados no site são *fictícios*, feitos só para a apresentação. Os nomes das empresas desenvolvedoras foram tirados da base pública [Voluntary Registry Offsets Database](https://gspp.berkeley.edu/berkeley-carbon-trading-project/offsets-database), do Berkeley Carbon Trading Project, mas os CNPJs, valores e projetos são de exemplo.

Contas para testar (senha Demo@1234):

| Perfil | E-mail |
|---|---|
| Vendedor | vendedor@demo.com |
| Vendedor 2 | vendedor2@demo.com |
| Comprador | comprador@demo.com |
| Auditor | auditor@demo.com |
| Certificadora | certificadora@demo.com |

A conta de Administrador do site publicado está no relatório do trabalho.

## Como rodar no computador

Precisa de Git, Docker, Python 3.10+ e Node 20+.

bash
git clone https://github.com/DiegoLiins/carbontrace.git
cd carbontrace
cp .env.example .env


### Com Docker (mais fácil)

bash
docker compose up -d --build
docker compose exec backend python -m app.seed   # dados de demonstração (opcional)
docker compose exec backend python -m app.importar_projetos   # 47 projetos do Brasil (Berkeley), após o seed


- Site: http://localhost:8080
- API: http://localhost:8000/api/docs
- Administrador local: admin@carbontrace.com / Admin@12345

O MySQL do Docker já roda os scripts 01 e 02 na primeira vez. Se o banco local for de uma versão antiga, use docker compose down -v antes (isso apaga os dados locais).

### Sem Docker (modo desenvolvimento)

bash
docker compose up -d mysql

# API
cd backend
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload    # http://localhost:8000

# Site (em outro terminal)
cd frontend
npm install
npm run dev                      # http://localhost:5173


As variáveis de ambiente estão explicadas no [.env.example](.env.example). O arquivo .env não vai para o GitHub.

## Testes

bash
# Backend (usa um MySQL de teste, criado e apagado pelos próprios testes)
cd backend
TEST_ADMIN_DATABASE_URL=mysql+pymysql://root:root@localhost:3306/mysql .venv/bin/pytest -q

# Frontend
cd frontend
npm run lint
npm run build


O GitHub Actions roda esses testes a cada push na main. Os resultados estão em [docs/RELATORIO_TESTES.md](docs/RELATORIO_TESTES.md).

## Estrutura das pastas

| Pasta | Conteúdo |
|---|---|
| frontend/ | Site em React |
| backend/ | API em FastAPI e testes (backend/tests/) |
| database/ | Scripts SQL e imagens do DER |
| docs/ | Documentação técnica, testes, segurança e monitoramento |
| tests/ | Teste rápido do ambiente Docker (smoke.sh) |

## O que ficou de fora

- Pagamento real das compras.
- Validação geoespacial das áreas dos projetos.
- Registro do consentimento das comunidades (CLPI).
- Teste de restauração de backup. O Aiven faz backup automático, mas não chegamos a restaurar um.
- No começo o plano era usar a Oracle Cloud (o docker-compose.oci.yml e o docs/deploy-oci.md são dessa fase), mas a hospedagem final ficou no Render com o banco no Aiven.

## Documentação

- [Documentação técnica](docs/DOCUMENTACAO_TECNICA.md)
- [Arquitetura](docs/arquitetura.md)
- [API](docs/api.md)
- [Autenticação e permissões](docs/AUTENTICACAO_PERMISSOES.md)
- [Critérios de cálculo de CO₂](docs/criterios-co2.md)
- [Operação e monitoramento](docs/OPERACAO_MONITORAMENTO.md)
- [Banco de dados](database/README.md)

## Acesso de avaliador (simpósio)

Com `LOGIN_AVALIADOR=true` na API, a tela de login ganha o botão "Entrar como avaliador": o avaliador digita o login
`nome.sobrenome` (o domínio `AVALIADOR_DOMINIO`, padrão `carbontrace.com.br`, é fixo) e uma senha (mínimo de 4
caracteres). Um login já usado com outra senha é recusado (409 `LOGIN_EM_USO`), então dois avaliadores nunca dividem a
mesma conta; basta acrescentar um número (`ana.silva2`). No primeiro acesso, `POST /api/auth/avaliador` cria um usuário Comprador na
empresa compradora fictícia compartilhada (`AVALIADOR_CNPJ_EMPRESA`, criada ativa se não existir) e devolve um JWT
normal; nos acessos seguintes, o mesmo e-mail e senha fazem o login normal. Os demais perfis continuam só com as contas
cadastradas. Limite: `AVALIADOR_MAX_POR_IP` contas novas por `AVALIADOR_JANELA_SEGUNDOS` (padrão 60 a cada 600 s).
Desligue depois do evento (`LOGIN_AVALIADOR=false`).

### Recursos para o simpósio

- **Status ao vivo:** o comprovante, Minhas compras e a fila da Auditoria se atualizam sozinhos a cada 4 a 5 segundos.
- **Certificado de compensação** (`/minhas-compras/:id/certificado`): disponível para compras concluídas, com QR Code.
- **Verificação pública** (`/verificar/:hash`, `GET /api/verificar/{hash}`): sem login, recalcula o HASH do ledger e mostra só dados da transação, sem dados pessoais.
- **Painel do simpósio** (`/painel`, `GET /api/painel/simposio`): tela para telão (Administrador e Auditor) com os totais das compras dos avaliadores, as últimas compras, a fila do Auditor e um QR Code para o login.
