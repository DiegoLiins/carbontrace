# Implantação na Oracle Cloud Infrastructure (RNF03)

A API (e o frontend) rodam em uma VM Compute com Docker; o MySQL é provisionado pelo responsável de Banco de Dados (MySQL HeatWave ou VM dedicada) na mesma VCN.

## 1. Rede (VCN)

1. Crie uma VCN com sub-rede **pública** (VM da aplicação) e sub-rede **privada** (MySQL).
2. Security List / NSG da sub-rede pública: liberar entrada TCP 22 (apenas seu IP), 80 e 443.
3. NSG do MySQL: liberar TCP 3306 **somente** a partir do IP privado da VM da aplicação.

## 2. VM da aplicação

- Imagem: Oracle Linux 8/9 ou Ubuntu 22.04; shape `VM.Standard.A1.Flex` (Always Free, ARM) ou `E2.1.Micro`.
- Instalar Docker e Git:

```bash
# Ubuntu
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER && newgrp docker
# Oracle Linux: sudo dnf install -y docker-ce docker-compose-plugin git (repo docker-ce)
```

- Firewall do SO (Oracle Linux): `sudo firewall-cmd --permanent --add-service=http --add-service=https && sudo firewall-cmd --reload`.

## 3. Configuração

```bash
git clone https://github.com/DiegoLiins/carbontrace.git && cd carbontrace
cat > .env <<'ENV'
APP_ENV=production
SECRET_KEY=<openssl rand -hex 32>
DATABASE_HOST=<IP_PRIVADO_MYSQL>
DATABASE_PORT=3306
DATABASE_NAME=carbontrace
DATABASE_USER=carbontrace_app
DATABASE_PASSWORD=<SENHA>
JWT_EXPIRATION_MINUTES=60
CORS_ORIGINS=http://<IP_PUBLICO_OU_DOMINIO>
ADMIN_EMAIL=admin@carbontrace.com
ADMIN_SENHA=<senha forte>
ENV
chmod 600 .env
```

Com `APP_ENV=production` (definido no `docker-compose.oci.yml`), a API **não inicia** se `SECRET_KEY` estiver ausente/curta (< 32 caracteres) ou se `ADMIN_SENHA` for a senha padrão.

O usuário `carbontrace_app` deve ter apenas `SELECT, INSERT, UPDATE` (ver [contrato](contrato-integracao.md)).

## 4. Subir os containers

```bash
docker compose -f docker-compose.oci.yml up -d --build
curl http://localhost:8000/api/health   # {"status":"ok","banco":"ok"}
```

- Web: `http://<IP_PUBLICO>` · API: `http://<IP_PUBLICO>/api/docs` (via Nginx do frontend).
- Recomenda-se não expor a porta 8000 publicamente (deixe apenas 80/443 na Security List).

## 5. HTTPS (recomendado)

Use um domínio apontando para o IP público e um proxy com TLS (ex.: Caddy ou Certbot + Nginx) na frente do container `frontend`, ou um **OCI Load Balancer** com certificado.

## 6. Atualização

```bash
git pull && docker compose -f docker-compose.oci.yml up -d --build
docker image prune -f
```

## 7. Operação

- Logs: `docker compose -f docker-compose.oci.yml logs -f backend`.
- Healthcheck do container consulta `/api/health`.
- Backup/recuperação e monitoramento de consultas do MySQL: responsabilidade do Banco de Dados (RNF04/RNF05).
