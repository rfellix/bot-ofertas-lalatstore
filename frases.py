"""
Frases do bot: bom dia, boa noite e chamadas das ofertas.
As combinações mudam todo dia (escolha baseada na data), então quase nunca repetem.
Para mudar o estilo, é só editar/adicionar frases nas listas abaixo.
"""

import random
from datetime import date, timedelta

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
    "pets": [
        "SEU PET MERECE! 🐶🐱",
        "RAÇÃO E MIMOS PRO PET COM DESCONTO! 🐾",
        "PROMOÇÃO PRO SEU MELHOR AMIGO! 🐕",
        "ACHADINHO PRA CÃES E GATOS! 😻",
    ],
    "alimentos": [
        "DESPENSA CHEIA GASTANDO MENOS! 🛒",
        "GOSTOSURA COM DESCONTO! 😋",
        "PRA CEIA E PRO DIA A DIA! 🍫",
        "ECONOMIA QUE DÁ ÁGUA NA BOCA! 🤤",
    ],
    "brinquedos": [
        "A CRIANÇADA VAI AMAR! 🧸",
        "PRESENTE CERTO PROS PEQUENOS! 🎁",
        "DIVERSÃO COM PREÇO BAIXO! 🎈",
        "BRINQUEDO BOM E BARATINHO! 🚗",
    ],
    "maquiagem": [
        "MAKE LINDA GASTANDO POUCO! 💄",
        "PRA ARRASAR NA MAKE! ✨",
        "SUA NÉCESSAIRE VAI AGRADECER! 💋",
        "MAQUIAGEM COM PRECINHO DE ACHADINHO! 💖",
    ],
    "cozinha": [
        "ENFIM UMA COZINHA DE GENTE GRANDE! 🍳",
        "COZINHA EQUIPADA E BOLSO FELIZ! 🥘",
        "ESSE VAI FACILITAR SUA COZINHA! 🙌",
        "UTENSÍLIO BOM COM PREÇO MELHOR! 🍽️",
    ],
    "informatica": [
        "UPGRADE NO PC COM DESCONTO! 💻",
        "SEU COMPUTADOR MAIS RÁPIDO GASTANDO POUCO! ⚡",
        "PEÇA BOA PRO SEU SETUP! 🖥️",
        "ACHADINHO DE INFORMÁTICA! 🖱️",
    ],
    "gamer": [
        "SETUP GAMER NO PRECINHO! 🎮",
        "PRA QUEM É GAMER DE VERDADE! 🕹️",
        "ACHADINHO GEEK PRA SUA COLEÇÃO! 🤓",
        "LEVEL UP NO DESCONTO! 🎮🔥",
    ],
    "ferramentas": [
        "FERRAMENTA BOA COM PREÇO DE OFERTA! 🛠️",
        "PRA QUEM GOSTA DE FAZER SOZINHO! 🔧",
        "SUA CAIXA DE FERRAMENTAS MERECE! 🧰",
        "OBRA E CONSERTO GASTANDO MENOS! 🔨",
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
    esp = data_especial()
    if esp:
        partes.insert(1, esp["bom_dia"])
    return "\n\n".join(partes)


# ------------------------------------------------------------------ peça seu produto
PEDIDO_MENSAGENS = [
    "🛍️ <b>NÃO ACHOU O QUE PROCURA?</b>\n\nMe conta qual produto você quer que eu procuro a melhor oferta pra você e te mando o link da loja oficial! 💖",
    "🔎 <b>PROCURANDO ALGUMA COISA ESPECÍFICA?</b>\n\nPeça seu produto pra gente! Encontramos o melhor preço e te mandamos o link direto da loja. 😉",
    "💬 <b>PEÇA SEU PRODUTO!</b>\n\nPresente de Natal, coisa pra casa, pro bebê, eletrônico... Fala com a gente que a gente caça a melhor oferta pra você! 🎁",
    "✨ <b>QUER UMA OFERTA SÓ PRA VOCÊ?</b>\n\nManda o nome do produto que você está procurando e receba o link com o melhor preço que encontrarmos! 🛒",
]
PEDIDO_SEGURANCA = (
    "🔒 Compra rápida e segura: o link é da loja oficial (Shopee, Amazon, Mercado Livre ou TikTok Shop) "
    "e o pagamento e a entrega são feitos pela própria loja."
)


CUPONS_MENSAGENS = [
    "🎟️ <b>CUPONS DO DIA!</b>\n\nAntes de comprar, pega o seu cupom: tem desconto extra e frete grátis esperando por você! 🤑",
    "💸 <b>ECONOMIA EXTRA!</b>\n\nOs cupons de hoje já estão liberados na Shopee, na Amazon e no Mercado Livre. Resgata antes que acabem! 🏃‍♀️",
    "🔥 <b>CUPOM É DINHEIRO NO BOLSO!</b>\n\nSeparamos as páginas de cupons das lojas pra você não pagar mais caro. 😉",
    "🎁 <b>RESGATE SEUS CUPONS!</b>\n\nCupom de desconto e de frete grátis todo dia. É só tocar na loja e salvar! ✨",
]


def mensagem_cupons() -> str:
    return _escolher_sem_repetir(CUPONS_MENSAGENS, "cupons")


def mensagem_pedido() -> str:
    return _escolher_sem_repetir(PEDIDO_MENSAGENS, "pedido") + "\n\n" + PEDIDO_SEGURANCA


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

# ------------------------------------------------------------------ datas especiais
def _pascoa(ano: int) -> date:
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


def _n_domingo(ano: int, mes: int, n: int) -> date:
    d = date(ano, mes, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _black_friday(ano: int) -> date:
    d = date(ano, 11, 1)
    d += timedelta(days=(3 - d.weekday()) % 7)  # 1ª quinta
    return d + timedelta(weeks=3, days=1)        # sexta após a 4ª quinta


def data_especial(hoje: date | None = None) -> dict | None:
    """Campanha sazonal do dia: {'nome', 'post', 'bom_dia'} ou None."""
    hoje = hoje or date.today()
    a = hoje.year
    pas = _pascoa(a)
    carnaval = pas - timedelta(days=47)
    bf = _black_friday(a)
    janelas = [
        # (início, fim, nome, linha no post, linha no bom dia)
        (bf - timedelta(days=6), bf + timedelta(days=3), "Black Friday",
         "🖤 ESQUENTA BLACK FRIDAY: preço baixo de verdade!", "🖤 Semana de BLACK FRIDAY! Hoje tem oferta pesada no canal, fica de olho! 🔥"),
        (date(a, 12, 1), date(a, 12, 25), "Natal",
         "🎄 Achadinho de Natal: garanta o presente antes de acabar!", "🎄 Contagem regressiva pro NATAL! Hoje tem presente bom e barato por aqui 🎁"),
        (date(a, 12, 26), date(a, 12, 31), "Ano Novo",
         "🥂 Oferta de Ano Novo: comece o ano economizando!", "🥂 Clima de ANO NOVO! Bora fechar o ano economizando ✨"),
        (date(a, 1, 1), date(a, 1, 3), "Ano Novo",
         "✨ Ano novo, preço novo: aproveite!", "✨ FELIZ ANO NOVO! Que esse ano seja cheio de achadinhos 🥳"),
        (carnaval - timedelta(days=10), carnaval + timedelta(days=1), "Carnaval",
         "🎭 Oferta de CARNAVAL: corre que é só até a folia!", "🎭 Chegou o CARNAVAL! Oferta pra curtir a folia sem gastar muito 🎉"),
        (date(a, 1, 4), date(a, 2, 20), "Volta às aulas",
         "🎒 VOLTA ÀS AULAS: economize na lista de material!", "🎒 Temporada de VOLTA ÀS AULAS! Hoje tem oferta pra mochila, material e lancheira 📚"),
        (date(a, 3, 1), date(a, 3, 8), "Dia da Mulher",
         "💐 Especial DIA DA MULHER", "💐 Semana do DIA DA MULHER! Mimos com preço especial 💖"),
        (date(a, 3, 9), date(a, 3, 15), "Dia do Consumidor",
         "🛍️ SEMANA DO CONSUMIDOR: descontos especiais!", "🛍️ SEMANA DO CONSUMIDOR! As lojas soltam descontos, fica ligado 👀"),
        (pas - timedelta(days=14), pas, "Páscoa",
         "🐰 Especial de PÁSCOA", "🐰 Semana de PÁSCOA chegando! Oferta docinha por aqui 🍫"),
        (_n_domingo(a, 5, 2) - timedelta(days=14), _n_domingo(a, 5, 2), "Dia das Mães",
         "💐 Presente de DIA DAS MÃES com desconto!", "💐 DIA DAS MÃES chegando! Presente lindo sem pesar no bolso 💖"),
        (date(a, 6, 1), date(a, 6, 12), "Dia dos Namorados",
         "💘 Presente de DIA DOS NAMORADOS", "💘 DIA DOS NAMORADOS chegando! Separei mimos com preço bom ❤️"),
        (date(a, 6, 13), date(a, 6, 30), "Festa Junina",
         "🌽 Arraiá de ofertas!", "🌽 Arraiá de OFERTAS! Bom dia, sô! 🎉"),
        (_n_domingo(a, 8, 2) - timedelta(days=14), _n_domingo(a, 8, 2), "Dia dos Pais",
         "👔 Presente de DIA DOS PAIS com desconto!", "👔 DIA DOS PAIS chegando! Presente bom e barato aqui 💙"),
        (date(a, 9, 8), date(a, 9, 15), "Dia do Cliente",
         "🎉 Semana do DIA DO CLIENTE", "🎉 Semana do DIA DO CLIENTE! Muita loja com desconto 🛍️"),
        (date(a, 9, 25), date(a, 10, 12), "Dia das Crianças",
         "🧸 Presente de DIA DAS CRIANÇAS", "🧸 DIA DAS CRIANÇAS chegando! Brinquedo com preço bom 🎈"),
        (date(a, 11, 1), date(a, 11, 11), "11.11",
         "🔥 Promoção 11.11", "🔥 Esquenta 11.11! Dia de desconto gigante nas lojas 🛒"),
    ]
    # dias "duplos" (1.1, 2.2 ... 12.12): têm prioridade sobre as outras datas
    if hoje.day == hoje.month and hoje.month != 1:  # 1.1 fica com o Ano Novo
        dd = f"{hoje.day}.{hoje.month}"
        return {"nome": f"Dia {dd}",
                "post": f"🔥 É HOJE: DIA {dd}! Oferta especial, só hoje!",
                "bom_dia": f"🔥 HOJE É DIA {dd}! Dia de desconto nas lojas, vou soltar as melhores ofertas o dia todo. Fica de olho! 🛒"}
    amanha = hoje + timedelta(days=1)
    if amanha.day == amanha.month and amanha.month != 1:
        dd = f"{amanha.day}.{amanha.month}"
        return {"nome": f"Véspera {dd}",
                "post": f"⏳ Esquenta {dd}: amanhã tem mais, ative as notificações!",
                "bom_dia": f"⏳ AMANHÃ É DIA {dd}! Ativa as notificações do canal pra não perder nada 🔔"}
    for ini, fim, nome, post, bd in janelas:
        if ini <= hoje <= fim:
            return {"nome": nome, "post": post, "bom_dia": bd}
    return None
