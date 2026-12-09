import os
import logging
import asyncio
import datetime
import json
import html
import urllib.request
from http.server import BaseHTTPRequestHandler
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import (
    Application,
    ContextTypes,
    ChatJoinRequestHandler,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ConversationHandler,
)

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# =====================================================================
# 🪄 𝐌.𝐊 𝐁𝐎𝐓 𝐒𝐄𝐓𝐔𝐏 𝐓𝐄𝐌𝐏𝐋𝐀𝐓𝐄 (𝐀𝐋𝐋 𝐒𝐄𝐓𝐓𝐈𝐍𝐆𝐒 𝐀𝐓 𝐎𝐍𝐄 𝐏𝐋𝐀𝐂𝐄) 🪄
# =====================================================================

# 👑 BRAND & BOT DETAILS
BRAND_NAME = "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑"
BOT_NAME = "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓"
BOT_USERNAME = "@MK_TRADER01_BOT"
TELEGRAM_BOT_TOKEN = "8675031763:AAEsL37hYCs0hMcRdbKzMtqgzyK0AIU6_Bw"

# 📢 CHANNEL & DATA SETTINGS
LOG_CHANNEL_ID = -1003724080321
VERIFY_CHANNEL_ID = -1003873965542
BROADCAST_CHANNEL_ID = -1003770321016

# 🔗 IMPORTANT LINKS
CHANNEL_LINK = "https://t.me/+Tn5svHBaxFpiMzc8"
QUOTEX_LINK = "https://broker-qx.pro/?lid=2428520"
ADMIN_USERNAME = "https://t.me/MK_TRADER586"
ADMIN_USER_ID = 7588675873
OTHER_BOT_LINK = "https://t.me/MK_TRADER_OFFICIAL_BOT?start=start"
PHOTO_URL = "https://i.postimg.cc/4nRdvZ79/file-00000000f56082118b205bedf79869e1.png"

# Upstash Redis Settings (Vercel Environment Variables mein set karein)
UPSTASH_REDIS_REST_URL = os.environ.get("UPSTASH_REDIS_REST_URL", "").rstrip("/")
UPSTASH_REDIS_REST_TOKEN = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "")
# =====================================================================

# Custom Emoji IDs
E_CHECK_BLUE = "5208727996315220567"
E_LIGHTNING = "5456140674028019486"
E_SIREN_ALERT = "5314504236132747481"
E_WARN_TRIANGLE = "5420323339723881652"
E_CHAT_BUBBLE = "5443038326535759644"
E_FIRE = "5424972470023104089"
E_TARGET_RING = "5424818078833715060"
E_DIAMOND = "5427168083074628963"
E_CROWN = "5217822164362739968"
E_SHIELD_BLUE = "5337080053119336309"
E_PIN_DOT = "5406745015365943482"
E_SHIELD_BADGE = "5251203410396458957"
E_LINK_CHAIN = "5271604874419647061"
E_BEACON_RED = "5395695537687123235"
E_MEDAL_RIBBON = "5440539497383087970"
E_HEART_RED = "5967787685480239155"
E_MOON_STARS = "5897659291967426441"
E_FOUR_STARS = "5990073381720953601"
E_DISCO_BALL = "6028306016653807599"
E_CONFETTI_CONE = "5989848973974704652"
E_TROPHY_CUP = "6267149259653518704"
E_PARTY_POPPER = "5042200814190330758"
E_DRINK_TOAST = "5039790268090418048"
E_GIFT_BOX = "5039850573726221609"
E_SHOOTING_STAR = "5336936450887786725"
E_MIC_STAGE = "5294339927318739359"
E_SEND_PLANE = "6276295766172502413"
E_BALLOONS = "6224445623895069779"
E_SOON_BADGE = "5440621591387980068"
E_SWIRL_BLUE = "5188481279963715781"
E_CHECK_GREEN = "5206607081334906820"

# Updated IDs from screenshots
E_BTN_OTC_BARS = "5231200819986047254"
E_BTN_COMPOUND_BOLT = "5224607267797606837"
E_BTN_SESSION_CAL = "5413879192267805083"
E_BTN_RULES_PIN = "5397782960512444700"
E_BTN_DEL_CROSS = "5210952531676504517"
E_BTN_AI_ROCKET = "5188481279963715781"

E_START_CROWN = "6165794224810759701"
E_START_MOON = "5897659291967426441"
E_START_GLOBE = "5447410659077661506"
E_START_TROPHY = "6267149259653518704"
E_START_STATS = "5231200819986047254"
E_START_LINK = "6100657257605763582"
E_START_BOLT = "5224607267797606837"
E_START_DOWN = "6206354659003600828"
E_START_SHIELD = "6114136544312824398"

WAITING_FOR_TRADER_ID = 1

JOIN_COUNTER_KEY = "mk_bot1:join_counter"
START_COUNTER_KEY = "mk_bot1:start_counter"
USERS_SET_KEY = "mk_bot1:users_set"

# Fallback /tmp paths
USERS_DB_FILE = "/tmp/users_db_mk_bot1.json"
JOIN_COUNTER_FILE = "/tmp/join_counter_mk1.txt"
START_COUNTER_FILE = "/tmp/start_counter_mk1.txt"


def redis_enabled() -> bool:
    return bool(UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN)


def redis_cmd(args: list):
    if not redis_enabled():
        return None
    url = UPSTASH_REDIS_REST_URL
    payload = json.dumps(args).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {UPSTASH_REDIS_REST_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if "error" in data and data["error"]:
                print(f"Upstash Redis error: {data['error']}")
                return None
            return data.get("result")
    except Exception as e:
        print(f"Upstash Redis request error: {e}")
        return None


def ce(emoji_id: str, fallback: str) -> str:
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'


def btn(text: str, style: str = "primary", emoji_id: str = None, url: str = None, callback_data: str = None) -> InlineKeyboardButton:
    kwargs = {"style": style}
    if emoji_id:
        kwargs["icon_custom_emoji_id"] = str(emoji_id)
    if url:
        return InlineKeyboardButton(text, url=url, api_kwargs=kwargs)
    return InlineKeyboardButton(text, callback_data=callback_data, api_kwargs=kwargs)


def get_next_count(key_or_file: str) -> int:
    if redis_enabled():
        redis_key = JOIN_COUNTER_KEY if "join" in key_or_file else START_COUNTER_KEY
        res = redis_cmd(["INCR", redis_key])
        if res is not None:
            return int(res)

    try:
        count = 1
        if os.path.exists(key_or_file):
            with open(key_or_file, "r") as f:
                content = f.read().strip()
                if content.isdigit():
                    count = int(content) + 1
        with open(key_or_file, "w") as f:
            f.write(str(count))
        return count
    except Exception as e:
        print(f"Counter error: {e}")
        return 1


def get_current_count(key_or_file: str) -> int:
    if redis_enabled():
        redis_key = JOIN_COUNTER_KEY if "join" in key_or_file else START_COUNTER_KEY
        res = redis_cmd(["GET", redis_key])
        if res is not None and str(res).isdigit():
            return int(res)

    try:
        if os.path.exists(key_or_file):
            with open(key_or_file, "r") as f:
                content = f.read().strip()
                if content.isdigit():
                    return int(content)
    except Exception as e:
        print(f"Get counter error: {e}")
    return 0


def save_user_id(user_id: int):
    uid = int(user_id)
    if redis_enabled():
        redis_cmd(["SADD", USERS_SET_KEY, str(uid)])

    try:
        users = set()
        if os.path.exists(USERS_DB_FILE):
            with open(USERS_DB_FILE, "r") as f:
                content = f.read().strip()
                if content:
                    users = set(json.loads(content))
        users.add(uid)
        with open(USERS_DB_FILE, "w") as f:
            f.write(json.dumps(list(users)))
    except Exception as e:
        print(f"User save error: {e}")


def get_all_users() -> set:
    users = set()
    if redis_enabled():
        res = redis_cmd(["SMEMBERS", USERS_SET_KEY])
        if isinstance(res, list):
            for item in res:
                try:
                    users.add(int(item))
                except Exception:
                    pass

    try:
        if os.path.exists(USERS_DB_FILE):
            with open(USERS_DB_FILE, "r") as f:
                content = f.read().strip()
                if content:
                    for item in json.loads(content):
                        users.add(int(item))
    except Exception as e:
        print(f"Get all users error: {e}")

    return users


def get_total_users() -> int:
    if redis_enabled():
        res = redis_cmd(["SCARD", USERS_SET_KEY])
        if res is not None:
            return int(res)
    return len(get_all_users())


def get_user_display_name(update: Update) -> str:
    user = update.effective_user if update and update.effective_user else getattr(update.chat_join_request, 'from_user', None)
    if user:
        full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()
        if full_name:
            return full_name
        if user.username:
            return f"@{user.username}"
    return "Trader"


def get_join_post_caption(user_first_name: str) -> str:
    safe_name = html.escape(user_first_name)
    return (
        f'{ce(E_FIRE, "🔥")} 𝟏𝟎,𝟎𝟎𝟎% 𝐏𝐑𝐎𝐅𝐈𝐓 𝐁𝐎𝐎𝐒𝐓 — 𝐕𝐈𝐏 𝐄𝐍𝐓𝐑𝐘 𝐎𝐏𝐄𝐍 𝐍𝐎𝐖! {ce(E_FIRE, "🔥")}\n\n'
        f'{ce(E_CHAT_BUBBLE, "👋")} 𝐇𝐞𝐲 𝐓𝐡𝐞𝐫𝐞, {safe_name}!\n'
        f'{ce(E_CROWN, "👑")} 𝐖𝐞𝐥𝐜𝐨𝐦𝐞 𝐓𝐨 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 {ce(E_HEART_RED, "🖤")}\n\n'
        f'{ce(E_LIGHTNING, "⚡️")} 𝐖𝐇𝐀𝐓 𝐘𝐎𝐔 𝐆𝐄𝐓 𝐈𝐍𝐒𝐈𝐃𝐄 𝐕𝐈𝐏:\n'
        f'{ce(E_CHECK_GREEN, "✅")} 𝟏𝟎 𝐅𝐫𝐞𝐞 𝐐𝐮𝐨𝐭𝐞𝐱 𝐒𝐢𝐠𝐧𝐚𝐥𝐬 𝐓𝐨 𝐒𝐭𝐚𝐫𝐭 {ce(E_SHOOTING_STAR, "📊")}\n'
        f'{ce(E_FOUR_STARS, "🚀")} 𝟏𝟎,𝟎𝟎𝟎% 𝐏𝐫𝐨𝐟𝐢𝐭 𝐏𝐮𝐬𝐡 & 𝐍𝐨𝐧-𝐒𝐭𝐨𝐩 𝐒𝐮𝐫𝐞𝐬𝐡𝐨𝐭𝐬 {ce(E_DIAMOND, "💰")}\n'
        f'{ce(E_SHIELD_BLUE, "🛡")} 𝐒𝐦𝐚𝐫𝐭 𝐑𝐢𝐬𝐤 𝐂𝐨𝐧𝐭𝐫𝐨𝐥 & 𝐒𝐭𝐞𝐩-𝐁𝐲-𝐒𝐭𝐞𝐩 𝐑𝐞𝐜𝐨𝐯𝐞𝐫𝐲 {ce(E_FOUR_STARS, "📈")}\n'
        f'{ce(E_MEDAL_RIBBON, "🧠")} 𝐋𝐢𝐯𝐞 𝐒𝐞𝐬𝐬𝐢𝐨𝐧 𝐃𝐢𝐬𝐜𝐢𝐩𝐥𝐢𝐧𝐞 & 𝐒𝐡𝐚𝐫𝐩 𝐄𝐧𝐭𝐫𝐢𝐞𝐬 {ce(E_TARGET_RING, "🎯")}\n'
        f'{ce(E_CROWN, "👑")} 𝐃𝐢𝐫𝐞𝐜𝐭 𝐀𝐜𝐜𝐞𝐬𝐬 𝐓𝐨 𝐄𝐥𝐢𝐭𝐞 𝐕𝐈𝐏 𝐒𝐞𝐬𝐬𝐢𝐨𝐧𝐬 {ce(E_FIRE, "🔥")}\n\n'
        f'{ce(E_SIREN_ALERT, "🚨")} 𝐋𝐢𝐦𝐢𝐭𝐞𝐝 𝐒𝐩𝐨𝐭𝐬 — 𝐉𝐨𝐢𝐧 𝐍𝐨𝐰 & 𝐓𝐮𝐫𝐧 𝐎𝐧 𝐀𝐥𝐞𝐫𝐭𝐬 𝐁𝐞𝐟𝐨𝐫𝐞 𝐓𝐡𝐞 𝐍𝐞𝐱𝐭 𝐖𝐚𝐯𝐞! {ce(E_LIGHTNING, "⚡️")}\n\n'
        f'{ce(E_LINK_CHAIN, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐇𝐀𝐍𝐍𝐄𝐋:\n'
        f'{CHANNEL_LINK}\n\n'
        f'{ce(E_CROWN, "👑")} 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 | 𝐄𝐋𝐈𝐓𝐄 𝐙𝐎𝐍𝐄 {ce(E_LIGHTNING, "⚡️")}'
    )


def build_welcome_message(user_display: str) -> str:
    safe_user = html.escape(user_display)
    return (
        f'{ce(E_START_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_START_CROWN, "👑")}\n\n'
        f'{ce(E_START_MOON, "🌕")} 𝐖𝐄𝐋𝐂𝐎𝐌𝐄 𝐁𝐀𝐂𝐊, {safe_user}!\n\n'
        f'{ce(E_START_GLOBE, "🌐")} 𝐖𝐄𝐋𝐂𝐎𝐌𝐄 𝐓𝐎 {html.escape(str(BRAND_NAME))} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐇𝐔𝐁 {ce(E_START_TROPHY, "🍷")}\n\n'
        f'{ce(E_START_STATS, "📊")} 𝐀𝐜𝐜𝐞𝐬𝐬 𝐓𝐫𝐚𝐝𝐢𝐧𝐠 𝐒𝐢𝐠𝐧𝐚𝐥𝐬, 𝐌𝐚𝐫𝐤𝐞𝐭 𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬, 𝐀𝐜𝐜𝐨𝐮𝐧𝐭 𝐆𝐮𝐢𝐝𝐞𝐬, 𝐕𝐈𝐏 𝐀𝐜𝐜𝐞𝐬𝐬, 𝐚𝐧𝐝 𝐁𝐨𝐭 𝐅𝐞𝐚𝐭𝐮𝐫𝐞𝐬 — 𝐀𝐥𝐥 𝐈𝐧 𝐎𝐧𝐞 𝐏𝐥𝐚𝐜𝐞.\n\n'
        f'━━━━━━━━━━━━━━━━━━\n\n'
        f'{ce(E_START_LINK, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋:\n'
        f'{CHANNEL_LINK}\n\n'
        f'━━━━━━━━━━━━━━━━━━\n\n'
        f'{ce(E_START_BOLT, "☄️")} 𝐒𝐭𝐚𝐲 𝐂𝐨𝐧𝐧𝐞𝐜𝐭𝐞𝐝 • 𝐒𝐭𝐚𝐲 𝐈𝐧𝐟𝐨𝐫𝐦𝐞𝐝\n\n'
        f'{ce(E_START_DOWN, "⬇️")} 𝐒𝐄𝐋𝐄𝐂𝐓 𝐘𝐎𝐔𝐑 𝐃𝐄𝐒𝐈𝐑𝐄𝐃 𝐎𝐏𝐓𝐈𝐎𝐍\n\n'
        f'{ce(E_START_SHIELD, "🛡")} <b>Trading involves financial risk. Signals are not guaranteed profits.</b>'
    )


# ==========================================
# 🌟 NORMAL DATA LOG FUNCTION (NO CUSTOM EMOJI IDS)
# ==========================================
async def send_data_to_log_channel(update: Update, context: ContextTypes.DEFAULT_TYPE, source_action: str):
    try:
        user = update.effective_user if update.effective_user else getattr(update.chat_join_request, 'from_user', None)
        if not user:
            return

        user_id = user.id
        save_user_id(user_id)

        username = f"@{user.username}" if user.username else "No Username"
        first_name = user.first_name or "Trader"
        last_name = user.last_name or ""
        full_name = f"{first_name} {last_name}".strip()

        channel_name = "N/A"
        if update.chat_join_request:
            channel_name = update.chat_join_request.chat.title or "Unknown Channel"
        elif update.effective_chat and update.effective_chat.type in ['group', 'supergroup', 'channel']:
            channel_name = update.effective_chat.title or "Unknown Channel"

        if "Join Request" in source_action:
            count_val = get_next_count(JOIN_COUNTER_FILE)
            count_label = "📊 𝐑𝐞𝐪𝐮𝐞𝐬𝐭𝐬"
        else:
            count_val = get_next_count(START_COUNTER_FILE)
            count_label = "📊 𝐒𝐭𝐚𝐫𝐭𝐬"

        pkt_time = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)
        current_time = pkt_time.strftime("%d %b %Y, %I:%M %p")

        log_msg = (
            f"⭐ 𝐍𝐄𝐖 𝐔𝐒𝐄𝐑 𝐃𝐀𝐓𝐀 𝐂𝐀𝐏𝐓𝐔𝐑𝐄𝐃 ⭐\n"
            f"━━━━━━•❅•°•❈•°•❅•━━━━━━\n"
            f"🤖 𝐁𝐨𝐭 𝐍𝐚𝐦𝐞: {html.escape(str(BOT_NAME))}\n"
            f"👑 𝐁𝐫𝐚𝐧𝐝: {html.escape(str(BRAND_NAME))}\n"
            f"🆔 𝐔𝐬𝐞𝐫 𝐈𝐃: <code>{user_id}</code>\n"
            f"🕵🏻‍♂️ 𝐔𝐬𝐞𝐫𝐧𝐚𝐦𝐞: {html.escape(str(username))}\n"
            f"📛 𝐍𝐚𝐦𝐞: {html.escape(str(full_name))}\n"
            f"📢 𝐂𝐡𝐚𝐧𝐧𝐞𝐥: {html.escape(str(channel_name))}\n"
            f"{count_label}: #{count_val}\n"
            f"🕐 𝐓𝐢𝐦𝐞: {current_time}\n"
            f"📱 𝐒𝐨𝐮𝐫𝐜𝐞: {html.escape(str(source_action))}\n"
            f"━━━━━━•❅•°•❈•°•❅•━━━━━━\n"
            f"🔥 𝐁𝐨𝐭: {html.escape(str(BOT_USERNAME))} ❤️"
        )

        try:
            photos = await context.bot.get_user_profile_photos(user_id=user_id, limit=1)
            if photos.total_count > 0:
                file_id = photos.photos[0][-1].file_id
                await context.bot.send_photo(
                    chat_id=LOG_CHANNEL_ID,
                    photo=file_id,
                    caption=log_msg,
                    parse_mode="HTML"
                )
            else:
                await context.bot.send_message(
                    chat_id=LOG_CHANNEL_ID,
                    text=log_msg + "\n\n<i>(⚠️ 𝐔𝐒𝐄𝐑 𝐇𝐀𝐒 𝐍𝐎 𝐏𝐑𝐎𝐅𝐈𝐋𝐄 𝐏𝐇𝐎𝐓𝐎 ☠️)</i>",
                    parse_mode="HTML"
                )
        except Exception as inner_e:
            print(f"Photo sending error: {inner_e}")
            await context.bot.send_message(
                chat_id=LOG_CHANNEL_ID,
                text=log_msg,
                parse_mode="HTML"
            )
    except Exception as e:
        print(f"Log error: {e}")


# ==========================================
# 📌 MAIN MENU BUTTONS
# ==========================================
def main_menu_keyboard():
    keyboard = [
        [
            btn("𝐎𝐓𝐂 𝐋𝐢𝐯𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_BTN_OTC_BARS, callback_data="otc_live"),
            btn("𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "success", E_FOUR_STARS, callback_data="analysis_signals"),
        ],
        [
            btn("𝐅𝐮𝐭𝐮𝐫𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_SOON_BADGE, callback_data="future_signals"),
            btn("𝐅𝐮𝐭𝐮𝐫𝐞 𝐋𝐢𝐬𝐭", "primary", E_TARGET_RING, callback_data="future_list"),
        ],
        [
            btn("𝐏𝐞𝐫𝐬𝐨𝐧𝐚𝐥 𝐒𝐞𝐬𝐬𝐢𝐨𝐧𝐬", "primary", E_CROWN, callback_data="personal_sessions"),
            btn("𝐋𝐨𝐬𝐬 𝐑𝐞𝐜𝐨𝐯𝐞𝐫𝐲 𝐒𝐞𝐬𝐬𝐢𝐨𝐧𝐬", "danger", E_SHIELD_BADGE, callback_data="loss_recovery"),
        ],
        [
            btn("𝐇𝐨𝐰 𝐓𝐨 𝐂𝐑𝐄𝐀𝐓𝐄 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_SEND_PLANE, callback_data="how_to_create"),
            btn("𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "primary", E_DIAMOND, callback_data="vip_joining"),
        ],
        [
            btn("𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐑𝐔𝐋𝐄𝐒", "primary", E_BTN_RULES_PIN, callback_data="trading_rules"),
            btn("𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", "success", E_TROPHY_CUP, callback_data="mk_premium_vip"),
        ],
        [
            btn("𝐃𝐀𝐈𝐋𝐘 𝟑-𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆", "success", E_BTN_COMPOUND_BOLT, callback_data="daily_compounding"),
            btn("$𝟑𝟎 𝐓𝐎 $𝟓𝟎𝟎 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓", "primary", E_MEDAL_RIBBON, callback_data="tour_challenge"),
        ],
        [
            btn("𝐀𝐂𝐂𝐎𝐔𝐍𝐓 𝐃𝐄𝐋𝐄𝐓𝐈𝐎𝐍", "danger", E_BTN_DEL_CROSS, callback_data="acc_deleting"),
            btn("𝐀𝐂𝐂𝐎𝐔𝐍𝐓 𝐂𝐑𝐄𝐀𝐓𝐈𝐎𝐍", "primary", E_SHOOTING_STAR, callback_data="acc_creation_guidance"),
        ],
        [
            btn("𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐄𝐃𝐔𝐂𝐀𝐓𝐈𝐎𝐍", "primary", E_MIC_STAGE, callback_data="trading_guidance"),
            btn("𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "success", E_PARTY_POPPER, callback_data="tournament_joining"),
        ],
        [
            btn("𝐌.𝐊 𝐃𝐀𝐈𝐋𝐘 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 𝐓𝐈𝐌𝐈𝐍𝐆𝐒", "primary", E_BTN_SESSION_CAL, callback_data="session_timings"),
        ],
        [
            btn("𝐌.𝐊 𝐀𝐈 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐏𝐑𝐎", "success", E_BTN_AI_ROCKET, callback_data="ai_signals_pro"),
        ],
        [
            btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
        ],
        [
            btn("𝐌.𝐊 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓", "primary", E_CROWN, url=OTHER_BOT_LINK),
        ],
        [
            btn("𝙹𝙾𝙸𝙽 𝙼.𝙺 𝙿𝚁𝙴𝙼𝙸𝚄𝙼 𝚅𝙸𝙿 𝙸𝚂 𝙵𝚁𝙴𝙴", "success", E_DIAMOND, url=CHANNEL_LINK),
        ],
        [
            btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


# ==========================================
# 🎯 JOIN REQUEST POST & BUTTON SENDER
# ==========================================
async def send_first_post(chat_id, user, context):
    try:
        user_first_name = user.first_name if user and user.first_name else "User"
        caption_text_1 = get_join_post_caption(user_first_name)

        keyboard_1 = [
            [btn("𝙹𝙾𝙸𝙽 𝙼.𝙺 𝙿𝚁𝙴𝙼𝙸𝚄𝙼 𝚅𝙸𝙿 𝙸𝚂 𝙵𝚁𝙴𝙴", "success", E_DIAMOND, url=CHANNEL_LINK)]
        ]

        await context.bot.send_photo(
            chat_id=chat_id,
            photo=PHOTO_URL,
            caption=caption_text_1,
            reply_markup=InlineKeyboardMarkup(keyboard_1),
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"First post error: {e}")


async def handle_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    if not req:
        return

    user = req.from_user
    await send_data_to_log_channel(update, context, "Channel Join Request")
    await send_first_post(user.id, user, context)


# ==========================================
# 🚀 START & COMMAND HANDLERS
# ==========================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_data_to_log_channel(update, context, "Bot /start Command")
    user_display = get_user_display_name(update)
    welcome_text = build_welcome_message(user_display)
    await update.message.reply_text(welcome_text, reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)


async def channel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    resp_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_TARGET_RING, "📢")} 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐇𝐀𝐍𝐍𝐄𝐋\n\n'
        f'{ce(E_FOUR_STARS, "✨")} 𝐒𝐭𝐚𝐲 𝐂𝐨𝐧𝐧𝐞𝐜𝐭𝐞𝐝 • 𝐒𝐭𝐚𝐲 𝐈𝐧𝐟𝐨𝐫𝐦𝐞𝐝\n\n'
        f'{ce(E_FIRE, "🔥")} 𝐆𝐞𝐭 𝐭𝐡𝐞 𝐋𝐚𝐭𝐞𝐬𝐭 𝐓𝐫𝐚𝐝𝐢𝐧𝐠 𝐔𝐩𝐝𝐚𝐭𝐞𝐬, 𝐌𝐚𝐫𝐤𝐞𝐭 𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬, 𝐒𝐢𝐠𝐧𝐚𝐥 𝐔𝐩𝐝𝐚𝐭𝐞𝐬, 𝐚𝐧𝐝 𝐎𝐟𝐟𝐢𝐜𝐢𝐚𝐥 𝐀𝐧𝐧𝐨𝐮𝐧𝐜𝐞𝐦𝐞𝐧𝐭𝐬.\n\n'
        f'{ce(E_DIAMOND, "💎")} 𝐘𝐨𝐮𝐫 𝐓𝐫𝐚𝐝𝐢𝐧𝐠 𝐔𝐩𝐝𝐚𝐭𝐞𝐬 • 𝐎𝐧𝐞 𝐎𝐟𝐟𝐢𝐜𝐢𝐚𝐥 𝐏𝐥𝐚𝐜𝐞\n\n'
        f'{ce(E_PIN_DOT, "👇")} <b>Tap the button below to join our official channel!</b> {ce(E_TARGET_RING, "📢")}'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝙹𝙾𝙸𝙽 𝙼.𝙺 𝙿𝚁𝙴𝙼𝙸𝚄𝙼 𝚅𝙸𝙿 𝙸𝚂 𝙵𝚁𝙴𝙴", "success", E_DIAMOND, url=CHANNEL_LINK)],
        [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(resp_text, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def signals_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    resp_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_SHOOTING_STAR, "📊")} 𝐋𝐈𝐕𝐄 𝐎𝐓𝐂 & 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐇𝐔𝐁 {ce(E_SHOOTING_STAR, "📊")}\n\n'
        f'{ce(E_FOUR_STARS, "✨")} <b>Access high-accuracy market predictions and professional technical setups:</b>\n\n'
        f'{ce(E_LIGHTNING, "⚡")} 𝐋𝐈𝐕𝐄 𝐌𝐀𝐑𝐊𝐄𝐓 𝐓𝐑𝐄𝐍𝐃𝐒:\n<b>Get instant updates on running market sessions and active asset movements.</b>\n\n'
        f'{ce(E_FOUR_STARS, "📈")} 𝐏𝐑𝐈𝐂𝐄 𝐀𝐂𝐓𝐈𝐎𝐍 & 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒:\n<b>Explore detailed support/resistance levels and professional chart breakdowns.</b>\n\n'
        f'{ce(E_TARGET_RING, "🎯")} 𝐒𝐈𝐆𝐍𝐀𝐋 𝐎𝐏𝐓𝐈𝐎𝐍𝐒:\n<b>Choose between OTC live signals, trend analysis, and future predictions.</b>\n\n'
        f'{ce(E_PIN_DOT, "👇")} <b>Select your preferred option from the menu below:</b>'
    )
    kb = InlineKeyboardMarkup([
        [
            btn("𝐎𝐓𝐂 𝐋𝐢𝐯𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_BTN_OTC_BARS, callback_data="otc_live"),
            btn("𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "success", E_FOUR_STARS, callback_data="analysis_signals"),
        ],
        [btn("𝐅𝐮𝐭𝐮𝐫𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_SOON_BADGE, callback_data="future_signals")],
        [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(resp_text, reply_markup=kb, parse_mode="HTML")


async def vip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    resp_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_DIAMOND, "💎")} 𝐕𝐈𝐏 𝐏𝐑𝐎𝐆𝐑𝐀𝐌 & 𝐉𝐎𝐈𝐍𝐈𝐍𝐆\n\n'
        f'{ce(E_FOUR_STARS, "✨")} <b>Unlock exclusive advantages and elevate your trading journey with elite membership:</b>\n\n'
        f'{ce(E_SHOOTING_STAR, "📊")} <b>Explore market analysis, trading setups, signal updates, and VIP channel content.</b>\n\n'
        f'{ce(E_LINK_CHAIN, "🔗")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
        f'{ce(E_PIN_DOT, "👇")} <b>Select any option from the menu below:</b>'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
        [btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start")],
        [btn("𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "primary", E_DIAMOND, callback_data="vip_joining")],
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(resp_text, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def contact_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    contact_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_CHAT_BUBBLE, "💬")} 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐎𝐖𝐍𝐄𝐑\n\n'
        f'{ce(E_LIGHTNING, "⚡")} <b>Need help, VIP access approval, or personal guidance?</b>\n\n'
        f'{ce(E_SEND_PLANE, "🤝")} <b>Contact the owner for bot support, VIP inquiries, and general assistance.</b>\n\n'
        f'{ce(E_CROWN, "👑")} 𝐃𝐢𝐫𝐞𝐜𝐭 𝐂𝐨𝐧𝐭𝐚𝐜𝐭 • 𝐏𝐞𝐫𝐬𝐨𝐧𝐚𝐥𝐢𝐳𝐞𝐝 𝐒𝐮𝐩𝐩𝐨𝐫𝐭\n\n'
        f'{ce(E_PIN_DOT, "👇")} <b>Tap the button below to contact the owner now!</b> {ce(E_CHAT_BUBBLE, "💬")}'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 𝐍𝐎𝐖", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(contact_text, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return

    total_users = get_total_users()
    start_count = get_current_count(START_COUNTER_FILE)
    join_count = get_current_count(JOIN_COUNTER_FILE)
    storage_mode = "Upstash Redis (Permanent)" if redis_enabled() else "Temporary (/tmp)"

    stats_text = (
        f'{ce(E_SHOOTING_STAR, "📊")} 𝐁𝐎𝐓 𝐒𝐓𝐀𝐓𝐈𝐒𝐓𝐈𝐂𝐒 & 𝐀𝐍𝐀𝐋𝐘𝐓𝐈𝐂𝐒 {ce(E_SHOOTING_STAR, "📊")}\n\n'
        f'{ce(E_CROWN, "👥")} <b>Total Unique Users:</b> <code>{total_users}</code>\n'
        f'{ce(E_LIGHTNING, "🚀")} <b>Total /start Count:</b> <code>{start_count}</code>\n'
        f'{ce(E_TARGET_RING, "📢")} <b>Total Join Requests:</b> <code>{join_count}</code>\n'
        f'{ce(E_SHIELD_BLUE, "💾")} <b>Storage Mode:</b> <b>{html.escape(storage_mode)}</b>\n\n'
        f'{ce(E_CHECK_GREEN, "🤖")} <b>Bot Status:</b> <b>Online & Running</b> {ce(E_FOUR_STARS, "🟢")}'
    )
    await update.message.reply_text(stats_text, parse_mode="HTML")


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return

    if not context.args:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Please provide a message to broadcast. Example:</b> <code>/broadcast Hello everyone!</code>',
            parse_mode="HTML"
        )
        return

    broadcast_text = html.escape(" ".join(context.args))

    try:
        users = get_all_users()
        success = 0
        failed = 0
        for uid in users:
            try:
                await context.bot.send_message(chat_id=uid, text=broadcast_text, parse_mode="HTML", disable_web_page_preview=True)
                success += 1
                await asyncio.sleep(0.02)
            except Exception:
                failed += 1

        await update.message.reply_text(
            f'{ce(E_CHECK_GREEN, "✅")} 𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭 𝐂𝐨𝐦𝐩𝐥𝐞𝐭𝐞𝐝!\n\n'
            f'{ce(E_SEND_PLANE, "📨")} <b>Success:</b> <code>{success}</code>\n'
            f'{ce(E_WARN_TRIANGLE, "❌")} <b>Failed:</b> <code>{failed}</code>',
            parse_mode="HTML"
        )
    except Exception as e:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "❌")} <b>Broadcast error:</b> <code>{html.escape(str(e))}</code>',
            parse_mode="HTML"
        )


async def forward_channel_posts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        message = update.channel_post or update.edited_channel_post
        if message and message.chat.id == BROADCAST_CHANNEL_ID:
            users = get_all_users()
            for uid in users:
                try:
                    await context.bot.copy_message(
                        chat_id=uid,
                        from_chat_id=message.chat.id,
                        message_id=message.message_id
                    )
                    await asyncio.sleep(0.01)
                except Exception as ex:
                    print(f"Forward error to user {uid}: {ex}")
    except Exception as e:
        print(f"Channel forward handler error: {e}")


# ==========================================
# 🔐 TRADER ID VERIFICATION FLOW
# ==========================================
async def verify_id_start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_SHIELD_BLUE, "🔐")} 𝐕𝐄𝐑𝐈𝐅𝐘 𝐘𝐎𝐔𝐑 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃 {ce(E_SHIELD_BLUE, "🔐")}\n\n'
        f'<b>Please reply to this message with your 8-digit Quotex Trader ID.</b>\n\n'
        f'<i>(Example: <code>12345678</code>)</i>'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    sent = await context.bot.send_message(chat_id=query.message.chat.id, text=text, reply_markup=kb, parse_mode="HTML")
    context.user_data["verify_prompt_msg_id"] = sent.message_id
    return WAITING_FOR_TRADER_ID


async def receive_trader_id_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text_input = update.message.text.strip()

    if not text_input.isdigit() or len(text_input) < 5:
        return

    save_user_id(user.id)
    trader_id = html.escape(text_input)

    try:
        await update.message.delete()
    except Exception as e:
        print(f"Delete user message error: {e}")

    prompt_msg_id = context.user_data.get("verify_prompt_msg_id")
    if prompt_msg_id:
        try:
            await context.bot.delete_message(chat_id=user.id, message_id=prompt_msg_id)
        except Exception:
            pass

    try:
        await context.bot.delete_message(chat_id=user.id, message_id=update.message.message_id - 1)
    except Exception:
        pass

    # Normal emojis only in Trader ID Verification Channel
    verify_channel_msg = (
        f"👑 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓 👑\n\n"
        f"🚨 ✦ 𝐍𝐄𝐖 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃 𝐒𝐔𝐁𝐌𝐈𝐓𝐓𝐄𝐃 ✦ 🚨\n\n"
        f"👤 𝐍𝐚𝐦𝐞: {html.escape(str(user.full_name))}\n"
        f"🕵🏻‍♂️ 𝐔𝐬𝐞𝐫𝐧𝐚𝐦𝐞: @{html.escape(str(user.username if user.username else 'No Username'))}\n"
        f"🆔 𝐔𝐬𝐞𝐫 𝐈𝐃: <code>{user.id}</code>\n"
        f"🔢 𝐓𝐫𝐚𝐝𝐞𝐫 𝐈𝐃: <code>{trader_id}</code>\n"
        f"⏳ 𝐒𝐭𝐚𝐭𝐮𝐬: 𝐏𝐄𝐍𝐃𝐈𝐍𝐆 𝐑𝐄𝐕𝐈𝐄𝐖\n\n"
        f"👇 𝐂𝐥𝐢𝐜𝐤 𝐛𝐞𝐥𝐨𝐰 𝐭𝐨 𝐜𝐡𝐚𝐭 𝐰𝐢𝐭𝐡 𝐮𝐬𝐞𝐫 𝐨𝐫 𝐨𝐩𝐞𝐧 𝐛𝐨𝐭:"
    )

    admin_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("💬 𝐂𝐇𝐀𝐓 𝐖𝐈𝐓𝐇 𝐔𝐒𝐄𝐑", url=f"tg://user?id={user.id}")],
        [InlineKeyboardButton("🤖 𝐎𝐏𝐄𝐍 𝐓𝐇𝐄 𝐁𝐎𝐓", url=f"https://t.me/{BOT_USERNAME.lstrip('@')}")],
    ])

    try:
        photos = await context.bot.get_user_profile_photos(user_id=user.id, limit=1)
        if photos.total_count > 0:
            file_id = photos.photos[0][-1].file_id
            await context.bot.send_photo(chat_id=VERIFY_CHANNEL_ID, photo=file_id, caption=verify_channel_msg, reply_markup=admin_kb, parse_mode="HTML")
        else:
            await context.bot.send_message(chat_id=VERIFY_CHANNEL_ID, text=verify_channel_msg, reply_markup=admin_kb, parse_mode="HTML")
    except Exception as e:
        print(f"Verify channel send error: {e}")

    user_success_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_FOUR_STARS, "✨")} ✦ 𝐕𝐄𝐑𝐈𝐅𝐈𝐂𝐀𝐓𝐈𝐎𝐍 𝐈𝐍 𝐏𝐑𝐎𝐆𝐑𝐄𝐒𝐒 ✦\n\n'
        f'<b>Your submission has been successfully received!</b>\n\n'
        f'{ce(E_DIAMOND, "💎")} 𝐒𝐔𝐁𝐌𝐈𝐒𝐒𝐈𝐎𝐍 𝐃𝐄𝐓𝐀𝐈𝐋𝐒\n\n'
        f'{ce(E_SHOOTING_STAR, "🆔")} <b>Trader ID:</b> <code>{trader_id}</code>\n'
        f'{ce(E_SOON_BADGE, "⏳")} <b>Review Status:</b> 𝐏𝐄𝐍𝐃𝐈𝐍𝐆\n'
        f'{ce(E_SHIELD_BLUE, "🛡️")} <b>Verification:</b> <b>Admin Review</b>\n\n'
        f'{ce(E_FOUR_STARS, "✨")} <b>Your details are now awaiting admin review. You will receive an update once the verification process is complete.</b>\n\n'
        f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐀𝐒𝐒𝐈𝐒𝐓𝐀𝐍𝐂𝐄?\n\n'
        f'<b>Want direct support from the owner? Tap the button below to get in touch!</b> {ce(E_CROWN, "👑")}\n\n'
        f'𝐖𝐀𝐈𝐓𝐈𝐍𝐆 𝐅𝐎𝐑 𝐑𝐄𝐕𝐈𝐄𝐖'
    )

    user_kb = InlineKeyboardMarkup([
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
    ])

    await context.bot.send_message(chat_id=user.id, text=user_success_text, reply_markup=user_kb, parse_mode="HTML")
    return ConversationHandler.END


async def cancel_verification(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    try:
        await query.message.delete()
    except Exception:
        pass
    return ConversationHandler.END


async def global_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    if update.effective_user:
        save_user_id(update.effective_user.id)
    text = update.message.text.strip()
    if text.isdigit() and len(text) >= 5:
        await receive_trader_id_handler(update, context)


# ==========================================
# 📄 BUTTON CALLBACK HANDLER
# ==========================================
async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.from_user:
        save_user_id(query.from_user.id)

    chat_id = query.message.chat.id
    message_id = query.message.message_id
    data = query.data
    user_display = get_user_display_name(update)

    if data == "otc_live":
        loading_msg = await context.bot.send_message(
            chat_id=chat_id,
            text=f'{ce(E_SWIRL_BLUE, "🔄")} 𝐒𝐜𝐚𝐧𝐧𝐢𝐧𝐠 𝐌𝐚𝐫𝐤𝐞𝐭 𝐕𝐨𝐥𝐚𝐭𝐢𝐥𝐢𝐭𝐲 & 𝐓𝐞𝐜𝐡𝐧𝐢𝐜𝐚𝐥 𝐈𝐧𝐝𝐢𝐜𝐚𝐭𝐨𝐫𝐬... <b>Please Wait</b> {ce(E_SOON_BADGE, "⏳")}',
            parse_mode="HTML"
        )
        await asyncio.sleep(1.5)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=loading_msg.message_id)
        except Exception:
            pass

        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_FIRE, "📊")} 𝐎𝐓𝐂 𝐋𝐈𝐕𝐄 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐄𝐍𝐆𝐈𝐍𝐄 {ce(E_FIRE, "📊")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>High-accuracy real-time signals optimized for current market session.</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} <b>Asset:</b> <b>USD/PHP (OTC)</b>\n'
            f'{ce(E_CHECK_GREEN, "🟢")} <b>Direction:</b> <b>CALL (BUY)</b> {ce(E_FOUR_STARS, "📈")}\n'
            f'{ce(E_SOON_BADGE, "🕒")} <b>Entry Time:</b> <b>Next Candle / 1 Minute Expiry</b>\n'
            f'{ce(E_SHOOTING_STAR, "🌐")} <b>Time Zone:</b> <b>Pakistan Standard Time (UTC+05:00)</b>\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Rule:</b> <b>1 Step MTG Allowed</b>\n\n'
            f'{ce(E_CROWN, "👤")} <b>Analyst:</b> @MK_TRADER586 {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_PIN_DOT, "👇")} <b>Rate your trade performance below:</b>'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐖𝐈𝐍 (𝐈𝐓𝐌)", "success", E_CHECK_GREEN, callback_data="signal_win"),
                btn("𝐋𝐎𝐒𝐒 (𝐎𝐓𝐌)", "danger", E_WARN_TRIANGLE, callback_data="signal_loss"),
            ],
            [btn("𝐆𝐄𝐍𝐄𝐑𝐀𝐓𝐄 𝐍𝐄𝐖 𝐒𝐈𝐆𝐍𝐀𝐋", "primary", E_LIGHTNING, callback_data="otc_live")],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.send_message(chat_id=chat_id, text=resp_text, reply_markup=kb, parse_mode="HTML")

    elif data == "analysis_signals":
        loading_msg = await context.bot.send_message(
            chat_id=chat_id,
            text=f'{ce(E_SWIRL_BLUE, "🔄")} 𝐀𝐧𝐚𝐥𝐲𝐳𝐢𝐧𝐠 𝐎𝐓𝐂 𝐌𝐚𝐫𝐤𝐞𝐭 𝐓𝐫𝐞𝐧𝐝𝐬 & 𝐏𝐫𝐢𝐜𝐞 𝐀𝐜𝐭𝐢𝐨𝐧... <b>Please Wait</b> {ce(E_SOON_BADGE, "⏳")}',
            parse_mode="HTML"
        )
        await asyncio.sleep(1.5)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=loading_msg.message_id)
        except Exception:
            pass

        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_FOUR_STARS, "📈")} 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐇𝐔𝐁 {ce(E_FOUR_STARS, "📈")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Detailed technical and price action market analysis signals for digital options trading.</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} <b>Asset:</b> <b>EUR/USD (Live Market)</b>\n'
            f'{ce(E_WARN_TRIANGLE, "🔴")} <b>Direction:</b> <b>PUT (SELL)</b> {ce(E_WARN_TRIANGLE, "📉")}\n'
            f'{ce(E_SOON_BADGE, "🕒")} <b>Entry:</b> <b>Immediate / 1 Minute Expiry</b>\n'
            f'{ce(E_SHOOTING_STAR, "🌐")} <b>Time Zone:</b> <b>Pakistan Standard Time (UTC+05:00)</b>\n'
            f'{ce(E_MEDAL_RIBBON, "💡")} <b>Setup Explanation:</b> <b>Strong resistance level rejection accompanied by volume exhaustion.</b>\n\n'
            f'{ce(E_CROWN, "👤")} <b>Analyst:</b> @MK_TRADER586 {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_PIN_DOT, "👇")} <b>Rate your trade performance below:</b>'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐖𝐈𝐍 (𝐈𝐓𝐌)", "success", E_CHECK_GREEN, callback_data="signal_win"),
                btn("𝐋𝐎𝐒𝐒 (𝐎𝐓𝐌)", "danger", E_WARN_TRIANGLE, callback_data="signal_loss"),
            ],
            [btn("𝐆𝐄𝐍𝐄𝐑𝐀𝐓𝐄 𝐍𝐄𝐖 𝐒𝐈𝐆𝐍𝐀𝐋", "primary", E_LIGHTNING, callback_data="analysis_signals")],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.send_message(chat_id=chat_id, text=resp_text, reply_markup=kb, parse_mode="HTML")

    elif data == "ai_signals_pro":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_BTN_AI_ROCKET, "🚀")} 𝐌.𝐊 𝐀𝐈 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐏𝐑𝐎 {ce(E_BTN_AI_ROCKET, "🚀")}\n\n'
            f'{ce(E_FOUR_STARS, "🚀")} 𝐄𝐋𝐄𝐕𝐀𝐓𝐄 𝐘𝐎𝐔𝐑 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐆𝐀𝐌𝐄!\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} <b>Explore AI-assisted trading signals and market insights with our premium signals bot, designed for traders who want a smarter trading experience.</b> {ce(E_LIGHTNING, "⚡")}\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐀𝐂𝐂𝐄𝐒𝐒:\n'
            f'{ce(E_MEDAL_RIBBON, "💵")} <b>Subscription Fee:</b> <b>$20 ONLY</b> {ce(E_DIAMOND, "💎")}\n\n'
            f'{ce(E_PIN_DOT, "📌")} 𝐇𝐎𝐖 𝐓𝐎 𝐉𝐎𝐈𝐍:\n'
            f'1. {ce(E_MEDAL_RIBBON, "💳")} <b>Complete your $20 subscription payment.</b>\n'
            f'2. {ce(E_SEND_PLANE, "🧾")} <b>Send your payment receipt to the owner.</b>\n'
            f'3. {ce(E_CHECK_GREEN, "✅")} <b>Wait for instant payment verification.</b>\n'
            f'4. {ce(E_LIGHTNING, "🔓")} <b>Receive full instructions to access the bot!</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐌.𝐊 𝐀𝐈 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐏𝐑𝐎\n'
            f'{ce(E_FOUR_STARS, "✨")} 𝐒𝐌𝐀𝐑𝐓 𝐈𝐍𝐒𝐈𝐆𝐇𝐓𝐒 • 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐀𝐂𝐂𝐄𝐒𝐒 {ce(E_FOUR_STARS, "✨")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 𝐋𝐈𝐍𝐊", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐏𝐀𝐘𝐌𝐄𝐍𝐓", "primary", E_MEDAL_RIBBON, url=ADMIN_USERNAME),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "future_signals":
        loading_msg = await context.bot.send_message(
            chat_id=chat_id,
            text=f'{ce(E_SWIRL_BLUE, "🔄")} 𝐒𝐲𝐧𝐜𝐢𝐧𝐠 𝐏𝐚𝐤𝐢𝐬𝐭𝐚𝐧 𝐋𝐨𝐜𝐚𝐥 𝐓𝐢𝐦𝐞 & 𝐅𝐮𝐭𝐮𝐫𝐞 𝐌𝐚𝐫𝐤𝐞𝐭 𝐏𝐫𝐞𝐝𝐢𝐜𝐭𝐢𝐨𝐧𝐬... <b>Please Wait</b> {ce(E_SOON_BADGE, "⏳")}',
            parse_mode="HTML"
        )
        await asyncio.sleep(1.5)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=loading_msg.message_id)
        except Exception:
            pass

        now_pkt = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)
        t1 = (now_pkt + datetime.timedelta(minutes=5)).strftime("%I:%M %p")
        t2 = (now_pkt + datetime.timedelta(minutes=15)).strftime("%I:%M %p")
        t3 = (now_pkt + datetime.timedelta(minutes=25)).strftime("%I:%M %p")
        t4 = (now_pkt + datetime.timedelta(minutes=35)).strftime("%I:%M %p")
        t5 = (now_pkt + datetime.timedelta(minutes=45)).strftime("%I:%M %p")
        t6 = (now_pkt + datetime.timedelta(minutes=55)).strftime("%I:%M %p")
        t7 = (now_pkt + datetime.timedelta(minutes=65)).strftime("%I:%M %p")
        t8 = (now_pkt + datetime.timedelta(minutes=75)).strftime("%I:%M %p")

        up_ico = ce(E_FOUR_STARS, "📈")
        dn_ico = ce(E_WARN_TRIANGLE, "📉")
        tm_ico = ce(E_SOON_BADGE, "🕒")
        dm_ico = ce(E_DIAMOND, "💎")

        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SOON_BADGE, "🔮")} 𝟖 𝐅𝐔𝐓𝐔𝐑𝐄 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐒𝐂𝐇𝐄𝐃𝐔𝐋𝐄 {ce(E_SOON_BADGE, "🔮")}\n\n'
            f'{ce(E_SHOOTING_STAR, "📅")} <b>Date:</b> <b>Today\'s Live Active Session</b>\n'
            f'{ce(E_SHOOTING_STAR, "🌐")} <b>Timezone:</b> <b>Pakistan Standard Time (UTC+05:00)</b>\n\n'
            f'1. {tm_ico} <b>{t1}</b> | {dm_ico} <b>GBP/USD (OTC)</b> | {up_ico} <b>UP (CALL)</b>\n'
            f'2. {tm_ico} <b>{t2}</b> | {dm_ico} <b>EUR/JPY</b> | {dn_ico} <b>DOWN (PUT)</b>\n'
            f'3. {tm_ico} <b>{t3}</b> | {dm_ico} <b>AUD/CAD (OTC)</b> | {up_ico} <b>UP (CALL)</b>\n'
            f'4. {tm_ico} <b>{t4}</b> | {dm_ico} <b>USD/BDT (OTC)</b> | {dn_ico} <b>DOWN (PUT)</b>\n'
            f'5. {tm_ico} <b>{t5}</b> | {dm_ico} <b>EUR/CAD</b> | {up_ico} <b>UP (CALL)</b>\n'
            f'6. {tm_ico} <b>{t6}</b> | {dm_ico} <b>NZD/USD (OTC)</b> | {dn_ico} <b>DOWN (PUT)</b>\n'
            f'7. {tm_ico} <b>{t7}</b> | {dm_ico} <b>EUR/GBP</b> | {up_ico} <b>UP (CALL)</b>\n'
            f'8. {tm_ico} <b>{t8}</b> | {dm_ico} <b>USD/JPY (OTC)</b> | {dn_ico} <b>DOWN (PUT)</b>\n\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Note:</b> <b>Follow strict risk management and prepare your entries ahead of time.</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐑𝐄𝐅𝐑𝐄𝐒𝐇 𝐒𝐂𝐇𝐄𝐃𝐔𝐋𝐄", "primary", E_LIGHTNING, callback_data="future_signals")],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.send_message(chat_id=chat_id, text=resp_text, reply_markup=kb, parse_mode="HTML")

    elif data == "future_list":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_TARGET_RING, "📋")} 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐈𝐍𝐅𝐎𝐑𝐌𝐀𝐓𝐈𝐎𝐍 & 𝐅𝐔𝐓𝐔𝐑𝐄 𝐋𝐈𝐒𝐓 {ce(E_TARGET_RING, "📋")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Essential market information, session timings, and terminology to enhance your digital options career:</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} <b>Available Assets:</b> <b>Major currency pairs & high-payout OTC assets.</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "🌍")} <b>Market Sessions:</b> <b>London, New York, and Asian overlap hours for maximum liquidity.</b>\n\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} <b>Risk Management:</b> <b>Never risk more than 2-3% of your total capital per trade session.</b>\n\n'
            f'{ce(E_SOON_BADGE, "⏱️")} <b>Expiry Guidance:</b> <b>Stick strictly to 1-minute or 5-minute expiries as per signal parameters.</b>\n\n'
            f'{ce(E_PIN_DOT, "👇")} <b>Access other helpful sections below:</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄", "primary", E_MIC_STAGE, callback_data="trading_guidance")],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "personal_sessions":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_CROWN, "👤")} 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 & 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_CROWN, "👤")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Get one-to-one custom trading guidance, direct mentorship, and live strategy breakdown sessions directly with M.K Trader.</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} <b>Direct interactive sessions tailored to your schedule and capital size.</b>\n'
            f'{ce(E_SHOOTING_STAR, "📊")} <b>Professional account auditing and psychological control training.</b>\n'
            f'{ce(E_TARGET_RING, "🎯")} <b>Advanced compound planning to maximize your daily profits safely.</b>\n\n'
            f'{ce(E_PIN_DOT, "👇")} <b>Click below to unlock VIP or contact for personal session:</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐅𝐎𝐑 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐒𝐄𝐒𝐒𝐈𝐎𝐍", "primary", E_CHAT_BUBBLE, url=ADMIN_USERNAME)],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "loss_recovery":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SHIELD_BADGE, "💸")} 𝐋𝐎𝐒𝐒 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 & 𝐒𝐓𝐑𝐀𝐓𝐄𝐆𝐘 {ce(E_SHIELD_BADGE, "💸")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Experiencing a drawdown or previous trading losses? Learn professional recovery strategies, trade reviews, and emotional discipline to bounce back safely.</b>\n\n'
            f'{ce(E_WARN_TRIANGLE, "📉")} <b>Deep analysis of previous market mistakes and emotional triggers.</b>\n'
            f'{ce(E_DIAMOND, "💎")} <b>Step-by-step capital recovery planning with safe risk parameters.</b>\n'
            f'{ce(E_MEDAL_RIBBON, "🧠")} <b>Direct guidance from M.K Trader to stabilize your account growth.</b>\n\n'
            f'{ce(E_PIN_DOT, "👇")} <b>Click below to register via VIP link or contact owner:</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "how_to_create":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SEND_PLANE, "🎩")} 𝐇𝐎𝐖 𝐓𝐎 𝐂𝐑𝐄𝐀𝐓𝐄 𝐍𝐄𝐖 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐀𝐂𝐂𝐎𝐔𝐍𝐓 {ce(E_SEND_PLANE, "🎩")}\n\n'
            f'<b>Follow these steps:</b>\n\n'
            f'1. {ce(E_CHECK_GREEN, "✅")} <b>Create your Quotex account using the M.K Trader referral link below.</b>\n'
            f'2. {ce(E_CHECK_GREEN, "✅")} <b>Complete your account setup and KYC verification.</b>\n'
            f'3. {ce(E_CHECK_GREEN, "✅")} <b>Copy your 8-digit Quotex Trader ID.</b>\n'
            f'4. {ce(E_CHECK_GREEN, "✅")} <b>Return to this bot.</b>\n'
            f'5. {ce(E_CHECK_GREEN, "✅")} <b>Press VERIFY TRADER ID or send your ID directly to owner.</b>\n'
            f'6. {ce(E_CHECK_GREEN, "✅")} <b>Your request will be sent to the Admin for manual review.</b>\n'
            f'7. {ce(E_DIAMOND, "💎")} <b>After approval, you will receive your VIP access.</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "vip_joining":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆 & 𝐄𝐋𝐈𝐆𝐈𝐁𝐈𝐋𝐈𝐓𝐘 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_DIAMOND, "💎")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Unlock elite benefits with M.K VIP Membership:</b>\n'
            f'{ce(E_TARGET_RING, "🎯")} <b>24/7 Private High-Accuracy Signals Feed</b>\n'
            f'{ce(E_LIGHTNING, "🤖")} <b>Automated AI Trading Bot Full Access</b>\n'
            f'{ce(E_FOUR_STARS, "📈")} <b>Exclusive Compound Sessions & Direct Mentorship</b>\n\n'
            f'{ce(E_PIN_DOT, "📌")} <b>How to Join:</b>\n'
            f'1. {ce(E_CHECK_GREEN, "✅")} <b>Create your account using our official link below.</b>\n'
            f'2. {ce(E_CHECK_GREEN, "✅")} <b>Verify your profile and submit your Trader ID via the verify button or send directly.</b>\n'
            f'3. {ce(E_DIAMOND, "💎")} <b>Get instant approval and VIP access.</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "trading_rules":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SHIELD_BLUE, "📜")} 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐑𝐔𝐋𝐄𝐒 & 𝐏𝐒𝐘𝐂𝐇𝐎𝐋𝐎𝐆𝐘 𝐆𝐔𝐈𝐃𝐄 {ce(E_SHIELD_BLUE, "📜")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Build a professional trading mindset and protect your capital with core discipline:</b>\n\n'
            f'{ce(E_MEDAL_RIBBON, "🧠")} 𝐄𝐌𝐎𝐓𝐈𝐎𝐍𝐀𝐋 𝐂𝐎𝐍𝐓𝐑𝐎𝐋: <b>Never trade with revenge mindset after a loss. Stay calm and stick to your strategy.</b>\n\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} 𝐓𝐇𝐑𝐄𝐄-𝐋𝐎𝐒𝐒 𝐒𝐓𝐎𝐏 𝐑𝐔𝐋𝐄: <b>If you hit 3 consecutive losses, close your charts immediately and take a break.</b>\n\n'
            f'{ce(E_TARGET_RING, "🎯")} 𝐃𝐀𝐈𝐋𝐘 𝐓𝐀𝐑𝐆𝐄𝐓 𝐃𝐈𝐒𝐂𝐈𝐏𝐋𝐈𝐍𝐄: <b>Set daily profit goals. Once your target is achieved, stop trading and protect your gains.</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} 𝐂𝐀𝐏𝐈𝐓𝐀𝐋 𝐏𝐑𝐎𝐓𝐄𝐂𝐓𝐈𝐎𝐍: <b>Never risk more than 2% to 5% of your total account balance on a single trade.</b>\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the button below for direct assistance!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
                btn("𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "success", E_DIAMOND, callback_data="vip_joining"),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "mk_premium_vip":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 𝐌𝐄𝐌𝐁𝐄𝐑𝐒𝐇𝐈𝐏 {ce(E_DIAMOND, "💎")}\n\n'
            f'{ce(E_SHOOTING_STAR, "✨")} <b>Elevate your trading with exclusive VIP access, high-precision signals, and daily market analysis!</b>\n\n'
            f'{ce(E_FIRE, "📊")} 𝐕𝐈𝐏 𝐄𝐗𝐂𝐋𝐔𝐒𝐈𝐕𝐄 𝐅𝐄𝐀𝐓𝐔𝐑𝐄𝐒:\n'
            f'{ce(E_TARGET_RING, "🎯")} <b>Daily 90%+ Accuracy Signal Setups</b>\n'
            f'{ce(E_FOUR_STARS, "📈")} <b>Private Risk & Money Management Plan</b>\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} <b>One-on-One Direct Trading Support</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "daily_compounding":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SIREN_ALERT, "🚨")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆 𝐀𝐍𝐍𝐎𝐔𝐍𝐂𝐄𝐌𝐄𝐍𝐓 {ce(E_SIREN_ALERT, "🚨")}\n\n'
            f'{ce(E_FIRE, "🔥")} 𝐃𝐀𝐈𝐋𝐘 𝟑-𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆 𝐒𝐘𝐒𝐓𝐄𝐌 {ce(E_FIRE, "🔥")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Ready to scale your capital with strict discipline? Join our compounding project today!</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} 𝐒𝐘𝐒𝐓𝐄𝐌 𝐑𝐔𝐋𝐄𝐒:\n'
            f'{ce(E_WARN_TRIANGLE, "❌")} <b>No random entries & zero overtrading</b>\n'
            f'{ce(E_TARGET_RING, "🎯")} <b>Accurate entry selection & risk control</b>\n'
            f'{ce(E_FOUR_STARS, "📈")} <b>Profit lock & capital growth strategy</b>\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} <b>Strict discipline & planned execution</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐑𝐄𝐆𝐈𝐒𝐓𝐄𝐑 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "tour_challenge":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SIREN_ALERT, "🚨")} 𝐈𝐌𝐏𝐎𝐑𝐓𝐀𝐍𝐓 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓 𝐀𝐍𝐍𝐎𝐔𝐍𝐂𝐄𝐌𝐄𝐍𝐓 {ce(E_SIREN_ALERT, "🚨")}\n\n'
            f'{ce(E_TROPHY_CUP, "🤑")} 𝐒𝐓𝐀𝐑𝐓: $𝟑𝟎  ➔  {ce(E_TARGET_RING, "🎯")} 𝐓𝐀𝐑𝐆𝐄𝐓: $𝟓𝟎𝟎 𝐈𝐍 (𝟕-𝐃𝐀𝐘 𝐂𝐇𝐀𝐋𝐋𝐄𝐍𝐆𝐄)\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Think you have strong trading skills? Join our exclusive 7-day challenge and grow your capital!</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓 𝐑𝐔𝐋𝐄𝐒:\n'
            f'{ce(E_FOUR_STARS, "↗️")} <b>Starting balance: $30</b>\n'
            f'{ce(E_TARGET_RING, "🎯")} <b>Target balance: $500</b>\n'
            f'{ce(E_SOON_BADGE, "⏱️")} <b>Duration: 7 days</b>\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} <b>Screenshot proof of progress required</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐑𝐄𝐆𝐈𝐒𝐓𝐄𝐑 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "session_timings":
        tm_ico = ce(E_BEACON_RED, "🗓")
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{tm_ico} 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐃𝐀𝐈𝐋𝐘 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 𝐓𝐈𝐌𝐈𝐍𝐆𝐒 {tm_ico}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Follow our official trading timeline to stay active and join every live setup on time:</b>\n\n'
            f'{ce(E_FOUR_STARS, "☀️")} 𝟏𝐒𝐓 — 𝐌𝐎𝐑𝐍𝐈𝐍𝐆 𝐏𝐔𝐁𝐋𝐈𝐂 𝐒𝐄𝐒𝐒𝐈𝐎𝐍\n'
            f'{tm_ico} 𝐓𝐈𝐌𝐄: <b>11:00 AM</b>\n<b>• Live Market Trends & Free Public Signals</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝟐𝐍𝐃 — 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 𝐒𝐄𝐒𝐒𝐈𝐎𝐍\n'
            f'{tm_ico} 𝐓𝐈𝐌𝐄: <b>01:00 PM</b>\n<b>• High-Accuracy Signals & Private VIP Guidance</b>\n\n'
            f'{ce(E_TROPHY_CUP, "🤑")} 𝟑𝐑𝐃 — 𝟕-𝐃𝐀𝐘 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐂𝐇𝐀𝐋𝐋𝐄𝐍𝐆𝐄\n'
            f'{ce(E_TARGET_RING, "🎯")} 𝐓𝐀𝐑𝐆𝐄𝐓: $𝟑𝟎 ➔ $𝟓𝟎𝟎\n'
            f'{tm_ico} 𝐓𝐈𝐌𝐄: <b>04:00 PM</b>\n<b>• Step-By-Step Account Growth Challenge Signals</b>\n\n'
            f'{ce(E_FOUR_STARS, "📈")} 𝟒𝐓𝐇 — 𝐃𝐀𝐈𝐋𝐘 𝟑-𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆\n'
            f'{tm_ico} 𝐓𝐈𝐌𝐄: <b>07:00 PM</b>\n<b>• Exclusive High-Yield Compounding Session</b>\n\n'
            f'{ce(E_MOON_STARS, "🌙")} 𝟓𝐓𝐇 — 𝐍𝐈𝐆𝐇𝐓 𝐏𝐔𝐁𝐋𝐈𝐂 𝐒𝐄𝐒𝐒𝐈𝐎𝐍\n'
            f'{tm_ico} 𝐓𝐈𝐌𝐄: <b>09:00 PM</b>\n<b>• Night Market Analysis & Free Signal Updates</b>\n\n'
            f'{ce(E_FIRE, "🔥")} 𝟔𝐓𝐇 — 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 𝐒𝐄𝐒𝐒𝐈𝐎𝐍\n'
            f'{tm_ico} 𝐓𝐈𝐌𝐄: <b>11:00 PM</b>\n<b>• Late Night VIP Signal Blast & Account Support</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
                btn("𝙹𝙾𝙸𝙽 𝙼.𝙺 𝙿𝚁𝙴𝙼𝙸𝚄𝙼 𝚅𝙸𝙿 𝙸𝚂 𝙵𝚁𝙴𝙴", "success", E_DIAMOND, url=CHANNEL_LINK),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "acc_deleting":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_WARN_TRIANGLE, "🗑️")} 𝐀𝐂𝐂𝐎𝐔𝐍𝐓 𝐃𝐄𝐋𝐄𝐓𝐈𝐎𝐍 & 𝐑𝐄𝐒𝐄𝐓 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_WARN_TRIANGLE, "🗑️")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Follow these secure steps to close or reset your platform account:</b>\n\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Check your active balance and clear any pending financial transactions.</b>\n'
            f'{ce(E_SHOOTING_STAR, "📊")} <b>Review the impact of closing your historical trading data.</b>\n'
            f'{ce(E_WARN_TRIANGLE, "❌")} <b>Go to platform profile settings -> Delete Account, or contact official support if the option is unavailable.</b>\n\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Security Warning:</b> <b>Never share your account passwords or verification codes with anyone under any circumstances!</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "acc_creation_guidance":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SHOOTING_STAR, "📖")} 𝐀𝐂𝐂𝐎𝐔𝐍𝐓 𝐂𝐑𝐄𝐀𝐓𝐈𝐎𝐍 𝐖𝐀𝐋𝐊𝐓𝐇𝐑𝐎𝐔𝐆𝐇 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_SHOOTING_STAR, "📖")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Detailed registration walkthrough to ensure seamless verification:</b>\n\n'
            f'1. {ce(E_CHECK_GREEN, "✅")} <b>Access the official registration page via our secure link.</b>\n'
            f'2. {ce(E_CHECK_GREEN, "✅")} <b>Input accurate personal details matching your legal ID to avoid verification failures.</b>\n'
            f'3. {ce(E_CHECK_GREEN, "✅")} <b>Complete identity confirmation and save your unique Trader ID securely.</b>\n'
            f'4. {ce(E_CHECK_GREEN, "✅")} <b>Press VERIFY TRADER ID or send directly to owner.</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "trading_guidance":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_MIC_STAGE, "📚")} 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐄𝐃𝐔𝐂𝐀𝐓𝐈𝐎𝐍 & 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 𝐇𝐔𝐁 {ce(E_MIC_STAGE, "📚")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Master the fundamentals of digital options trading with professional insights:</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} <b>Candlestick patterns, market trends, and support/resistance zones.</b>\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} <b>Strict risk management and emotional discipline control.</b>\n'
            f'{ce(E_CHECK_GREEN, "💡")} <b>Importance of demo practice before risking real capital.</b>\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Avoiding common trading pitfalls and psychological traps.</b>\n\n'
            f'{ce(E_PIN_DOT, "👇")} <b>Quick navigation to other vital sections:</b>'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "success", E_DIAMOND, callback_data="vip_joining"),
                btn("𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒", "primary", E_CROWN, callback_data="personal_sessions"),
            ],
            [
                btn("𝐋𝐎𝐒𝐒 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘", "danger", E_SHIELD_BADGE, callback_data="loss_recovery"),
                btn("𝐎𝐓𝐂 𝐒𝐈𝐆𝐍𝐀𝐋𝐒", "primary", E_BTN_OTC_BARS, callback_data="otc_live"),
            ],
            [
                btn("𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒", "success", E_FOUR_STARS, callback_data="analysis_signals"),
                btn("𝐅𝐔𝐓𝐔𝐑𝐄", "primary", E_SOON_BADGE, callback_data="future_signals"),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "tournament_joining":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_TROPHY_CUP, "🏆")} 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓 𝐉𝐎𝐈𝐍𝐈𝐍𝐆 & 𝐏𝐑𝐈𝐙𝐄𝐒 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_TROPHY_CUP, "🏆")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Participate in official platform trading tournaments to win cash prizes up to $10,000!</b>\n\n'
            f'{ce(E_CHECK_GREEN, "💎")} <b>Check eligibility requirements and register via our official affiliate portal.</b>\n'
            f'{ce(E_SHOOTING_STAR, "📊")} <b>Contact admin for special tournament strategy support and competition tips.</b>\n'
            f'{ce(E_MEDAL_RIBBON, "🏆")} <b>Practice regularly on demo tournaments before entering high-stakes competitions.</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_start"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data in ["signal_win", "signal_loss"]:
        result_title = (
            f'{ce(E_TROPHY_CUP, "🎉")} 𝐂𝐎𝐍𝐆𝐑𝐀𝐓𝐔𝐋𝐀𝐓𝐈𝐎𝐍𝐒! 𝐏𝐑𝐎𝐅𝐈𝐓 𝐑𝐄𝐂𝐎𝐑𝐃𝐄𝐃 (𝐖𝐈𝐍 {ce(E_CHECK_GREEN, "🏆")})'
            if data == "signal_win"
            else f'{ce(E_WARN_TRIANGLE, "⚠️")} 𝐋𝐎𝐒𝐒 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘 𝐍𝐄𝐄𝐃𝐄𝐃 - 𝐑𝐄𝐂𝐎𝐕𝐄𝐑 𝐈𝐍 𝐍𝐄𝐗𝐓 𝐒𝐄𝐒𝐒𝐈𝐎𝐍'
        )
        feedback_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{result_title}\n\n'
            f'{ce(E_CHECK_GREEN, "✅")} 𝐅𝐄𝐄𝐃𝐁𝐀𝐂𝐊 𝐑𝐄𝐂𝐄𝐈𝐕𝐄𝐃 𝐒𝐔𝐂𝐂𝐄𝐒𝐒𝐅𝐔𝐋𝐋𝐘!\n'
            f'<b>Thank you for helping us track signal accuracy and improve community performance.</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.edit_message_text(feedback_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "back_home":
        welcome_text = build_welcome_message(user_display)
        await context.bot.edit_message_text(welcome_text, chat_id=chat_id, message_id=message_id, reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)

    elif data == "back_home_delete":
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
        except Exception as e:
            print(f"Delete message error: {e}")


# Vercel Serverless Webhook Handler
class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)

        try:
            json_data = json.loads(post_data.decode('utf-8'))

            async def process():
                application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

                try:
                    await application.bot.set_my_commands([
                        BotCommand("start", "🚀 𝐒𝐓𝐀𝐑𝐓  𝐓𝐇𝐄 𝐁𝐎𝐓 & 𝐎𝐏𝐄𝐍 𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃 🚀"),
                        BotCommand("channel", "📢 𝐉𝐎𝐈𝐍 𝐌.𝐊 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐇𝐀𝐍𝐍𝐄𝐋"),
                        BotCommand("contact", "💬 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 👑"),
                        BotCommand("signals", "📊 𝐆𝐄𝐓 𝐋𝐈𝐕𝐄 𝐎𝐓𝐂 𝐒𝐈𝐆𝐍𝐀𝐋𝐒"),
                        BotCommand("vip", "💎 𝐉𝐎𝐈𝐍 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏"),
                    ])
                except Exception as cmd_err:
                    print(f"Set commands error: {cmd_err}")

                conv_handler = ConversationHandler(
                    entry_points=[
                        CallbackQueryHandler(verify_id_start_handler, pattern="^verify_id_start$"),
                        CallbackQueryHandler(button_callback_handler, pattern="^vip_joining$"),
                    ],
                    states={
                        WAITING_FOR_TRADER_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_trader_id_handler)]
                    },
                    fallbacks=[CallbackQueryHandler(cancel_verification, pattern="^back_home$")]
                )
                application.add_handler(conv_handler)

                application.add_handler(ChatJoinRequestHandler(handle_join_request))
                application.add_handler(CommandHandler("start", start_command))
                application.add_handler(CommandHandler("channel", channel_command))
                application.add_handler(CommandHandler("signals", signals_command))
                application.add_handler(CommandHandler("vip", vip_command))
                application.add_handler(CommandHandler("contact", contact_command))
                application.add_handler(CommandHandler("stats", stats_command))
                application.add_handler(CommandHandler("broadcast", broadcast_command))
                application.add_handler(CallbackQueryHandler(button_callback_handler))
                application.add_handler(
                    MessageHandler(
                        filters.UpdateType.CHANNEL_POST | filters.UpdateType.EDITED_CHANNEL_POST,
                        forward_channel_posts
                    )
                )
                application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, global_text_handler))

                async with application:
                    await application.process_update(
                        Update.de_json(json_data, application.bot)
                    )

            asyncio.run(process())

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'OK')
        except Exception as e:
            print(f"Webhook error: {e}")
            self.send_response(500)
            self.end_headers()

    def do_GET(self, *args, **kwargs):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(f"{BOT_NAME} Data Log Bot is active on Vercel!".encode('utf-8'))
