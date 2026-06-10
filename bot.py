import discord
from discord.ext import commands
import asyncio
import random
import re
import datetime
import logging
import google.generativeai as genai
from config import Config, ChannelConfig

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

message_history = {}
cooldown_tracker = {}
fallback_messages = []

with open("pesan.txt", "r", encoding="utf-8") as f:
    fallback_messages = [line.strip() for line in f if line.strip()]

PERSONAS = [
    "anak muda santai yang suka nongkrong, pake bahasa gaul ringan",
    "orang dewasa yang sopan dan helpful",
    "teman ngobrol casual yang santai dan asik",
    "orang biasa yang lagi gabut dan ngobrol aja",
]

def is_active_hours():
    if Config.ACTIVE_MODE == "24jam":
        return True
    now = datetime.datetime.now().time()
    start = datetime.datetime.strptime(Config.ACTIVE_START, "%H:%M").time()
    end = datetime.datetime.strptime(Config.ACTIVE_END, "%H:%M").time()
    if start <= end:
        return start <= now <= end
    return now >= start or now <= end

def should_ignore(is_important=False):
    if is_important:
        return False
    return random.randint(1, 100) <= Config.IGNORE_CHANCE

def is_on_cooldown(channel_id, author_id):
    key = (channel_id, author_id)
    now = datetime.datetime.now()
    if key in cooldown_tracker:
        elapsed = (now - cooldown_tracker[key]).total_seconds()
        if elapsed < Config.COOLDOWN:
            return True
    cooldown_tracker[key] = now
    return False

def human_delay(message_length=0):
    base = random.uniform(Config.MIN_DELAY, Config.MAX_DELAY)
    if message_length > 100:
        base += random.uniform(2, 5)
    elif message_length > 50:
        base += random.uniform(1, 3)
    return base + random.uniform(1, 4)

def simulate_typing_delay(text):
    words = len(text.split())
    wpm = random.randint(40, 70)
    return (words * 60) / wpm

def maybe_typo(text):
    if random.randint(1, 100) > Config.TYPO_CHANCE:
        return text
    words = text.split()
    if len(words) < 2:
        return text
    idx = random.randint(0, len(words) - 1)
    word = words[idx]
    if len(word) < 3:
        return text
    typo_types = [
        lambda w: w[:len(w)//2] + w[len(w)//2 + 1:],
        lambda w: w[:1] + w[2:] if len(w) > 3 else w,
        lambda w: w + w[-1],
        lambda w: w.replace(w[random.randint(0, len(w)-1)], '', 1) if len(w) > 4 else w,
    ]
    words[idx] = random.choice(typo_types)(word)
    return " ".join(words)

def split_message(text):
    if random.randint(1, 100) > Config.SPLIT_MESSAGE_CHANCE or len(text) < 30:
        return [text]
    sentences = re.split(r'(?<=[.!?])\s+', text)
    if len(sentences) < 2:
        sentences = text.split(", ")
        if len(sentences) < 2:
            mid = len(text) // 2
            return [text[:mid].strip(), text[mid:].strip()]
    parts, current, char_count = [], [], 0
    for s in sentences:
        if char_count + len(s) > 100 and current:
            parts.append(" ".join(current))
            current = [s]
            char_count = len(s)
        else:
            current.append(s)
            char_count += len(s)
    if current:
        parts.append(" ".join(current))
    return parts if len(parts) > 1 else [text]

async def generate_ai_response(user_message, author_name, channel_id, api_key, lang="id"):
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")
    persona = random.choice(PERSONAS)
    key = channel_id
    if key not in message_history:
        message_history[key] = []
    ctx = message_history[key][-5:]

    if lang == "id":
        system = (
            f"Kamu adalah {persona}. Kamu sedang ngobrol santai di Discord server Indonesia. "
            "Balas seperti manusia normal — jangan kaku, jangan formal. "
            "Gunakan bahasa Indonesia sehari-hari, kadang pake bahasa gaul ringan. "
            "Jangan terlalu panjang (maks 2-3 kalimat), kadang cukup 1 kalimat atau beberapa kata. "
            "Variasikan gayamu. Jangan pernah bilang 'sebagai AI' atau 'saya adalah AI'. "
            "Gunakan lowercase kadang-kadang."
        )
        if ctx:
            system += "\nKonteks:\n" + "\n".join(f"{c['author']}: {c['msg']}" for c in ctx)
        system += f"\n\n{author_name}: {user_message}\nKamu:"
    else:
        system = (
            f"You are {persona}. Casual Discord chat. "
            "Reply like a normal human — not stiff, not formal. "
            "Keep it short (1-3 sentences max), sometimes just a few words. "
            "Vary your style. Never say 'as an AI'. Use lowercase sometimes."
        )
        if ctx:
            system += "\nContext:\n" + "\n".join(f"{c['author']}: {c['msg']}" for c in ctx)
        system += f"\n\n{author_name}: {user_message}\nYou:"

    try:
        response = model.generate_content(system)
        text = response.text.strip()
        text = re.sub(r'^["\']|["\']$', '', text)
        for p in ["Sebagai AI", "sebagai AI", "As an AI", "as an AI"]:
            text = text.replace(p, "")
        text = text.strip()
        return text or random.choice(fallback_messages)
    except Exception as e:
        log.error(f"AI error: {e}")
        return random.choice(fallback_messages)

async def send_human_like(channel, text, reply_to=None):
    parts = split_message(text)
    for i, part in enumerate(parts):
        if not part.strip():
            continue
        if i == 0 and random.randint(1, 100) <= Config.TYPO_CHANCE:
            part = maybe_typo(part)
        typing_time = simulate_typing_delay(part)
        async with channel.typing():
            await asyncio.sleep(typing_time)
        kwargs = {"content": part}
        if reply_to and i == 0:
            kwargs["reference"] = reply_to
        sent_msg = await channel.send(**kwargs)
        log.info(f"Sent: {part[:60]}")

        if i == 0 and random.randint(1, 100) <= Config.EDIT_MESSAGE_CHANCE and len(part) > 8:
            edit_delay = random.uniform(5, 25)
            await asyncio.sleep(edit_delay)
            addition = random.choice([" wkwk", " sih", " btw", " lol", " :v", ""])
            addition = addition.replace(" ", " " + random.choice(["", "", "a", "e", "h"])).strip()
            if addition:
                try:
                    await sent_msg.edit(content=part + " " + addition)
                    log.info(f"Edited after {edit_delay:.0f}s")
                except:
                    pass
        if i < len(parts) - 1:
            await asyncio.sleep(random.uniform(0.5, 3))

async def process_message(message, channel_config):
    if message.author == message.guild.me if message.guild else False:
        return False
    if not message.content or not message.content.strip():
        return False
    if str(message.channel.id) != channel_config.channel_id:
        return False
    if not is_active_hours():
        return False

    msg_lower = message.content.lower()
    is_mention = message.guild.me in message.mentions if message.guild else False
    is_reply_to_bot = (message.reference and message.reference.resolved
                       and message.reference.resolved.author == message.guild.me if message.guild else False)

    important = is_mention or is_reply_to_bot

    if not important and should_ignore():
        return False
    if not important and is_on_cooldown(channel_config.channel_id, str(message.author.id)):
        return False
    if not important and not is_reply_to_bot and not is_mention:
        is_question = any(k in msg_lower for k in ["?", "kah", "apa", "siapa", "kenapa", "bagaimana", "kapan", "dimana"])
        if not is_question and random.random() < 0.5:
            return False

    await asyncio.sleep(human_delay(len(message.content)))

    if Config.USE_AI and channel_config.api_key:
        response = await generate_ai_response(
            message.content, message.author.display_name,
            channel_config.channel_id, channel_config.api_key, Config.LANGUAGE
        )
    else:
        response = random.choice(fallback_messages)

    if not response or not response.strip():
        return False

    await send_human_like(message.channel, response, reply_to=message)

    cid = channel_config.channel_id
    if cid not in message_history:
        message_history[cid] = []
    message_history[cid].append({"author": message.author.display_name, "msg": message.content})
    if len(message_history[cid]) > 20:
        message_history[cid] = message_history[cid][-20:]

    return True

def create_bot_instance(channel_config):
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True

    bot_instance = commands.Bot(command_prefix="!", intents=intents, help_command=None)

    @bot_instance.event
    async def on_ready():
        log.info(f"[{channel_config.channel_id}] Bot online: {bot_instance.user}")

        guild_id = None
        try:
            channel = await bot_instance.fetch_channel(int(channel_config.channel_id))
            guild_id = channel.guild.id
            log.info(f"[{channel_config.channel_id}] Terhubung ke server: {channel.guild.name} | channel: {channel.name}")
        except:
            log.warning(f"[{channel_config.channel_id}] Gagal fetch channel info")

        await bot_instance.change_presence(
            activity=discord.Activity(type=discord.ActivityType.listening, name="obrolan server")
        )

    @bot_instance.event
    async def on_message(message):
        if message.author == bot_instance.user:
            return
        await process_message(message, channel_config)

    return bot_instance

async def main():
    configs = Config.validate()
    log.info(f"Memuat {len(configs)} channel config dari file")

    bots = {}
    for cfg in configs:
        token = cfg.token
        if token not in bots:
            bots[token] = []
        bots[token].append(cfg)

    log.info(f"Menjalankan {len(bots)} bot instance")

    tasks = []
    for token, cfgs in bots.items():
        for cfg in cfgs:
            bot_instance = create_bot_instance(cfg)
            tasks.append(bot_instance.start(token))
            log.info(f"[{cfg.channel_id}] Starting bot instance...")

    if tasks:
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    asyncio.run(main())
