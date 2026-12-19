"""
Fontes de ofertas: Shopee, Amazon, Mercado Livre e a planilha da Lala T Store.

Cada fonte só liga se as chaves dela estiverem configuradas (variáveis de ambiente).
Toda oferta volta como um dicionário no formato usado pelo bot:
  {id, loja, categoria, nome, preco_por, preco_de, desconto, link, foto, extras}
"""

import csv
import hashlib
import json
import logging
import os
import random
import time
from pathlib import Path

import httpx

log = logging.getLogger("fontes")

DESCONTO_MINIMO = int((os.getenv("DESCONTO_MINIMO") or "25"))
NOTA_MINIMA = float((os.getenv("NOTA_MINIMA") or "4.5"))
VENDAS_MINIMAS = int((os.getenv("VENDAS_MINIMAS") or "20"))
# Comissão: quanto mais alta, mais o produto é preferido (peso por ponto percentual)
PESO_COMISSAO = float((os.getenv("PESO_COMISSAO") or "2"))
# Página de cupons da Shopee (vira link de afiliado e aparece nos posts da Shopee)
CUPONS_SHOPEE_URL = os.getenv("CUPONS_SHOPEE") or "https://shopee.com.br/user/voucher-wallet"


def pontuar(desconto, nota, vendas) -> float:
    """Nota de 0 a ~100 para escolher a melhor oferta: desconto + avaliação + vendas."""
    import math
    return (desconto or 0) + max((nota or 0) - 4.0, 0) * 25 + min(math.log10((vendas or 0) + 1), 4) * 5

def bonus_preco(preco) -> float:
    """Pontos extras para produtos de valor maior (para não vir só coisa muito barata)."""
    import math
    return min(math.log10(max(preco or 1, 1)), 4) * 6  # R$ 10 -> 6 pts, R$ 100 -> 12, R$ 1.000 -> 18


# Palavras usadas para buscar ofertas em cada categoria (pode editar à vontade)
CATEGORIAS = {
    "alimentos": ["chocolate", "café em grãos", "café em cápsulas", "panetone", "azeite", "castanhas", "biscoito", "achocolatado", "cesta de natal"],
    "brinquedos": ["brinquedo infantil", "boneca", "carrinho de controle remoto", "blocos de montar", "jogo de tabuleiro", "pelúcia", "massinha de modelar", "brinquedo educativo"],
    "cabelo": ["óleo capilar", "kit shampoo condicionador", "máscara capilar", "secador de cabelo", "chapinha", "escova secadora", "leave-in", "babyliss"],
    "maquiagem": ["kit maquiagem", "base líquida", "paleta de sombras", "batom", "pincel de maquiagem", "máscara de cílios", "corretivo", "pó compacto"],
    "bebe": ["shampoo infantil", "condicionador infantil", "fralda", "lenço umedecido", "roupa de bebê", "body bebê", "kit higiene bebê", "mamadeira"],
    "moda": [
        "bermuda jeans masculina", "bermuda masculina", "bermuda tactel masculina", "bermuda moletom masculina",
        "bermuda jeans feminina", "camiseta masculina", "camiseta básica algodão", "kit camisetas masculinas",
        "camiseta oversized", "camiseta nike", "camiseta adidas", "camiseta puma", "camiseta feminina",
        "regata masculina", "regata dry fit", "regata feminina", "regata nike", "regata adidas",
        "roupa infantil", "conjunto infantil", "vestido feminino", "conjunto feminino", "pijama",
    ],
    "eletronicos": ["fone bluetooth", "smartwatch", "caixa de som bluetooth", "carregador turbo", "power bank", "smart tv", "câmera wifi", "projetor"],
    "celulares": ["smartphone samsung", "smartphone motorola", "xiaomi redmi", "iphone", "capinha celular", "película celular"],
    "cozinha": ["jogo de panelas", "copos de vidro", "jogo de taças", "forno elétrico", "air fryer", "jogo de facas", "potes herméticos", "liquidificador", "garrafa térmica"],
    "casa": ["geladeira", "fogão", "micro-ondas", "forno elétrico", "máquina de lavar", "aspirador de pó", "ventilador", "purificador de água", "cooktop", "lava e seca", "máquina de secar"],
    "informatica": ["placa mãe", "memória ram ddr4", "memória ram ddr5", "ssd", "ssd nvme", "hd externo", "pendrive", "mouse sem fio", "teclado sem fio", "teclado e mouse com fio"],
    "gamer": ["headset gamer", "mouse gamer", "teclado mecânico gamer", "cadeira gamer", "controle ps5", "mousepad gamer", "action figure", "funko pop", "caneca geek"],
    "pets": ["ração para cachorro", "ração para gato", "areia para gato", "tapete higiênico", "sachê para gato", "petisco para cachorro", "petisco para gato", "arranhador para gato", "cama para cachorro"],
    "ferramentas": ["parafusadeira", "furadeira", "kit ferramentas", "jogo de chaves", "esmerilhadeira", "serra tico-tico", "trena a laser", "caixa de ferramentas", "lavadora de alta pressão"],
    "computadores": ["notebook", "computador", "pc gamer", "monitor gamer", "all in one"],
    "nerd": ["impressora 3d", "filamento pla", "colecionável", "luminária geek", "quadro geek", "camiseta geek", "boneco colecionável", "miniatura colecionável"],
    "achadinhos": ["achadinhos", "achadinho cozinha", "achadinho casa", "utilidades domésticas"],
    "cama": [
        "lençol casal", "lençol queen", "lençol king size", "lençol solteiro",
        "jogo de cama casal", "jogo de cama queen", "jogo de cama king size", "jogo de cama solteiro",
        "jogo de lençol casal 400 fios", "jogo de lençol queen 400 fios", "jogo de lençol king 400 fios",
        "travesseiro", "travesseiro nasa", "kit 2 travesseiros",
        "capa de colchão", "protetor de colchão impermeável", "capa de colchão queen", "capa de colchão king",
        "edredom casal", "cobre leito queen",
    ],
    "limpeza": [
        "detergente", "sabão em pó", "sabão líquido", "sabão líquido para roupas", "sabonete líquido",
        "amaciante", "desinfetante", "limpador multiuso", "veja limpador", "água sanitária",
        "kit produtos de limpeza", "limpa vidros", "esponja de limpeza", "mop giratório",
    ],
    "utilidades": [
        "utilidades domésticas", "mixer", "mixer de mão", "concha inox", "kit utensílios inox",
        "tábua de inox", "tábua de corte inox", "escorredor de louça", "jogo de talheres inox",
        "organizador de cozinha", "lixeira inox", "panela de pressão", "espremedor de frutas",
    ],
    "tenis": [
        "tênis nike original", "tênis nike masculino", "tênis nike feminino", "tênis adidas original",
        "tênis adidas masculino", "tênis adidas feminino", "tênis puma original", "tênis puma masculino",
        "tênis new balance original", "tênis asics original", "tênis mizuno original", "tênis fila original",
        "tênis olympikus", "tênis vans original", "tênis all star converse", "tênis under armour",
        "tênis feminino original", "tênis masculino original",
    ],
    "automotivo": [
        "tapete de carro", "tapete automotivo borracha", "tapete carpete carro",
        "pneu aro 13", "pneu aro 14", "pneu aro 15", "pneu aro 16", "pneu aro 17",
    ],
}

# ------------------------------------------------------------------ DESTAQUE (roupas e tênis)
# Categorias que aparecem com mais frequência no canal e com filtro de qualidade mais rígido
DESTAQUE = [c.strip() for c in (os.getenv("DESTAQUE") or "moda,tenis").split(",") if c.strip()]
NOTA_MINIMA_DESTAQUE = float((os.getenv("NOTA_MINIMA_DESTAQUE") or "4.7"))
VENDAS_MINIMAS_DESTAQUE = int((os.getenv("VENDAS_MINIMAS_DESTAQUE") or "100"))
MARCAS = ["nike", "adidas", "puma", "new balance", "asics", "mizuno", "fila", "olympikus",
          "vans", "converse", "all star", "under armour"]


def marca_ok(termo: str, nome: str) -> bool:
    """Se a busca é por uma marca (ex.: 'tênis nike'), o produto precisa ter a marca no nome."""
    t, n = (termo or "").lower(), (nome or "").lower()
    for m in MARCAS:
        if m in t:
            return m in n or (m == "all star" and "converse" in n) or (m == "converse" and "all star" in n)
    return True


# ------------------------------------------------------------------ DESCONTO E PREÇO
# Produtos caros aceitam desconto menor; produtos baratos precisam de desconto maior.
PRECO_CARO = float((os.getenv("PRECO_CARO") or "100"))        # a partir de R$ 100 = "caro"
DESCONTO_CAROS = int((os.getenv("DESCONTO_CAROS") or "5"))     # caros: 5% OFF ou mais
DESCONTO_BARATOS = int((os.getenv("DESCONTO_BARATOS") or "10"))  # baratos: 10% OFF ou mais
PRECO_MINIMO = float((os.getenv("PRECO_MINIMO") or "8"))       # nada abaixo de R$ 8
# DESCONTO_MINIMO antigo continua existindo só para quem já usava; não é mais o filtro principal
DESCONTO_MINIMO = min(DESCONTO_CAROS, DESCONTO_BARATOS)


def desconto_ok(desconto, preco) -> bool:
    """Caro (>= PRECO_CARO): 5%+ de desconto. Barato: 10%+. Abaixo de R$ 8: fora."""
    if not preco or preco < PRECO_MINIMO:
        return False
    minimo = DESCONTO_CAROS if preco >= PRECO_CARO else DESCONTO_BARATOS
    return (desconto or 0) >= minimo


# Faixas de preço para misturar produtos baratos e caros no canal
FAIXAS_PRECO = [("barato", 0, 60), ("medio", 60, 250), ("caro", 250, 10**9)]


def faixa_de(preco) -> str:
    for nome, ini, fim in FAIXAS_PRECO:
        if ini <= (preco or 0) < fim:
            return nome
    return "caro"


def desconto_minimo_para(termo: str = "") -> int:
    """Menor desconto aceito em qualquer faixa (usado para pedir a busca às APIs)."""
    return DESCONTO_MINIMO


def _num(v) -> float | None:
    try:
        n = float(str(v).replace(",", "."))
        return n if n > 0 else None
    except (TypeError, ValueError):
        return None


# =============================================================== SHOPEE
class Shopee:
    """Shopee Affiliate Open API (affiliate.shopee.com.br > Open API)."""

    nome = "Shopee"
    URL = (os.getenv("SHOPEE_API_URL") or "https://open-api.affiliate.shopee.com.br/graphql")

    def __init__(self):
        self.app_id = (os.getenv("SHOPEE_APP_ID") or "").strip()
        self.secret = (os.getenv("SHOPEE_SECRET") or "").strip()

    @property
    def ativa(self):
        return bool(self.app_id and self.secret)

    def _chamar(self, query: str) -> dict:
        payload = json.dumps({"query": query}, separators=(",", ":"))
        ts = str(int(time.time()))
        assinatura = hashlib.sha256((self.app_id + ts + payload + self.secret).encode()).hexdigest()
        r = httpx.post(
            self.URL,
            content=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"SHA256 Credential={self.app_id}, Timestamp={ts}, Signature={assinatura}",
            },
            timeout=20,
        )
        r.raise_for_status()
        dados = r.json()
        if dados.get("errors"):
            raise RuntimeError(f"Shopee: {dados['errors']}")
        return dados["data"]

    _com_comissao = True  # se a API recusar os campos de comissão, volta para a busca simples

    def _nodes(self, termo_seguro: str) -> list:
        base = "itemId productName price priceMin priceMax priceDiscountRate imageUrl offerLink shopName sales ratingStar"
        if Shopee._com_comissao:
            q = ('{productOfferV2(keyword: "%s", sortType: 2, page: 1, limit: 40)'
                 "{nodes{%s commissionRate}}}" % (termo_seguro, base))
            for tentativa in (1, 2):  # o "System Error" da Shopee costuma passar na 2ª tentativa
                try:
                    return self._chamar(q)["productOfferV2"]["nodes"] or []
                except Exception as ex:
                    if tentativa == 2:
                        log.info("Shopee: busca com comissão falhou 2x (%s); usando a busca simples", str(ex)[:60])
                    else:
                        time.sleep(2)
        q = '{productOfferV2(keyword: "%s", sortType: 2, page: 1, limit: 30){nodes{%s}}}' % (termo_seguro, base)
        for tentativa in (1, 2):
            try:
                return self._chamar(q)["productOfferV2"]["nodes"] or []
            except Exception:
                if tentativa == 2:
                    raise
                time.sleep(2)

    _cupons = None  # link de afiliado da página de cupons (gerado 1 vez por execução)

    def link_cupons(self) -> str | None:
        if Shopee._cupons is None:
            try:
                Shopee._cupons = self.link_afiliado(CUPONS_SHOPEE_URL) or ""
            except Exception as ex:
                log.warning("Shopee: não consegui gerar o link dos cupons (%s)", str(ex)[:80])
                Shopee._cupons = ""
        return Shopee._cupons or None

    def link_afiliado(self, url: str) -> str | None:
        """Transforma qualquer link da Shopee em link de afiliado (shope.ee)."""
        q = 'mutation{generateShortLink(input:{originUrl:"%s",subIds:["cupons"]}){shortLink}}' % url.replace('"', "")
        return (self._chamar(q).get("generateShortLink") or {}).get("shortLink")

    def buscar(self, categoria: str, termo: str) -> list[dict]:
        termo_seguro = termo.replace('"', "")
        nodes = self._nodes(termo_seguro)
        ofertas = []
        for n in nodes:
            taxa = _num(n.get("priceDiscountRate")) or 0
            desconto = int(round(taxa * 100 if taxa < 1 else taxa))
            preco = _num(n.get("priceMin")) or _num(n.get("price"))
            nota = _num(n.get("ratingStar")) or 0
            if not desconto_ok(desconto, preco) or not n.get("offerLink"):
                continue
            vendas = int(_num(n.get("sales")) or 0)
            if categoria in DESTAQUE:
                if nota < NOTA_MINIMA_DESTAQUE or vendas < VENDAS_MINIMAS_DESTAQUE:
                    continue
                if not marca_ok(termo, n.get("productName")):
                    continue
            elif nota < NOTA_MINIMA or vendas < VENDAS_MINIMAS:
                continue
            extras = []
            if vendas >= 100:
                extras.append(f"🔥 Mais de {vendas:,} vendidos".replace(",", "."))
            if nota:
                extras.append(f"⭐ Nota {nota:.1f}")
            link_cupons = self.link_cupons()
            if link_cupons:
                extras.append(f"🎟️ Pegue seus cupons aqui: {link_cupons}")
            else:
                extras.append("🎟️ Antes de pagar, resgate os cupons da loja e de frete grátis")
            com = _num(n.get("commissionRate")) or 0
            comissao = round(com * 100 if com < 1 else com, 1)  # em %
            ofertas.append({
                "id": f"shopee-{n['itemId']}",
                "pontos": pontuar(desconto, nota, vendas) + comissao * PESO_COMISSAO + bonus_preco(preco),
                "comissao": comissao,
                "loja": "Shopee",
                "categoria": categoria,
                "nome": n.get("productName", "").strip(),
                "preco_por": preco,
                "preco_de": None,  # a API só informa o % de desconto
                "desconto": desconto,
                "link": n["offerLink"],
                "foto": n.get("imageUrl"),
                "extras": extras,
            })
        return ofertas


# =============================================================== AMAZON
class Amazon:
    """
    Amazon Creators API (substituta da antiga PA-API).
    Credenciais: Amazon Associados > Ferramentas > Creators API.
    """

    nome = "Amazon"

    def __init__(self):
        self.cred_id = (os.getenv("AMAZON_CREDENTIAL_ID") or "").strip()
        self.cred_secret = (os.getenv("AMAZON_CREDENTIAL_SECRET") or "").strip()
        self.versao = (os.getenv("AMAZON_VERSION") or "2.1").strip()
        self.tag = (os.getenv("AMAZON_TAG") or "").strip()
        self._api = None

    @property
    def ativa(self):
        return bool(self.cred_id and self.cred_secret and self.tag)

    def _cliente(self):
        if self._api is None:
            from amazon_creatorsapi import AmazonCreatorsApi  # pacote python-amazon-paapi 7+
            self._api = AmazonCreatorsApi(
                self.cred_id, self.cred_secret, self.versao, self.tag, country="BR", throttling=1.5
            )
        return self._api

    _inelegivel = False  # conta ainda sem acesso à API (precisa de vendas qualificadas)

    def buscar(self, categoria: str, termo: str) -> list[dict]:
        from amazon_creatorsapi.errors import ItemsNotFoundError
        if Amazon._inelegivel:
            return []
        try:
            resultado = self._cliente().search_items(
                keywords=termo, min_saving_percent=desconto_minimo_para(termo), item_count=10, min_reviews_rating=4
            )
        except ItemsNotFoundError:
            return []
        except Exception as ex:
            if "AssociateNotEligible" in str(ex):
                log.info("Amazon: conta ainda não liberada na API (AssociateNotEligible); Amazon só pela planilha")
                Amazon._inelegivel = True
                return []
            raise
        ofertas = []
        for item in getattr(resultado, "items", None) or []:
            try:
                preco_obj = item.offers_v2.listings[0].price
                preco = preco_obj.money.amount
                desconto = int(getattr(preco_obj.savings, "percentage", 0) or 0)
                base = getattr(preco_obj, "saving_basis", None)
                preco_de = base.money.amount if base and base.money else None
                nome = item.item_info.title.display_value
                foto = item.images.primary.large.url
            except (AttributeError, IndexError, TypeError):
                continue
            if not desconto_ok(desconto, float(preco or 0)):
                continue
            extras = []
            rev = getattr(item, "customer_reviews", None)
            nota = getattr(getattr(rev, "star_rating", None), "value", None)
            if nota:
                extras.append(f"⭐ Nota {float(nota):.1f}")
            ofertas.append({
                "id": f"amazon-{item.asin}",
                "loja": "Amazon",
                "categoria": categoria,
                "nome": nome,
                "preco_por": float(preco),
                "preco_de": float(preco_de) if preco_de else None,
                "desconto": desconto,
                "link": item.detail_page_url,  # já vem com a sua tag de afiliado
                "foto": foto,
                "extras": extras,
            })
        return ofertas


# ======================================================== MERCADO LIVRE
# Parâmetros do link de afiliado (os mesmos do "Link completo" do Gerador de links).
# Não são senha: aparecem em todo link de afiliado que você compartilha.
ML_PARAMS_PADRAO = "matt_word=promodamao&matt_tool=78683444"


# Categorias do bot -> categorias do Mercado Livre (para a lista de mais vendidos)
CATEGORIAS_ML = {
    "alimentos": "MLB1403", "brinquedos": "MLB1132", "cabelo": "MLB1246", "maquiagem": "MLB1246",
    "bebe": "MLB1384", "moda": "MLB1430", "eletronicos": "MLB1000", "celulares": "MLB1051",
    "cozinha": "MLB1574", "casa": "MLB5726", "informatica": "MLB1648", "gamer": "MLB1144",
    "ferramentas": "MLB263532", "pets": "MLB1071",
    "cama": "MLB1574", "limpeza": "MLB1574", "utilidades": "MLB1574",
    "tenis": "MLB1430", "automotivo": "MLB1747",
}


class MercadoLivre:
    """
    Busca ofertas no Mercado Livre pela API oficial (developers.mercadolivre.com.br)
    e monta o link com os seus parâmetros de afiliado (matt_word/matt_tool).

    1º tenta a busca por palavra (/sites/MLB/search).
    Se a API recusar (o ML restringiu a busca para alguns apps), usa os
    "mais vendidos" da categoria (/highlights) e confere preço e desconto de cada um.
    """

    nome = "Mercado Livre"
    API = "https://api.mercadolibre.com"
    _items_bloqueado = False

    def __init__(self):
        self.client_id = (os.getenv("ML_CLIENT_ID") or "").strip()
        self.secret = (os.getenv("ML_CLIENT_SECRET") or "").strip()
        self.params_afiliado = ((os.getenv("ML_AFILIADO_PARAMS") or "").strip() or ML_PARAMS_PADRAO).lstrip("?&")
        self._token, self._expira = None, 0
        self._busca_bloqueada = False
        self._sem_acesso = False

    @property
    def ativa(self):
        return bool(self.client_id and self.secret and self.params_afiliado)

    def _token_valido(self) -> str:
        if self._token and time.time() < self._expira:
            return self._token
        r = httpx.post(
            f"{self.API}/oauth/token",
            data={"grant_type": "client_credentials", "client_id": self.client_id, "client_secret": self.secret},
            timeout=20,
        )
        r.raise_for_status()
        d = r.json()
        self._token, self._expira = d["access_token"], time.time() + int(d.get("expires_in", 21600)) - 300
        return self._token

    def _get(self, caminho: str, **params):
        r = httpx.get(
            f"{self.API}{caminho}", params=params or None, timeout=20,
            headers={"Authorization": f"Bearer {self._token_valido()}"},
        )
        r.raise_for_status()
        return r.json()

    def _link(self, permalink: str) -> str:
        link = (permalink or "").split("#")[0]
        return link + ("&" if "?" in link else "?") + self.params_afiliado

    def _oferta(self, categoria, id_, nome, preco, original, permalink, foto, frete=False):
        preco, original = _num(preco), _num(original)
        if not preco or not original or original <= preco or not permalink:
            return None
        desconto = round((1 - preco / original) * 100)
        if not desconto_ok(desconto, preco):
            return None
        extras = []
        if frete:
            extras.append("🚚 Frete grátis")
        extras.append("🎟️ Confira os cupons na página do produto antes de pagar")
        foto = (foto or "").replace("http://", "https://").replace("-I.jpg", "-O.jpg")
        return {
            "id": f"ml-{id_}",
            "pontos": pontuar(desconto, 4.6, 100) + bonus_preco(preco),
            "loja": "Mercado Livre",
            "categoria": categoria,
            "nome": (nome or "").strip(),
            "preco_por": preco,
            "preco_de": original,
            "desconto": desconto,
            "link": self._link(permalink),
            "foto": foto or None,
            "extras": extras,
        }

    def _busca_palavra(self, categoria, termo):
        d = self._get("/sites/MLB/search", q=termo, limit=50)
        out = []
        for it in d.get("results", []):
            o = self._oferta(categoria, it.get("id"), it.get("title"), it.get("price"), it.get("original_price"),
                             it.get("permalink"), it.get("thumbnail"),
                             (it.get("shipping") or {}).get("free_shipping"))
            if o:
                out.append(o)
        return out

    def _busca_mais_vendidos(self, categoria, termo):
        cat_id = CATEGORIAS_ML.get(categoria)
        if not cat_id:
            return []
        conteudo = (self._get(f"/highlights/MLB/category/{cat_id}") or {}).get("content", [])
        out = []
        for c in conteudo[:20]:
            if c.get("type") == "ITEM" and MercadoLivre._items_bloqueado:
                continue  # o ML recusa /items para este app: só usa as páginas de catálogo
            try:
                if c.get("type") == "ITEM":
                    try:
                        it = self._get(f"/items/{c['id']}")
                    except httpx.HTTPStatusError as ex:
                        if ex.response.status_code == 403:
                            MercadoLivre._items_bloqueado = True
                            log.info("ML: /items recusado (403); usando só as páginas de catálogo")
                        raise
                    o = self._oferta(categoria, it.get("id"), it.get("title"), it.get("price"),
                                     it.get("original_price"), it.get("permalink"),
                                     ((it.get("pictures") or [{}])[0]).get("secure_url") or it.get("thumbnail"),
                                     (it.get("shipping") or {}).get("free_shipping"))
                else:  # PRODUCT / USER_PRODUCT (página de catálogo)
                    pr = self._get(f"/products/{c['id']}")
                    bb = pr.get("buy_box_winner") or {}
                    foto = ((pr.get("pictures") or [{}])[0]).get("url")
                    o = self._oferta(categoria, c["id"], pr.get("name"), bb.get("price"),
                                     bb.get("original_price"), pr.get("permalink"), foto,
                                     (bb.get("shipping") or {}).get("free_shipping"))
            except Exception as ex:
                log.info("ML: pulei %s (%s)", c.get("id"), str(ex).split(" for url")[0])
                continue
            if o:
                out.append(o)
        return out

    def buscar(self, categoria: str, termo: str) -> list[dict]:
        if self._sem_acesso:
            return []
        if not self._busca_bloqueada:
            try:
                return self._busca_palavra(categoria, termo)
            except httpx.HTTPStatusError as ex:
                if ex.response.status_code not in (401, 403):
                    raise
                log.info("ML: busca por palavra recusada (%s); usando os mais vendidos", ex.response.status_code)
                self._busca_bloqueada = True
        try:
            return self._busca_mais_vendidos(categoria, termo)
        except httpx.HTTPStatusError as ex:
            if ex.response.status_code not in (401, 403):
                raise
            # O ML ainda não liberou a busca para este app: não tenta de novo nesta execução
            log.info("ML: API sem acesso às buscas (%s); ofertas do ML só pela planilha", ex.response.status_code)
            self._sem_acesso = True
            return []


# ======================================================== MAGAZINE LUIZA
# Loja no Parceiro Magalu e API oficial de links (https://ia.magalu.com.br/static/link.html).
# A API recebe o código do produto e devolve nome, preço, desconto, foto, parcelas
# e o link com a sua comissão. Ela NÃO busca produtos: a lista fica em magalu.csv
# (sku;categoria), montada a partir de buscas no site do Magalu.
MAGALU_LOJA = (os.getenv("MAGALU_LOJA") or "promodamao").strip().lower().removeprefix("magazine")
MAGALU_API = os.getenv("MAGALU_API") or "https://ia.magalu.com.br/api/v1/links/generate"


def sku_magalu(url: str) -> str | None:
    """Código do produto num link do Magalu (o que vem depois de /p/)."""
    import re
    m = re.search(r"/p/([a-z0-9]{6,14})(?:/|$|\?)", url or "", re.I)
    return m.group(1) if m else None


def magalu_api(sku: str) -> dict:
    r = httpx.post(
        MAGALU_API,
        json={"store_name": MAGALU_LOJA, "navigation_id": sku, "utm_source": "telegram",
              "utm_medium": "bot", "utm_campaign": "lalatstore"},
        timeout=20,
    )
    r.raise_for_status()
    d = r.json()
    if d.get("status") != "success":
        raise RuntimeError(d.get("detail") or "Magalu: produto não encontrado")
    return d


def link_magalu(url: str, completo: bool = False):
    """Link comum do Magalu -> link com a sua comissão (pela API oficial).
    Se a API falhar, devolve o link original.
    completo=True devolve (link curto, link do site): o link curto (onelink.me)
    não mostra a foto no WhatsApp; o do site (magazineluiza.com.br, com a
    mesma comissão) mostra."""
    sku = sku_magalu(url)
    curto = site = url
    if sku:
        try:
            d = magalu_api(sku)
            curto = d.get("shortlink_url") or d.get("affiliate_url") or d.get("web_affiliate_url") or url
            site = d.get("web_affiliate_url") or curto
        except Exception as ex:
            log.warning("Magalu: não consegui gerar o link de %s (%s)", sku, str(ex)[:80])
    return (curto, site) if completo else curto


class Magalu:
    nome = "Magalu"

    def __init__(self, arquivo: Path | None = None):
        self.arquivo = arquivo or Path(__file__).resolve().parent / "magalu.csv"
        self._lista = None
        self._fora = False  # API fora do ar nesta execução

    def lista(self) -> list[tuple[str, str]]:
        if self._lista is None:
            self._lista = []
            try:
                for linha in self.arquivo.read_text(encoding="utf-8").splitlines()[1:]:
                    partes = [x.strip() for x in linha.split(";")]
                    if len(partes) >= 2 and partes[0]:
                        self._lista.append((partes[0], partes[1]))
            except FileNotFoundError:
                pass
        return self._lista

    @property
    def ativa(self):
        return bool(self.lista()) and not self._fora

    def oferta(self, sku: str, categoria: str) -> dict | None:
        d = magalu_api(sku)
        preco = _num(d.get("price_to") or d.get("price"))
        de = _num(d.get("price_from") or d.get("original_price"))
        if not preco or not de or de <= preco:
            return None
        desconto = round((1 - preco / de) * 100)
        if not desconto_ok(desconto, preco):
            return None
        link = d.get("shortlink_url") or d.get("affiliate_url") or d.get("web_affiliate_url")
        if not link or not d.get("title"):
            return None
        extras = []
        if d.get("installment_text") and not str(d["installment_text"]).startswith("1x"):
            extras.append(f"💳 {d['installment_text']}")
        extras.append("💙 Oferta Magazine Luiza")
        return {
            "id": f"magalu-{sku}",
            "pontos": pontuar(desconto, 4.6, 100) + bonus_preco(preco),
            "loja": "Magalu",
            "categoria": categoria,
            "nome": d["title"].strip().rstrip(","),
            "preco_por": preco,
            "preco_de": de,
            "desconto": desconto,
            "link": link,
            # no WhatsApp vai o link do site: o onelink.me não gera prévia com foto
            "link_whatsapp": d.get("web_affiliate_url") or link,
            "foto": d.get("image_url"),
            "extras": extras,
        }

    def buscar(self, categoria: str, termo: str = "") -> list[dict]:
        if self._fora:
            return []
        skus = [s for s, c in self.lista() if c == categoria]
        random.shuffle(skus)
        ofertas = []
        for sku in skus[:6]:  # confere até 6 produtos da categoria por vez
            try:
                o = self.oferta(sku, categoria)
            except httpx.HTTPStatusError as ex:
                if ex.response.status_code in (400, 404, 422):  # produto saiu do ar: pula só ele
                    log.info("Magalu: pulei %s (%s)", sku, ex.response.status_code)
                    continue
                log.warning("Magalu: API não respondeu (%s); pulando o Magalu nesta execução", str(ex)[:80])
                self._fora = True
                break
            except httpx.HTTPError as ex:
                log.warning("Magalu: API não respondeu (%s); pulando o Magalu nesta execução", str(ex)[:80])
                self._fora = True
                break
            except Exception as ex:
                log.info("Magalu: pulei %s (%s)", sku, str(ex)[:60])
                continue
            if o:
                ofertas.append(o)
        return ofertas


# ================================================ PLANILHA LALA T STORE
def _loja_do_link(link: str, loja: str = "") -> tuple[str, list[str]]:
    """Descobre a loja pela coluna 'loja' (opcional) ou pelo próprio link."""
    l = ((loja or "") + " " + link).lower()
    if "magalu" in l or "magazineluiza" in l or "magazinevoce" in l:
        return "Magalu", ["💙 Oferta Magazine Luiza"]
    if "amazon" in l or "amzn." in l:
        return "Amazon", ["📦 Oferta Amazon"]
    if "shopee" in l or "shp.ee" in l:
        return "Shopee", ["🧡 Achadinho da Shopee"]
    if "mercadoli" in l or "meli.la" in l:
        return "Mercado Livre", ["💛 Oferta Mercado Livre"]
    return "TikTok Shop", ["💖 Achadinho da vitrine Lala T Store no TikTok Shop"]


class PlanilhaLala:
    """
    Produtos da Lala T Store (TikTok Shop) num arquivo CSV:
      nome;preco;preco_de;link;foto;chamada;categoria
    """

    nome = "Lala T Store"

    def __init__(self, arquivo: Path):
        self.arquivo = arquivo
        # Planilha do Google publicada como CSV (Arquivo > Compartilhar > Publicar na Web > CSV)
        self.url = (os.getenv("LALA_PLANILHA_URL") or "").strip()
        self._cache = None

    @property
    def ativa(self):
        return bool(self.produtos())

    def _texto_csv(self) -> str:
        if self.url:
            try:
                r = httpx.get(self.url, timeout=20, follow_redirects=True)
                r.raise_for_status()
                return r.content.decode("utf-8-sig")
            except Exception as e:
                log.warning("Não consegui ler a planilha do Google (%s); usando o arquivo local", e)
        try:
            return self.arquivo.read_text(encoding="utf-8-sig")
        except FileNotFoundError:
            return ""

    def produtos(self) -> list[dict]:
        if self._cache is not None:
            return list(self._cache)
        texto = self._texto_csv()
        if not texto.strip():
            self._cache = []
            return []
        amostra = texto[:2048]
        sep = ";" if amostra.count(";") > amostra.count(",") else ","
        import io
        linhas = list(csv.DictReader(io.StringIO(texto), delimiter=sep))
        produtos = []
        for i, l in enumerate(linhas):
            l = {k.strip().lower(): (v or "").strip() for k, v in l.items() if k}
            if l.get("ativo", "sim").lower() in ("nao", "não", "n", "0", "false"):
                continue
            if l.get("nome", "").upper().startswith("EXEMPLO"):
                continue
            preco = _num((l.get("preco") or "").replace("R$", "").replace(".", "").replace(",", ".")) \
                if "," in (l.get("preco") or "") else _num((l.get("preco") or "").replace("R$", ""))
            if not l.get("nome") or not l.get("link") or not preco:
                continue
            de_txt = (l.get("preco_de") or "").replace("R$", "")
            preco_de = _num(de_txt.replace(".", "").replace(",", ".")) if "," in de_txt else _num(de_txt)
            loja, extras = _loja_do_link(l["link"], l.get("loja"))
            link_whatsapp = None
            if loja == "Magalu":  # link comum do Magalu vira link com a sua comissão (API oficial)
                l["link"], link_whatsapp = link_magalu(l["link"], completo=True)
            produtos.append({
                "id": f"lala-{hashlib.md5(l['link'].encode()).hexdigest()[:10]}",
                "loja": loja,
                "categoria": l.get("categoria") or "geral",
                "nome": l["nome"],
                "preco_por": preco,
                "preco_de": preco_de,
                "desconto": round((1 - preco / preco_de) * 100) if preco_de and preco_de > preco else None,
                "link": l["link"],
                "link_whatsapp": link_whatsapp,
                "foto": l.get("foto") or None,
                "chamada": l.get("chamada") or None,
                "a_partir": (l.get("a_partir_de") or "").lower() in ("sim", "s", "x", "1"),
                "extras": extras,
            })
            # cupom: código curto (ex.: NATAL10) vira "Use o cupom"; frase vira linha extra
            cupom = (l.get("cupom") or "").strip()
            if cupom:
                if " " in cupom or len(cupom) > 25:
                    produtos[-1]["extras"].insert(0, f"🎟️ {cupom}")
                else:
                    produtos[-1]["cupom"] = cupom
            if (l.get("erro_preco") or "").lower() in ("sim", "s", "x", "1"):
                produtos[-1]["erro_preco"] = True
                produtos[-1]["extras"].insert(0, "🚨 Preço muito abaixo do normal, pode ser corrigido a qualquer momento!")
        self._cache = produtos
        return list(produtos)

    def buscar(self, categoria: str = "", termo: str = "") -> list[dict]:
        p = self.produtos()
        random.shuffle(p)
        return p
