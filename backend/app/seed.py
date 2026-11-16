"""Popula o banco com dados de demonstração (fictícios): python -m app.seed

Tudo passa pela própria API (mesmas regras, logs, auditoria e ledger). Não executar no banco oficial.
"""

from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.main import app

SENHA = "Demo@1234"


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

        met = {n: ok(c.post("/api/metodologias", headers=adm, json={"nome": n, "versao": v, "descricao": d}))["id_metodologia"]
               for n, v, d in [("ACM0001", "19.0", "Queima ou aproveitamento de gás de aterro sanitário"),
                               ("VM0015", "1.1", "Desmatamento não planejado evitado (REDD+)")]}
        cert = ok(c.post("/api/certificadoras", headers=adm, json={
            "nome": "Certifica Verde", "cnpj": "45123987000110", "licenca": "LIC-DEMO-001", "pais": "Brasil"}))
        ok(c.post("/api/usuarios", headers=adm, json={
            "nome": "Eng. Rafael Certificador", "cpf": "52998224725", "email": "certificadora@demo.com", "senha": SENHA,
            "perfil": "CERTIFICADORA", "id_certificadora": cert["id_certificadora"]}))
        ok(c.post("/api/usuarios", headers=adm, json={
            "nome": "Matheus", "cpf": "11144477735", "email": "auditor@demo.com", "senha": SENHA, "perfil": "AUDITOR"}))

        # Empresas desenvolvedoras conforme o Voluntary Registry Offsets Database (Berkeley, v2026-06); CNPJs de exemplo.
        for nome, cpf, email, perfil, empresa, cnpj in [
            ("Leonardo", "39053344705", "vendedor@demo.com", "VENDEDOR", "ORIZON Valorização de Resíduos S.A.", "48291736000192"),
            ("Breno", "86288366757", "vendedor2@demo.com", "VENDEDOR", "Floresta Verde Serviços Ltda.", "57310482000101"),
            ("Samuel", "71428793860", "comprador@demo.com", "COMPRADOR", "Indústria Azul S.A.", "33000167000101"),
        ]:
            u = ok(c.post("/api/auth/registrar", json={"nome": nome, "cpf": cpf, "email": email, "senha": SENHA,
                                                        "perfil": perfil, "empresa": {"razao_social": empresa, "cnpj": cnpj}}))
            ok(c.patch(f"/api/empresas/{u['empresa']['id_empresa']}", headers=adm, json={"status": "ATIVA"}))

        v1, v2, comp = login("vendedor@demo.com"), login("vendedor2@demo.com"), login("comprador@demo.com")
        hc, aud = login("certificadora@demo.com"), login("auditor@demo.com")

        def projeto(h, dados, metodologia, aprovar=None, validar=False):
            p = ok(c.post("/api/projetos", headers=h, json={**dados, "id_certificadora": cert["id_certificadora"],
                                                             "metodologias": [metodologia]}))
            ok(c.post(f"/api/projetos/{p['id_projeto']}/enviar", headers=h))
            if aprovar:
                ok(c.post(f"/api/projetos/{p['id_projeto']}/certificacao", headers=hc,
                          json={"aprovado": True, "parecer": "Documentação conferida", "quantidade_creditos": aprovar}))
            if validar:
                cred = ok(c.get(f"/api/creditos?id_projeto={p['id_projeto']}", headers=h))[0]
                ok(c.post(f"/api/creditos/{cred['id_credito']}/validacao", headers=aud,
                          json={"aprovado": True, "justificativa": "Evidências e medições conferidas"}))
            return p["id_projeto"]

        candeias = projeto(v1, {
            "nome": "Ecoparque Candeias Landfill Gas Project", "tipo": "RESIDUOS",
            "localizacao": "Jaboatão dos Guararapes - PE", "data_inicio": "2021-01-01",
            "descricao": "Captura e queima do gás gerado pela decomposição de resíduos orgânicos no aterro sanitário "
                         "Ecoparque Candeias, na Região Metropolitana do Recife, com geração de energia elétrica para a "
                         "rede nacional. Gold Standard GS12047: https://registry.goldstandard.org/projects?q=GS12047"},
            met["ACM0001"], aprovar="3297178", validar=True)
        projeto(v1, {
            "nome": "Ecoparque Sergipe Landfill Gas Project", "tipo": "RESIDUOS",
            "localizacao": "Sergipe", "data_inicio": "2023-01-01",
            "descricao": "Coleta do gás de aterro (rico em metano) no Ecoparque Sergipe, com destruição em flares "
                         "fechados de alta temperatura, uso como combustível em motogeradores e fornecimento de gás "
                         "tratado a consumidores. Gold Standard GS12205: https://registry.goldstandard.org/projects?q=GS12205"},
            met["ACM0001"])
        projeto(v2, {
            "nome": "Floresta Verde REDD+ Project", "tipo": "CONSERVACAO_FLORESTAL",
            "localizacao": "Brasil", "data_inicio": "2016-01-01",
            "descricao": "Projeto REDD+ de desmatamento não planejado evitado (metodologia VM0015), certificado "
                         "CCB-Climate Gold. Verra VCS1953: https://registry.verra.org/verra/public/program/VCS/projects/1953"},
            met["VM0015"], aprovar="941618")

        cred = next(x for x in ok(c.get(f"/api/creditos?id_projeto={candeias}", headers=v1))
                    if x["origem_emissao"] == "APROVACAO_PROJETO")
        o = ok(c.post("/api/ofertas", headers=v1, json={"id_credito": cred["id_credito"], "quantidade": "10000", "preco_tco2e": "60.00"}))
        t = ok(c.post("/api/transacoes/compras", headers=comp, json={"id_oferta": o["id_oferta"], "quantidade": "1000", "preco_esperado": "60.00"}))
        ok(c.post(f"/api/transacoes/{t['id_transacao']}/auditoria", headers=aud, json={"resultado": "APROVADA", "parecer": "Compra conferida"}))
        ok(c.post("/api/transacoes/compras", headers=comp, json={"id_oferta": o["id_oferta"], "quantidade": "500", "preco_esperado": "60.00"}))
    print(f"Seed de demonstração aplicado. Senha das contas de demonstração: {SENHA}")


if __name__ == "__main__":
    main()
