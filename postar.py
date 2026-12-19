"""
Postagem automática (roda no GitHub Actions a cada 15 min e posta de 7 em 7 min, de graça).

A cada execução decide sozinho, pelo horário de Brasília:
  - 8h (primeira execução do dia) -> mensagem de BOM DIA
  - entre 8h e 22h                -> posta 1 oferta (no máximo 1 a cada INTERVALO_MINUTOS)
  - 22h (primeira execução)       -> mensagem de BOA NOITE e para até o dia seguinte

Uso manual:
  python postar.py            -> modo automático (o que o horário mandar)
  python postar.py oferta     -> força uma oferta agora
  python postar.py bomdia | boanoite | teste
Com SIMULAR=1 nada é enviado: só mostra na tela.
"""

import json
import logging
import re
import os
import random
import sys
import time
from datetime import datetime, timedelta
from urllib.parse import quote
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

import frases
from bot import montar_post  # mesmo modelo de post do bot manual
from fontes import CATEGORIAS, DESTAQUE, FAIXAS_PRECO, Amazon, Magalu, MercadoLivre, PlanilhaLala, Shopee, faixa_de, marca_ok

PASTA = Path(__file__).resolve().parent
ARQ_ESTADO = PASTA / "estado.json"
FUSO = ZoneInfo("America/Sao_Paulo")

TOKEN = (os.getenv("BOT_TOKEN") or "").strip()
CANAL = (os.getenv("CANAL_ID") or "").strip()
HORA_INICIO = int((os.getenv("HORA_INICIO") or "8"))
HORA_FIM = int((os.getenv("HORA_FIM") or "22"))
INTERVALO = int((os.getenv("INTERVALO_MINUTOS") or "7"))
# Quantas postagens cada execução do GitHub faz (espera INTERVALO entre elas).
# O agendador do GitHub não roda de 7 em 7 min com precisão, então cada execução
# posta, espera e posta de novo.
POSTS_POR_EXECUCAO = int((os.getenv("POSTS_POR_EXECUCAO") or "2"))
LALA_A_CADA = int((os.getenv("LALA_A_CADA") or "5"))  # 1 produto da Lala a cada N posts
DESTAQUE_A_CADA = int((os.getenv("DESTAQUE_A_CADA") or "4"))  # 1 post de roupa/tênis a cada N posts (0 = desliga)
NAO_REPETIR_DIAS = int((os.getenv("NAO_REPETIR_DIAS") or "7"))
SIMULAR = (os.getenv("SIMULAR") or "") == "1"
# "Peça seu produto": horários (Brasília) e WhatsApp que recebe os pedidos
PEDIDO_HORAS = [int(h) for h in (os.getenv("PEDIDO_HORAS") or "11,15,19").split(",") if h.strip()]
PEDIDO_WHATSAPP = re.sub(r"\D", "", os.getenv("PEDIDO_WHATSAPP") or "5511954577910")
PEDIDO_TEXTO = "Olá! Vim da página de ofertas da Lala T Store e quero pedir um produto: "
PEDIDO_LINK_CURTO = f"https://wa.me/{PEDIDO_WHATSAPP}"
# "Cupons do dia": horários (Brasília) da mensagem com os links de cupons de cada loja
CUPONS_HORAS = [int(h) for h in (os.getenv("CUPONS_HORAS") or "10,17,21").split(",") if h.strip()]
CUPONS_AMAZON = os.getenv("CUPONS_AMAZON") or "https://www.amazon.com.br/coupons?tag=promodamao-20"
CUPONS_ML = os.getenv("CUPONS_ML") or "https://www.mercadolivre.com.br/cupons?matt_word=promodamao&matt_tool=78683444"
CUPONS_SHOPEE = os.getenv("CUPONS_SHOPEE") or "https://shopee.com.br/user/voucher-wallet"
# Chat privado que recebe a cópia de cada post no formato do WhatsApp (opcional)
WHATSAPP_CHAT_ID = (os.getenv("WHATSAPP_CHAT_ID") or "").strip()

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
log = logging.getLogger("postar")


# ------------------------------------------------------------------ estado
def carregar_estado() -> dict:
    try:
        return json.loads(ARQ_ESTADO.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def salvar_estado(e: dict):
    ARQ_ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def limpar_antigos(e: dict, agora: datetime):
    limite = (agora - timedelta(days=NAO_REPETIR_DIAS)).date().isoformat()
    e["postados"] = {k: v for k, v in e.get("postados", {}).items() if v >= limite}


# ---------------------------------------------------------------- telegram
def telegram(metodo: str, **dados):
    if SIMULAR:
        print(f"\n===== [SIMULAÇÃO] {metodo} =====")
        print(dados.get("caption") or dados.get("text"))
        if dados.get("photo"):
            print(f"[foto] {dados['photo']}")
        return {"ok": True}
    r = httpx.post(f"https://api.telegram.org/bot{TOKEN}/{metodo}", data=dados, timeout=30)
    resp = r.json()
    if not resp.get("ok"):
        raise RuntimeError(f"Telegram recusou ({metodo}): {resp.get('description')}")
    return resp


def enviar_texto(texto: str):
    telegram("sendMessage", chat_id=CANAL, text=texto, parse_mode="HTML", disable_web_page_preview="true")
    copia_whatsapp(texto)


def copia_whatsapp(texto: str, foto: str | None = None):
    """Manda pra você, no privado, a foto + o texto prontos pra colar no canal do WhatsApp."""
    if not WHATSAPP_CHAT_ID:
        return
    texto = re.sub(r"</?b>", "*", texto)
    texto = re.sub(r"<[^>]+>", "", texto)
    try:
        # Foto + texto numa mensagem só: é só tocar em Compartilhar > WhatsApp
        # que a imagem vai junto com a legenda.
        if foto and len(texto) <= 1024:
            try:
                telegram("sendPhoto", chat_id=WHATSAPP_CHAT_ID, photo=foto, caption=texto)
                return
            except Exception as e:
                log.warning("Foto da cópia falhou (%s), mandando separado", e)
        if foto:
            telegram("sendPhoto", chat_id=WHATSAPP_CHAT_ID, photo=foto)
        telegram("sendMessage", chat_id=WHATSAPP_CHAT_ID, text=texto, disable_web_page_preview="true")
    except Exception as e:  # a cópia nunca pode atrapalhar o post do canal
        log.warning("Cópia para o WhatsApp falhou: %s", e)


# ------------------------------------------------ página de prévia (WhatsApp)
# O WhatsApp não consegue ler a foto dos links do Magalu (o site bloqueia o robô
# de prévia). Então o bot cria uma paginazinha no GitHub Pages com a foto e o nome
# do produto, que abre direto o link de afiliado. No WhatsApp aparece a foto.
PAGES_URL = (os.getenv("PAGES_URL") or "https://rfellix.github.io/bot-ofertas-lalatstore").rstrip("/")
PASTA_PREVIAS = PASTA / "o"
LOJAS_COM_PREVIA = {"Magalu"}


def _publicar_previas():
    """Sobe as páginas novas para o GitHub na hora (o Pages publica em ~1 min)."""
    import subprocess
    if SIMULAR or not os.getenv("GITHUB_ACTIONS"):
        return
    cmds = [
        ["git", "config", "user.name", "bot-ofertas"],
        ["git", "config", "user.email", "bot-ofertas@users.noreply.github.com"],
        ["git", "add", "o"],
        ["git", "commit", "-q", "-m", "previa do WhatsApp"],
    ]
    try:
        for c in cmds:
            subprocess.run(c, cwd=PASTA, check=c[1] != "commit", capture_output=True, timeout=30)
        for _ in range(3):
            if subprocess.run(["git", "push", "-q"], cwd=PASTA, capture_output=True, timeout=60).returncode == 0:
                return
            subprocess.run(["git", "pull", "-q", "--rebase", "-X", "theirs"], cwd=PASTA, capture_output=True, timeout=60)
        log.warning("Prévia do WhatsApp: não consegui subir a página")
    except Exception as ex:
        log.warning("Prévia do WhatsApp falhou: %s", ex)


def pagina_previa(o: dict) -> str | None:
    """Cria o/<id>.html com foto + nome (para a prévia) que redireciona pro link de afiliado."""
    import html as _h
    if o.get("loja") not in LOJAS_COM_PREVIA or not o.get("foto") or not o.get("link"):
        return None
    try:
        PASTA_PREVIAS.mkdir(exist_ok=True)
        # apaga páginas com mais de 3 dias (a data vai no começo do nome do arquivo,
        # porque no GitHub a data de modificação dos arquivos é sempre "agora")
        hoje = datetime.now(FUSO).date()
        for f in PASTA_PREVIAS.glob("*.html"):
            try:
                dia = datetime.strptime(f.name[:8], "%Y%m%d").date()
            except ValueError:
                continue
            if (hoje - dia).days > 3:
                f.unlink()
        nome_arq = f"{hoje:%Y%m%d}-" + re.sub(r"[^a-z0-9-]", "", str(o["id"]).lower())[:60] + ".html"
        destino = o["link"]
        titulo = o["nome"][:120]
        preco = f"Por R$ {o['preco_por']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        e = lambda x: _h.escape(str(x), quote=True)
        # foto menor para a prévia (o WhatsApp ignora imagens muito pesadas)
        foto = re.sub(r"/\d{3,4}x\d{3,4}/", "/470x352/", o["foto"], count=1) if "mlcdn.com.br" in o["foto"] else o["foto"]
        (PASTA_PREVIAS / nome_arq).write_text(
            "<!DOCTYPE html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
            f"<title>{e(titulo)}</title>"
            f"<meta property=\"og:title\" content=\"{e(titulo)}\">"
            f"<meta property=\"og:description\" content=\"{e(preco)} · Lala T Store Ofertas\">"
            f"<meta property=\"og:image\" content=\"{e(foto)}\">"
            "<meta property=\"og:type\" content=\"product\">"
            "<meta name=\"robots\" content=\"noindex\">"
            f"<meta http-equiv=\"refresh\" content=\"0; url={e(destino)}\">"
            f"<script>location.replace({json.dumps(destino)})</script>"
            f"</head><body><a href=\"{e(destino)}\">Abrir oferta</a></body></html>",
            encoding="utf-8",
        )
        _publicar_previas()
        return f"{PAGES_URL}/o/{nome_arq}"
    except Exception as ex:
        log.warning("Prévia do WhatsApp falhou: %s", ex)
        return None


def enviar_oferta(o: dict):
    texto = montar_post(o, "telegram")
    foto_ok = False
    if o.get("foto") and len(texto) <= 1024:
        try:
            telegram("sendPhoto", chat_id=CANAL, photo=o["foto"], caption=texto, parse_mode="HTML")
            foto_ok = True
        except RuntimeError as e:  # foto inválida: manda só o texto
            log.warning("Foto falhou (%s), enviando sem foto", e)
    if not foto_ok:
        telegram("sendMessage", chat_id=CANAL, text=texto, parse_mode="HTML")
    previa = pagina_previa(o)
    if previa:
        o = {**o, "link_whatsapp": previa}
    copia_whatsapp(montar_post(o, "whatsapp"), o.get("foto") if foto_ok else None)


# ----------------------------------------------------------- achar oferta
def fontes_ativas():
    return [f for f in (Shopee(), Amazon(), MercadoLivre(), Magalu()) if f.ativa]


def escolher_oferta(e: dict) -> dict | None:
    postados = e.setdefault("postados", {})
    total = e.get("total_posts", 0)

    lala = PlanilhaLala(PASTA / "produtos_lalatstore.csv")
    if LALA_A_CADA > 0 and total % LALA_A_CADA == LALA_A_CADA - 1 and lala.ativa:
        produtos = lala.buscar()
        # a Lala pode repetir, mas evita o mesmo produto no mesmo dia
        hoje = datetime.now(FUSO).date().isoformat()
        for p in produtos:
            if (postados.get(p["id"]) or "")[:10] != hoje:
                return p

    def proximo_da_vitrine():
        # roda a lista inteira antes de repetir
        # (nunca postado primeiro, depois o que foi postado há mais tempo)
        if not lala.ativa:
            return None
        produtos = lala.buscar()
        produtos.sort(key=lambda p: postados.get(p["id"]) or "")
        return produtos[0]

    fontes = fontes_ativas()
    if not fontes:
        log.warning("Nenhuma loja configurada (faltam as chaves das APIs).")
        return proximo_da_vitrine()

    cats = list(CATEGORIAS)
    inicio = e.get("prox_categoria", 0)
    # mistura barato / médio / caro: cada post procura uma faixa de preço diferente
    faixa_alvo = FAIXAS_PRECO[total % len(FAIXAS_PRECO)][0]
    # destaque: a cada DESTAQUE_A_CADA posts, as primeiras tentativas são de roupas/tênis
    destaque = [c for c in DESTAQUE if c in CATEGORIAS]
    vez_destaque = bool(destaque) and DESTAQUE_A_CADA > 0 and total % DESTAQUE_A_CADA == 0
    if vez_destaque:
        log.info("Vez do destaque (%s)", ", ".join(destaque))
    for tentativa in range(len(cats) * 2):
        if vez_destaque and tentativa < 4:
            cat = destaque[(total // DESTAQUE_A_CADA + tentativa) % len(destaque)]
        else:
            cat = cats[(inicio + tentativa) % len(cats)]
        termo = random.choice(CATEGORIAS[cat])
        random.shuffle(fontes)
        # Shopee costuma ter mais ofertas boas: fica na frente na maioria das vezes
        fontes.sort(key=lambda f: 0 if (f.nome == "Shopee" and random.random() < 0.6) else 1)
        for fonte in fontes:
            try:
                achadas = fonte.buscar(cat, termo)
            except Exception as ex:
                log.warning("%s falhou em '%s': %s", fonte.nome, termo, ex)
                continue
            novas = [o for o in achadas if o["id"] not in postados and o.get("nome") and marca_ok(termo, o["nome"])]
            log.info("%s · %s · '%s': %d ofertas, %d novas", fonte.nome, cat, termo, len(achadas), len(novas))
            if novas:
                na_faixa = [o for o in novas if faixa_de(o.get("preco_por")) == faixa_alvo]
                if na_faixa:
                    novas = na_faixa
                elif tentativa < 3:
                    continue  # tenta outra categoria/loja para achar a faixa de preço da vez
                # entre as 5 melhores (desconto + avaliação + vendas), sorteia uma (variedade)
                novas.sort(key=lambda o: o.get("pontos") or o.get("desconto") or 0, reverse=True)
                if not (vez_destaque and tentativa < 4):
                    e["prox_categoria"] = (inicio + tentativa + 1) % len(cats)
                return random.choice(novas[:5])
    # nenhuma loja trouxe oferta (API fora do ar, conta ainda não liberada...):
    # posta da vitrine para o canal não ficar parado
    log.warning("Nenhuma oferta nova nas lojas; usando a vitrine Lala.")
    return proximo_da_vitrine()


# ------------------------------------------------------------------ ações
def acao_oferta(e: dict, agora: datetime) -> bool:
    o = escolher_oferta(e)
    if not o:
        log.warning("Nenhuma oferta nova encontrada desta vez.")
        return False
    if not o.get("chamada"):
        o["chamada"] = frases.chamada(o.get("categoria", "geral"), o.get("desconto"))
    esp = frases.data_especial(agora.date())
    if esp and esp.get("post"):
        o["extras"] = [esp["post"]] + list(o.get("extras") or [])
    enviar_oferta(o)
    e.setdefault("postados", {})[o["id"]] = agora.isoformat(timespec="seconds")
    e["total_posts"] = e.get("total_posts", 0) + 1
    e["ultimo_post"] = agora.isoformat()
    log.info("✅ Postado: [%s] %s", o["loja"], o["nome"][:70])
    return True


def acao_pedido(e: dict, agora: datetime):
    """Mensagem convidando o cliente a pedir um produto pelo WhatsApp.
    O botão leva a mensagem pronta (o link grande fica escondido no botão);
    no texto aparece só o link curto."""
    link_botao = f"https://wa.me/{PEDIDO_WHATSAPP}?text={quote(PEDIDO_TEXTO)}"
    base = frases.mensagem_pedido()
    telegram(
        "sendMessage", chat_id=CANAL, parse_mode="HTML", disable_web_page_preview="true",
        text=base + '\n\n👉 Toque no botão abaixo e peça pelo WhatsApp!',
        reply_markup=json.dumps({"inline_keyboard": [[{"text": "🛍️ Pedir meu produto", "url": link_botao}]]}),
    )
    copia_whatsapp(base + f"\n\n👉 Peça aqui: {PEDIDO_LINK_CURTO}\n(diga que veio da Lala T Store 😉)")
    e["ultimo_pedido"] = agora.strftime("%Y-%m-%d-%H")
    e["ultimo_post"] = agora.isoformat()
    log.info("🛍️ Mensagem 'peça seu produto' enviada")


def acao_cupons(e: dict, agora: datetime):
    """Mensagem com os links das páginas de cupons de cada loja (com os links de afiliado)."""
    shopee = CUPONS_SHOPEE
    try:  # transforma o link da Shopee em link de afiliado (shope.ee/...)
        sh = Shopee()
        if sh.ativa:
            shopee = sh.link_cupons() or CUPONS_SHOPEE
    except Exception as ex:
        log.warning("Link de afiliado da página de cupons da Shopee falhou: %s", ex)
    texto = frases.mensagem_cupons()
    botoes = [
        [{"text": "🧡 Cupons Shopee", "url": shopee}],
        [{"text": "📦 Cupons Amazon", "url": CUPONS_AMAZON}],
        [{"text": "💛 Cupons Mercado Livre", "url": CUPONS_ML}],
    ]
    telegram(
        "sendMessage", chat_id=CANAL, parse_mode="HTML", disable_web_page_preview="true",
        text=texto + "\n\n👇 Toque na loja e resgate antes de comprar:",
        reply_markup=json.dumps({"inline_keyboard": botoes}),
    )
    copia_whatsapp(texto + f"\n\n🧡 Shopee: {shopee}\n📦 Amazon: {CUPONS_AMAZON}\n💛 Mercado Livre: {CUPONS_ML}")
    e["ultimo_cupons"] = agora.strftime("%Y-%m-%d-%H")
    e["ultimo_post"] = agora.isoformat()
    log.info("🎟️ Mensagem de cupons enviada")


def modo_automatico(e: dict, agora: datetime) -> bool:
    """Faz o que o horário mandar. Devolve True se publicou uma oferta/pedido
    (aí a execução pode esperar o intervalo e postar de novo)."""
    hoje = agora.date().isoformat()
    hora = agora.hour

    if hora >= HORA_FIM:
        if e.get("boa_noite") != hoje:
            enviar_texto(frases.mensagem_boa_noite())
            e["boa_noite"] = hoje
            log.info("🌙 Boa noite enviado")
        else:
            log.info("Fora do horário. Até amanhã!")
        return False

    if hora < HORA_INICIO:
        log.info("Ainda não são %dh. Dormindo.", HORA_INICIO)
        return False

    if e.get("bom_dia") != hoje:
        e["bom_dia"] = hoje
        if hora < HORA_INICIO + 2:  # bom dia só de manhã (se ligar o bot à tarde, não manda)
            enviar_texto(frases.mensagem_bom_dia())
            log.info("☀️ Bom dia enviado")
            e["ultimo_post"] = agora.isoformat()
            return True  # a primeira oferta vem depois do intervalo

    ultimo = e.get("ultimo_post")
    if ultimo:
        passou = (agora - datetime.fromisoformat(ultimo)).total_seconds() / 60
        if passou < INTERVALO - 1.5:  # pequena tolerância
            log.info("Último post há %.0f min (intervalo %d). Aguardando.", passou, INTERVALO)
            return False
    if hora in CUPONS_HORAS and e.get("ultimo_cupons") != agora.strftime("%Y-%m-%d-%H"):
        acao_cupons(e, agora)
        return True
    if hora in PEDIDO_HORAS and e.get("ultimo_pedido") != agora.strftime("%Y-%m-%d-%H"):
        acao_pedido(e, agora)
        return True
    return acao_oferta(e, agora)


def main():
    modo = (sys.argv[1] if len(sys.argv) > 1 else (os.getenv("MODO") or "auto") or "auto").lower()
    if not SIMULAR and (not TOKEN or not CANAL):
        if modo == "auto":  # agendado: só avisa no log, sem gerar erro/e-mail
            log.warning("BOT_TOKEN ou CANAL_ID ainda não configurados. Nada a fazer.")
            return
        sys.exit("❌ Configure o secret BOT_TOKEN e a variável CANAL_ID no GitHub.")
    agora = datetime.now(FUSO)
    e = carregar_estado()
    limpar_antigos(e, agora)

    if modo == "auto":
        # bom dia/boa noite sempre; ofertas só se houver loja/planilha.
        # Posta, espera o intervalo e posta de novo (POSTS_POR_EXECUCAO vezes).
        for rodada in range(max(POSTS_POR_EXECUCAO, 1)):
            if rodada:
                salvar_estado(e)
                espera = INTERVALO * 60
                ultimo = e.get("ultimo_post")
                if ultimo:
                    passou = (datetime.now(FUSO) - datetime.fromisoformat(ultimo)).total_seconds()
                    espera = max(INTERVALO * 60 - passou, 0)
                log.info("Esperando %.0f s para a próxima postagem...", espera)
                if not SIMULAR:
                    time.sleep(espera)
                agora = datetime.now(FUSO)
            if not modo_automatico(e, agora):
                break
    elif modo == "oferta":
        acao_oferta(e, agora)
    elif modo == "pedido":
        acao_pedido(e, agora)
    elif modo == "cupons":
        acao_cupons(e, agora)
    elif modo == "bomdia":
        enviar_texto(frases.mensagem_bom_dia())
        e["bom_dia"] = agora.date().isoformat()
    elif modo == "boanoite":
        enviar_texto(frases.mensagem_boa_noite())
        e["boa_noite"] = agora.date().isoformat()
    elif modo == "comissao":
        # diagnóstico: mostra no log a comissão da Shopee, sem postar nada
        sh = Shopee()
        for cat in ("pets", "bebe", "eletronicos", "casa"):
            termo = CATEGORIAS[cat][0]
            try:
                achadas = sorted(sh.buscar(cat, termo), key=lambda o: o.get("pontos") or 0, reverse=True)
                log.info("Shopee · %s · '%s': %d ofertas (comissão ligada: %s)", cat, termo, len(achadas), Shopee._com_comissao)
                for o in achadas[:5]:
                    log.info("   comissão %s%% | %s%% OFF | R$ %s | %s", o.get("comissao"), o["desconto"], o["preco_por"], o["nome"][:45])
            except Exception as ex:
                log.warning("Shopee falhou em '%s': %s", termo, ex)
        return
    elif modo == "mlsite":
        # teste: o GitHub consegue ler a página pública de ofertas do Mercado Livre? (não posta nada)
        import httpx as _hx, re as _re
        ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
              "Accept-Language": "pt-BR,pt;q=0.9"}
        for url in ("https://www.mercadolivre.com.br/ofertas", "https://www.mercadolivre.com.br/ofertas?page=2"):
            try:
                r = _hx.get(url, headers=ua, timeout=25, follow_redirects=True)
                h = r.text
                titulos = _re.findall(r'poly-component__title[^>]*>([^<]{5,90})<', h)
                log.info("ML site %s -> %s | final=%s | tamanho=%d | cards=%d | precos=%d | titulos=%d",
                         url[-12:], r.status_code, str(r.url).split("?")[0][-45:], len(h), h.count("poly-card"),
                         h.count("andes-money-amount"), len(titulos))
                for t in titulos[:5]:
                    log.info("   ML site: %s", t)
            except Exception as ex:
                log.warning("ML site falhou: %s", ex)
        return
    elif modo == "ml":
        # diagnóstico: mostra no log o que o Mercado Livre devolve, sem postar nada
        ml = MercadoLivre()
        log.info("Mercado Livre ativo: %s", ml.ativa)
        for cat in ("eletronicos", "casa", "bebe"):
            termo = CATEGORIAS[cat][0]
            try:
                achadas = ml.buscar(cat, termo)
                log.info("ML · %s · '%s': %d ofertas", cat, termo, len(achadas))
                for o in achadas[:3]:
                    log.info("   %s%% | R$ %s | %s | %s", o["desconto"], o["preco_por"], o["nome"][:50], o["link"][:60])
            except Exception as ex:
                log.warning("ML falhou em '%s': %s", termo, ex)
        # sondagem: quais endereços da API respondem para os mais vendidos
        import httpx as _hx
        try:
            cont = (ml._get("/highlights/MLB/category/MLB1000") or {}).get("content", [])
            from collections import Counter
            log.info("ML sonda: mais vendidos=%d tipos=%s", len(cont), dict(Counter(c.get("type") for c in cont)))
            for c in cont[:4]:
                i = c["id"]
                try:
                    pr = ml._get(f"/products/{i}")
                    bb = pr.get("buy_box_winner")
                    log.info("ML produto %s | nome=%s | chaves=%s", i, (pr.get("name") or "")[:40], ",".join(sorted(pr.keys()))[:300])
                    log.info("ML produto %s | buy_box_winner=%s", i, str(bb)[:400])
                    log.info("ML produto %s | permalink=%s | fotos=%d", i, pr.get("permalink"), len(pr.get("pictures") or []))
                except Exception as ex:
                    log.info("ML produto %s erro %s", i, ex)
                for rota in (f"/products/{i}/items",):
                    try:
                        r = _hx.get(ml.API + rota, headers={"Authorization": f"Bearer {ml._token_valido()}"}, timeout=15)
                        log.info("ML sonda %s %s -> %s %s", c.get("type"), rota, r.status_code, r.text[:90].replace("\n", " "))
                    except Exception as ex:
                        log.info("ML sonda %s -> erro %s", rota, ex)
        except Exception as ex:
            log.warning("ML sonda falhou: %s", ex)
        return
    elif modo == "teste":
        ativas = [f.nome for f in fontes_ativas()]
        lala = PlanilhaLala(PASTA / "produtos_lalatstore.csv")
        if lala.ativa:
            ativas.append(f"Lala T Store ({len(lala.produtos())} produtos)")
        enviar_texto(
            "✅ <b>Bot automático conectado!</b>\n\n"
            f"Lojas ativas: {', '.join(ativas) or 'nenhuma ainda'}\n"
            f"Horário: {HORA_INICIO}h às {HORA_FIM}h · 1 oferta a cada {INTERVALO} min"
        )
    else:
        sys.exit(f"Modo desconhecido: {modo}")

    salvar_estado(e)


if __name__ == "__main__":
    main()
