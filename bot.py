"""
Bot de Ofertas para Telegram — modelo "Promoções do Dia"
--------------------------------------------------------
Você cola o link de afiliado no bot, responde as perguntas (chamada, nome,
preços, info extra, cupom, foto) e ele publica no canal neste formato:

    [FOTO]
    ESSE ÓLEO É O SEGREDO DO BRILHO! ✨      <- chamada (opcional)

    ✅ Óleo Capilar Kérastase Glaze Drops

    ❌ DE R$ 399,90                          <- riscado (opcional)
    🔥 POR R$ 269,00 no Pix 🔥

    💰 0,84 a tira                           <- info extra (opcional)
    🎟️ Cupom: JBL10                          <- cupom (opcional)

    🛒 Compre aqui: https://meli.la/xxxx

    ⚠️ Promoção sujeita a alteração a qualquer momento.
    🛍️ Confira promoções de outras categorias nos grupos: https://...
    🚨 HOJE É CYBER MONDAY! Liga as notificações   <- aviso do dia (opcional)

Depois de publicar, o bot também te manda a versão pronta para o WhatsApp.
"""

import html
import json
import logging
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

PASTA = Path(__file__).resolve().parent
load_dotenv(PASTA / ".env")

BOT_TOKEN = (os.getenv("BOT_TOKEN") or "").strip()
CANAL_ID = (os.getenv("CANAL_ID") or "").strip()
ADMIN_IDS = {int(x) for x in re.findall(r"-?\d+", (os.getenv("ADMIN_IDS") or ""))}
BOTAO_COMPRAR = (os.getenv("BOTAO_COMPRAR") or "nao").strip().lower() in ("sim", "s", "1", "true")

# Textos que dá para mudar pelo próprio bot (ficam salvos em config.json)
ARQ_CONFIG = PASTA / "config.json"
PADRAO = {
    "rodape": (os.getenv("RODAPE") or "⚠️ Promoção sujeita a alteração a qualquer momento."),
    "grupos": (os.getenv("LINK_GRUPOS") or ""),
    "aviso": (os.getenv("AVISO") or ""),
}

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("bot_ofertas")

LINK, CHAMADA, NOME, PRECO_DE, PRECO_POR, EXTRA, CUPOM, FOTO, CONFIRMAR = range(9)

LOJAS = [
    (("amazon.", "amzn."), "Amazon"),
    (("mercadolivre.", "mercadolibre.", "meli.la"), "Mercado Livre"),
    (("shopee.", "shp.ee"), "Shopee"),
    (("magazineluiza.", "magazinevoce.", "magalu.", "onelink.me"), "Magalu"),
]
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


# ------------------------------------------------------------- configuração
def carregar_config() -> dict:
    cfg = dict(PADRAO)
    try:
        cfg.update(json.loads(ARQ_CONFIG.read_text(encoding="utf-8")))
    except (FileNotFoundError, ValueError):
        pass
    return cfg


def salvar_config(cfg: dict):
    ARQ_CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


CFG = carregar_config()


# ---------------------------------------------------------------- utilidades
def identificar_loja(url: str) -> str:
    u = url.lower()
    for chaves, nome in LOJAS:
        if any(c in u for c in chaves):
            return nome
    return "Loja"


def ler_preco(texto: str) -> tuple[float | None, str]:
    """Lê o primeiro valor e devolve (valor, resto). Ex: '50,00 no pix' -> (50.0, 'no Pix')."""
    m = re.search(r"(?:R\$\s*)?(\d[\d\.,]*)", texto or "")
    if not m:
        return None, ""
    t = m.group(1).rstrip(".,")
    if "," in t:  # brasileiro: ponto = milhar, vírgula = decimal
        t = t.replace(".", "").replace(",", ".")
    elif t.count(".") > 1 or re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        valor = float(t)
    except ValueError:
        return None, ""
    resto = (texto[: m.start()] + texto[m.end():]).strip(" -–")
    resto = re.sub(r"\bpix\b", "Pix", resto, flags=re.IGNORECASE)
    return (valor if valor > 0 else None), resto


def reais(valor: float) -> str:
    s = f"{valor:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def montar_post(o: dict, estilo: str = "telegram") -> str:
    """estilo 'telegram' (HTML) ou 'whatsapp' (*negrito* ~riscado~ _itálico_)."""
    tg = estilo == "telegram"
    esc = html.escape if tg else (lambda s: s)
    b = (lambda s: f"<b>{s}</b>") if tg else (lambda s: f"*{s}*")
    s_ = (lambda s: f"<s>{s}</s>") if tg else (lambda s: f"~{s}~")
    i_ = (lambda s: f"<i>{s}</i>") if tg else (lambda s: f"_{s}_")

    blocos = []
    if o.get("chamada"):
        blocos.append(b(esc(o["chamada"].upper())))

    blocos.append(f"✅ {b(esc(o['nome']))}")

    precos = []
    de, por = o.get("preco_de"), o["preco_por"]
    sufixo = f" {esc(o['sufixo'])}" if o.get("sufixo") else ""
    if de and de > por:
        precos.append(f"❌ DE {s_(reais(de))}")
    rotulo = "A PARTIR DE" if o.get("a_partir") else "POR"
    precos.append(f"🔥 {rotulo} {b(reais(por))}{sufixo} 🔥")
    if not (de and de > por) and o.get("desconto"):
        precos.append(f"📉 {b(str(o['desconto']) + '% OFF')}")
    blocos.append("\n".join(precos))

    info = [x if not x[:1].isalnum() else f"💰 {x}" for x in o.get("extras", [])]
    info = [esc(x) for x in info]
    cupom = o.get("cupom")
    if cupom:
        link_cupom = URL_RE.search(cupom)
        codigo = URL_RE.sub("", cupom).strip(" :|-")
        if codigo:
            info.append(f"🎟️ Use o cupom: {b(esc(codigo))}" if not tg else f"🎟️ Use o cupom: <code>{esc(codigo)}</code>")
        if link_cupom:
            info.append(f"👉 Resgate o cupom aqui: {esc(link_cupom.group(0))}")
    # o link de compra vem ANTES do cupom/extras: no WhatsApp a prévia (foto)
    # é sempre do primeiro link da mensagem
    # Magalu: no WhatsApp usa o link do site (o onelink.me não mostra a foto)
    link = o["link"] if tg else (o.get("link_whatsapp") or o["link"])
    blocos.append(f"🛒 Compre aqui: {esc(link)}")

    if info:
        blocos.append("\n".join(info))

    final = []
    if CFG.get("rodape"):
        final.append(i_(esc(CFG["rodape"])))
    if CFG.get("grupos"):
        final.append(f"🛍️ Confira promoções de outras categorias nos grupos: {esc(CFG['grupos'])}")
    if final:
        blocos.append("\n".join(final))

    if CFG.get("aviso"):
        aviso = esc(CFG["aviso"])
        blocos.append(f"<blockquote>{aviso}</blockquote>" if tg else f"> {i_(aviso)}")

    return "\n\n".join(blocos)


def teclado_compra(o: dict):
    if not BOTAO_COMPRAR:
        return None
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(f"🛒 Comprar na {identificar_loja(o['link'])}", url=o["link"])]]
    )


async def enviar(bot, chat_id, o: dict):
    texto = montar_post(o, "telegram")
    botao = teclado_compra(o)
    if o.get("foto"):
        if len(texto) <= 1024:  # limite de legenda do Telegram
            return await bot.send_photo(chat_id, o["foto"], caption=texto, parse_mode="HTML", reply_markup=botao)
        await bot.send_photo(chat_id, o["foto"])
    return await bot.send_message(chat_id, texto, parse_mode="HTML", reply_markup=botao)


def eh_admin(update: Update) -> bool:
    return not ADMIN_IDS or update.effective_user.id in ADMIN_IDS


BOTOES_CONFIRMAR = InlineKeyboardMarkup(
    [[
        InlineKeyboardButton("📢 Publicar", callback_data="publicar"),
        InlineKeyboardButton("🗑️ Cancelar", callback_data="cancelar"),
    ]]
)


# ------------------------------------------------------------------ comandos
AJUDA = (
    "🤖 <b>Bot de Ofertas</b> — seu ID: <code>{id}</code>\n\n"
    "<b>Postar oferta</b>\n"
    "• Cole o <b>link de afiliado</b> aqui (ou /oferta) e responda as perguntas\n"
    "• /rapida — oferta numa mensagem só (mande /rapida sozinho para ver o modelo)\n"
    "• /cancelar — desiste da oferta em andamento\n\n"
    "<b>Textos fixos do canal</b>\n"
    "• /grupos <i>link</i> — link \"Confira promoções de outras categorias\"\n"
    "• /aviso <i>texto</i> — aviso do dia no fim do post (ex: 🚨 HOJE É CYBER MONDAY!)\n"
    "• /aviso — sem texto: remove o aviso\n"
    "• /rodape <i>texto</i> — troca o \"⚠️ Promoção sujeita a alteração...\"\n"
    "• /config — mostra os textos atuais\n\n"
    "• /teste — confere se consigo postar no canal"
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not eh_admin(update):
        await update.message.reply_text("Olá! 👋 Entre no nosso canal para ver as promoções do dia! 🛍️")
        return
    await update.message.reply_text(AJUDA.format(id=update.effective_user.id), parse_mode="HTML")


async def meu_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Seu ID: <code>{update.effective_user.id}</code>\nID deste chat: <code>{update.effective_chat.id}</code>",
        parse_mode="HTML",
    )


def _definir(chave: str, nome: str):
    async def handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not eh_admin(update):
            return
        texto = update.message.text.partition(" ")[2].strip()
        CFG[chave] = texto
        salvar_config(CFG)
        if texto:
            await update.message.reply_text(f"✅ {nome} atualizado:\n{texto}")
        else:
            await update.message.reply_text(f"🗑️ {nome} removido.")
    return handler


async def ver_config(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not eh_admin(update):
        return
    await update.message.reply_text(
        f"📢 Canal: {CANAL_ID or '(não configurado)'}\n"
        f"🛍️ Grupos: {CFG.get('grupos') or '(vazio)'}\n"
        f"⚠️ Rodapé: {CFG.get('rodape') or '(vazio)'}\n"
        f"🚨 Aviso do dia: {CFG.get('aviso') or '(nenhum)'}\n"
        f"🔘 Botão comprar: {'sim' if BOTAO_COMPRAR else 'não'}",
        disable_web_page_preview=True,
    )


async def teste(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not eh_admin(update):
        return
    if not CANAL_ID:
        await update.message.reply_text("⚠️ CANAL_ID não está configurado no arquivo .env")
        return
    try:
        await context.bot.send_message(CANAL_ID, "✅ Bot de ofertas conectado!")
        await update.message.reply_text(f"Tudo certo! Postei uma mensagem de teste em {CANAL_ID}.")
    except Exception as e:
        await update.message.reply_text(
            f"❌ Não consegui postar em {CANAL_ID}.\nErro: {e}\n\n"
            "Confira se o bot é administrador do canal com permissão de publicar."
        )


# ------------------------------------------------------- conversa da oferta
async def nova_oferta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not eh_admin(update):
        return ConversationHandler.END
    context.user_data["oferta"] = {}
    await update.message.reply_text("🔗 Manda o <b>link de afiliado</b> do produto:", parse_mode="HTML")
    return LINK


async def receber_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not eh_admin(update):
        return ConversationHandler.END
    achou = URL_RE.search(update.message.text or "")
    if not achou:
        await update.message.reply_text("Não achei um link aí. Manda o link começando com https://")
        return LINK
    context.user_data["oferta"] = {"link": achou.group(0), "extras": []}
    await update.message.reply_text(
        f"🛍️ Link da {identificar_loja(achou.group(0))} recebido!\n\n"
        "📣 Qual a <b>frase de chamada</b>?\n"
        "<i>Ex: ESSE ÓLEO É O SEGREDO DO BRILHO! ✨</i>\nOu /pular",
        parse_mode="HTML",
    )
    return CHAMADA


async def receber_chamada(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["oferta"]["chamada"] = update.message.text.strip()[:150]
    return await perguntar_nome(update)


async def pular_chamada(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await perguntar_nome(update)


async def perguntar_nome(update: Update):
    await update.message.reply_text("✅ Qual o <b>nome do produto</b>?", parse_mode="HTML")
    return NOME


async def receber_nome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["oferta"]["nome"] = update.message.text.strip()[:250]
    await update.message.reply_text(
        "❌ Qual o <b>preço antigo</b> (DE)? Ex: 399,90\nSe não tiver, /pular", parse_mode="HTML"
    )
    return PRECO_DE


async def receber_preco_de(update: Update, context: ContextTypes.DEFAULT_TYPE):
    valor, _ = ler_preco(update.message.text)
    if valor is None:
        await update.message.reply_text("Não entendi o valor. Ex: 399,90 — ou /pular")
        return PRECO_DE
    context.user_data["oferta"]["preco_de"] = valor
    return await perguntar_preco_por(update)


async def pular_preco_de(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await perguntar_preco_por(update)


async def perguntar_preco_por(update: Update):
    await update.message.reply_text(
        "🔥 Qual o <b>preço da promoção</b> (POR)?\n<i>Ex: 269,00  ou  50,00 no Pix  ou  314,91 à vista</i>",
        parse_mode="HTML",
    )
    return PRECO_POR


async def receber_preco_por(update: Update, context: ContextTypes.DEFAULT_TYPE):
    valor, resto = ler_preco(update.message.text)
    if valor is None:
        await update.message.reply_text("Não entendi o valor. Ex: 269,00 ou 50,00 no Pix")
        return PRECO_POR
    o = context.user_data["oferta"]
    o["preco_por"], o["sufixo"] = valor, resto[:40]
    await update.message.reply_text(
        "💰 Alguma <b>informação extra</b>? Uma por linha.\n"
        "<i>Ex:\n0,84 a tira\nPagamentos no Pix têm + desconto\nFrete grátis comprando 3 ou mais\n"
        "Selecione \"Comprar com recorrência\"</i>\nOu /pular",
        parse_mode="HTML",
    )
    return EXTRA


async def receber_extra(update: Update, context: ContextTypes.DEFAULT_TYPE):
    linhas = [l.strip(" •-") for l in update.message.text.splitlines() if l.strip(" •-")]
    context.user_data["oferta"]["extras"] = [l[:150] for l in linhas[:6]]
    return await perguntar_cupom(update)


async def pular_extra(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await perguntar_cupom(update)


async def perguntar_cupom(update: Update):
    await update.message.reply_text(
        "🎟️ Tem <b>cupom</b>? Mande o código, o link para resgatar, ou os dois.\n"
        "<i>Ex: DESCONTO10  https://s.shopee.com.br/xxxx</i>\nOu /pular",
        parse_mode="HTML",
    )
    return CUPOM


async def receber_cupom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["oferta"]["cupom"] = update.message.text.strip()[:200]
    return await perguntar_foto(update)


async def pular_cupom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await perguntar_foto(update)


async def perguntar_foto(update: Update):
    await update.message.reply_text(
        "📸 Manda a <b>foto do produto</b> (é ela que chama atenção no canal!)\nOu /pular",
        parse_mode="HTML",
    )
    return FOTO


async def receber_foto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["oferta"]["foto"] = update.message.photo[-1].file_id
    return await mostrar_previa(update, context)


async def pular_foto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await mostrar_previa(update, context)


async def mostrar_previa(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👀 <b>Prévia:</b>", parse_mode="HTML")
    await enviar(context.bot, update.effective_chat.id, context.user_data["oferta"])
    await update.message.reply_text("Publico no canal?", reply_markup=BOTOES_CONFIRMAR)
    return CONFIRMAR


async def confirmar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not eh_admin(update):
        return ConversationHandler.END
    o = context.user_data.pop("oferta", None)
    if q.data != "publicar" or not o:
        await q.edit_message_text("Oferta cancelada. 🗑️")
        return ConversationHandler.END
    if not CANAL_ID:
        await q.edit_message_text("⚠️ CANAL_ID não configurado no .env — não publiquei.")
        return ConversationHandler.END
    try:
        await enviar(context.bot, CANAL_ID, o)
    except Exception as e:
        log.exception("Falha ao publicar")
        await q.edit_message_text(f"❌ Erro ao publicar: {e}")
        return ConversationHandler.END

    log.info("Oferta publicada: %s", o.get("nome"))
    await q.edit_message_text(f"✅ Publicado em {CANAL_ID}!")
    # Versão para o WhatsApp: toque e segure na mensagem abaixo para copiar
    await context.bot.send_message(
        q.message.chat_id, "📲 <b>Versão para o WhatsApp</b> (toque e segure a próxima mensagem → Copiar):",
        parse_mode="HTML",
    )
    await context.bot.send_message(q.message.chat_id, montar_post(o, "whatsapp"), disable_web_page_preview=True)
    await context.bot.send_message(q.message.chat_id, "Manda o próximo link quando quiser! 🚀")
    return ConversationHandler.END


async def cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("oferta", None)
    await update.message.reply_text("Ok, cancelei. 👍")
    return ConversationHandler.END


# ------------------------------------------------------------ modo rápido
MODELO_RAPIDO = (
    "<b>Modo rápido</b> — tudo numa mensagem, uma coisa por linha:\n\n"
    "<code>/rapida\n"
    "https://meli.la/xxxx\n"
    "Óleo Capilar Kérastase Glaze Drops\n"
    "399,90 269,00 no Pix\n"
    "chamada: ESSE ÓLEO É O SEGREDO DO BRILHO ✨\n"
    "cupom: DESCONTO10\n"
    "Pagamentos no Pix têm + desconto</code>\n\n"
    "• Linha 1: link · Linha 2: nome · Linha 3: preço DE e POR (ou só o POR)\n"
    "• Depois, opcionais: <code>chamada:</code>, <code>cupom:</code> e qualquer outra linha vira info extra 💰\n"
    "• Pode mandar como <b>legenda da foto</b> do produto"
)


async def rapida(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not eh_admin(update):
        return
    texto = update.message.text or update.message.caption or ""
    linhas = [l.strip() for l in texto.splitlines()[1:] if l.strip()]
    if len(linhas) < 3 or not URL_RE.search(linhas[0]):
        await update.message.reply_text(MODELO_RAPIDO, parse_mode="HTML")
        return

    # linha de preços: "399,90 269,00 no Pix" ou "269,00"
    valores = re.findall(r"(?:R\$\s*)?\d[\d\.,]*", linhas[2])
    if not valores:
        await update.message.reply_text("Não entendi os preços da 3ª linha.\n\n" + MODELO_RAPIDO, parse_mode="HTML")
        return
    preco_de = ler_preco(valores[0])[0] if len(valores) > 1 else None
    preco_por, sufixo = ler_preco(linhas[2][linhas[2].rfind(valores[-1]):])

    o = {
        "link": URL_RE.search(linhas[0]).group(0),
        "nome": linhas[1][:250],
        "preco_de": preco_de,
        "preco_por": preco_por,
        "sufixo": sufixo[:40],
        "extras": [],
    }
    for l in linhas[3:]:
        chave, _, valor = l.partition(":")
        if chave.strip().lower() == "chamada":
            o["chamada"] = valor.strip()[:150]
        elif chave.strip().lower() == "cupom":
            o["cupom"] = valor.strip()[:200]
        else:
            o["extras"].append(l.strip(" •-")[:150])
    if update.message.photo:
        o["foto"] = update.message.photo[-1].file_id

    context.user_data["oferta"] = o
    await update.message.reply_text("👀 <b>Prévia:</b>", parse_mode="HTML")
    await enviar(context.bot, update.effective_chat.id, o)
    await update.message.reply_text("Publico no canal?", reply_markup=BOTOES_CONFIRMAR)


async def erro(update: object, context: ContextTypes.DEFAULT_TYPE):
    log.error("Erro: %s", context.error)


# --------------------------------------------------------------------- main
def main():
    if not BOT_TOKEN:
        raise SystemExit("❌ Coloque o BOT_TOKEN no arquivo .env (veja o LEIA-ME).")

    app = Application.builder().token(BOT_TOKEN).build()
    txt = filters.TEXT & ~filters.COMMAND

    conversa = ConversationHandler(
        entry_points=[
            CommandHandler("oferta", nova_oferta),
            MessageHandler(filters.ChatType.PRIVATE & txt & filters.Regex(URL_RE), receber_link),
        ],
        states={
            LINK: [MessageHandler(txt, receber_link)],
            CHAMADA: [CommandHandler("pular", pular_chamada), MessageHandler(txt, receber_chamada)],
            NOME: [MessageHandler(txt, receber_nome)],
            PRECO_DE: [CommandHandler("pular", pular_preco_de), MessageHandler(txt, receber_preco_de)],
            PRECO_POR: [MessageHandler(txt, receber_preco_por)],
            EXTRA: [CommandHandler("pular", pular_extra), MessageHandler(txt, receber_extra)],
            CUPOM: [CommandHandler("pular", pular_cupom), MessageHandler(txt, receber_cupom)],
            FOTO: [CommandHandler("pular", pular_foto), MessageHandler(filters.PHOTO, receber_foto)],
            CONFIRMAR: [CallbackQueryHandler(confirmar, pattern="^(publicar|cancelar)$")],
        },
        fallbacks=[CommandHandler("cancelar", cancelar), CommandHandler("oferta", nova_oferta)],
    )

    app.add_handler(CommandHandler(["start", "ajuda"], start))
    app.add_handler(CommandHandler("id", meu_id))
    app.add_handler(CommandHandler("teste", teste))
    app.add_handler(CommandHandler("config", ver_config))
    app.add_handler(CommandHandler("grupos", _definir("grupos", "Link dos grupos")))
    app.add_handler(CommandHandler("aviso", _definir("aviso", "Aviso do dia")))
    app.add_handler(CommandHandler("rodape", _definir("rodape", "Rodapé")))
    app.add_handler(CommandHandler("rapida", rapida))
    app.add_handler(MessageHandler(filters.PHOTO & filters.CaptionRegex(r"^/rapida"), rapida))
    app.add_handler(conversa)
    app.add_handler(CallbackQueryHandler(confirmar, pattern="^(publicar|cancelar)$"))
    app.add_error_handler(erro)

    if not ADMIN_IDS:
        log.warning("ADMIN_IDS vazio: QUALQUER pessoa pode usar o bot. Coloque seu ID no .env!")
    log.info("Bot de ofertas rodando... (Ctrl+C para parar)")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
