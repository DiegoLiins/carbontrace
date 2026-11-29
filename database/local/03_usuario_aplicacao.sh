# Executado (via source) pelo entrypoint do MySQL somente na criação do volume local.
# Cria o usuário da aplicação com privilégios mínimos — o mesmo modelo recomendado para o banco oficial
# (docs/CONEXAO_BANCO.md). Nunca dá DROP/ALTER/CREATE nem DELETE geral; triggers barram alterações no histórico.
docker_process_sql --database=mysql <<-EOSQL
	CREATE USER IF NOT EXISTS '${APP_DB_USER}'@'%' IDENTIFIED BY '${APP_DB_PASSWORD}';
	GRANT SELECT, INSERT, UPDATE ON \`${MYSQL_DATABASE}\`.* TO '${APP_DB_USER}'@'%';
	GRANT DELETE ON \`${MYSQL_DATABASE}\`.\`projeto_metodologia\` TO '${APP_DB_USER}'@'%';
EOSQL
