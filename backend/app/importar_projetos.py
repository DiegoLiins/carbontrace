"""Importa projetos brasileiros do Voluntary Registry Offsets Database (Berkeley): python -m app.importar_projetos

Usa o arquivo app/dados/projetos_berkeley_br.json (47 dos maiores projetos do Brasil com créditos remanescentes).
Tudo passa pela própria API, como no seed: cadastro, envio, certificação, validação do crédito e anúncio, com
logs, auditoria e ledger. Dados do registro (nome, código, tipo, metodologia, desenvolvedora, créditos) são reais;
CNPJs, CPFs, contas e preços são fictícios. Rodar depois do seed (usa a Certificadora e o Auditor de demonstração).
Idempotente: projetos que já existem (mesmo nome) são ignorados.
"""

import hashlib
import json
import os
import re
import secrets
import unicodedata
from pathlib import Path

from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.main import app
from app.seed import SENHA
from app.services.avaliadores import cnpj_ficticio, cpf_ficticio

DADOS = Path(__file__).parent / "dados" / "projetos_berkeley_br.json"

TIPOS = {
    "REDD+": "CONSERVACAO_FLORESTAL", "Afforestation/Reforestation": "REFLORESTAMENTO", "Landfill Methane": "RESIDUOS",
    "Biomass": "ENERGIA_RENOVAVEL", "Hydropower": "ENERGIA_RENOVAVEL", "Wind": "ENERGIA_RENOVAVEL",
    "RE Bundled": "ENERGIA_RENOVAVEL",
}
TIPOS_PT = {
    "REDD+": "REDD+ (desmatamento evitado)", "Afforestation/Reforestation": "florestamento/reflorestamento",
    "Landfill Methane": "metano de aterro sanitário", "Biomass": "biomassa", "Hydropower": "hidrelétrica",
    "Wind": "eólica", "RE Bundled": "energia renovável (conjunto)",
}
# Faixa de preço fictícia (R$ por tCO2e) por tipo de projeto.
PRECOS = {"CONSERVACAO_FLORESTAL": (55, 75), "REFLORESTAMENTO": (85, 110), "RESIDUOS": (38, 52), "ENERGIA_RENOVAVEL": (24, 36)}
# Estado só quando aparece no próprio registro (coluna State ou nome do projeto).
ESTADOS_NO_NOME = {
    "Acre": "AC", "Amapá": "AP", "AMAPÁ": "AP", "Pará": "PA", "Para ": "PA", "Mato Grosso": "MT", "Manaus": "AM",
    "Itacoatiara": "AM", "Ceará": "CE", "Caucaia": "CE", "Uberlândia": "MG", "Cariacica": "ES", "Madeira": "RO",
}
DESENVOLVEDORAS = {
    "AUREN ENERGIA S.A.": "Auren Energia S.A.", "Auren Comercializadora de Energia LTDA.": "Auren Energia S.A.",
    "Auren Comercializadora de Energia LTDA. 2": "Auren Energia S.A.",
    'Avoided Deforestation Project (Manaus) Limited ("A': "Avoided Deforestation Project (Manaus) Limited",
    "ORIZON VALORIZACAO DE RESIDUOS S.A": "ORIZON Valorização de Resíduos S.A.",
}
SEM_DESENVOLVEDORA = {"Multiple Proponents", "Converted from other GHG program", None}
LINKS = {
    "VCS": "https://registry.verra.org/app/projectDetail/VCS/{n}",
    "GOLD": "https://registry.goldstandard.org/projects?q={id}",
    "ACR": "https://acrcarbon.org/?s={id}",
}


def _slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40]


def _preco(p: dict, tipo: str) -> str:
    menor, maior = PRECOS[tipo]
    fator = int(hashlib.sha256(p["id_registro"].encode()).hexdigest()[:4], 16) / 0xFFFF
    return f"{menor + (maior - menor) * fator:.2f}"


def _localizacao(p: dict) -> str:
    if p.get("estado"):
        return f"{p['local']} - {p['estado']}" if p.get("local") else p["estado"]
    for termo, uf in ESTADOS_NO_NOME.items():
        if termo in p["nome"]:
            return uf
    return "Brasil"


def _empresa(p: dict) -> str:
    d = p.get("desenvolvedora")
    if d in SEM_DESENVOLVEDORA:
        return f"Proponentes do projeto {p['id_registro']}"
    return DESENVOLVEDORAS.get(d, d)


def _descricao(p: dict) -> str:
    n = re.sub(r"\D", "", p["id_registro"])
    link = LINKS.get(p["registro"], "").format(n=n, id=p["id_registro"])
    fmt = lambda v: f"{v:,}".replace(",", ".")  # noqa: E731
    return (
        f"Projeto de {TIPOS_PT[p['tipo_origem']]} registrado no {p['registro']} sob o código {p['id_registro']} "
        f"(situação no registro: {p['status_registro']}). Desenvolvedora no registro: {p.get('desenvolvedora') or 'não informada'}. "
        f"Créditos no registro: {fmt(p['creditos_emitidos'])} emitidos, {fmt(p['creditos_aposentados'])} aposentados e "
        f"{fmt(p['creditos_remanescentes'])} remanescentes. Fonte: Berkeley Carbon Trading Project, Voluntary Registry "
        f"Offsets Database v2026-06. No CarbonTrace, CNPJ, contas e preço do anúncio são fictícios."
        + (f" Registro: {link}" if link else "")
    )


def main() -> None:
    s = get_settings()
    dados = json.loads(DADOS.read_text(encoding="utf-8"))["projetos"]
    senha_demo = os.environ.get("SENHA_DEMO", SENHA)
    with TestClient(app) as c:
        def ok(r):
            if r.status_code >= 400:
                raise RuntimeError(f"{r.request.method} {r.request.url.path}: {r.status_code} {r.text}")
            return r.json()

        def login(email: str, senha: str) -> dict:
            return {"Authorization": f"Bearer {ok(c.post('/api/auth/login', json={'email': email, 'senha': senha}))['access_token']}"}

        adm = login(s.admin_email, s.admin_senha)
        cert_h, aud = login("certificadora@demo.com", senha_demo), login("auditor@demo.com", senha_demo)
        cert = ok(c.get("/api/auth/me", headers=cert_h))["id_certificadora"]
        existentes = {p["nome"] for p in ok(c.get("/api/projetos", headers=adm))}
        metodologias = {m["nome"]: m["id_metodologia"] for m in ok(c.get("/api/metodologias", headers=adm))}
        vendedores: dict[str, dict] = {"ORIZON Valorização de Resíduos S.A.": login("vendedor@demo.com", senha_demo)}
        criados = 0

        def vendedor(nome_empresa: str) -> dict:
            if nome_empresa not in vendedores:
                email, senha = f"{_slug(nome_empresa)}@vendedores.demo.com", secrets.token_urlsafe(12) + "Aa1!"
                u = ok(c.post("/api/auth/registrar", json={
                    "nome": f"Responsável {nome_empresa}"[:150], "cpf": cpf_ficticio(), "email": email, "senha": senha,
                    "perfil": "VENDEDOR", "empresa": {"razao_social": nome_empresa[:150], "cnpj": cnpj_ficticio()}}))
                ok(c.patch(f"/api/empresas/{u['empresa']['id_empresa']}", headers=adm, json={"status": "ATIVA"}))
                vendedores[nome_empresa] = login(email, senha)
            return vendedores[nome_empresa]

        def metodologia(p: dict) -> int:
            texto = p.get("metodologia") or f"{p['registro']}-{p['tipo_origem']}"
            codigo, _, descricao = texto.partition(" ")
            if codigo not in metodologias:
                metodologias[codigo] = ok(c.post("/api/metodologias", headers=adm, json={
                    "nome": codigo, "versao": p.get("versao_metodologia") or "N/I",
                    "descricao": descricao or f"Metodologia não informada no registro ({p['tipo_origem']})"}))["id_metodologia"]
            return metodologias[codigo]

        for p in dados:
            if p["nome"] in existentes:
                continue
            tipo = TIPOS[p["tipo_origem"]]
            h = vendedor(_empresa(p))
            proj = ok(c.post("/api/projetos", headers=h, json={
                "nome": p["nome"][:150], "tipo": tipo, "localizacao": _localizacao(p), "descricao": _descricao(p),
                "data_inicio": f"{p['primeiro_ano']}-01-01" if p.get("primeiro_ano") else None,
                "id_certificadora": cert, "metodologias": [metodologia(p)]}))
            ok(c.post(f"/api/projetos/{proj['id_projeto']}/enviar", headers=h))
            ok(c.post(f"/api/projetos/{proj['id_projeto']}/certificacao", headers=cert_h, json={
                "aprovado": True, "quantidade_creditos": str(p["creditos_emitidos"]),
                "parecer": f"Créditos emitidos conforme o registro {p['id_registro']} ({p['registro']})"}))
            credito = ok(c.get(f"/api/creditos?id_projeto={proj['id_projeto']}", headers=h))[0]
            ok(c.post(f"/api/creditos/{credito['id_credito']}/validacao", headers=aud, json={
                "aprovado": True, "justificativa": f"Quantidade conferida com o registro público {p['id_registro']}"}))
            ok(c.post("/api/ofertas", headers=h, json={
                "id_credito": credito["id_credito"], "quantidade": str(p["creditos_remanescentes"]),
                "preco_tco2e": _preco(p, tipo)}))
            criados += 1
            print(f"{p['id_registro']:>8}  {p['nome'][:70]}")
    print(f"{criados} projetos importados; {len(dados) - criados} já existiam.")


if __name__ == "__main__":
    main()
