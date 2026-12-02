<p align="center">
  <img src="logo.jpg" alt="Lala T Store" width="140">
</p>

<h1 align="center">🛍️ Bot de Ofertas — Lala T Store</h1>

<p align="center">
  Busca promoções na <b>Amazon</b>, <b>Mercado Livre</b> e <b>Shopee</b> e publica sozinho no canal do Telegram,<br>
  todos os dias, das 8h às 22h — rodando de graça no GitHub Actions, sem computador ligado.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/GitHub%20Actions-automático-2088FF?logo=githubactions&logoColor=white" alt="GitHub Actions">
  <img src="https://img.shields.io/badge/Telegram-Bot%20API-26A5E4?logo=telegram&logoColor=white" alt="Telegram">
  <a href="https://t.me/lalatstore_ofertas"><img src="https://img.shields.io/badge/Canal-@lalatstore__ofertas-26A5E4?logo=telegram&logoColor=white" alt="Canal no Telegram"></a>
</p>

---

## ✨ O que ele faz

| Horário (Brasília) | Ação |
|---|---|
| **08:00** | Mensagem de bom dia (texto diferente a cada dia) |
| **08h – 22h** | 1 oferta a cada 15 ou 30 min, só com **25%+ de desconto** |
| **22:00** | Mensagem de boa noite e pausa até o dia seguinte |

- 🔄 **Alterna categorias**: casa, eletrônicos, celulares, moda, utilidades, beleza, cabelo e bebê
- 🧠 **Tem memória**: não repete o mesmo produto por 7 dias (`estado.json`, salvo automaticamente pelo workflow)
- 🏪 **Divulga a loja própria**: a cada 5 posts, entra um produto da Lala T Store a partir de uma planilha
- 📲 **Cópia para WhatsApp** (opcional): envia cada post já formatado para um chat privado, pronto para repassar
- 🧪 **Modo simulação** (`SIMULAR=1`): mostra os posts na tela sem enviar nada

## 🏗️ Como funciona

```
GitHub Actions (cron a cada 15 min)
        │
        ▼
   postar.py ──► decide pelo horário: bom dia / oferta / boa noite
        │
        ├──► fontes.py ──► Amazon (Creators API) · Mercado Livre (OAuth) · Shopee (Open API) · planilha da loja
        ├──► frases.py ──► textos variados para cada post
        └──► Telegram Bot API ──► canal @lalatstore_ofertas
        │
        ▼
   estado.json  (commit automático: o que já foi postado)
```

## 📁 Estrutura

| Arquivo | Função |
|---|---|
| `postar.py` | Postagem automática chamada pelo GitHub Actions |
| `bot.py` | Bot interativo (uso manual) e modelo dos posts |
| `fontes.py` | Integração com Amazon, Mercado Livre, Shopee e a planilha da loja |
| `frases.py` | Banco de frases de bom dia, boa noite e chamadas |
| `.github/workflows/ofertas.yml` | Agendamento (cron) e execução na nuvem |
| `produtos_lalatstore_EXEMPLO.csv` | Modelo da planilha de produtos próprios |

## ⚙️ Configuração

Nenhuma chave fica no código: tudo vai em **Settings → Secrets and variables → Actions**.

**Secrets:** `BOT_TOKEN` (obrigatório), `SHOPEE_APP_ID`, `SHOPEE_SECRET`, `AMAZON_CREDENTIAL_ID`, `AMAZON_CREDENTIAL_SECRET`, `AMAZON_TAG`, `ML_CLIENT_ID`, `ML_CLIENT_SECRET`, `ML_AFILIADO_PARAMS`

**Variables:** `CANAL_ID` (obrigatório), `INTERVALO_MINUTOS`, `DESCONTO_MINIMO`, `AMAZON_VERSION`, `LINK_GRUPOS`, `AVISO`

O passo a passo completo está no [`LEIA-ME.txt`](LEIA-ME.txt).

### Rodar no computador

```bash
pip install -r requirements.txt
SIMULAR=1 python postar.py teste   # testa sem enviar nada
python postar.py oferta            # força uma oferta agora
```

Também dá para disparar manualmente pela aba **Actions → Ofertas automáticas → Run workflow**.

## 🛠️ Tecnologias

Python 3.12 · httpx · python-telegram-bot · python-amazon-paapi · GitHub Actions

---

<p align="center">Feito por <a href="https://github.com/rfellix">Roberto Felix</a></p>
