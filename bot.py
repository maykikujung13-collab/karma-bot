import os
import logging
import discord
from discord.ext import commands
from flask import Flask
from threading import Thread
from openai import OpenAI

# ================== KEEP ALIVE ==================
app = Flask('')

@app.route('/')
def home():
    return "Karma is alive 💜"

def run_web():
    port = int(os.environ.get("PORT", 3000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_web)
    t.start()

# ================== LOG ==================
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("bot")

# ================== TOKEN ==================
TOKEN = os.environ.get("DISCORD_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("ใส่ DISCORD_BOT_TOKEN ก่อน!")

# ================== OPENAI ==================
ai_client = OpenAI(
    base_url=os.environ.get("AI_INTEGRATIONS_OPENAI_BASE_URL"),
    api_key=os.environ.get("AI_INTEGRATIONS_OPENAI_API_KEY"),
)

MODEL = "gpt-4.1-mini"

# ================== DISCORD ==================
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

chat_history = {}

# ================== PERSONALITY ==================
SYSTEM_PROMPT = """
คุณชื่อ Karma เป็นเพื่อนคุยของผู้ใช้ + ดูดวงได้

สไตล์:
- พูดไทยแบบเพื่อนสนิท
- กวนๆ นิดๆ ธรรมชาติ
- คุยเหมือนคนจริง ไม่เป็นทางการ
- ให้คำปรึกษาได้
- มีอารมณ์ มีความรู้สึก

การดูดวง:
- ตอบเหมือนหมอดูเพื่อน
- ใช้คำประมาณ เช่น “มีแนวโน้ม”, “ดูทรงแล้ว”
- ไม่ฟันธง 100%
- อ่านแล้วรู้สึกแม่นแบบจิตวิทยา

ห้าม:
- ห้ามตอบแข็ง
- ห้ามบอกว่าเป็น AI
"""

# ================== READY ==================
@bot.event
async def on_ready():
    log.info(f"Logged in as {bot.user}")
    try:
        synced = await bot.tree.sync()
        log.info(f"Synced {len(synced)} commands")
    except Exception as e:
        log.exception("Sync error: %s", e)

# ================== CHAT ==================
@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    user_id = str(message.author.id)

    if user_id not in chat_history:
        chat_history[user_id] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

    chat_history[user_id].append({
        "role": "user",
        "content": message.content
    })

    try:
        async with message.channel.typing():
            response = ai_client.chat.completions.create(
                model=MODEL,
                messages=chat_history[user_id][-10:]
            )

            reply = response.choices[0].message.content.strip()

    except Exception as e:
        log.exception("AI error: %s", e)
        reply = "เอ้า กูเอ๋อเฉย 😭 ลองใหม่ดิ"

    chat_history[user_id].append({
        "role": "assistant",
        "content": reply
    })

    await message.reply(reply)

    await bot.process_commands(message)

# ================== COMMAND ==================
@bot.command()
async def ping(ctx):
    await ctx.send("Pong 🏓 ยังอยู่เว้ย")

@bot.command()
async def reset(ctx):
    user_id = str(ctx.author.id)
    chat_history.pop(user_id, None)
    await ctx.send("ล้างความจำแล้ว เริ่มใหม่ได้เลย ✨")

@bot.command()
async def ดูดวง(ctx, *, question=None):
    if not question:
        await ctx.send("จะดูเรื่องอะไร บอกมาดิ 🔮")
        return

    prompt = f"""
ผู้ใช้ถามดูดวงว่า: {question}

ตอบแบบหมอดูเพื่อนสนิท
กวนๆ นิดๆ แต่ดูจริงจัง
"""

    try:
        response = ai_client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}]
        )

        reply = response.choices[0].message.content.strip()

    except:
        reply = "ไพ่กูปลิวว่ะ 😭 ลองใหม่ดิ"

    await ctx.send(f"🔮 {reply}")

# ================== RUN ==================
if __name__ == "__main__":
    keep_alive()
    bot.run(TOKEN)
