"""
Frases do bot: bom dia, boa noite e chamadas das ofertas.
As combinações mudam todo dia (escolha baseada na data), então quase nunca repetem.
Para mudar o estilo, é só editar/adicionar frases nas listas abaixo.
"""

import random
from datetime import date

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

# ------------------------------------------------------------------ BOM DIA
BOM_DIA_ABERTURA = [
    "☀️ BOM DIA, CAÇADORES DE OFERTAS!",
    "🌞 Bom diaaa, pessoal! O café tá pronto e as promoções também! ☕",
    "☀️ BOM DIA! Acordou? Então corre que as ofertas já acordaram!",
    "🌅 Bom dia, família Lala T Store! 💖",
    "☕ Bom dia! Nada melhor que começar o dia economizando!",
    "🌞 Bom dia, gente linda! Hoje o dia promete! 🔥",
    "🐓 Cocoricó! Bom dia, quem ama um desconto! 😍",
    "☀️ Bom dia! Pega o café e vem garimpar promoção comigo!",
    "🌻 Bom dia! Que hoje seu carrinho fique cheio e o bolso também! 💸",
    "🌅 BOM DIA! Mais um dia de achadinhos imperdíveis!",
    "☀️ Bom dia, pessoal! Já ativou as notificações? Hoje vem coisa boa! 🔔",
    "🌞 Bom dia! Sabe aquele produto que você queria? Pode ser que ele baixe de preço hoje 👀",
]

BOM_DIA_DIA_SEMANA = {
    "segunda": "Segunda-feira é dia de começar a semana com o pé direito... e com desconto! 💪",
    "terça": "Terça-feira chegou e trouxe preço baixo junto! 🛒",
    "quarta": "Quarta-feira: metade da semana e o dobro de ofertas! ⚡",
    "quinta": "Quinta-feira já é quase sexta... e as ofertas já estão no clima! 😎",
    "sexta": "SEXTOU! 🎉 E sexta combina com o quê? PROMOÇÃO!",
    "sábado": "Sábado é dia de descansar e comprar sem sair do sofá! 🛋️",
    "domingo": "Domingão de preguiça e achadinhos no precinho! 😴🛍️",
}

BOM_DIA_CORPO = [
    "A partir de agora vou postar as melhores ofertas da Amazon, Shopee e Mercado Livre até as 22h!",
    "Hoje tem casa, beleza, eletrônicos, moda, bebê e muito mais com desconto de verdade!",
    "Separei só ofertas com desconto bom: nada de promoção fake por aqui! ✅",
    "Fica de olho porque as melhores ofertas acabam em minutos! ⏰",
    "Os preços mudam rápido, então quem vê primeiro, leva primeiro! 🏃‍♀️",
    "Ao longo do dia vão chegar achadinhos que você nem sabia que precisava! 😅",
]

BOM_DIA_FECHO = [
    "🔔 Ativa as notificações e bora economizar!",
    "👇 Fica ligado aqui no canal que já vem a primeira!",
    "💖 Compartilha o canal com quem ama uma promoção!",
    "🛒 Prepara o carrinho que hoje vai ter muita coisa boa!",
    "🔥 Bora que o dia vai ser cheio de oferta!",
    "📲 Manda o link do canal pra aquela amiga que vive procurando desconto!",
]

# ---------------------------------------------------------------- BOA NOITE
BOA_NOITE_ABERTURA = [
    "🌙 BOA NOITE, PESSOAL!",
    "✨ Boa noite, família Lala T Store! 💖",
    "🌙 Por hoje é só, gente!",
    "😴 Hora de descansar!",
    "🌜 Boa noite! O dia foi cheio de ofertas, hein?!",
    "⭐ Encerramos por hoje!",
    "🌙 Boa noite, caçadores de promoção!",
    "💤 Fim do expediente das ofertas!",
]

BOA_NOITE_CORPO = [
    "Obrigada por acompanhar as promoções de hoje! Espero que tenha garantido seus achadinhos 🛍️",
    "Se perdeu alguma oferta, rola o canal pra cima que ainda dá tempo em algumas! 👆",
    "Amanhã às 8h tem mais desconto fresquinho pra você! ☀️",
    "Hoje teve muita coisa boa... e amanhã promete ainda mais! 🔥",
    "Lembra: os preços podem mudar a qualquer momento, então se gostou de algo, garante logo! ⏰",
    "Descansa que amanhã cedinho eu volto com mais ofertas imperdíveis! 😉",
]

BOA_NOITE_FECHO = [
    "Durma bem e até amanhã! 💤",
    "Bons sonhos (com o carrinho cheio) 😴🛒",
    "Até amanhã às 8h! 👋",
    "Boa noite e até amanhã! 💖",
    "Deixa as notificações ligadas pra não perder nada amanhã! 🔔",
    "Fui! Amanhã tem mais! ✌️",
]

# ---------------------------------------------------------- CHAMADAS (posts)
CHAMADAS = {
    "casa": [
        "SUA CASA MERECE ESSE MIMO! 🏠✨",
        "ORGANIZAÇÃO QUE DÁ GOSTO DE VER! 😍",
        "ACHADINHO PRA DEIXAR A CASA MAIS LINDA! 🏡",
        "ENFIM UMA COZINHA DE GENTE GRANDE! 🍳",
        "ESSE AQUI VAI MUDAR SUA ROTINA EM CASA! 🙌",
    ],
    "eletronicos": [
        "TECNOLOGIA COM PREÇO DE ACHADINHO! ⚡",
        "OLHA ESSE PRECINHO NA TECNOLOGIA! 🤯",
        "PRA QUEM AMA UM GADGET! 🎧",
        "ESSE PREÇO NÃO VAI DURAR! ⏰",
    ],
    "celulares": [
        "CELULAR NOVO COM DESCONTÃO! 📱🔥",
        "HORA DE TROCAR DE CELULAR! 📲",
        "PREÇO DE CELULAR QUE A GENTE QUASE NÃO VÊ! 😱",
        "SEU CELULAR NOVO TÁ AQUI! 📱",
    ],
    "moda": [
        "LOOK NOVO COM PREÇO DE AMIGA! 👗",
        "PRA ARRASAR GASTANDO POUCO! 💃",
        "ESTILO E DESCONTO NO MESMO LUGAR! ✨",
        "ESSE VAI PRO CARRINHO AGORA! 🛒",
    ],
    "utilidades": [
        "UTILIDADE QUE VOCÊ NEM SABIA QUE PRECISAVA! 💡",
        "ACHADINHO ÚTIL E BARATINHO! 🙌",
        "FACILITA A VIDA E CABE NO BOLSO! 😉",
        "TODO MUNDO PRECISA DE UM DESSES! ✅",
    ],
    "beleza": [
        "AUTOCUIDADO COM DESCONTO É OUTRO NÍVEL! 💄",
        "PRA FICAR AINDA MAIS LINDA! ✨",
        "SKINCARE NO PRECINHO! 🧴",
        "BELEZA SEM PESAR NO BOLSO! 💖",
    ],
    "cabelo": [
        "ESSE É O SEGREDO DO CABELO DOS SONHOS! ✨",
        "CABELO LINDO E PREÇO MELHOR AINDA! 💇‍♀️",
        "O SEGREDO PRA DAR BRILHO E MACIEZ! 💫",
        "SEU CABELO VAI AGRADECER! 🙏",
    ],
    "bebe": [
        "PRO SEU BEBÊ, O MELHOR PREÇO! 👶💙",
        "MAMÃE, CORRE QUE TÁ BARATINHO! 🍼",
        "ACHADINHO PRO BEBÊ! 🧸",
        "ECONOMIA PRA MAMÃE E CONFORTO PRO BEBÊ! 💕",
    ],
    "geral": [
        "OLHA ESSE PRECINHO! 😱",
        "CORRE QUE ESSE VAI ESGOTAR! 🏃‍♀️",
        "ACHADINHO DO DIA! 🔥",
        "PROMOÇÃO BOA DE VERDADE! ✅",
        "ESSE PREÇO TÁ UM CRIME! 🚨",
    ],
}

CHAMADAS_DESCONTAO = [
    "DESCONTÃO DE {d}%! 🤯",
    "{d}% OFF! ISSO É QUASE DE GRAÇA! 😱",
    "BAIXOU {d}%! CORRE! 🏃‍♀️🔥",
]


def _rng_do_dia(extra: str = "") -> random.Random:
    return random.Random(f"{date.today().isoformat()}-{extra}")


def _escolher_sem_repetir(lista: list, chave: str) -> str:
    """Escolhe pela data: muda todo dia e percorre a lista toda antes de repetir."""
    ordem = list(range(len(lista)))
    random.Random(chave).shuffle(ordem)  # ordem fixa por 'chave'
    dia = date.today().toordinal()
    return lista[ordem[dia % len(lista)]]


def mensagem_bom_dia() -> str:
    dia = DIAS[date.today().weekday()]
    partes = [
        _escolher_sem_repetir(BOM_DIA_ABERTURA, "bd1"),
        BOM_DIA_DIA_SEMANA[dia],
        _escolher_sem_repetir(BOM_DIA_CORPO, "bd2"),
        _escolher_sem_repetir(BOM_DIA_FECHO, "bd3"),
    ]
    return "\n\n".join(partes)


def mensagem_boa_noite() -> str:
    partes = [
        _escolher_sem_repetir(BOA_NOITE_ABERTURA, "bn1"),
        _escolher_sem_repetir(BOA_NOITE_CORPO, "bn2"),
        _escolher_sem_repetir(BOA_NOITE_FECHO, "bn3"),
    ]
    return "\n\n".join(partes)


def chamada(categoria: str, desconto: int | None = None) -> str:
    if desconto and desconto >= 40 and random.random() < 0.5:
        return random.choice(CHAMADAS_DESCONTAO).format(d=desconto)
    lista = CHAMADAS.get(categoria) or CHAMADAS["geral"]
    if random.random() < 0.2:
        lista = CHAMADAS["geral"]
    return random.choice(lista)
