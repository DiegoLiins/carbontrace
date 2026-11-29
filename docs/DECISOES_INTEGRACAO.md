# Decisões da integração com o banco oficial

Respostas do Diego (15/11/2026) às pendências P1–P7 do [mapeamento](MAPEAMENTO_INTEGRACAO.md) e as regras que o backend segue a partir delas.

## Respostas

| Pendência | Decisão |
|---|---|
| P4 — preço e anúncios | Autorizado criar anúncio com preço: tabela `oferta`, `item_transacao.preco_unitario` e `transacao.id_oferta` (`database/oficial/02_ajustes_aplicacao.sql`). |
| P3 — certificadora | A certificadora faz login. Perfil `CERTIFICADORA` + `usuario.id_certificadora` (a tabela `certificadora` continua separada). |
| P5 — auditoria | A compra só é concluída depois de aprovada pelo auditor. |
| P5 — reserva | O saldo só é movimentado na conclusão (não há reserva; `quantidade_bloqueada` fica 0). |
| P2 — triggers | Triggers impedem apagar transações, itens, auditorias, ledger e log; ledger, log, itens e auditorias também não podem ser alterados; transação concluída/cancelada não muda. SQLSTATE `45000` → API 409 `REGISTRO_IMUTAVEL`. |
| P1 — HASH | SHA-256 (detalhes abaixo). |
| P9 — script | Corrigido em `database/oficial/01_schema_consolidado.sql` (o original fica intacto). |

## Regras adotadas pelo backend

- **Empresas:** autocadastro de Vendedor/Comprador cria a empresa com status `PENDENTE`; o administrador ativa. Só empresa `ATIVA` cadastra projeto, anuncia ou compra.
- **Projeto:** `EM_ANALISE` (editável) → `AGUARDANDO_CERTIFICACAO` (exige certificadora e ao menos uma metodologia) → `APROVADO`/`REJEITADO` pela certificadora do projeto. Projeto rejeitado volta a ser editável e pode ser reenviado. O administrador pode suspender (`SUSPENSO`).
- **Emissão de créditos:**
  - na aprovação do projeto, a certificadora pode informar uma quantidade inicial (origem `APROVACAO_PROJETO`);
  - na aprovação de um monitoramento `CONCLUIDO`, é emitido crédito com origem `MONITORAMENTO` e quantidade = reduções + remoções − emissões registradas no período (sem crédito se o resultado for ≤ 0);
  - o crédito entra na `carteira_credito` da empresa do projeto.
- **`credito.status`** (P7): `DISPONIVEL` enquanto a empresa emissora tiver saldo; `VENDIDO` quando todo o saldo saiu da emissora; `CANCELADO` pelo administrador (sem transação pendente). `RESERVADO` não é usado, porque não há reserva.
- **Anúncio:** o vendedor anuncia parte do saldo de um crédito com preço por tCO₂e. A soma dos anúncios ativos não pode passar do saldo disponível.
- **Compra:**
  1. O comprador pede uma quantidade de um anúncio, informando o preço que viu. Se o preço mudou, a API responde 409 `PRECO_ALTERADO`. A transação fica `PENDENTE`.
  2. O auditor aprova: numa única transação do banco, com `SELECT … FOR UPDATE` na transação, no anúncio e nas carteiras, a API confere o saldo, debita o vendedor, credita o comprador, conclui a transação, grava a auditoria, o ledger e o log.
  3. Se faltar saldo, responde 409 `SALDO_INSUFICIENTE` e nada muda.
  4. Se o auditor reprova, a transação é `CANCELADA`. O solicitante pode cancelar enquanto ela estiver pendente.
- **Transferência** (sem preço): mesmo fluxo de auditoria, com tipo `TRANSFERENCIA`.
- **Venda dupla:** as linhas são bloqueadas com `FOR UPDATE`, a transação só é concluída se ainda estiver `PENDENTE`, e os CHECKs do banco impedem saldo negativo.
- **HASH do ledger:**
  - `dados_registro` guarda um JSON com a transação concluída: id, tipo, empresas, solicitante, data, auditoria e itens com crédito, código, quantidade e preço;
  - o hash é `hash_atual = SHA-256(hash_anterior + JSON canônico)`, em que o JSON canônico tem chaves ordenadas, sem espaços, UTF-8, e decimais como texto;
  - no primeiro registro, `hash_anterior` é `NULL` e entra no cálculo como texto vazio;
  - as inserções são serializadas com `GET_LOCK('carbontrace_ledger')`.
- **Verificação:**
  - recalcula a cadeia;
  - compara `dados_registro` com o estado atual da transação e dos itens;
  - avisa sobre transações concluídas sem registro no ledger;
  - confere a sequência: início da cadeia, formato do HASH, registro duplicado, referência trocada, transação não concluída e datas fora de ordem;
  - `registrado_em` não entra no HASH; é conferido contra `auditoria_transacao.data_auditoria` da aprovação (imutável), com tolerância de 60 s;
  - só lê os registros históricos; também roda fora do site com `python -m app.auditoria_hash`;
  - cada execução fica gravada no `log_auditoria`.
- **Log de auditoria:** login (inclusive falhas, com `id_usuario` nulo), cadastros, aprovações, transações e verificações.
- **Evidências:** `caminho_arquivo` guarda um link `http(s)` para o documento; não há upload de arquivos.
