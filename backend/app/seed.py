"""Popula o banco com dados FICTÍCIOS de demonstração: python -m app.seed

Todos os nomes recebem o prefixo [FICTÍCIO] para que nunca sejam confundidos com dados reais.
Remover/substituir após a integração com o banco oficial.
"""

from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_senha
from app.main import app
from app.models import Usuario

SENHA = "Demo@1234"
PREFIXO = "[FICTÍCIO] "
USUARIOS = [
    (PREFIXO + "Verde Vivo Ltda.", "vendedor@demo.com", "VENDEDOR"),
    (PREFIXO + "SolarNorte Energia", "vendedor2@demo.com", "VENDEDOR"),
    (PREFIXO + "Indústria Azul S.A.", "comprador@demo.com", "COMPRADOR"),
    (PREFIXO + "Dra. Carla Auditora", "auditor@demo.com", "AUDITOR"),
]
PROJETOS = [
    ("vendedor@demo.com", {"nome": PREFIXO + "Reflorestamento Serra do Mar", "tipo": "REFLORESTAMENTO", "localizacao": "Ubatuba - SP",
                            "metodologia": "VM0047", "area_hectares": "850.00", "descricao": "Recuperação de Mata Atlântica com espécies nativas."}),
    ("vendedor@demo.com", {"nome": PREFIXO + "Conservação Amazônia Viva", "tipo": "CONSERVACAO_FLORESTAL", "localizacao": "Lábrea - AM",
                            "metodologia": "VM0015 (REDD+)", "area_hectares": "12000.00", "descricao": "Prevenção de desmatamento evitado."}),
    ("vendedor2@demo.com", {"nome": PREFIXO + "Parque Solar Sertão", "tipo": "ENERGIA_RENOVAVEL", "localizacao": "Petrolina - PE",
                             "metodologia": "ACM0002", "descricao": "Geração fotovoltaica conectada à rede."}),
]


def main() -> None:
    with SessionLocal() as db:
        for nome, email, perfil in USUARIOS:
            if not db.execute(select(Usuario).where(Usuario.email == email)).scalar_one_or_none():
                db.add(Usuario(nome=nome, email=email, senha_hash=hash_senha(SENHA), perfil=perfil, ativo=True))
        db.commit()

    with TestClient(app) as c:
        def h(email):
            tok = c.post("/api/auth/login", json={"email": email, "senha": SENHA}).json()["access_token"]
            return {"Authorization": f"Bearer {tok}"}

        if c.get("/api/projetos", headers=h("vendedor@demo.com"), params={"meus": True}).json():
            print("Dados de demonstração já existem.")
            return
        auditor, comprador = h("auditor@demo.com"), h("comprador@demo.com")
        for i, (dono, dados) in enumerate(PROJETOS):
            hv = h(dono)
            p = c.post("/api/projetos", headers=hv, json=dados).json()
            for ano, t in ((2023, 1200 + i * 300), (2024, 950 + i * 200), (2025, 700 + i * 150)):
                cr = c.post("/api/creditos", headers=hv, json={"projeto_id": p["id"], "ano_referencia": ano, "toneladas_co2": str(t)}).json()
                if ano == 2025 and i == 1:
                    continue  # permanece PENDENTE
                resultado = "REJEITADO" if (ano == 2023 and i == 2) else "APROVADO"
                c.post(f"/api/creditos/{cr['id']}/validar", headers=auditor, json={"resultado": resultado, "parecer": "[FICTÍCIO] Parecer de demonstração."})
                if resultado == "APROVADO":
                    c.post(f"/api/creditos/{cr['id']}/oferta", headers=hv, json={"preco_tonelada": str(Decimal("45.00") + i * 10 + (ano - 2023) * 5)})
                    if ano == 2023:
                        c.post("/api/transacoes", headers=comprador, json={"credito_id": cr["id"]})
        c.post("/api/auditoria/hash", headers=auditor)
    print(f"Dados FICTÍCIOS de demonstração criados. Senha de todos os usuários demo: {SENHA}")


if __name__ == "__main__":
    main()
