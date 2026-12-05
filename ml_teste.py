"""
Teste do Mercado Livre com acesso de USUÁRIO (login do Roberto autorizando a aplicação).
Troca o código de autorização por um token e testa a busca. Não posta nada
e não mostra o token no log.
"""
import os
import sys

import httpx

API = "https://api.mercadolibre.com"
cid = (os.getenv("ML_CLIENT_ID") or "").strip()
sec = (os.getenv("ML_CLIENT_SECRET") or "").strip()
code = (os.getenv("ML_CODE") or "").strip()
redirect = os.getenv("ML_REDIRECT") or "https://lalatstore.github.io/"
if "code=" in code:  # aceita o endereço inteiro
    code = code.split("code=", 1)[1].split("&", 1)[0]
if not (cid and sec and code):
    sys.exit("Faltam ML_CLIENT_ID, ML_CLIENT_SECRET ou o código.")

r = httpx.post(f"{API}/oauth/token", data={
    "grant_type": "authorization_code", "client_id": cid, "client_secret": sec,
    "code": code, "redirect_uri": redirect}, timeout=20)
print("Troca do código:", r.status_code)
if r.status_code != 200:
    print("Resposta:", r.text[:300])
    sys.exit(1)
d = r.json()
tok = d["access_token"]
print("Token de usuário OK. Expira em", d.get("expires_in"), "s. Refresh token:", "sim" if d.get("refresh_token") else "não",
      "| scopes:", d.get("scope"))
h = {"Authorization": f"Bearer {tok}"}


def teste(nome, url, **params):
    try:
        x = httpx.get(API + url, params=params or None, headers=h, timeout=20)
        info = ""
        if x.status_code == 200:
            j = x.json()
            if isinstance(j, dict):
                info = f"results={len(j.get('results') or j.get('content') or [])}"
            elif isinstance(j, list):
                info = f"itens={len(j)}"
        else:
            info = x.text[:160]
        print(f"{nome}: {x.status_code} {info}")
    except Exception as ex:
        print(f"{nome}: ERRO {ex}")


teste("Minha conta (/users/me)", "/users/me")
teste("Busca por palavra", "/sites/MLB/search", q="fone bluetooth", limit=5)
teste("Mais vendidos (eletrônicos)", "/highlights/MLB/category/MLB1000")
teste("Descobrir categoria", "/sites/MLB/domain_discovery/search", q="ração gato", limit=1)
teste("Produto de catálogo", "/products/MLB54014512")
