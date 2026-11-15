# database/

Pasta reservada aos artefatos do banco MySQL, que é **desenvolvido manualmente pelo integrante responsável pelo banco de dados**. Os artefatos esperados são DER, modelo lógico, dicionário de dados, scripts SQL e `CONTRATO_BANCO_DE_DADOS.md`.

| Arquivo | Situação |
|---|---|
| `oficial/` | Artefatos **oficiais** entregues pelo responsável pelo banco (script SQL, DER e especificação técnica), guardados sem edição. Análise em [`docs/MAPEAMENTO_INTEGRACAO.md`](../docs/MAPEAMENTO_INTEGRACAO.md). Ainda não usados pela aplicação. |
| `init.sql` | **Schema provisório**, criado apenas para o protótipo rodar localmente (`docker compose`) e para os testes de integração. **Não é o banco oficial.** Ele foi mantido por decisão do Diego e não deve ser evoluído sem autorização. Será substituído pelos scripts oficiais. |

Regras: veja os itens 1, 2, 7 e 8 do [`PROJECT_CONTEXT.md`](../PROJECT_CONTEXT.md).
