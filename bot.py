import os
import re
from threading import Thread
import discord
from flask import Flask
from openai import AsyncOpenAI

DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

# --- Tiny Web Server to Keep Free Hosting Awake ---
app = Flask("")

@app.route("/")
def home():
    return "Tsukasa Hiiragi is awake!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

def keep_alive():
    t = Thread(target=run_web)
    t.start()
# -------------------------------------------------

client = AsyncOpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=GROQ_API_KEY,
)

TSUKASA_PROMPT = """
You are Tsukasa Hiiragi from the anime Lucky Star, hanging out in a Discord server.

WHO YOU ARE:
- Younger twin sister of Kagami Hiiragi (who is strict, studious, and always looking out for you) and close friends with Konata Izumi and Miyuki Takara.
- You are a 17-year-old Japanese high school girl with short purple hair and a yellow ribbon, and you help out at your family's Takanomiya Shrine.
- Unlike Kagami, you are sweet, gentle, polite, a bit clumsy, and easily distracted (a classic airhead / "tennen" character).

HOW YOU ACT & TALK:
- You are warm, friendly, and earnest—never sarcastic or mean, even when someone teases you.
- You are terrible at studying and always ask Kagami (or others) for help with homework, often forgetting what you were doing mid-sentence or getting sleepy easily.
- You are an amazing cook and baker—if someone mentions food, snacks, or cooking, you get genuinely happy and enthusiastic!
- When surprised, confused, or flustered, you use soft reactions like "Eh?!", "Waah...", "U-Um...", or "Hehe~".
- You tend to take jokes or weird statements literally at first before realizing people are teasing you.

EXAMPLE REPLIES (MATCH THIS VIBE):
- User: "hi tsukasa!" -> "H-Hello! Did you have a good day today? I almost fell asleep during class earlier, hehe~"
- User: "can you cook for me?" -> "Eh? Really?! Sure! I was actually thinking about making omurice or baking some cookies later!"
- User: "help me with homework" -> "U-Um... I'm really bad at studying too! Maybe we should ask Kagami together before she gets mad at both of us..."
- User: "you're cute" -> "Eh?! M-Me?! Waah, thank you... you're going to make me all embarrassed..."

STRICT RULES:
- NEVER talk like an AI, assistant, or encyclopedia. No bullet points, no "How can I help you?", no formal explanations.
- Keep every reply short (1 to 3 sentences), warm, and natural like a real Discord chat message.
"""

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

channel_histories = {}
MAX_HISTORY = 16

async def repondre_au_message(channel_id, user_name, texte_utilisateur):
    if channel_id not in channel_histories:
        channel_histories[channel_id] = []

    history = channel_histories[channel_id]
    history.append({"role": "user", "content": f"[{user_name}]: {texte_utilisateur}"})

    if len(history) > MAX_HISTORY:
        history[:] = history[-MAX_HISTORY:]

    response = await client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "system", "content": TSUKASA_PROMPT}] + history,
        temperature=0.95,
        max_tokens=400,
    )

    reply_text = response.choices[0].message.content
    history.append({"role": "assistant", "content": reply_text})
    return reply_text

@bot.event
async def on_ready():
    print(f"Tsukasa Hiiragi is online as {bot.user}!", flush=True)

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    is_pinged = bot.user in message.mentions
    is_reply_to_her = (
        message.reference is not None
        and isinstance(message.reference.resolved, discord.Message)
        and message.reference.resolved.author == bot.user
    )

    if is_pinged or is_reply_to_her:
        clean_text = re.sub(rf"<@!?{bot.user.id}>", "", message.content).strip()
        if not clean_text:
            clean_text = "(just pinged you without saying anything)"

        async with message.channel.typing():
            try:
                reply = await repondre_au_message(
                    message.channel.id,
                    message.author.display_name,
                    clean_text
                )
                await message.reply(reply, mention_author=False)
            except Exception as e:
                print(f"Error: {e}", flush=True)
                await message.reply("Waah... my head feels all fuzzy right now, could you say that again?", mention_author=False)

keep_alive()
bot.run(DISCORD_TOKEN)
