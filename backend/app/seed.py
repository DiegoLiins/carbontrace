"""Popula o banco LOCAL com dados FICTÍCIOS de demonstração: python -m app.seed

Tudo passa pela própria API (mesmas regras, logs, auditoria e ledger). Nomes recebem o prefixo
[FICTÍCIO] para nunca serem confundidos com dados reais. Não executar no banco oficial.
"""

from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.main import app

SENHA = "Demo@1234"
F = "[FICTÍCIO] "


def main() -> None:
    s = get_settings()
    with TestClient(app) as c:
        def login(email: str, senha: str = SENHA) -> dict:
            r = c.post("/api/auth/login", json={"email": email, "senha": senha})
            r.raise_for_status()
            return {"Authorization": f"Bearer {r.json()['access_token']}"}

        def ok(r):
            if r.status_code >= 400:
                raise RuntimeError(f"{r.request.method} {r.request.url.path}: {r.status_code} {r.text}")
            return r.json()

        if c.post("/api/auth/login", json={"email": "vendedor@demo.com", "senha": SENHA}).status_code == 200:
            print("Seed já aplicado; nada a fazer.")
            return
        adm = login(s.admin_email, s.admin_senha)

        met = {n: ok(c.post("/api/metodologias", headers=adm, json={"nome": n, "versao": v, "descricao": F + d}))["id_metodologia"]
               for n, v, d in [("VM0047", "1.0", "Florestamento, reflorestamento e revegetação"),
                               ("VM0015", "1.2", "REDD+ — desmatamento evitado"),
                               ("ACM0002", "21.0", "Geração de energia renovável conectada à rede")]}
        cert = ok(c.post("/api/certificadoras", headers=adm, json={
            "nome": F + "Certifica Verde", "cnpj": "45123987000110", "licenca": "LIC-DEMO-001", "pais": "Brasil"}))
        ok(c.post("/api/usuarios", headers=adm, json={
            "nome": F + "Eng. Rafael Certificador", "cpf": "52998224725", "email": "certificadora@demo.com", "senha": SENHA,
            "perfil": "CERTIFICADORA", "id_certificadora": cert["id_certificadora"]}))
        ok(c.post("/api/usuarios", headers=adm, json={
            "nome": F + "Dra. Carla Auditora", "cpf": "11144477735", "email": "auditor@demo.com", "senha": SENHA, "perfil": "AUDITOR"}))

        for nome, cpf, email, perfil, empresa, cnpj in [
            ("Ana Vendedora", "39053344705", "vendedor@demo.com", "VENDEDOR", "Verde Vivo Ltda.", "11222333000181"),
            ("Bruno Vendedor", "86288366757", "vendedor2@demo.com", "VENDEDOR", "SolarNorte Energia", "60701190000104"),
            ("Paula Compradora", "71428793860", "comprador@demo.com", "COMPRADOR", "Indústria Azul S.A.", "33000167000101"),
        ]:
            u = ok(c.post("/api/auth/registrar", json={"nome": F + nome, "cpf": cpf, "email": email, "senha": SENHA,
                                                        "perfil": perfil, "empresa": {"razao_social": F + empresa, "cnpj": cnpj}}))
            ok(c.patch(f"/api/empresas/{u['empresa']['id_empresa']}", headers=adm, json={"status": "ATIVA"}))

        v1, v2, comp = login("vendedor@demo.com"), login("vendedor2@demo.com"), login("comprador@demo.com")
        hc, aud = login("certificadora@demo.com"), login("auditor@demo.com")

        def projeto(h, dados, metodologia, aprovar=None):
            p = ok(c.post("/api/projetos", headers=h, json={**dados, "nome": F + dados["nome"],
                                                             "id_certificadora": cert["id_certificadora"], "metodologias": [metodologia]}))
            ok(c.post(f"/api/projetos/{p['id_projeto']}/enviar", headers=h))
            if aprovar:
                ok(c.post(f"/api/projetos/{p['id_projeto']}/certificacao", headers=hc,
                          json={"aprovado": True, "parecer": F + "Documentação conferida", "quantidade_creditos": aprovar}))
                cred = ok(c.get(f"/api/creditos?id_projeto={p['id_projeto']}", headers=h))[0]
                ok(c.post(f"/api/creditos/{cred['id_credito']}/validacao", headers=aud,
                          json={"aprovado": True, "justificativa": F + "Evidências e medições conferidas"}))
            return p["id_projeto"]

        serra = projeto(v1, {"nome": "Reflorestamento Serra do Mar", "tipo": "REFLORESTAMENTO", "localizacao": "Ubatuba - SP",
                             "area_hectares": "850.00", "descricao": "Recuperação de Mata Atlântica com espécies nativas."},
                        met["VM0047"], aprovar="500")
        projeto(v1, {"nome": "Conservação Amazônia Viva", "tipo": "CONSERVACAO_FLORESTAL", "localizacao": "Lábrea - AM",
                     "area_hectares": "12000.00", "descricao": "Prevenção de desmatamento."}, met["VM0015"])
        solar = projeto(v2, {"nome": "Parque Solar Sertão", "tipo": "ENERGIA_RENOVAVEL", "localizacao": "Petrolina - PE",
                             "descricao": "Geração fotovoltaica conectada à rede."}, met["ACM0002"], aprovar="300")

        m = ok(c.post(f"/api/projetos/{serra}/monitoramentos", headers=v1,
                      json={"periodo_inicio": "2026-01-01", "periodo_fim": "2026-06-30", "descricao": F + "1º semestre"}))
        for tipo, qtd in (("REMOCAO", "120"), ("EMISSAO", "10")):
            ok(c.post(f"/api/monitoramentos/{m['id_monitoramento']}/registros", headers=v1,
                      json={"tipo": tipo, "quantidade_tco2e": qtd, "data_registro": "2026-06-30"}))
        ok(c.post(f"/api/monitoramentos/{m['id_monitoramento']}/concluir", headers=v1))
        ok(c.post(f"/api/monitoramentos/{m['id_monitoramento']}/decisao", headers=hc, json={"aprovado": True, "parecer": F + "Medições conferidas"}))

        def oferta(h, id_projeto, qtd, preco):
            cred = next(x for x in ok(c.get(f"/api/creditos?id_projeto={id_projeto}", headers=h))
                    if x["origem_emissao"] == "APROVACAO_PROJETO")
            return ok(c.post("/api/ofertas", headers=h, json={"id_credito": cred["id_credito"], "quantidade": qtd, "preco_tco2e": preco}))

        o1, o2 = oferta(v1, serra, "200", "45.00"), oferta(v2, solar, "150", "32.50")
        t = ok(c.post("/api/transacoes/compras", headers=comp, json={"id_oferta": o1["id_oferta"], "quantidade": "50", "preco_esperado": "45.00"}))
        ok(c.post(f"/api/transacoes/{t['id_transacao']}/auditoria", headers=aud, json={"resultado": "APROVADA", "parecer": F + "Compra conferida"}))
        ok(c.post("/api/transacoes/compras", headers=comp, json={"id_oferta": o2["id_oferta"], "quantidade": "20", "preco_esperado": "32.50"}))
    print(f"Seed FICTÍCIO aplicado. Senha das contas de demonstração: {SENHA}")


if __name__ == "__main__":
    main()
