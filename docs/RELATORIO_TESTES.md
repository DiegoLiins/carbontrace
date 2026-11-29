# Relatório de testes funcionais, de segurança e de integridade (Prompt 13)

Execução: 2026-11-16 03:22 UTC, banco MySQL local isolado (`carbontrace_test`, recriado do schema oficial consolidado), dados fictícios.
Comando: `cd backend && pytest -q -rA --junitxml=junit.xml`. **Resultado: 229 testes, 229 passaram, 0 falhas, 0 erros, 0 ignorados (600 s).**
Frontend: `tsc -b`, `eslint src` e `vite build` sem erros. O banco oficial não foi usado e a OCI não foi configurada.

| Arquivo | Testes | Falhas |
|---|---:|---:|
| test_auditoria_hash.py | 14 | 0 |
| test_auth_seguranca.py | 22 | 0 |
| test_concorrencia.py | 3 | 0 |
| test_conexao.py | 12 | 0 |
| test_creditos.py | 11 | 0 |
| test_fluxo.py | 14 | 0 |
| test_imutabilidade_hash.py | 14 | 0 |
| test_marketplace.py | 11 | 0 |
| test_perfis.py | 51 | 0 |
| test_projetos.py | 28 | 0 |
| test_relatorios.py | 9 | 0 |
| test_seguranca_revisao.py | 14 | 0 |
| test_validacao.py | 26 | 0 |

Testes parametrizados contam uma vez por caso. "Manual" indica verificação feita fora do pytest, descrita na evidência.

## Testes funcionais

| Teste | Resultado | Evidência | Problema encontrado |
|---|---|---|---|
| Cadastro de usuários | Passou | `test_auth_seguranca`: autocadastro cria empresa PENDENTE, recusa perfis privilegiados, e-mail/CPF/CNPJ duplicados, senha fraca e CPF inválido; `test_perfis::test_usuario_comum_nao_se_promove` | — |
| Perfis e permissões | Passou | `test_perfis::test_matriz_de_acesso` (cada rota × 5 perfis + sem login: permitido, 403 e 401); `test_auth_seguranca::test_autorizacao_por_perfil` | — |
| Cadastro de projetos | Passou | `test_projetos` (28): cadastro, 8 dados inválidos, referências, só Vendedor, visibilidade por perfil, filtros, responsável, histórico | — |
| Geração de créditos | Passou | `test_fluxo::test_aprovacao_do_projeto_emite_credito_na_carteira`, `::test_monitoramento_aprovado_emite_credito_pelo_saldo_liquido`; `test_creditos::test_origem_e_quantidade`, `::test_monitoramento_sem_saldo_liquido_nao_gera_credito` | — |
| Validação pelo auditor | Passou | `test_validacao` (26): fila, aprovação, reprovação, só Auditor, conflito de interesse, justificativa, decisão única e simultânea, histórico imutável | — |
| Compra e venda | Passou | `test_marketplace::test_compra_valida_registra_transacao_e_historico`, `::test_compra_invalida`; `test_fluxo` (pendente até auditoria, aprovação move saldo, reprovação, preço alterado, próprio anúncio, transferência) | — |
| Prevenção de vendas duplicadas | Passou | `test_marketplace::test_pedido_duplicado_da_mesma_empresa`, `::test_clique_duplo_simultaneo_gera_um_pedido`, `::test_pedidos_pendentes_nao_ultrapassam_o_anuncio`; `test_concorrencia::test_aprovacoes_concorrentes_nao_vendem_alem_do_anuncio` | — |
| Auditoria por HASH | Passou | `test_auditoria_hash` (14) e `test_imutabilidade_hash::test_hash_sha256_encadeado` | — |
| Relatórios de CO₂ | Passou | `test_relatorios` (por projeto em 4 períodos, filtros, visibilidade, CSV); `test_fluxo::test_dashboard_e_relatorio` | — |
| Dashboard | Passou | `test_relatorios::test_dashboard_confere_com_sql_direto`, `::test_valores_esperados_do_cenario` | — |

## Imutabilidade

| Teste | Resultado | Evidência | Problema encontrado |
|---|---|---|---|
| Triggers bloqueiam UPDATE/DELETE em transacao, item_transacao, historico_ledger, auditoria_transacao e log_auditoria | Passou | `test_imutabilidade_hash::test_triggers_bloqueiam_alteracao_e_exclusao` (10 comandos, erro MySQL 1644) | — |
| Backend respeita as triggers | Passou | `test_imutabilidade_hash::test_api_converte_trigger_em_409`; `test_conexao::test_usuario_da_aplicacao_nao_apaga_historico` | — |
| Transação pendente ainda pode mudar de status | Passou | `test_imutabilidade_hash::test_transacao_pendente_pode_mudar_de_status` | — |
| Decisões de validação não podem ser alteradas nem apagadas | Passou | `test_validacao::test_decisao_registrada_e_imutavel` | — |

## Segurança

| Teste | Resultado | Evidência | Problema encontrado |
|---|---|---|---|
| Autenticação | Passou | `test_auth_seguranca::test_login_invalido_e_limite_de_tentativas`, `::test_rotas_exigem_autenticacao`; `test_perfis::test_logout_revoga_tokens_anteriores` | — |
| Autorização | Passou | `test_perfis::test_matriz_de_acesso`; `test_auth_seguranca::test_certificadora_so_avalia_projetos_designados`, `::test_vendedor_nao_altera_projeto_de_outra_empresa` | — |
| Acesso indevido | Passou | `test_auth_seguranca::test_empresa_nao_ve_transacao_alheia`, `::test_perfil_vem_do_banco_e_usuario_desativado_perde_acesso`; `test_perfis::test_perfil_do_token_e_ignorado`; `test_projetos::test_projeto_em_analise_visivel_so_para_quem_participa` | — |
| SQL Injection | Passou | `test_seguranca_revisao::test_sql_injection_em_busca_e_filtros`, `::test_sql_injection_no_login`, `::test_texto_malicioso_e_gravado_literalmente` (6 cargas em busca, filtros, login e URL; tabelas intactas). Manual: revisão do código — consultas via SQLAlchemy parametrizado; `text()` só com SQL fixo e parâmetros nomeados | — |
| Tratamento de tokens | Passou | `test_seguranca_revisao::test_tratamento_de_tokens` (expirado, outra chave, sem `exp`, sem `Bearer`, na URL, assinatura alterada, validade de 60 min); `test_perfis::test_token_adulterado_ou_incompleto` (`alg=none`, sem `sid`) | — |
| Exposição de credenciais | Passou | `test_seguranca_revisao::test_respostas_nunca_trazem_senha`, `::test_erro_interno_nao_vaza_detalhes`, `::test_repositorio_sem_segredos`, `::test_producao_desliga_documentacao_interativa`; `test_auth_seguranca::test_producao_exige_segredos`; `test_conexao::test_log_de_requisicao_sem_dados_sensiveis` | `/api/docs` ficava aberto em produção — **corrigido** |
| CORS | Passou | `test_seguranca_revisao::test_cors_permite_so_origens_configuradas` (origem permitida, origem estranha, método e cabeçalho não permitidos, sem credenciais) | — |
| Cabeçalhos de segurança | Passou | `test_seguranca_revisao::test_cabecalhos_de_seguranca_em_toda_resposta` (4 cabeçalhos × 3 rotas, inclusive 401 e 404). Manual: `curl -I` no Nginx mostrou CSP e Permissions-Policy, e o site carregou com dados no navegador headless | Nginx sem CSP e Permissions-Policy — **corrigido** |
| Dependências do backend | Corrigido | `pip-audit`: 62 vulnerabilidades antes (Starlette 0.41.3, cryptography 44.0.0, PyJWT 2.10.1, python-multipart 0.0.20, dnspython 2.8.0); depois da atualização, 2 | Restam 2 do dnspython 2.8.0: não há versão corrigida no índice de pacotes acessível; é usado só pelo email-validator para checar DNS, e o pydantic chama com `check_deliverability=False` |
| Dependências do frontend | Registrado | `npm audit --omit=dev`: 2 moderadas no react-router 6.30.6 | Correção só na v7. Uma é redirecionamento aberto com `\` em `<Link>`/`useNavigate` (o site só usa caminhos internos fixos); a outra é de SSR, que o site não usa. Risco baixo, decisão do Diego |

## Transações

| Teste | Resultado | Evidência | Problema encontrado |
|---|---|---|---|
| Operações simultâneas | Passou | `test_concorrencia` (3); `test_marketplace::test_pedidos_simultaneos_respeitam_o_anuncio`; `test_validacao::test_decisoes_simultaneas_so_uma_vale`; `test_creditos::test_decisoes_simultaneas_em_credito_sem_bloqueio` | — |
| Duplicidade | Passou | `test_fluxo::test_transacao_auditada_nao_pode_ser_auditada_de_novo`; `test_marketplace::test_pedido_duplicado_da_mesma_empresa`; `test_validacao::test_decisao_e_unica` | — |
| Rollback | Passou | `test_marketplace::test_rollback_quando_falha_ao_gravar_o_ledger`, `::test_rollback_quando_falha_ao_registrar_o_pedido` | — |
| Inconsistências e falhas | Passou | `test_marketplace::test_banco_barra_saldo_negativo_e_venda_duplicada`; `test_fluxo::test_transferencia_reduz_anuncio_acima_do_saldo`; `test_conexao::test_banco_fora_do_ar_retorna_503`, `::test_senha_do_banco_errada_retorna_503`, `::test_usuario_sem_privilegio_de_escrita` | — |

## HASH

| Teste | Resultado | Evidência | Problema encontrado |
|---|---|---|---|
| Geração | Passou | `test_imutabilidade_hash::test_hash_sha256_encadeado`; `test_concorrencia::test_ledger_consistente_apos_aprovacoes_paralelas` | — |
| Verificação | Passou | `test_auditoria_hash::test_cadeia_integra_com_dados_de_demonstracao`, `::test_verificacao_de_uma_transacao_aponta_o_problema`, `::test_rotina_por_linha_de_comando`, `::test_verificacao_somente_le_os_registros_historicos` | — |
| Detecção de alteração | Passou | `test_auditoria_hash::test_alteracao_indevida_e_detectada` (8 casos), `::test_referencia_trocada_e_detectada`, `::test_registro_falso_com_hash_valido_e_detectado`; `test_imutabilidade_hash::test_adulteracao_da_carteira_...` | — |
| Sequência de eventos | Passou | casos `inicio_da_cadeia`, `hash_anterior`, `registro_apagado` e `data` (fora de ordem) de `test_alteracao_indevida_e_detectada` | — |

## Relatórios

| Teste | Resultado | Evidência | Problema encontrado |
|---|---|---|---|
| API × consultas reais no banco | Passou | `test_relatorios::test_dashboard_confere_com_sql_direto` e `::test_relatorio_por_projeto_e_periodo_confere_com_sql` usam o SQL de `backend/tests/sql_conferencia.py`. Manual: 10 indicadores iguais na cópia local (`docs/CONFERENCIA_RELATORIOS.md`) | — |

## Pendências e limitações conhecidas

- **HTTPS:** não há TLS configurado; senhas e tokens só ficam protegidos em trânsito quando houver domínio e certificado na hospedagem.
- **Token no `localStorage`:** um XSS conseguiria lê-lo. A CSP nova reduz esse risco; usar cookie `HttpOnly` exigiria mudar a autenticação.
- **dnspython** e **react-router**: registrados acima.
- A imagem Docker do frontend não foi reconstruída localmente (limite de downloads do Docker Hub); o `nginx.conf` novo foi aplicado no container em execução para a verificação manual.

## Atualização (Prompt 16)

- Na reexecução completa para a documentação final, `test_registro_falso_com_hash_valido_e_detectado` falhou 1 vez
  (e 1 em 3 execuções isoladas): o registro forjado copia a data de uma transação antiga e, conforme o segundo em que os
  elos foram gravados, a auditoria também aponta `DATA_FORA_DE_ORDEM` nele, o que é correto. O teste exigia só
  `REGISTRO_DUPLICADO`; foi corrigido para aceitar os dois códigos, sempre no registro forjado. A auditoria não mudou.
