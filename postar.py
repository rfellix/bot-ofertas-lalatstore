"""
Postagem automática (roda no GitHub Actions a cada 30 min, de graça).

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
from datetime import datetime, timedelta
from urllib.parse import quote
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

import frases
from bot import montar_post  # mesmo modelo de post do bot manual
from fontes import CATEGORIAS, Amazon, MercadoLivre, PlanilhaLala, Shopee

PASTA = Path(__file__).resolve().parent
ARQ_ESTADO = PASTA / "estado.json"
FUSO = ZoneInfo("America/Sao_Paulo")

TOKEN = (os.getenv("BOT_TOKEN") or "").strip()
CANAL = (os.getenv("CANAL_ID") or "").strip()
HORA_INICIO = int((os.getenv("HORA_INICIO") or "8"))
HORA_FIM = int((os.getenv("HORA_FIM") or "22"))
INTERVALO = int((os.getenv("INTERVALO_MINUTOS") or "30"))
LALA_A_CADA = int((os.getenv("LALA_A_CADA") or "5"))  # 1 produto da Lala a cada N posts
NAO_REPETIR_DIAS = int((os.getenv("NAO_REPETIR_DIAS") or "7"))
SIMULAR = (os.getenv("SIMULAR") or "") == "1"
# "Peça seu produto": horários (Brasília) e WhatsApp que recebe os pedidos
PEDIDO_HORAS = [int(h) for h in (os.getenv("PEDIDO_HORAS") or "11,15,19").split(",") if h.strip()]
PEDIDO_WHATSAPP = re.sub(r"\D", "", os.getenv("PEDIDO_WHATSAPP") or "5511954577910")
PEDIDO_TEXTO = "Olá! Vim da página de ofertas da Lala T Store e quero pedir um produto: "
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
    copia_whatsapp(montar_post(o, "whatsapp"), o.get("foto") if foto_ok else None)


# ----------------------------------------------------------- achar oferta
def fontes_ativas():
    return [f for f in (Shopee(), Amazon(), MercadoLivre()) if f.ativa]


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
    for tentativa in range(len(cats) * 2):
        cat = cats[(inicio + tentativa) % len(cats)]
        termo = random.choice(CATEGORIAS[cat])
        random.shuffle(fontes)
        for fonte in fontes:
            try:
                achadas = fonte.buscar(cat, termo)
            except Exception as ex:
                log.warning("%s falhou em '%s': %s", fonte.nome, termo, ex)
                continue
            novas = [o for o in achadas if o["id"] not in postados and o.get("nome")]
            log.info("%s · %s · '%s': %d ofertas, %d novas", fonte.nome, cat, termo, len(achadas), len(novas))
            if novas:
                # entre as 5 melhores (desconto + avaliação + vendas), sorteia uma (variedade)
                novas.sort(key=lambda o: o.get("pontos") or o.get("desconto") or 0, reverse=True)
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
    if esp:
        o["extras"] = [esp["post"]] + list(o.get("extras") or [])
    enviar_oferta(o)
    e.setdefault("postados", {})[o["id"]] = agora.isoformat(timespec="seconds")
    e["total_posts"] = e.get("total_posts", 0) + 1
    e["ultimo_post"] = agora.isoformat()
    log.info("✅ Postado: [%s] %s", o["loja"], o["nome"][:70])
    return True


def acao_pedido(e: dict, agora: datetime):
    """Mensagem convidando o cliente a pedir um produto pelo WhatsApp."""
    link = f"https://wa.me/{PEDIDO_WHATSAPP}?text={quote(PEDIDO_TEXTO)}"
    base = frases.mensagem_pedido()
    telegram(
        "sendMessage", chat_id=CANAL, parse_mode="HTML", disable_web_page_preview="true",
        text=base + f'\n\n👉 <a href="{link}">Peça pelo WhatsApp</a>',
        reply_markup=json.dumps({"inline_keyboard": [[{"text": "🛍️ Pedir meu produto", "url": link}]]}),
    )
    copia_whatsapp(base + f"\n\n👉 Peça aqui: {link}")
    e["ultimo_pedido"] = agora.strftime("%Y-%m-%d-%H")
    e["ultimo_post"] = agora.isoformat()
    log.info("🛍️ Mensagem 'peça seu produto' enviada")


def modo_automatico(e: dict, agora: datetime):
    hoje = agora.date().isoformat()
    hora = agora.hour

    if hora >= HORA_FIM:
        if e.get("boa_noite") != hoje:
            enviar_texto(frases.mensagem_boa_noite())
            e["boa_noite"] = hoje
            log.info("🌙 Boa noite enviado")
        else:
            log.info("Fora do horário. Até amanhã!")
        return

    if hora < HORA_INICIO:
        log.info("Ainda não são %dh. Dormindo.", HORA_INICIO)
        return

    if e.get("bom_dia") != hoje:
        e["bom_dia"] = hoje
        if hora < HORA_INICIO + 2:  # bom dia só de manhã (se ligar o bot à tarde, não manda)
            enviar_texto(frases.mensagem_bom_dia())
            log.info("☀️ Bom dia enviado")
            return  # a primeira oferta vem na próxima execução

    ultimo = e.get("ultimo_post")
    if ultimo:
        passou = (agora - datetime.fromisoformat(ultimo)).total_seconds() / 60
        if passou < INTERVALO - 3:  # tolerância para o atraso do agendador
            log.info("Último post há %.0f min (intervalo %d). Aguardando.", passou, INTERVALO)
            return
    if hora in PEDIDO_HORAS and e.get("ultimo_pedido") != agora.strftime("%Y-%m-%d-%H"):
        acao_pedido(e, agora)
        return
    acao_oferta(e, agora)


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
        modo_automatico(e, agora)  # bom dia/boa noite sempre; ofertas só se houver loja/planilha
    elif modo == "oferta":
        acao_oferta(e, agora)
    elif modo == "pedido":
        acao_pedido(e, agora)
    elif modo == "bomdia":
        enviar_texto(frases.mensagem_bom_dia())
        e["bom_dia"] = agora.date().isoformat()
    elif modo == "boanoite":
        enviar_texto(frases.mensagem_boa_noite())
        e["boa_noite"] = agora.date().isoformat()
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
