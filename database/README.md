# database/

Pasta reservada aos artefatos do banco MySQL, que é **desenvolvido manualmente pelo integrante responsável pelo banco de dados**. Os artefatos esperados são DER, modelo lógico, dicionário de dados, scripts SQL e `CONTRATO_BANCO_DE_DADOS.md`.

| Arquivo | Situação |
|---|---|
| `oficial/carbontrace.sql`, DER e especificação | Artefatos **oficiais** entregues pelo responsável pelo banco, guardados sem edição. |
| `oficial/01_schema_consolidado.sql` | Versão do script oficial que roda do início ao fim (remove o `DROP CHECK` repetido); mesmas 19 tabelas, CHECKs e FKs. |
| `oficial/02_ajustes_aplicacao.sql` | Ajustes autorizados pelo Diego: perfil `CERTIFICADORA`, `usuario.id_certificadora`, tabela `oferta`, `transacao.id_oferta`, `item_transacao.preco_unitario` e triggers de imutabilidade. |

O `docker-compose.yml` e os testes executam `01` e depois `02`. Decisões em [`docs/DECISOES_INTEGRACAO.md`](../docs/DECISOES_INTEGRACAO.md).

Regras: veja os itens 1, 2, 7 e 8 do [`PROJECT_CONTEXT.md`](../PROJECT_CONTEXT.md).
