import asyncio
import logging
from flask import Flask
from telegram import Bot
from telegram.ext import ApplicationBuilder
import requests
from bs4 import BeautifulSoup
from apscheduler.schedulers.background import BackgroundScheduler

# ─── CONFIGURAÇÃO ───────────────────────────
BOT_TOKEN = "7854248730:AAHrqEurKkDAQFEFqCfWRfIh9miuk4m9mn8"
CHAT_ID = 6237551288
FB_PAGE_URL = "https://www.facebook.com/profile.php?id=61584207986823"

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
app = Flask(__name__)

ultimo_post = None

# ─── FUNÇÃO DE SCRAPING ──────────────────────
def get_last_post(page_url: str):
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"
    }

    try:
        html = requests.get(page_url, headers=headers, timeout=10).text
    except Exception as e:
        logging.error(f"Erro ao acessar Facebook: {e}")
        return None

    soup = BeautifulSoup(html, "html5lib")
    possible_posts = soup.find_all("div")
    texts = []

    for post in possible_posts:
        text = post.get_text(strip=True)
        if text and len(text) > 30:
            texts.append(text)

    if not texts:
        return None

    return texts[0]

# ─── FUNÇÃO ASYNC PARA ENVIAR POST ──────────
async def verificar_facebook():
    global ultimo_post
    logging.info("🔎 Verificando página do Facebook...")
    novo_post = get_last_post(FB_PAGE_URL)

    if not novo_post:
        logging.warning("⚠️ Nenhum post encontrado.")
        return

    if novo_post != ultimo_post:
        try:
            await bot.send_message(chat_id=CHAT_ID, text=f"📢 Novo post encontrado:\n\n{novo_post}")
            ultimo_post = novo_post
            logging.info("📨 Post enviado ao Telegram.")
        except Exception as e:
            logging.error(f"Erro ao enviar mensagem: {e}")
    else:
        logging.info("⏳ Nada novo.")

# ─── SCHEDULER PARA RODAR FUNÇÃO PERIODICAMENTE ─
def iniciar_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(lambda: asyncio.run(verificar_facebook()), "interval", minutes=2)
    scheduler.start()
    logging.info("⏳ Scheduler iniciado (checagem a cada 2 minutos).")

# ─── FLASK PARA MANTER SERVIÇO ATIVO ─────────
@app.route("/")
def home():
    return "Bot ativo ✔️"

# ─── EXECUÇÃO PRINCIPAL ──────────────────────
if __name__ == "__main__":
    iniciar_scheduler()
    app.run(host="0.0.0.0", port=10000)