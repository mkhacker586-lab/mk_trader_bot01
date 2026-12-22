import os
import logging
import asyncio
import datetime
import json
import html
import random
import re
import uuid
import urllib.request
import urllib.parse
from http.server import BaseHTTPRequestHandler
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    BotCommand,
)
from telegram.error import Forbidden, RetryAfter
from telegram.ext import (
    Application,
    ContextTypes,
    ChatJoinRequestHandler,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _clean_webhook_url(raw_url: str) -> str:
    cleaned = (raw_url or "").strip().strip('"').strip("'").strip("[]<>")
    match = re.search(r"https?://[^\s<>\"']+", cleaned)
    if match:
        return match.group(0).rstrip("]>\"'")
    return cleaned


def to_bold_serif(text: str) -> str:
    mapping = {
        "0": "𝟎", "1": "𝟏", "2": "𝟐", "3": "𝟑", "4": "𝟒",
        "5": "𝟓", "6": "𝟔", "7": "𝟕", "8": "𝟖", "9": "𝟗",
        "A": "𝐀", "B": "𝐁", "C": "𝐂", "D": "𝐃", "E": "𝐄", "F": "𝐅", "G": "𝐆",
        "H": "𝐇", "I": "𝐈", "J": "𝐉", "K": "𝐊", "L": "𝐋", "M": "𝐌", "N": "𝐍",
        "O": "𝐎", "P": "𝐏", "Q": "𝐐", "R": "𝐑", "S": "𝐒", "T": "𝐓", "U": "𝐔",
        "V": "𝐕", "W": "𝐖", "X": "𝐗", "Y": "𝐘", "Z": "𝐙",
        "a": "𝐚", "b": "𝐛", "c": "𝐜", "d": "𝐝", "e": "𝐞", "f": "𝐟", "g": "𝐠",
        "h": "𝐡", "i": "𝐢", "j": "𝐣", "k": "𝐤", "l": "𝐥", "m": "𝐦", "n": "𝐧",
        "o": "𝐨", "p": "𝐩", "q": "𝐪", "r": "𝐫", "s": "𝐬", "t": "𝐭", "u": "𝐮",
        "v": "𝐯", "w": "𝐰", "x": "𝐱", "y": "𝐲", "z": "𝐳",
    }
    return "".join(mapping.get(ch, ch) for ch in str(text))


def _strip_normal_emojis(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(
        r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]",
        "",
        str(text),
    )
    return re.sub(r"\s{2,}", " ", cleaned).strip()


# ==========================================
# ⚙ ADMIN & BOT SETTINGS:
# ==========================================
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "8744737316:AAE0yEkRY3jlLfEQkTokgutiIo1P0k_vCT0").strip()
BRAND_NAME = "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑"
BOT_NAME = "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓"
BOT_USERNAME = "@MK_TRADER_OFFICIAL_BOT"
BOT_START_URL = f"https://t.me/{BOT_USERNAME.lstrip('@')}?start=start"
BOT_1_START = "https://t.me/MK_TRADER_OFFICIAL_BOT?start=join_sync"
BOT_KEY_PREFIX = os.environ.get("BOT_KEY_PREFIX", "mk_official_bot").strip()
SHARED_KEY_PREFIX = os.environ.get("SHARED_KEY_PREFIX", "mk_shared_all_bots").strip()
WEBHOOK_URL = _clean_webhook_url(os.environ.get("WEBHOOK_URL", "https://mk-official-bot.vercel.app/api/bot"))
LOG_CHANNEL_ID = _env_int("LOG_CHANNEL_ID", -1003724080321)
VERIFY_CHANNEL_ID = _env_int("VERIFY_CHANNEL_ID", -1003873965542)

# 3 Broadcast Channels
BROADCAST_CHANNEL_PLAIN_ID = _env_int("BROADCAST_CHANNEL_PLAIN_ID", -1003770321016)
BROADCAST_CHANNEL_FIXED_ID = _env_int("BROADCAST_CHANNEL_FIXED_ID", -1005894897239)
BROADCAST_CHANNEL_ASK_ID = _env_int("BROADCAST_CHANNEL_ASK_ID", -1005775616527)
BROADCAST_CHANNEL_ID = BROADCAST_CHANNEL_PLAIN_ID

CHANNEL_LINK = "https://t.me/+FdbFgVgsoT41ZGU8"
QUOTEX_LINK = "https://broker-qx.pro/?lid=2428520"
ADMIN_USERNAME = "https://t.me/MK_TRADER586"
ADMIN_USER_ID = _env_int("ADMIN_USER_ID", 7588675873)

# Requested Access Channel Links
VIP_GROUP_LINK = "https://t.me/+sNwS3c-9Uqg4NTlk"
COMPOUND_GROUP_LINK = "https://t.me/+_IJyr3uY2xU5ZTFk"
TOURNAMENT_GROUP_LINK = "https://t.me/+tYB-2hP6JBRmZDc0"

E_DIAMOND = "5427168083074628963"
E_BTN_COMPOUND_BOLT = "5224607267797606837"
E_TROPHY_CUP = "6267149259653518704"
E_FOUR_STARS = "5990073381720953601"

ACCESS_TARGETS = {
    "vip": {
        "label": "𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏",
        "links": [("𝐉𝐎𝐈𝐍 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", VIP_GROUP_LINK, "danger", E_DIAMOND)],
    },
    "compound": {
        "label": "𝐃𝐀𝐈𝐋𝐘 𝟑 𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆",
        "links": [("𝐉𝐎𝐈𝐍 𝐃𝐀𝐈𝐋𝐘 𝟑 𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆", COMPOUND_GROUP_LINK, "primary", E_BTN_COMPOUND_BOLT)],
    },
    "tournament": {
        "label": "𝟑𝟎$ 𝐓𝐎 𝟓𝟎𝟎$ 𝐈𝐍 𝟕 𝐃𝐀𝐘𝐒 𝐕𝐈𝐏 𝐂𝐇𝐀𝐋𝐋𝐄𝐍𝐆𝐄",
        "links": [("𝐉𝐎𝐈𝐍 𝟑𝟎$ 𝐓𝐎 𝟓𝟎𝟎$ 𝐈𝐍 𝟕 𝐃𝐀𝐘𝐒 𝐕𝐈𝐏 𝐂𝐇𝐀𝐋𝐋𝐄𝐍𝐆𝐄", TOURNAMENT_GROUP_LINK, "success", E_TROPHY_CUP)],
    },
    "all": {
        "label": "𝐀𝐋𝐋 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐆𝐑𝐎𝐔𝐏𝐒",
        "links": [
            ("𝐉𝐎𝐈𝐍 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", VIP_GROUP_LINK, "danger", E_DIAMOND),
            ("𝐉𝐎𝐈𝐍 𝐃𝐀𝐈𝐋𝐘 𝟑 𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆", COMPOUND_GROUP_LINK, "primary", E_BTN_COMPOUND_BOLT),
            ("𝐉𝐎𝐈𝐍 𝟑𝟎$ 𝐓𝐎 𝟓𝟎𝟎$ 𝐈𝐍 𝟕 𝐃𝐀𝐘𝐒 𝐕𝐈𝐏 𝐂𝐇𝐀𝐋𝐋𝐄𝐍𝐆𝐄", TOURNAMENT_GROUP_LINK, "success", E_TROPHY_CUP),
        ],
    },
}

# Upstash Redis Settings (Vercel Environment Variables mein set karein)
UPSTASH_REDIS_REST_URL = _clean_webhook_url(os.environ.get("UPSTASH_REDIS_REST_URL", "")).rstrip("/")
UPSTASH_REDIS_REST_TOKEN = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "").strip().strip('"').strip("'")
LAST_REDIS_ERROR = ""
MENU_COMMANDS_SYNCED = False
# ==========================================

# Custom Emoji IDs
E_CHECK_BLUE = "5208727996315220567"
E_LIGHTNING = "5456140674028019486"
E_SIREN_ALERT = "5314504236132747481"
E_WARN_TRIANGLE = "5420323339723881652"
E_CHAT_BUBBLE = "5443038326535759644"
E_FIRE = "5424972470023104089"
E_TARGET_RING = "5424818078833715060"
E_CROWN = "5217822164362739968"
E_SHIELD_BLUE = "5337080053119336309"
E_PIN_DOT = "5406745015365943482"
E_SHIELD_BADGE = "5251203410396458957"
E_LINK_CHAIN = "5271604874419647061"
E_BEACON_RED = "5395695537687123235"
E_MEDAL_RIBBON = "5440539497383087970"
E_HEART_RED = "5337080053119336309"
E_RAINBOW = "5989971676895383397"
E_ROCKET_BLAST = "5188481279963715781"
E_MOON_STARS = "5897659291967426441"
E_DISCO_BALL = "6028306016653807599"
E_CONFETTI_CONE = "5989848973974704652"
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

E_BTN_OTC_BARS = "5231200819986047254"
E_BTN_SESSION_CAL = "5413879192267805083"
E_BTN_RULES_PIN = "5397782960512444700"
E_BTN_DEL_CROSS = "5210952531676504517"
E_BTN_AI_ROCKET = "5188481279963715781"

E_START_CROWN = "5217822164362739968"
E_START_MOON = "5897659291967426441"
E_START_GLOBE = "5447410659077661506"
E_START_TROPHY = "6267149259653518704"
E_START_STATS = "5231200819986047254"
E_START_LINK = "6100657257605763582"
E_START_BOLT = "5224607267797606837"
E_START_DOWN = "6206354659003600828"
E_START_SHIELD = "5337080053119336309"

E_DOLLAR_GREEN = "5409048419211682843"
E_BELL_GOLD = "6264510702329797113"
E_UP_TREND = "5449683594425410231"
E_DOWN_TREND = "5447183459602669338"
E_STOPWATCH = "5440621591387980068"
E_LIGHT_BULB = "5422439311196834318"
E_SIREN_RED = "5395695537687123235"
E_PEOPLE_GROUP = "5453957997418004470"
E_BOT_ICON = "5983534401386976295"
E_LOCK_BLUE = "5296369303661067030"

WAITING_FOR_TRADER_ID = 1

# Shared Users Key (across all bots) + Per-Bot Keys
SHARED_USERS_SET_KEY = f"{SHARED_KEY_PREFIX}:users_set"
BLOCKED_USERS_SET_KEY = f"{BOT_KEY_PREFIX}:blocked_users_set"
JOIN_COUNTER_KEY = f"{BOT_KEY_PREFIX}:join_counter"
START_COUNTER_KEY = f"{BOT_KEY_PREFIX}:start_counter"
USERS_SET_KEY = f"{BOT_KEY_PREFIX}:users_set"
JOIN_USERS_SET_KEY = f"{BOT_KEY_PREFIX}:join_users_set"
START_USERS_SET_KEY = f"{BOT_KEY_PREFIX}:start_users_set"
USERS_META_HASH_KEY = f"{BOT_KEY_PREFIX}:users_meta"
WIN_COUNTER_KEY = f"{BOT_KEY_PREFIX}:signal_wins"
LOSS_COUNTER_KEY = f"{BOT_KEY_PREFIX}:signal_losses"
ALERTS_OPT_OUT_KEY = f"{BOT_KEY_PREFIX}:alerts_off_users"
VERIFIED_USERS_HASH_KEY = f"{BOT_KEY_PREFIX}:verified_traders"
CHANNEL_POST_COUNTER_KEY = f"{BOT_KEY_PREFIX}:channel_posts_sent"
PROCESSED_POSTS_SET_KEY = f"{BOT_KEY_PREFIX}:processed_channel_posts"
PENDING_BCAST_HASH_KEY = f"{BOT_KEY_PREFIX}:pending_broadcasts"
ADMIN_ACTIVE_DRAFT_KEY = f"{BOT_KEY_PREFIX}:admin_active_draft"
USER_SIG_USAGE_HASH_KEY = f"{BOT_KEY_PREFIX}:user_signal_usage"
PENDING_JOIN_MSG_HASH_KEY = f"{BOT_KEY_PREFIX}:pending_join_msgs"

# Fallback /tmp paths
JOIN_COUNTER_FILE = f"/tmp/join_counter_{BOT_KEY_PREFIX}.txt"
START_COUNTER_FILE = f"/tmp/start_counter_{BOT_KEY_PREFIX}.txt"
USERS_DB_FILE = f"/tmp/users_db_{SHARED_KEY_PREFIX}.json"
BLOCKED_DB_FILE = f"/tmp/blocked_db_{BOT_KEY_PREFIX}.json"
WIN_COUNTER_FILE = f"/tmp/win_counter_{BOT_KEY_PREFIX}.txt"
LOSS_COUNTER_FILE = f"/tmp/loss_counter_{BOT_KEY_PREFIX}.txt"
ALERTS_OFF_FILE = f"/tmp/alerts_off_{BOT_KEY_PREFIX}.json"
VERIFIED_USERS_FILE = f"/tmp/verified_traders_{BOT_KEY_PREFIX}.json"
PERIOD_COUNTS_FILE = f"/tmp/period_counts_{BOT_KEY_PREFIX}.json"
PENDING_BCAST_FILE = f"/tmp/pending_bcast_{BOT_KEY_PREFIX}.json"
USER_SIG_USAGE_FILE = f"/tmp/user_sig_usage_{BOT_KEY_PREFIX}.json"
PENDING_JOIN_MSG_FILE = f"/tmp/pending_join_msgs_{BOT_KEY_PREFIX}.json"

OTC_ASSETS = [
    "USD/PHP (OTC)",
    "GBP/USD (OTC)",
    "USD/BDT (OTC)",
    "AUD/CAD (OTC)",
    "EUR/USD (OTC)",
    "USD/JPY (OTC)",
    "NZD/USD (OTC)",
]

LIVE_ASSETS = [
    "EUR/USD (Live Market)",
    "GBP/USD (Live Market)",
    "EUR/JPY (Live Market)",
    "USD/CHF (Live Market)",
    "AUD/USD (Live Market)",
    "EUR/GBP (Live Market)",
]

FUTURE_ASSETS_POOL = [
    ("GBP/USD (OTC)", "UP (CALL)", "RSI Oversold + Support Bounce"),
    ("EUR/JPY", "DOWN (PUT)", "EMA Rejection + Bearish Engulfing"),
    ("AUD/CAD (OTC)", "UP (CALL)", "Higher Low + Volume Spike"),
    ("USD/BDT (OTC)", "DOWN (PUT)", "Supply Zone + Wick Rejection"),
    ("EUR/CAD", "UP (CALL)", "Trendline Breakout + Retest"),
    ("NZD/USD (OTC)", "DOWN (PUT)", "Overbought Stoch + Pin Bar"),
    ("EUR/GBP", "UP (CALL)", "Liquidity Sweep + Bullish Impulse"),
    ("USD/JPY (OTC)", "DOWN (PUT)", "Resistance Ceiling + Momentum Fade"),
    ("USD/PHP (OTC)", "UP (CALL)", "Micro Channel + Buyer Pressure"),
    ("EUR/USD (OTC)", "DOWN (PUT)", "Lower High + Rejection Candle"),
]


def get_pkt_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)


def redis_enabled() -> bool:
    return bool(
        UPSTASH_REDIS_REST_URL
        and UPSTASH_REDIS_REST_TOKEN
        and (UPSTASH_REDIS_REST_URL.startswith("https://") or UPSTASH_REDIS_REST_URL.startswith("http://"))
    )


def redis_cmd(args: list):
    global LAST_REDIS_ERROR
    if not redis_enabled():
        LAST_REDIS_ERROR = "Set UPSTASH_REDIS_REST_URL & UPSTASH_REDIS_REST_TOKEN in Vercel Env Vars"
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
            if isinstance(data, dict) and data.get("error"):
                LAST_REDIS_ERROR = str(data["error"])
                logging.error(f"Upstash Redis error: {data['error']}")
                return None
            LAST_REDIS_ERROR = ""
            return data.get("result") if isinstance(data, dict) else data
    except Exception as e:
        LAST_REDIS_ERROR = str(e)
        logging.error(f"Upstash Redis request error: {e}")
        return None


def redis_pipeline(commands: list):
    global LAST_REDIS_ERROR
    if not redis_enabled():
        LAST_REDIS_ERROR = "Set UPSTASH_REDIS_REST_URL & UPSTASH_REDIS_REST_TOKEN in Vercel Env Vars"
        return None
    url = f"{UPSTASH_REDIS_REST_URL}/pipeline"
    payload = json.dumps(commands).encode("utf-8")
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
            if isinstance(data, list):
                LAST_REDIS_ERROR = ""
                return [item.get("result") if isinstance(item, dict) else item for item in data]
            return None
    except Exception as e:
        LAST_REDIS_ERROR = str(e)
        logging.error(f"Upstash Redis pipeline error: {e}")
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


def cbtn(text: str, style: str, emoji_id: str, url: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(
        text,
        url=url,
        api_kwargs={"style": style, "icon_custom_emoji_id": str(emoji_id)},
    )


pending_kb = InlineKeyboardMarkup([
    [cbtn(
        "𝐋𝐀𝐔𝐍𝐂𝐇 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓",
        "primary",
        E_BTN_AI_ROCKET,
        BOT_1_START
    )],
])


def _normalize_color_style(color_raw: str) -> tuple[str, str, str]:
    c = (color_raw or "").strip().lower()
    if c in ("red", "danger", "crimson"):
        return "danger", E_CROWN, ""
    if c in ("green", "success", "emerald"):
        return "success", E_DIAMOND, ""
    return "primary", E_ROCKET_BLAST, ""


def _emoji_for_button_label(label: str, fallback_emoji: str, fallback_text: str) -> tuple[str, str]:
    low = (label or "").lower()
    if "contact" in low or "owner" in low or "dm" in low:
        return E_CROWN, ""
    if "start" in low or "bot" in low:
        return E_ROCKET_BLAST, ""
    if "channel" in low or "join" in low or "vip" in low:
        return E_DIAMOND, ""
    return fallback_emoji, ""


def build_fixed_broadcast_2_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            btn("𝐒𝐓𝐀𝐑𝐓 𝐓𝐇𝐄 𝐁𝐎𝐓", "success", E_ROCKET_BLAST, url=BOT_START_URL),
        ]
    ])


def parse_custom_buttons_input(raw_text: str) -> list[dict]:
    buttons = []
    for raw_line in (raw_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        line = re.sub(r"^btn\s*\d+\s*:\s*", "", line, flags=re.IGNORECASE)
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 2:
            continue
        raw_label = _strip_normal_emojis(parts[0]).strip()
        label = to_bold_serif(raw_label)
        url = _clean_webhook_url(parts[1])
        color = parts[2] if len(parts) >= 3 else "blue"
        if not label or not (
            url.startswith("https://") or url.startswith("http://") or url.startswith("tg://")
        ):
            continue
        style, emoji_id, fallback = _normalize_color_style(color)
        emoji_id, _ = _emoji_for_button_label(raw_label, emoji_id, fallback)
        buttons.append({
            "label": label,
            "url": url,
            "style": style,
            "emoji_id": emoji_id,
            "fallback": "",
        })
        if len(buttons) == 3:
            break
    return buttons


def build_markup_from_buttons_spec(buttons_spec: list[dict]) -> InlineKeyboardMarkup | None:
    if not buttons_spec:
        return None
    items = [
        btn(
            _strip_normal_emojis(spec["label"]),
            spec.get("style", "primary"),
            spec.get("emoji_id", E_DIAMOND),
            url=spec["url"],
        )
        for spec in buttons_spec[:3]
    ]
    if len(items) == 2:
        return InlineKeyboardMarkup([items])
    if len(items) == 3:
        return InlineKeyboardMarkup([items[:2], [items[2]]])
    return InlineKeyboardMarkup([[items[0]]])


def build_broadcast_report_text(channel_title: str, res: dict) -> str:
    failed_total = int(res.get("failed", 0)) + int(res.get("newly_blocked", 0))
    clean_title = _strip_normal_emojis(channel_title) or channel_title
    return (
        f'{ce(E_CHECK_GREEN, "✅")} <b>Channel Auto-Broadcast Delivered!</b>\n\n'
        f'{ce(E_TARGET_RING, "📢")} <b>Channel:</b> {html.escape(clean_title)}\n'
        f'{ce(E_PEOPLE_GROUP, "👥")} <b>Total Saved Users:</b> <code>{res["total_saved"]}</code>\n'
        f'{ce(E_SEND_PLANE, "📨")} <b>Delivered:</b> <code>{res["delivered"]}</code>\n'
        f'{ce(E_WARN_TRIANGLE, "❌")} <b>Blocked/Failed:</b> <code>{failed_total}</code>'
    )


def _read_local_json(file_path: str, default):
    try:
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                raw = f.read().strip()
                if raw:
                    return json.loads(raw)
    except Exception:
        pass
    return default


def _write_local_json(file_path: str, obj):
    try:
        with open(file_path, "w") as f:
            f.write(json.dumps(obj))
    except Exception:
        pass


def _read_local_set(file_path: str) -> set:
    out = set()
    data = _read_local_json(file_path, [])
    if isinstance(data, list):
        for x in data:
            try:
                out.add(int(x))
            except Exception:
                pass
    return out


def _write_local_set(file_path: str, s: set):
    _write_local_json(file_path, sorted(int(x) for x in s))


def save_pending_join_message_id(user_id: int, message_id: int):
    uid_str = str(int(user_id))
    mid_str = str(int(message_id))
    if redis_enabled():
        redis_cmd(["HSET", PENDING_JOIN_MSG_HASH_KEY, uid_str, mid_str])
    data = _read_local_json(PENDING_JOIN_MSG_FILE, {})
    data[uid_str] = int(message_id)
    _write_local_json(PENDING_JOIN_MSG_FILE, data)


def get_pending_join_message_id(user_id: int) -> int | None:
    uid_str = str(int(user_id))
    if redis_enabled():
        res = redis_cmd(["HGET", PENDING_JOIN_MSG_HASH_KEY, uid_str])
        if res is not None and str(res).strip().isdigit():
            return int(str(res).strip())
    data = _read_local_json(PENDING_JOIN_MSG_FILE, {})
    val = data.get(uid_str)
    return int(val) if val is not None else None


def clear_pending_join_message_id(user_id: int):
    uid_str = str(int(user_id))
    if redis_enabled():
        redis_cmd(["HDEL", PENDING_JOIN_MSG_HASH_KEY, uid_str])
    data = _read_local_json(PENDING_JOIN_MSG_FILE, {})
    data.pop(uid_str, None)
    _write_local_json(PENDING_JOIN_MSG_FILE, data)


async def clear_pending_join_message(context: ContextTypes.DEFAULT_TYPE, user_id: int, fallback_message_id: int = None):
    msg_id = get_pending_join_message_id(user_id) or fallback_message_id
    if msg_id:
        try:
            await context.bot.delete_message(chat_id=user_id, message_id=int(msg_id))
        except Exception as e:
            logging.error(f"Delete pending join message error ({user_id}/{msg_id}): {e}")
    clear_pending_join_message_id(user_id)


def _key_to_redis_and_file(key_or_file: str):
    if key_or_file == JOIN_COUNTER_KEY or "join" in key_or_file:
        return JOIN_COUNTER_KEY, JOIN_COUNTER_FILE
    if key_or_file == WIN_COUNTER_KEY or "win" in key_or_file:
        return WIN_COUNTER_KEY, WIN_COUNTER_FILE
    if key_or_file == LOSS_COUNTER_KEY or "loss" in key_or_file:
        return LOSS_COUNTER_KEY, LOSS_COUNTER_FILE
    if key_or_file == CHANNEL_POST_COUNTER_KEY:
        return CHANNEL_POST_COUNTER_KEY, f"/tmp/channel_posts_{BOT_KEY_PREFIX}.txt"
    return START_COUNTER_KEY, START_COUNTER_FILE


def _read_local_int(file_path: str) -> int:
    try:
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                content = f.read().strip()
                if content.isdigit():
                    return int(content)
    except Exception as e:
        logging.error(f"Read local counter error ({file_path}): {e}")
    return 0


def _write_local_int(file_path: str, val: int):
    try:
        with open(file_path, "w") as f:
            f.write(str(int(val)))
    except Exception as e:
        logging.error(f"Write local counter error ({file_path}): {e}")


def get_next_count(key_or_file: str) -> int:
    redis_key, file_path = _key_to_redis_and_file(key_or_file)
    if redis_enabled():
        res = redis_cmd(["INCR", redis_key])
        if res is not None:
            try:
                val = int(res)
                _write_local_int(file_path, val)
                return val
            except Exception:
                pass

    next_val = _read_local_int(file_path) + 1
    _write_local_int(file_path, next_val)
    return next_val


def get_current_count(key_or_file: str) -> int:
    redis_key, file_path = _key_to_redis_and_file(key_or_file)
    if redis_enabled():
        res = redis_cmd(["GET", redis_key])
        if res is not None and str(res).strip().isdigit():
            return int(str(res).strip())
        if res is None and not LAST_REDIS_ERROR:
            return 0
    return _read_local_int(file_path)


def _read_local_period_dict() -> dict:
    d = _read_local_json(PERIOD_COUNTS_FILE, {})
    return d if isinstance(d, dict) else {}


def _write_local_period_dict(data: dict):
    _write_local_json(PERIOD_COUNTS_FILE, data)


def increment_activity_counters(event_type: str) -> dict:
    now_pkt = get_pkt_now()
    day_str = now_pkt.strftime("%Y-%m-%d")
    month_str = now_pkt.strftime("%Y-%m")

    if event_type == "join":
        life_key = JOIN_COUNTER_KEY
        month_key = f"{BOT_KEY_PREFIX}:join_monthly:{month_str}"
        day_key = f"{BOT_KEY_PREFIX}:join_daily:{day_str}"
    else:
        life_key = START_COUNTER_KEY
        month_key = f"{BOT_KEY_PREFIX}:start_monthly:{month_str}"
        day_key = f"{BOT_KEY_PREFIX}:start_daily:{day_str}"

    if redis_enabled():
        res = redis_pipeline([
            ["INCR", life_key],
            ["INCR", month_key],
            ["INCR", day_key],
        ])
        if isinstance(res, list) and len(res) == 3 and all(x is not None for x in res):
            return {
                "lifetime": int(res[0]),
                "monthly": int(res[1]),
                "daily": int(res[2]),
                "day_str": day_str,
                "month_str": month_str,
            }

    p = _read_local_period_dict()
    p[life_key] = int(p.get(life_key, 0)) + 1
    p[month_key] = int(p.get(month_key, 0)) + 1
    p[day_key] = int(p.get(day_key, 0)) + 1
    _write_local_period_dict(p)
    return {
        "lifetime": p[life_key],
        "monthly": p[month_key],
        "daily": p[day_key],
        "day_str": day_str,
        "month_str": month_str,
    }


def get_blocked_users() -> set:
    blocked = _read_local_set(BLOCKED_DB_FILE)
    if redis_enabled():
        res = redis_cmd(["SMEMBERS", BLOCKED_USERS_SET_KEY])
        if isinstance(res, list):
            for x in res:
                try:
                    blocked.add(int(x))
                except Exception:
                    pass
    return blocked


def mark_user_blocked(uid: int):
    blocked = _read_local_set(BLOCKED_DB_FILE)
    blocked.add(int(uid))
    _write_local_set(BLOCKED_DB_FILE, blocked)
    if redis_enabled():
        redis_cmd(["SADD", BLOCKED_USERS_SET_KEY, str(int(uid))])


def reset_blocked_users() -> int:
    blocked = get_blocked_users()
    count = len(blocked)
    _write_local_set(BLOCKED_DB_FILE, set())
    if redis_enabled():
        redis_cmd(["DEL", BLOCKED_USERS_SET_KEY])
    return count


def get_full_activity_stats() -> dict:
    now_pkt = get_pkt_now()
    day_str = now_pkt.strftime("%Y-%m-%d")
    month_str = now_pkt.strftime("%Y-%m")

    keys = [
        START_COUNTER_KEY,
        f"{BOT_KEY_PREFIX}:start_monthly:{month_str}",
        f"{BOT_KEY_PREFIX}:start_daily:{day_str}",
        JOIN_COUNTER_KEY,
        f"{BOT_KEY_PREFIX}:join_monthly:{month_str}",
        f"{BOT_KEY_PREFIX}:join_daily:{day_str}",
        WIN_COUNTER_KEY,
        LOSS_COUNTER_KEY,
        CHANNEL_POST_COUNTER_KEY,
    ]

    if redis_enabled():
        res = redis_pipeline([["GET", k] for k in keys] + [
            ["SCARD", SHARED_USERS_SET_KEY],
            ["SCARD", START_USERS_SET_KEY],
            ["SCARD", JOIN_USERS_SET_KEY],
            ["SCARD", ALERTS_OPT_OUT_KEY],
            ["SCARD", BLOCKED_USERS_SET_KEY],
        ])
        if isinstance(res, list) and len(res) == len(keys) + 5:
            vals = [int(x) if (x is not None and str(x).strip().isdigit()) else 0 for x in res]
            total_u = max(vals[9], len(_read_local_users()))
            alerts_off = vals[12]
            blocked_cnt = vals[13]
            wins, losses = vals[6], vals[7]
            tot_sig = wins + losses
            win_rate = round((wins / tot_sig) * 100, 1) if tot_sig > 0 else 88.5
            return {
                "day_str": day_str,
                "month_str": month_str,
                "total_users": total_u,
                "blocked_users": blocked_cnt,
                "start_unique_users": vals[10],
                "join_unique_users": vals[11],
                "alerts_active_users": max(0, total_u - alerts_off),
                "start_lifetime": vals[0],
                "start_monthly": vals[1],
                "start_daily": vals[2],
                "join_lifetime": vals[3],
                "join_monthly": vals[4],
                "join_daily": vals[5],
                "wins": wins,
                "losses": losses,
                "win_rate": win_rate,
                "channel_posts_sent": vals[8],
            }

    p = _read_local_period_dict()
    local_u = _read_local_users()
    blocked_cnt = len(get_blocked_users())
    wins = _read_local_int(WIN_COUNTER_FILE)
    losses = _read_local_int(LOSS_COUNTER_FILE)
    tot_sig = wins + losses
    win_rate = round((wins / tot_sig) * 100, 1) if tot_sig > 0 else 88.5
    return {
        "day_str": day_str,
        "month_str": month_str,
        "total_users": len(local_u),
        "blocked_users": blocked_cnt,
        "start_unique_users": 0,
        "join_unique_users": 0,
        "alerts_active_users": len(local_u),
        "start_lifetime": int(p.get(START_COUNTER_KEY, _read_local_int(START_COUNTER_FILE))),
        "start_monthly": int(p.get(f"{BOT_KEY_PREFIX}:start_monthly:{month_str}", 0)),
        "start_daily": int(p.get(f"{BOT_KEY_PREFIX}:start_daily:{day_str}", 0)),
        "join_lifetime": int(p.get(JOIN_COUNTER_KEY, _read_local_int(JOIN_COUNTER_FILE))),
        "join_monthly": int(p.get(f"{BOT_KEY_PREFIX}:join_monthly:{month_str}", 0)),
        "join_daily": int(p.get(f"{BOT_KEY_PREFIX}:join_daily:{day_str}", 0)),
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
        "channel_posts_sent": 0,
    }


def _stats_refresh_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("𝐑𝐄𝐅𝐑𝐄𝐒𝐇 𝐒𝐓𝐀𝐓𝐒", "primary", E_SWIRL_BLUE, callback_data="admin_refresh_stats")],
    ])


def build_stats_message(st: dict) -> str:
    redis_ok = redis_enabled()
    storage_mode = "Upstash Redis (Permanent)" if redis_ok else "Temporary (/tmp)"
    err_line = f'\n{ce(E_WARN_TRIANGLE, "⚠️")} <b>Error:</b> <code>{html.escape(LAST_REDIS_ERROR)}</code>' if LAST_REDIS_ERROR else ""
    day_fmt = to_bold_serif(f"{st['day_str']} PKT")
    month_fmt = to_bold_serif(st["month_str"])

    return (
        f'{ce(E_SHOOTING_STAR, "📊")} 𝐁𝐎𝐓 𝐒𝐓𝐀𝐓𝐈𝐒𝐓𝐈𝐂𝐒 & 𝐀𝐍𝐀𝐋𝐘𝐓𝐈𝐂𝐒 {ce(E_SHOOTING_STAR, "📊")}\n\n'
        f'{ce(E_DIAMOND, "💎")} 𝐏𝐄𝐑𝐌𝐀𝐍𝐄𝐍𝐓 𝐃𝐀𝐓𝐀𝐁𝐀𝐒𝐄\n'
        f'{ce(E_PEOPLE_GROUP, "👥")} <b>Saved Users (Permanent):</b> <code>{st["total_users"]}</code>\n'
        f'{ce(E_WARN_TRIANGLE, "🚫")} <b>Quarantined Blocked:</b> <code>{st["blocked_users"]}</code>\n'
        f'{ce(E_LIGHTNING, "⚡")} <b>Total /start Users:</b> <code>{st["start_unique_users"]}</code>\n'
        f'{ce(E_TARGET_RING, "🎯")} <b>Total Join Users:</b> <code>{st["join_unique_users"]}</code>\n'
        f'{ce(E_BELL_GOLD, "🔔")} <b>Active Alerts Users:</b> <code>{st["alerts_active_users"]}</code>\n\n'
        f'{ce(E_BTN_SESSION_CAL, "📅")} 𝐃𝐀𝐈𝐋𝐘 ({html.escape(day_fmt)})\n'
        f'• <b>/start:</b> <code>{st["start_daily"]}</code>  |  <b>Join Requests:</b> <code>{st["join_daily"]}</code>\n\n'
        f'{ce(E_SHOOTING_STAR, "🗓")} 𝐌𝐎𝐍𝐓𝐇𝐋𝐘 ({html.escape(month_fmt)})\n'
        f'• <b>/start:</b> <code>{st["start_monthly"]}</code>  |  <b>Join Requests:</b> <code>{st["join_monthly"]}</code>\n\n'
        f'{ce(E_TROPHY_CUP, "🏆")} 𝐋𝐈𝐅𝐄𝐓𝐈𝐌𝐄 (𝐀𝐋𝐋-𝐓𝐈𝐌𝐄)\n'
        f'• <b>/start:</b> <code>{st["start_lifetime"]}</code>  |  <b>Join Requests:</b> <code>{st["join_lifetime"]}</code>\n'
        f'• <b>Auto-Posts Sent:</b> <code>{st["channel_posts_sent"]}</code>\n\n'
        f'{ce(E_CHECK_GREEN, "✅")} <b>Accuracy:</b> <b>{st["win_rate"]}% ({st["wins"]}W / {st["losses"]}L)</b>\n'
        f'{ce(E_SHIELD_BLUE, "🛡")} <b>Storage:</b> <b>{html.escape(storage_mode)}</b>{err_line}\n'
        f'{ce(E_FIRE, "🔥")} <b>Status:</b> <b>Online & Permanent</b>'
    )


def _read_local_users() -> set:
    return _read_local_set(USERS_DB_FILE)


def _write_local_users(users: set):
    _write_local_set(USERS_DB_FILE, users)


def save_user_permanent(user, source_tag: str = "interaction"):
    if not user:
        return
    uid = int(user.id) if hasattr(user, "id") else int(user)
    if not uid:
        return

    local_users = _read_local_users()
    local_users.add(uid)
    _write_local_users(local_users)

    if redis_enabled():
        now_str = get_pkt_now().strftime("%Y-%m-%d %H:%M PKT")
        cmds = [
            ["SADD", SHARED_USERS_SET_KEY, str(uid)],
            ["SADD", USERS_SET_KEY, str(uid)],
            ["SREM", BLOCKED_USERS_SET_KEY, str(uid)],
        ]
        if source_tag == "start":
            cmds.append(["SADD", START_USERS_SET_KEY, str(uid)])
        elif source_tag == "join":
            cmds.append(["SADD", JOIN_USERS_SET_KEY, str(uid)])

        if hasattr(user, "first_name"):
            meta_obj = json.dumps({
                "name": f"{user.first_name or ''} {user.last_name or ''}".strip(),
                "username": user.username or "",
                "source": source_tag,
                "bot": BOT_USERNAME,
                "last_seen": now_str,
            })
            cmds.append(["HSET", USERS_META_HASH_KEY, str(uid), meta_obj])

        redis_pipeline(cmds)


def save_user_id(user_id: int):
    save_user_permanent(user_id, "interaction")


def get_all_users() -> set:
    users = _read_local_users()
    if redis_enabled():
        res = redis_cmd(["SMEMBERS", SHARED_USERS_SET_KEY])
        if isinstance(res, list):
            for item in res:
                try:
                    users.add(int(item))
                except Exception:
                    pass
        if users:
            _write_local_users(users)
    return users


def get_total_users() -> int:
    if redis_enabled():
        res = redis_cmd(["SCARD", SHARED_USERS_SET_KEY])
        if res is not None:
            try:
                return max(int(res), len(_read_local_users()))
            except Exception:
                pass
    return len(get_all_users())


def increment_user_signal_usage(user_id: int, kind: str):
    uid_str = str(int(user_id))
    if redis_enabled():
        redis_cmd(["HINCRBY", USER_SIG_USAGE_HASH_KEY, f"{uid_str}:{kind}", 1])
        return
    data = _read_local_json(USER_SIG_USAGE_FILE, {})
    u = data.get(uid_str, {"otc": 0, "live": 0, "future": 0})
    u[kind] = int(u.get(kind, 0)) + 1
    data[uid_str] = u
    _write_local_json(USER_SIG_USAGE_FILE, data)


def get_user_signal_usage(user_id: int) -> dict:
    uid_str = str(int(user_id))
    if redis_enabled():
        res = redis_pipeline([
            ["HGET", USER_SIG_USAGE_HASH_KEY, f"{uid_str}:otc"],
            ["HGET", USER_SIG_USAGE_HASH_KEY, f"{uid_str}:live"],
            ["HGET", USER_SIG_USAGE_HASH_KEY, f"{uid_str}:future"],
        ])
        if isinstance(res, list) and len(res) == 3:
            return {
                "otc": int(res[0] or 0),
                "live": int(res[1] or 0),
                "future": int(res[2] or 0),
            }
    data = _read_local_json(USER_SIG_USAGE_FILE, {})
    u = data.get(uid_str, {})
    return {
        "otc": int(u.get("otc", 0)),
        "live": int(u.get("live", 0)),
        "future": int(u.get("future", 0)),
    }


def set_trader_record(user_id: int, status: str, access_key: str = None):
    uid_str = str(int(user_id))
    existing_key = access_key
    raw_existing = None

    if redis_enabled():
        raw_existing = redis_cmd(["HGET", VERIFIED_USERS_HASH_KEY, uid_str])
    elif os.path.exists(VERIFIED_USERS_FILE):
        try:
            with open(VERIFIED_USERS_FILE, "r") as f:
                d = json.loads(f.read() or "{}")
                raw_existing = d.get(uid_str)
        except Exception:
            raw_existing = None

    if not existing_key and raw_existing:
        try:
            prev = json.loads(raw_existing) if isinstance(raw_existing, str) else raw_existing
            existing_key = prev.get("access_key")
        except Exception:
            existing_key = None

    payload = json.dumps({
        "status": status,
        "access_key": existing_key or "vip",
        "updated_at": datetime.datetime.utcnow().isoformat(),
    })

    if redis_enabled():
        redis_cmd(["HSET", VERIFIED_USERS_HASH_KEY, uid_str, payload])
        return

    try:
        data = {}
        if os.path.exists(VERIFIED_USERS_FILE):
            with open(VERIFIED_USERS_FILE, "r") as f:
                raw = f.read().strip()
                if raw:
                    data = json.loads(raw)
        data[uid_str] = payload
        with open(VERIFIED_USERS_FILE, "w") as f:
            f.write(json.dumps(data))
    except Exception as e:
        logging.error(f"Set trader record error: {e}")


def get_trader_record(user_id: int) -> dict:
    uid_str = str(int(user_id))
    raw_val = redis_cmd(["HGET", VERIFIED_USERS_HASH_KEY, uid_str]) if redis_enabled() else _read_local_json(VERIFIED_USERS_FILE, {}).get(uid_str)
    if raw_val:
        try:
            parsed = json.loads(raw_val) if isinstance(raw_val, str) else raw_val
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    return {"status": "FREE", "access_key": "vip"}


def get_trader_access_key(user_id: int) -> str:
    k = get_trader_record(user_id).get("access_key")
    return k if k in ACCESS_TARGETS else "vip"


def is_alerts_enabled(user_id: int) -> bool:
    uid_str = str(int(user_id))
    if redis_enabled():
        res = redis_cmd(["SISMEMBER", ALERTS_OPT_OUT_KEY, uid_str])
        if res is not None:
            return int(res) == 0
        return True
    try:
        if os.path.exists(ALERTS_OFF_FILE):
            with open(ALERTS_OFF_FILE, "r") as f:
                content = f.read().strip()
                if content:
                    off_list = set(json.loads(content))
                    return int(user_id) not in off_list
    except Exception:
        pass
    return True


def toggle_user_alerts(user_id: int) -> bool:
    currently_on = is_alerts_enabled(user_id)
    new_on = not currently_on
    uid_str = str(int(user_id))

    if redis_enabled():
        if new_on:
            redis_cmd(["SREM", ALERTS_OPT_OUT_KEY, uid_str])
        else:
            redis_cmd(["SADD", ALERTS_OPT_OUT_KEY, uid_str])
        return new_on

    try:
        off_set = set()
        if os.path.exists(ALERTS_OFF_FILE):
            with open(ALERTS_OFF_FILE, "r") as f:
                content = f.read().strip()
                if content:
                    off_set = set(int(x) for x in json.loads(content))
        if new_on:
            off_set.discard(int(user_id))
        else:
            off_set.add(int(user_id))
        with open(ALERTS_OFF_FILE, "w") as f:
            f.write(json.dumps(list(off_set)))
    except Exception as e:
        logging.error(f"Toggle alerts error: {e}")

    return new_on


def get_accuracy_summary() -> dict:
    wins = get_current_count(WIN_COUNTER_KEY)
    losses = get_current_count(LOSS_COUNTER_KEY)
    total = wins + losses
    win_rate = round((wins / total) * 100, 1) if total > 0 else 88.5
    return {"wins": wins, "losses": losses, "total": total, "win_rate": win_rate}


# Pending Broadcast 3 Drafts
def save_pending_draft(draft_id: str, draft_data: dict):
    raw = json.dumps(draft_data)
    if redis_enabled():
        redis_pipeline([
            ["HSET", PENDING_BCAST_HASH_KEY, draft_id, raw],
            ["SET", ADMIN_ACTIVE_DRAFT_KEY, draft_id],
        ])
    store = _read_local_json(PENDING_BCAST_FILE, {"drafts": {}, "active": ""})
    store["drafts"][draft_id] = draft_data
    store["active"] = draft_id
    _write_local_json(PENDING_BCAST_FILE, store)


def get_pending_draft(draft_id: str = None) -> tuple[str, dict | None]:
    if not draft_id:
        if redis_enabled():
            draft_id = redis_cmd(["GET", ADMIN_ACTIVE_DRAFT_KEY])
        if not draft_id:
            store = _read_local_json(PENDING_BCAST_FILE, {"drafts": {}, "active": ""})
            draft_id = store.get("active", "")
    if not draft_id:
        return "", None
    if redis_enabled():
        raw = redis_cmd(["HGET", PENDING_BCAST_HASH_KEY, str(draft_id)])
        if raw:
            try:
                return str(draft_id), json.loads(raw)
            except Exception:
                pass
    store = _read_local_json(PENDING_BCAST_FILE, {"drafts": {}, "active": ""})
    d = store.get("drafts", {}).get(str(draft_id))
    return str(draft_id), d


def delete_pending_draft(draft_id: str):
    if redis_enabled():
        redis_pipeline([
            ["HDEL", PENDING_BCAST_HASH_KEY, str(draft_id)],
            ["DEL", ADMIN_ACTIVE_DRAFT_KEY],
        ])
    store = _read_local_json(PENDING_BCAST_FILE, {"drafts": {}, "active": ""})
    store.get("drafts", {}).pop(str(draft_id), None)
    if store.get("active") == str(draft_id):
        store["active"] = ""
    _write_local_json(PENDING_BCAST_FILE, store)


async def deliver_to_users(
    context: ContextTypes.DEFAULT_TYPE,
    from_chat_id: int,
    message_id: int,
    fallback_text: str = None,
    reply_markup: InlineKeyboardMarkup = None,
    photo_file_id: str = None,
    sticker_file_id: str = None,
    plain_text: str = None,
) -> dict:
    all_users = get_all_users()
    blocked_users = get_blocked_users()
    targets = [uid for uid in all_users if uid not in blocked_users]

    delivered = 0
    newly_blocked = 0
    failed = 0

    has_html_text = bool(fallback_text and str(fallback_text).strip())
    has_plain_text = bool(plain_text and str(plain_text).strip())
    clean_plain = (
        plain_text.strip()
        if has_plain_text
        else html.unescape(re.sub(r"<[^>]+>", "", fallback_text or "")).strip()
    )

    for uid in targets:
        sent_ok = False
        for attempt in range(2):
            try:
                if photo_file_id:
                    caption_val = fallback_text if has_html_text else (clean_plain or None)
                    try:
                        await context.bot.send_photo(
                            chat_id=uid,
                            photo=photo_file_id,
                            caption=caption_val or None,
                            reply_markup=reply_markup,
                            parse_mode="HTML" if (caption_val and has_html_text) else None,
                        )
                    except Exception:
                        await context.bot.copy_message(
                            chat_id=uid,
                            from_chat_id=from_chat_id,
                            message_id=message_id,
                            reply_markup=reply_markup,
                        )
                elif sticker_file_id:
                    await context.bot.copy_message(
                        chat_id=uid,
                        from_chat_id=from_chat_id,
                        message_id=message_id,
                    )
                elif has_html_text or clean_plain:
                    txt = fallback_text if has_html_text else clean_plain
                    try:
                        await context.bot.send_message(
                            chat_id=uid,
                            text=txt,
                            reply_markup=reply_markup,
                            parse_mode="HTML" if has_html_text else None,
                            disable_web_page_preview=True,
                        )
                    except Exception as e_html:
                        logging.error(f"HTML broadcast failed for {uid}: {e_html}")
                        try:
                            await context.bot.send_message(
                                chat_id=uid,
                                text=clean_plain or txt,
                                reply_markup=reply_markup,
                                disable_web_page_preview=True,
                            )
                        except Exception as e_plain:
                            logging.error(f"Plain broadcast failed for {uid}: {e_plain}")
                            await context.bot.copy_message(
                                chat_id=uid,
                                from_chat_id=from_chat_id,
                                message_id=message_id,
                                reply_markup=reply_markup,
                            )
                else:
                    await context.bot.copy_message(
                        chat_id=uid,
                        from_chat_id=from_chat_id,
                        message_id=message_id,
                        reply_markup=reply_markup,
                    )
                delivered += 1
                sent_ok = True
                break
            except Forbidden:
                mark_user_blocked(uid)
                newly_blocked += 1
                break
            except RetryAfter as ra:
                await asyncio.sleep(min(float(ra.retry_after) + 0.5, 5.0))
            except Exception as ex:
                err_s = str(ex).lower()
                if "blocked" in err_s or "deactivated" in err_s or "user is deactivated" in err_s:
                    mark_user_blocked(uid)
                    newly_blocked += 1
                    break
                if attempt == 0:
                    await asyncio.sleep(0.2)
                else:
                    failed += 1
                    break
        if sent_ok:
            await asyncio.sleep(0.03)

    return {
        "total_saved": len(all_users),
        "skipped_blocked": len(blocked_users),
        "delivered": delivered,
        "newly_blocked": newly_blocked,
        "failed": failed,
    }


async def sync_menu_commands(application: Application):
    global MENU_COMMANDS_SYNCED
    if MENU_COMMANDS_SYNCED:
        return
    try:
        await application.bot.set_my_commands([
            BotCommand("start", "🚀 𝐒𝐓𝐀𝐑𝐓 𝐓𝐇𝐄 𝐁𝐎𝐓 & 𝐎𝐏𝐄𝐍 𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃 🚀"),
            BotCommand("channel", "📢 𝐉𝐎𝐈𝐍 𝐌.𝐊 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐇𝐀𝐍𝐍𝐄𝐋"),
            BotCommand("contact", "💬 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 👑"),
            BotCommand("signals", "📊 𝐆𝐄𝐓 𝐋𝐈𝐕𝐄 𝐎𝐓𝐂 𝐒𝐈𝐆𝐍𝐀𝐋𝐒"),
            BotCommand("vip", "💎 𝐉𝐎𝐈𝐍 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏"),
            BotCommand("profile", "👑 𝐌𝐘 𝐏𝐑𝐎𝐅𝐈𝐋𝐄 💎"),
        ])
        MENU_COMMANDS_SYNCED = True
    except Exception as e:
        logging.error(f"set_my_commands error: {e}")


def format_compounding_breakdown(base_amount: float, payout_pct: float) -> str:
    mult = 1.0 + (payout_pct / 100.0)
    s1 = round(base_amount * mult, 2)
    s2 = round(s1 * mult, 2)
    s3 = round(s2 * mult, 2)
    safe_risk = round(base_amount * 0.03, 2)
    return (
        f'{ce(E_BTN_COMPOUND_BOLT, "⚡")} <b>3-Step Compounding (Base: <code>${base_amount:.2f}</code> @ <code>{payout_pct:.0f}%</code>):</b>\n'
        f'<b>• Step 1:</b> <code>${base_amount:.2f}</code> ➔ Target: <code>${s1:.2f}</code>\n'
        f'<b>• Step 2:</b> <code>${s1:.2f}</code> ➔ Target: <code>${s2:.2f}</code>\n'
        f'<b>• Step 3:</b> <code>${s2:.2f}</code> ➔ Target: <code>${s3:.2f}</code> (Lock Profit & Stop)\n'
        f'{ce(E_SHIELD_BLUE, "🛡️")} <b>Suggested Safe Single-Trade Risk (~3%):</b> <code>${safe_risk:.2f}</code>\n'
        f'{ce(E_TROPHY_CUP, "🏆")} <b>7-Day Challenge ($30 ➔ $500):</b> <b>Steady daily progression with max 2 consecutive losses stop-rule.</b>'
    )


def analyze_market_setup(mode: str = "otc") -> dict:
    pkt_now = get_pkt_now()
    hour = pkt_now.hour

    if 11 <= hour <= 14 or 16 <= hour <= 23:
        session_tag = "Prime Active Session (High Flow)"
        base_conf = 90
    else:
        session_tag = "Controlled Session (Strict Filter)"
        base_conf = 87

    if mode == "analysis":
        asset = random.choice(LIVE_ASSETS)
        direction_code = random.choice(["CALL", "PUT"])
        setups_call = [
            "Strong support floor bounce + bullish engulfing candle + RSI(7) rising from 28",
            "Breakout above minor resistance with volume surge + clean pullback hold",
            "EMA(5/14) bullish cross near demand zone + rejection wick on lower candle",
        ]
        setups_put = [
            "Strong resistance ceiling rejection + shooting star wick + RSI(7) cooling from 74",
            "Breakdown below dynamic trendline + lower high confirmation + seller volume",
            "EMA(5/14) bearish cross at supply zone + consecutive red momentum candles",
        ]
        reason = random.choice(setups_call if direction_code == "CALL" else setups_put)
    else:
        asset = random.choice(OTC_ASSETS)
        direction_code = random.choice(["CALL", "PUT"])
        otc_call = [
            "OTC round-number floor hold + 2-candle buyer pressure + low-wick recovery",
            "OTC pullback to micro support + RSI rebound + clean entry at next minute open",
        ]
        otc_put = [
            "OTC supply zone rejection + upper wick exhaustion + bearish follow-through candle",
            "OTC push into resistance ceiling + RSI reversal + disciplined next-candle entry",
        ]
        reason = random.choice(otc_call if direction_code == "CALL" else otc_put)

    confidence = min(94, max(86, base_conf + random.randint(-1, 3)))
    next_candle = (pkt_now + datetime.timedelta(minutes=1)).replace(second=0, microsecond=0)
    entry_str = next_candle.strftime("%I:%M %p")

    if direction_code == "CALL":
        dir_label = "CALL (BUY)"
        dir_icon = ce(E_UP_TREND, "📈")
        badge_icon = ce(E_CHECK_GREEN, "✅")
    else:
        dir_label = "PUT (SELL)"
        dir_icon = ce(E_DOWN_TREND, "📉")
        badge_icon = ce(E_WARN_TRIANGLE, "⚠️")

    return {
        "asset": asset,
        "direction_code": direction_code,
        "dir_label": dir_label,
        "dir_icon": dir_icon,
        "badge_icon": badge_icon,
        "entry_str": entry_str,
        "confidence": confidence,
        "session_tag": session_tag,
        "reason": reason,
    }


def get_user_display_name(update: Update) -> str:
    user = update.effective_user if update and update.effective_user else getattr(update.chat_join_request, 'from_user', None)
    if user:
        full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()
        if full_name:
            return full_name
        if user.username:
            return f"@{user.username}"
    return BRAND_NAME


def build_welcome_message(user_display: str) -> str:
    safe_user = html.escape(user_display)
    return (
        f'{ce(E_START_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_START_CROWN, "👑")}\n\n'
        f'{ce(E_START_MOON, "🌕")} 𝐖𝐄𝐋𝐂𝐎𝐌𝐄 𝐁𝐀𝐂𝐊, {safe_user}!\n\n'
        f'{ce(E_START_GLOBE, "🌐")} 𝐖𝐄𝐋𝐂𝐎𝐌𝐄 𝐓𝐎 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐇𝐔𝐁 {ce(E_START_TROPHY, "🍷")}\n\n'
        f'{ce(E_START_STATS, "📊")} 𝐀𝐜𝐜𝐞𝐬𝐬 𝐓𝐫𝐚𝐝𝐢𝐧𝐠 𝐒𝐢𝐠𝐧𝐚𝐥𝐬, 𝐌𝐚𝐫𝐤𝐞𝐭 𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬, 𝐀𝐜𝐜𝐨𝐮𝐧𝐭 𝐆𝐮𝐢𝐝𝐞𝐬, 𝐕𝐈𝐏 𝐀𝐜𝐜𝐞𝐬𝐬, 𝐚𝐧𝐝 𝐁𝐨𝐭 𝐅𝐞𝐚𝐭𝐮𝐫𝐞𝐬 — 𝐀𝐥𝐥 𝐈𝐧 𝐎𝐧𝐞 𝐏𝐥𝐚𝐜𝐞.\n\n'
        f'━━━━━━━━━━━━━━━━━━\n\n'
        f'{ce(E_START_LINK, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋:\n'
        f'{CHANNEL_LINK}\n\n'
        f'━━━━━━━━━━━━━━━━━━\n\n'
        f'{ce(E_START_BOLT, "☄️")} 𝐒𝐭𝐚𝐲 𝐂𝐨𝐧𝐧𝐞𝐜𝐭𝐞𝐝 • 𝐒𝐭𝐚𝐲 𝐈𝐧𝐟𝐨𝐫𝐦𝐞𝐝\n\n'
        f'{ce(E_START_DOWN, "⬇️")} 𝐒𝐄𝐋𝐄𝐂𝐓 𝐘𝐎𝐔𝐑 𝐃𝐄𝐒𝐈𝐑𝐄𝐃 𝐎𝐏𝐓𝐈𝐎𝐍\n\n'
        f'{ce(E_START_SHIELD, "🛡")} 𝐓𝐫𝐚𝐝𝐢𝐧𝐠 𝐢𝐧𝐯𝐨𝐥𝐯𝐞𝐬 𝐟𝐢𝐧𝐚𝐧𝐜𝐢𝐚𝐥 𝐫𝐢𝐬𝐤. 𝐒𝐢𝐠𝐧𝐚𝐥𝐬 𝐚𝐫𝐞 𝐧𝐨𝐭 𝐠𝐮𝐚𝐫𝐚𝐧𝐭𝐞𝐞𝐝 𝐩𝐫𝐨𝐟𝐢𝐭𝐬.'
    )


def build_my_profile_text(user) -> str:
    rec = get_trader_record(user.id)
    status = (rec.get("status") or "FREE").upper()
    is_vip = status == "APPROVED"
    plan_label = "𝐕𝐈𝐏 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐀𝐂𝐓𝐈𝐕𝐄" if is_vip else f"𝐅𝐑𝐄𝐄 ({html.escape(status)})"
    usage = get_user_signal_usage(user.id)
    full_name = html.escape(f"{user.first_name or ''} {user.last_name or ''}".strip() or "Trader")
    uname = html.escape(f"@{user.username}" if user.username else "No Username")
    joined_str = get_pkt_now().strftime("%d %b %Y")

    return (
        f'{ce(E_CROWN, "👑")} 𝐌𝐘 𝐏𝐑𝐎𝐅𝐈𝐋𝐄 {ce(E_CROWN, "👑")}\n'
        f'━━━━━━━━━━━━━━━━━━\n'
        f'{ce(E_PEOPLE_GROUP, "👤")} <b>Name:</b> <b>{full_name}</b>\n'
        f'{ce(E_BOT_ICON, "🕵🏻‍♂️")} <b>Username:</b> <b>{uname}</b>\n'
        f'{ce(E_LOCK_BLUE, "🆔")} <b>User ID:</b> <code>{user.id}</code>\n'
        f'{ce(E_BTN_SESSION_CAL, "📅")} <b>Active Since:</b> <b>{joined_str}</b>\n'
        f'{ce(E_DIAMOND, "💎")} <b>Membership:</b> <b>{plan_label}</b>\n\n'
        f'{ce(E_START_STATS, "📊")} 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐔𝐒𝐀𝐆𝐄\n'
        f'• {ce(E_BTN_OTC_BARS, "📊")} <b>OTC Signals:</b> <code>{usage["otc"]}</code>\n'
        f'• {ce(E_FOUR_STARS, "📈")} <b>Live Analysis Signals:</b> <code>{usage["live"]}</code>\n'
        f'• {ce(E_STOPWATCH, "🔮")} <b>Future Signals Lists:</b> <code>{usage["future"]}</code>\n\n'
        f'{ce(E_SHIELD_BLUE, "🛡")} <b>Status:</b> <b>{"VIP Access Unlocked" if is_vip else "Verify Trader ID for VIP Groups"}</b>'
    )


def my_profile_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn("𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", "danger", E_DIAMOND, callback_data="mk_premium_vip"),
            btn("𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "success", E_TARGET_RING, url=CHANNEL_LINK),
        ],
        [
            btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_choose"),
        ],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "success", E_FOUR_STARS, callback_data="back_home")],
    ])


async def send_data_to_log_channel(update: Update, context: ContextTypes.DEFAULT_TYPE, source_action: str):
    try:
        user = update.effective_user if update and update.effective_user else getattr(update.chat_join_request, 'from_user', None)
        if not user:
            return

        is_join = "Join Request" in source_action
        event_type = "join" if is_join else "start"

        save_user_permanent(user, event_type)
        counts = increment_activity_counters(event_type)
        total_saved = get_total_users()
        blocked_cnt = len(get_blocked_users())

        user_id = user.id
        username = f"@{user.username}" if user.username else "No Username"
        first_name = user.first_name or "Trader"
        last_name = user.last_name or ""
        full_name = f"{first_name} {last_name}".strip()

        channel_name = "N/A"
        if update.chat_join_request:
            channel_name = update.chat_join_request.chat.title or "Unknown Channel"
        elif update.effective_chat and update.effective_chat.type in ['group', 'supergroup', 'channel']:
            channel_name = update.effective_chat.title or "Unknown Channel"

        label_title = "𝐑𝐞𝐪𝐮𝐞𝐬𝐭𝐬" if is_join else "𝐒𝐭𝐚𝐫𝐭𝐬"
        pkt_time = get_pkt_now()
        current_time = pkt_time.strftime("%d %b %Y, %I:%M %p")

        log_msg = (
            f'{ce(E_FOUR_STARS, "⭐")} 𝐍𝐄𝐖 𝐔𝐒𝐄𝐑 𝐃𝐀𝐓𝐀 𝐂𝐀𝐏𝐓𝐔𝐑𝐄𝐃 {ce(E_FOUR_STARS, "⭐")}\n'
            f'━━━━━━•❅•°•❈•°•❅•━━━━━━\n'
            f'{ce(E_BOT_ICON, "🤖")} 𝐁𝐨𝐭 𝐍𝐚𝐦𝐞: {html.escape(str(BOT_NAME))}\n'
            f'{ce(E_CROWN, "👑")} 𝐁𝐫𝐚𝐧𝐝: {html.escape(str(BRAND_NAME))}\n'
            f'{ce(E_LOCK_BLUE, "🆔")} 𝐔𝐬𝐞𝐫 𝐈𝐃: <code>{user_id}</code>\n'
            f'{ce(E_PEOPLE_GROUP, "🕵🏻‍♂️")} 𝐔𝐬𝐞𝐫𝐧𝐚𝐦𝐞: {html.escape(str(username))}\n'
            f'{ce(E_FOUR_STARS, "📛")} 𝐍𝐚𝐦𝐞: {html.escape(str(full_name))}\n'
            f'{ce(E_TARGET_RING, "📢")} 𝐂𝐡𝐚𝐧𝐧𝐞𝐥: {html.escape(str(channel_name))}\n'
            f'{ce(E_START_STATS, "📊")} 𝐓𝐨𝐝𝐚𝐲 {label_title}: <b>#{counts["daily"]}</b>\n'
            f'{ce(E_BTN_SESSION_CAL, "📅")} 𝐌𝐨𝐧𝐭𝐡𝐥𝐲 {label_title}: <b>#{counts["monthly"]}</b>\n'
            f'{ce(E_TROPHY_CUP, "🏆")} 𝐋𝐢𝐟𝐞𝐭𝐢𝐦𝐞 {label_title}: <b>#{counts["lifetime"]}</b>\n'
            f'{ce(E_DIAMOND, "💎")} 𝐓𝐨𝐭𝐚𝐥 𝐒𝐚𝐯𝐞𝐝 𝐔𝐬𝐞𝐫𝐬: <b>{total_saved}</b> (Blocked: <b>{blocked_cnt}</b>)\n'
            f'{ce(E_STOPWATCH, "🕐")} 𝐓𝐢𝐦𝐞: <b>{current_time}</b>\n'
            f'{ce(E_LIGHTNING, "📱")} 𝐒𝐨𝐮𝐫𝐜𝐞: <b>{html.escape(str(source_action))}</b>\n'
            f'━━━━━━•❅•°•❈•°•❅•━━━━━━\n'
            f'{ce(E_DIAMOND, "💎")} 𝐁𝐨𝐭: {html.escape(str(BOT_USERNAME))} {ce(E_HEART_RED, "❤️")}'
        )

        log_kb = InlineKeyboardMarkup([
            [btn("💬 𝐂𝐇𝐀𝐓 𝐖𝐈𝐓𝐇 𝐔𝐒𝐄𝐑", "primary", E_CHAT_BUBBLE, url=f"tg://user?id={user_id}")],
            [btn("🤖 𝐎𝐏𝐄𝐍 𝐓𝐇𝐄 𝐁𝐎𝐓", "success", E_BOT_ICON, url=f"https://t.me/{BOT_USERNAME.lstrip('@')}")],
        ])

        sent_to_log = False
        try:
            photos = await context.bot.get_user_profile_photos(user_id=user_id, limit=1)
            if photos.total_count > 0:
                file_id = photos.photos[0][-1].file_id
                await context.bot.send_photo(
                    chat_id=LOG_CHANNEL_ID,
                    photo=file_id,
                    caption=log_msg,
                    reply_markup=log_kb,
                    parse_mode="HTML"
                )
                sent_to_log = True
            else:
                await context.bot.send_message(
                    chat_id=LOG_CHANNEL_ID,
                    text=log_msg + '\n\n⚠️ 𝐔𝐒𝐄𝐑 𝐇𝐀𝐒 𝐍𝐎 𝐏𝐑𝐎𝐅𝐈𝐋𝐄 𝐏𝐇𝐎𝐓𝐎 ☠️',
                    reply_markup=log_kb,
                    parse_mode="HTML"
                )
                sent_to_log = True
        except Exception as inner_e:
            logging.error(f"Photo/log sending error ({LOG_CHANNEL_ID}): {inner_e}")
            try:
                await context.bot.send_message(
                    chat_id=LOG_CHANNEL_ID,
                    text=log_msg,
                    reply_markup=log_kb,
                    parse_mode="HTML"
                )
                sent_to_log = True
            except Exception as text_e:
                logging.error(f"LOG_CHANNEL_ID message error ({LOG_CHANNEL_ID}): {text_e}")

        if not sent_to_log and is_join:
            try:
                await context.bot.send_message(
                    chat_id=ADMIN_USER_ID,
                    text=f'⚠️ <b>Log Channel Post Failed</b> (<code>{LOG_CHANNEL_ID}</code>) for join request user <code>{user_id}</code>.',
                    parse_mode="HTML"
                )
            except Exception:
                pass
    except Exception as e:
        logging.error(f"Log error: {e}")


def main_menu_keyboard():
    keyboard = [
        [
            btn("𝐌𝐘 𝐏𝐑𝐎𝐅𝐈𝐋𝐄", "danger", E_CROWN, callback_data="my_profile"),
            btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "success", E_CHECK_GREEN, callback_data="verify_id_choose"),
        ],
        [
            btn("𝐎𝐓𝐂 𝐋𝐢𝐯𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_BTN_OTC_BARS, callback_data="otc_live"),
            btn("𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "success", E_FOUR_STARS, callback_data="analysis_signals"),
        ],
        [
            btn("𝐅𝐮𝐭𝐮𝐫𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_STOPWATCH, callback_data="future_signals"),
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
            btn("𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", "danger", E_TROPHY_CUP, callback_data="mk_premium_vip"),
        ],
        [
            btn("𝐃𝐀𝐈𝐋𝐘 𝟑-𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆", "success", E_BTN_COMPOUND_BOLT, callback_data="daily_compounding"),
            btn("$𝟑𝟎 𝐓𝐎 $𝟓𝟎𝟎 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓", "primary", E_MEDAL_RIBBON, callback_data="tour_challenge"),
        ],
        [
            btn("𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃 𝐂𝐀𝐋𝐂𝐔𝐋𝐀𝐓𝐎𝐑", "success", E_DOLLAR_GREEN, callback_data="compound_calc"),
            btn("𝐀𝐂𝐂𝐔𝐑𝐀𝐂𝐘 & 𝐀𝐋𝐄𝐑𝐓𝐒", "primary", E_BELL_GOLD, callback_data="accuracy_alerts_hub"),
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
            btn("𝐉𝐎𝐈𝐍 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "success", E_DIAMOND, url=CHANNEL_LINK),
        ],
        [
            btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def handle_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    if not req or not req.from_user:
        return

    user = req.from_user
    save_user_permanent(user, "join")
    await send_data_to_log_channel(update, context, "Channel Join Request")

    real_user_name = html.escape(user.first_name or "Trader")

    pending_msg = (
        f'{ce(E_CROWN, "👑")} {ce(E_FOUR_STARS, "✨")} 𝐖𝐄𝐋𝐂𝐎𝐌𝐄 𝐓𝐎 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓 {ce(E_FOUR_STARS, "✨")} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_DIAMOND, "💎")} 𝐇𝐄𝐋𝐋𝐎, {real_user_name}!\n\n'
        f'{ce(E_STOPWATCH, "⏱")} 𝐉𝐎𝐈𝐍 𝐑𝐄𝐐𝐔𝐄𝐒𝐓 𝐏𝐄𝐍𝐃𝐈𝐍𝐆 {ce(E_STOPWATCH, "⏱")}\n\n'
        f'{ce(E_CHAT_BUBBLE, "💌")} <b>Your join request has been received and is currently pending admin approval. You\'ll get access once your request is accepted.</b> {ce(E_HEART_RED, "❤️")}\n\n'
        f'{ce(E_SHIELD_BLUE, "📜")} 𝐂𝐎𝐌𝐌𝐔𝐍𝐈𝐓𝐘 𝐆𝐔𝐈𝐃𝐄𝐋𝐈𝐍𝐄𝐒\n\n'
        f'{ce(E_TARGET_RING, "🎯")} 𝐅𝐎𝐋𝐋𝐎𝐖 𝐀𝐋𝐋 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒\n'
        f'{ce(E_STOPWATCH, "⏱")} <b>Join on time and stay active during scheduled sessions.</b>\n\n'
        f'{ce(E_MEDAL_RIBBON, "📝")} 𝐒𝐄𝐍𝐃 𝐅𝐄𝐄𝐃𝐁𝐀𝐂𝐊\n'
        f'{ce(E_CHECK_GREEN, "✅")} <b>Submit your session feedback after every session.</b>\n\n'
        f'{ce(E_SHOOTING_STAR, "📊")} 𝐒𝐓𝐀𝐘 𝐔𝐏𝐃𝐀𝐓𝐄𝐃\n'
        f'{ce(E_LIGHTNING, "⚡")} <b>Follow official announcements and market updates.</b>\n\n'
        f'{ce(E_SEND_PLANE, "🤝")} 𝐌𝐀𝐈𝐍𝐓𝐀𝐈𝐍 𝐃𝐈𝐒𝐂𝐈𝐏𝐋𝐈𝐍𝐄\n'
        f'{ce(E_SHIELD_BADGE, "💎")} <b>Respect community rules and follow the instructions.</b>\n\n'
        f'{ce(E_WARN_TRIANGLE, "⚠️")} 𝐌𝐀𝐍𝐀𝐆𝐄 𝐑𝐈𝐒𝐊 𝐖𝐈𝐒𝐄𝐋𝐘\n'
        f'<b>Never make decisions without understanding the risks.</b>\n\n'
        f'{ce(E_FOUR_STARS, "🚀")} 𝐀𝐂𝐂𝐄𝐒𝐒 𝐀𝐋𝐋 𝐁𝐎𝐓 𝐅𝐄𝐀𝐓𝐔𝐑𝐄𝐒\n\n'
        f'{ce(E_PIN_DOT, "👇")} 𝐂𝐋𝐈𝐂𝐊 𝐓𝐎 𝐎𝐏𝐄𝐍 𝐁𝐎𝐓 𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃'
    )

    kb = InlineKeyboardMarkup([
        [btn("𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
        [
            btn("𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐒𝐄𝐒𝐒𝐈𝐎𝐍", "primary", E_CROWN, url="https://t.me/m/jY55Z4p_Yzhk"),
            btn("𝐋𝐎𝐒𝐒 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘", "danger", E_SHIELD_BADGE, url="https://t.me/m/i7Y4TWPaMWZk"),
        ],
        [
            btn("𝐕𝐈𝐏 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐀𝐂𝐂𝐄𝐒𝐒", "primary", E_DIAMOND, url="https://t.me/m/7LE78wShYTc0"),
            btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
        ],
        [btn("𝐕𝐈𝐄𝐖 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "primary", E_TARGET_RING, url=CHANNEL_LINK)],
        [btn("𝐎𝐏𝐄𝐍 𝐁𝐎𝐓 𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃", "success", E_FOUR_STARS, callback_data="pending_open_dashboard")],
        pending_kb.inline_keyboard[0],
    ])

    try:
        sent = await context.bot.send_message(
            chat_id=user.id,
            text=pending_msg,
            reply_markup=kb,
            parse_mode="HTML",
            disable_web_page_preview=True
        )
        save_pending_join_message_id(user.id, sent.message_id)
    except Forbidden:
        mark_user_blocked(user.id)
        logging.warning(f"Join request DM blocked by user {user.id}")
        return
    except Exception as e:
        logging.error(f"Join request message error for {user.id}: {e}")

    reply_kb = ReplyKeyboardMarkup(
        [[KeyboardButton(
            "𝐋𝐀𝐔𝐍𝐂𝐇 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓",
            api_kwargs={"style": "primary", "icon_custom_emoji_id": str(E_BTN_AI_ROCKET)},
        )]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    try:
        await context.bot.send_message(
            chat_id=user.id,
            text=f'{ce(E_PIN_DOT, "👇")} <b>Tap below to launch & open bot dashboard:</b>',
            reply_markup=reply_kb,
            parse_mode="HTML",
        )
    except Exception as e:
        logging.error(f"Reply keyboard send error for {user.id}: {e}")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "start")
    context.user_data.pop("awaiting_trader_id", None)

    is_join_sync = bool(context.args and context.args[0].strip().lower() == "join_sync")
    source_label = "Join Request Launch Sync" if is_join_sync else "Bot /start Command"

    if is_join_sync and update.effective_user:
        await clear_pending_join_message(context, update.effective_user.id)

    await send_data_to_log_channel(update, context, source_label)
    user_display = get_user_display_name(update)
    welcome_text = build_welcome_message(user_display)
    await update.message.reply_text(welcome_text, reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or not update.message:
        return
    save_user_permanent(update.effective_user, "interaction")
    await update.message.reply_text(build_my_profile_text(update.effective_user), reply_markup=my_profile_keyboard(), parse_mode="HTML")


async def reset_blocked_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return
    restored = reset_blocked_users()
    await update.message.reply_text(
        f'{ce(E_CHECK_GREEN, "✅")} <b>Restored</b> <code>{restored}</code> <b>blocked users back to active list.</b>',
        parse_mode="HTML"
    )


async def set_hook_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return
    save_user_permanent(user, "start")
    raw_arg = " ".join(context.args).strip() if context.args else WEBHOOK_URL
    target_url = _clean_webhook_url(raw_arg)
    if not (target_url.startswith("https://") or target_url.startswith("http://")):
        target_url = _clean_webhook_url(WEBHOOK_URL)

    allowed_updates = ["message", "callback_query", "chat_join_request", "channel_post", "edited_channel_post"]

    last_err = None
    for attempt in range(1, 4):
        try:
            ok = await context.bot.set_webhook(
                url=target_url,
                allowed_updates=allowed_updates,
                read_timeout=15,
                write_timeout=15,
                connect_timeout=15,
            )
            await update.message.reply_text(
                f'{ce(E_CHECK_GREEN, "✅")} <b>Webhook Updated!</b> (Attempt {attempt})\n'
                f'<b>URL:</b> <code>{html.escape(target_url)}</code>\n'
                f'<b>Result:</b> <code>{html.escape(str(ok))}</code>',
                parse_mode="HTML"
            )
            return
        except Exception as e:
            last_err = e
            await asyncio.sleep(0.5)

    await update.message.reply_text(
        f'{ce(E_WARN_TRIANGLE, "❌")} <b>Webhook Error:</b> <code>{html.escape(str(last_err))}</code>',
        parse_mode="HTML"
    )


async def channel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    resp_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_TARGET_RING, "📢")} 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐇𝐀𝐍𝐍𝐄𝐋\n\n'
        f'{ce(E_FOUR_STARS, "✨")} <b>Stay Connected • Stay Informed</b>\n\n'
        f'{ce(E_FIRE, "🔥")} <b>Get the Latest Trading Updates, Market Analysis, Signal Updates, and Official Announcements.</b>\n\n'
        f'{ce(E_PIN_DOT, "👇")} 𝐓𝐚𝐩 𝐭𝐡𝐞 𝐁𝐮𝐭𝐭𝐨𝐧 𝐁𝐞𝐥𝐨𝐰 𝐭𝐨 𝐉𝐨𝐢𝐧 𝐎𝐮𝐫 𝐎𝐟𝐟𝐢𝐜𝐢𝐚𝐥 𝐂𝐡𝐚𝐧𝐧𝐞𝐥! {ce(E_TARGET_RING, "📢")}'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐉𝐎𝐈𝐍 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "success", E_DIAMOND, url=CHANNEL_LINK)],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(resp_text, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def signals_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    resp_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_SHOOTING_STAR, "📊")} 𝐋𝐈𝐕𝐄 𝐎𝐓𝐂 & 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐇𝐔𝐁 {ce(E_SHOOTING_STAR, "📊")}\n\n'
        f'{ce(E_FOUR_STARS, "✨")} <b>Access high-accuracy market predictions and professional technical setups:</b>\n\n'
        f'{ce(E_LIGHTNING, "⚡")} 𝐋𝐈𝐕𝐄 𝐌𝐀𝐑𝐊𝐄𝐓 𝐓𝐑𝐄𝐍𝐃𝐒:\n<b>Get instant updates on running market sessions and active asset movements.</b>\n\n'
        f'{ce(E_FOUR_STARS, "📈")} 𝐏𝐑𝐈𝐂𝐄 𝐀𝐂𝐓𝐈𝐎𝐍 & 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒:\n<b>Explore detailed support/resistance levels and professional chart breakdowns.</b>\n\n'
        f'{ce(E_TARGET_RING, "🎯")} 𝐒𝐈𝐆𝐍𝐀𝐋 𝐎𝐏𝐓𝐈𝐎𝐍𝐒:\n<b>Choose between OTC live signals, trend analysis, and future predictions.</b>\n\n'
        f'{ce(E_PIN_DOT, "👇")} 𝐒𝐄𝐋𝐄𝐂𝐓 𝐘𝐎𝐔𝐑 𝐏𝐑𝐄𝐅𝐄𝐑𝐑𝐄𝐃 𝐎𝐏𝐓𝐈𝐎𝐍 𝐅𝐑𝐎𝐌 𝐓𝐇𝐄 𝐌𝐄𝐍𝐔 𝐁𝐄𝐋𝐎𝐖:'
    )
    kb = InlineKeyboardMarkup([
        [
            btn("𝐎𝐓𝐂 𝐋𝐢𝐯𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_FIRE, callback_data="otc_live"),
            btn("𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "success", E_FOUR_STARS, callback_data="analysis_signals"),
        ],
        [btn("𝐅𝐮𝐭𝐮𝐫𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_STOPWATCH, callback_data="future_signals")],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(resp_text, reply_markup=kb, parse_mode="HTML")


async def vip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    resp_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_DIAMOND, "💎")} 𝐕𝐈𝐏 𝐏𝐑𝐎𝐆𝐑𝐀𝐌 & 𝐉𝐎𝐈𝐍𝐈𝐍𝐆\n\n'
        f'{ce(E_FOUR_STARS, "✨")} <b>Unlock exclusive advantages and elevate your trading journey with elite membership:</b>\n\n'
        f'{ce(E_SHOOTING_STAR, "📊")} <b>Explore Market Analysis, Trading Setups, Signal Updates, and VIP Channel Content.</b>\n\n'
        f'{ce(E_LINK_CHAIN, "🔗")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
        f'{ce(E_PIN_DOT, "👇")} 𝐒𝐄𝐋𝐄𝐂𝐓 𝐀𝐍𝐘 𝐎𝐏𝐓𝐈𝐎𝐍 𝐅𝐑𝐎𝐌 𝐓𝐇𝐄 𝐌𝐄𝐍𝐔 𝐁𝐄𝐋𝐎𝐖:'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
        [btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_vip")],
        [btn("𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "primary", E_DIAMOND, callback_data="vip_joining")],
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(resp_text, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def contact_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    contact_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_CHAT_BUBBLE, "💬")} 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐌.𝐊 𝐎𝐖𝐍𝐄𝐑 {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_FOUR_STARS, "✨")} <b>If you have any questions, need VIP access approval, or want personal guidance, click the button below to contact the owner directly:</b>\n\n'
        f'{ce(E_LINK_CHAIN, "🔗")} 𝐃𝐈𝐑𝐄𝐂𝐓 𝐂𝐎𝐍𝐓𝐀𝐂𝐓:\n{ADMIN_USERNAME} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
        f'{ce(E_PIN_DOT, "👇")} 𝐓𝐚𝐩 𝐭𝐡𝐞 "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 𝐍𝐎𝐖" 𝐛𝐮𝐭𝐭𝐨𝐧 𝐛𝐞𝐥𝐨𝐰! {ce(E_CHECK_GREEN, "✅")}'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 𝐍𝐎𝐖", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(contact_text, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def calc_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")

    base_amt = 10.0
    payout = 85.0
    if context.args:
        try:
            base_amt = max(1.0, float(context.args[0]))
        except Exception:
            pass
        if len(context.args) >= 2:
            try:
                payout = min(99.0, max(50.0, float(context.args[1])))
            except Exception:
                pass

    text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_DOLLAR_GREEN, "💲")} 𝐂𝐔𝐒𝐓𝐎𝐌 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆 𝐂𝐀𝐋𝐂𝐔𝐋𝐀𝐓𝐎𝐑 {ce(E_DOLLAR_GREEN, "💲")}\n\n'
        + format_compounding_breakdown(base_amt, payout)
        + f'\n\n<i>(Tip: Use <code>/calc 30 85</code> for $30 base at 85% payout)</i>'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(text, reply_markup=kb, parse_mode="HTML")


async def approve_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Usage:</b> <code>/approve 123456789</code>',
            parse_mode="HTML"
        )
        return

    target_uid = int(context.args[0])
    access_key = get_trader_access_key(target_uid)
    target_info = ACCESS_TARGETS.get(access_key, ACCESS_TARGETS["vip"])
    set_trader_record(target_uid, "APPROVED", access_key)

    link_rows = [
        [btn(btn_title, b_style, b_emoji, url=grp_url)]
        for btn_title, grp_url, b_style, b_emoji in target_info["links"]
    ]
    link_rows.append([btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "danger", E_FOUR_STARS, callback_data="back_home")])

    try:
        msg = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Your Trader ID has been APPROVED by Admin!</b>\n'
            f'{ce(E_DIAMOND, "💎")} <b>Approved Access:</b> <b>{html.escape(target_info["label"])}</b>\n\n'
            f'{ce(E_START_DOWN, "⬇️")} <b>Tap below to join your requested group/channel:</b>'
        )
        await context.bot.send_message(
            chat_id=target_uid,
            text=msg,
            reply_markup=InlineKeyboardMarkup(link_rows),
            parse_mode="HTML",
            disable_web_page_preview=True
        )
        await update.message.reply_text(
            f'{ce(E_CHECK_GREEN, "✅")} <b>Approved & sent link(s) for</b> <b>{html.escape(target_info["label"])}</b> <b>to user</b> <code>{target_uid}</code>',
            parse_mode="HTML"
        )
    except Exception as e:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Saved APPROVED for</b> <code>{target_uid}</code>, <b>but DM failed:</b> <code>{html.escape(str(e))}</code>',
            parse_mode="HTML"
        )


async def reject_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Usage:</b> <code>/reject 123456789 [reason]</code>',
            parse_mode="HTML"
        )
        return

    target_uid = int(context.args[0])
    reason = html.escape(" ".join(context.args[1:]).strip() or "Please verify your Trader ID under our official link and submit again.")
    set_trader_record(target_uid, "REJECTED")
    try:
        msg = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Trader ID Verification Update</b>\n'
            f'<b>Status:</b> <b>NOT APPROVED</b>\n'
            f'<b>Note:</b> <b>{reason}</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
        ])
        await context.bot.send_message(chat_id=target_uid, text=msg, reply_markup=kb, parse_mode="HTML")
        await update.message.reply_text(
            f'{ce(E_CHECK_GREEN, "✅")} <b>Rejected & notified user</b> <code>{target_uid}</code>',
            parse_mode="HTML"
        )
    except Exception as e:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Saved REJECTED for</b> <code>{target_uid}</code>, <b>but DM failed:</b> <code>{html.escape(str(e))}</code>',
            parse_mode="HTML"
        )


async def session_alert_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return

    title = html.escape(" ".join(context.args).strip() if context.args else "Live Trading Session Starting Soon!")
    pkt_now = get_pkt_now()
    time_str = pkt_now.strftime("%I:%M %p PKT")

    alert_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_BELL_GOLD, "🔔")} <b>SESSION ALERT ({time_str})</b>\n\n'
        f'<b>{title}</b>\n'
        f'<b>Get ready on time and follow strict risk management.</b>'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐉𝐎𝐈𝐍 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "success", E_DIAMOND, url=CHANNEL_LINK)],
        [btn("𝐎𝐓𝐂 𝐋𝐢𝐯𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_BTN_OTC_BARS, callback_data="otc_live")],
    ])

    users = list(get_all_users())
    blocked = get_blocked_users()
    sent = 0
    skipped_off = 0
    failed = 0

    for uid in users:
        if uid in blocked:
            continue
        if not is_alerts_enabled(uid):
            skipped_off += 1
            continue
        try:
            await context.bot.send_message(chat_id=uid, text=alert_text, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)
            sent += 1
            await asyncio.sleep(0.03)
        except Forbidden:
            mark_user_blocked(uid)
            failed += 1
        except Exception:
            failed += 1

    await update.message.reply_text(
        f'{ce(E_CHECK_GREEN, "✅")} <b>Session Alert Dispatched!</b>\n\n'
        f'{ce(E_SEND_PLANE, "📨")} <b>Sent (Alerts ON):</b> <code>{sent}</code>\n'
        f'{ce(E_BELL_GOLD, "🔕")} <b>Skipped (Alerts OFF):</b> <code>{skipped_off}</code>\n'
        f'{ce(E_WARN_TRIANGLE, "❌")} <b>Failed:</b> <code>{failed}</code>',
        parse_mode="HTML"
    )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return

    save_user_permanent(user, "interaction")
    st = get_full_activity_stats()
    stats_text = build_stats_message(st)
    await update.message.reply_text(stats_text, reply_markup=_stats_refresh_keyboard(), parse_mode="HTML")


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return

    save_user_permanent(user, "interaction")
    users = [uid for uid in get_all_users() if uid not in get_blocked_users()]
    if not users:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>No saved users found yet. Make sure Upstash Redis env vars are set on Vercel.</b>',
            parse_mode="HTML"
        )
        return

    reply_msg = update.message.reply_to_message
    raw_text = update.message.text.partition(" ")[2].strip() if " " in (update.message.text or "") else ""

    if not raw_text and not reply_msg:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Use:</b> <code>/broadcast Your message here</code> <b>or reply to a message with</b> <code>/broadcast</code>',
            parse_mode="HTML"
        )
        return

    success = 0
    failed = 0

    for uid in users:
        try:
            if reply_msg:
                await context.bot.copy_message(
                    chat_id=uid,
                    from_chat_id=reply_msg.chat.id,
                    message_id=reply_msg.message_id,
                    reply_markup=reply_msg.reply_markup
                )
            else:
                try:
                    await context.bot.send_message(
                        chat_id=uid,
                        text=raw_text,
                        parse_mode="HTML",
                        disable_web_page_preview=True
                    )
                except Exception:
                    await context.bot.send_message(
                        chat_id=uid,
                        text=raw_text,
                        disable_web_page_preview=True
                    )
            success += 1
            await asyncio.sleep(0.03)
        except Forbidden:
            mark_user_blocked(uid)
            failed += 1
        except Exception:
            failed += 1

    await update.message.reply_text(
        f'{ce(E_CHECK_GREEN, "✅")} 𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭 𝐂𝐨𝐦𝐩𝐥𝐞𝐭𝐞𝐝!\n\n'
        f'{ce(E_PEOPLE_GROUP, "👥")} <b>Total Saved Targets:</b> <code>{len(users)}</code>\n'
        f'{ce(E_SEND_PLANE, "📨")} <b>Success:</b> <code>{success}</code>\n'
        f'{ce(E_WARN_TRIANGLE, "❌")} <b>Failed:</b> <code>{failed}</code>',
        parse_mode="HTML"
    )


async def send_btn_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return

    save_user_permanent(user, "interaction")
    users = [uid for uid in get_all_users() if uid not in get_blocked_users()]
    if not users:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>No saved users found yet.</b>',
            parse_mode="HTML"
        )
        return

    payload_str = update.message.text.partition(" ")[2].strip() if " " in (update.message.text or "") else ""
    parts = [p.strip() for p in payload_str.split("|")] if payload_str else []

    if len(parts) < 3 or not parts[0]:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Usage:</b>\n'
            f'<code>/send_btn Your message here | JOIN CHANNEL | https://t.me/... | CONTACT OWNER | https://t.me/MK_TRADER586</code>',
            parse_mode="HTML"
        )
        return

    msg_text = parts[0]
    btn_rows = []
    idx = 1
    while idx + 1 < len(parts):
        b_label = parts[idx]
        b_url = parts[idx + 1]
        if b_label and (b_url.startswith("https://") or b_url.startswith("http://") or b_url.startswith("tg://")):
            btn_rows.append([btn(b_label, "success", E_DIAMOND, url=b_url)])
        idx += 2

    if not btn_rows:
        await update.message.reply_text(
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Please provide valid URLs starting with https:// or http://</b>',
            parse_mode="HTML"
        )
        return

    kb = InlineKeyboardMarkup(btn_rows)
    success = 0
    failed = 0

    for uid in users:
        try:
            try:
                await context.bot.send_message(
                    chat_id=uid,
                    text=msg_text,
                    reply_markup=kb,
                    parse_mode="HTML",
                    disable_web_page_preview=True
                )
            except Exception:
                await context.bot.send_message(
                    chat_id=uid,
                    text=msg_text,
                    reply_markup=kb,
                    disable_web_page_preview=True
                )
            success += 1
            await asyncio.sleep(0.03)
        except Forbidden:
            mark_user_blocked(uid)
            failed += 1
        except Exception:
            failed += 1

    await update.message.reply_text(
        f'{ce(E_CHECK_GREEN, "✅")} <b>Button Broadcast Sent!</b>\n\n'
        f'{ce(E_PEOPLE_GROUP, "👥")} <b>Total Saved Targets:</b> <code>{len(users)}</code>\n'
        f'{ce(E_SEND_PLANE, "📨")} <b>Success:</b> <code>{success}</code>\n'
        f'{ce(E_WARN_TRIANGLE, "❌")} <b>Failed:</b> <code>{failed}</code>',
        parse_mode="HTML"
    )


async def forward_channel_posts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        message = update.channel_post or update.edited_channel_post
        if not message:
            return
        chat_id = int(message.chat.id)
        channel_title = message.chat.title or "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓 𝐏𝐎𝐒𝐓𝐈𝐍𝐆𝐒"
        post_key = f"{chat_id}:{message.message_id}:{message.edit_date or 'new'}"
        if redis_enabled():
            if redis_cmd(["SADD", PROCESSED_POSTS_SET_KEY, post_key]) == 0:
                return

        photo_id = message.photo[-1].file_id if message.photo else None
        is_sticker = bool(message.sticker)
        text_or_caption = message.caption_html or message.text_html or message.caption or message.text or ""
        plain_raw = message.caption or message.text or ""

        # Broadcast 1: Plain / No Buttons
        if chat_id == int(BROADCAST_CHANNEL_PLAIN_ID):
            res = await deliver_to_users(
                context,
                from_chat_id=chat_id,
                message_id=message.message_id,
                fallback_text=text_or_caption if not is_sticker else None,
                reply_markup=None,
                photo_file_id=photo_id,
                sticker_file_id=message.sticker.file_id if is_sticker else None,
                plain_text=plain_raw if not is_sticker else None,
            )
            get_next_count(CHANNEL_POST_COUNTER_KEY)
            try:
                await context.bot.send_message(
                    chat_id=ADMIN_USER_ID,
                    text=build_broadcast_report_text(channel_title, res),
                    parse_mode="HTML"
                )
            except Exception:
                pass
            return

        # Broadcast 2: Fixed Buttons (CONTACT OWNER + START THE BOT)
        if chat_id == int(BROADCAST_CHANNEL_FIXED_ID):
            res = await deliver_to_users(
                context,
                from_chat_id=chat_id,
                message_id=message.message_id,
                fallback_text=text_or_caption if not is_sticker else None,
                reply_markup=None if is_sticker else build_fixed_broadcast_2_keyboard(),
                photo_file_id=photo_id,
                sticker_file_id=message.sticker.file_id if is_sticker else None,
                plain_text=plain_raw if not is_sticker else None,
            )
            get_next_count(CHANNEL_POST_COUNTER_KEY)
            try:
                await context.bot.send_message(
                    chat_id=ADMIN_USER_ID,
                    text=build_broadcast_report_text(channel_title, res),
                    parse_mode="HTML"
                )
            except Exception:
                pass
            return

        # Broadcast 3: Ask-Before-Send
        if chat_id == int(BROADCAST_CHANNEL_ASK_ID):
            draft_id = uuid.uuid4().hex[:8]
            draft_data = {
                "from_chat_id": chat_id,
                "channel_title": channel_title,
                "message_id": message.message_id,
                "photo_file_id": photo_id,
                "is_sticker": is_sticker,
                "sticker_file_id": message.sticker.file_id if is_sticker else None,
                "text_or_caption": text_or_caption,
                "plain_text": plain_raw,
                "buttons": [],
            }
            save_pending_draft(draft_id, draft_data)
            prompt_text = (
                f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
                f'{ce(E_BELL_GOLD, "🔔")} <b>Broadcast 3 Pending Draft</b> (<code>{draft_id}</code>)\n'
                f'{ce(E_TARGET_RING, "📢")} <b>Channel:</b> {html.escape(channel_title)}\n\n'
                f'{ce(E_FOUR_STARS, "✨")} <b>Post hold par hai. 2 ya 3 buttons ka reply bhejein:</b>\n\n'
                f'<code>Btn1: 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋 | {CHANNEL_LINK} | green\n'
                f'Btn2: 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 | {ADMIN_USERNAME} | red\n'
                f'Btn3: 𝐒𝐓𝐀𝐑𝐓 𝐓𝐇𝐄 𝐁𝐎𝐓 | {BOT_START_URL} | blue</code>'
            )
            kb = InlineKeyboardMarkup([[btn("𝐂𝐀𝐍𝐂𝐄𝐋 𝐃𝐑𝐀𝐅𝐓", "danger", E_BTN_DEL_CROSS, callback_data=f"bcast3_cancel:{draft_id}")]])
            try:
                await context.bot.send_message(chat_id=ADMIN_USER_ID, text=prompt_text, reply_markup=kb, parse_mode="HTML")
            except Exception:
                pass
    except Exception as e:
        logging.error(f"Channel forward handler error: {e}")


async def verify_id_choose_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.from_user:
        save_user_permanent(query.from_user, "interaction")

    text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_TARGET_RING, "🎯")} 𝐒𝐄𝐋𝐄𝐂𝐓 𝐘𝐎𝐔𝐑 𝐓𝐀𝐑𝐆𝐄𝐓 𝐆𝐑𝐎𝐔𝐏 / 𝐂𝐇𝐀𝐍𝐍𝐄𝐋 {ce(E_HEART_RED, "❤️")}\n\n'
        f'<b>Please select where you want to join after Trader ID verification:</b>'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐀𝐋𝐋 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐆𝐑𝐎𝐔𝐏𝐒", "danger", E_CROWN, callback_data="verify_id_all")],
        [btn("𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", "success", E_DIAMOND, callback_data="verify_id_vip")],
        [btn("𝐃𝐀𝐈𝐋𝐘 𝟑 𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆", "primary", E_BTN_COMPOUND_BOLT, callback_data="verify_id_compound")],
        [btn("𝟑𝟎$ 𝐓𝐎 𝟓𝟎𝟎$ 𝐈𝐍 𝟕 𝐃𝐀𝐘𝐒 𝐕𝐈𝐏 𝐂𝐇𝐀𝐋𝐋𝐄𝐍𝐆𝐄", "success", E_TROPHY_CUP, callback_data="verify_id_tournament")],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "danger", E_FOUR_STARS, callback_data="back_home")],
    ])
    await context.bot.edit_message_text(
        text=text,
        chat_id=query.message.chat.id,
        message_id=query.message.message_id,
        reply_markup=kb,
        parse_mode="HTML"
    )


async def verify_id_start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.from_user:
        save_user_permanent(query.from_user, "interaction")

    data = query.data or ""
    if data.endswith("_vip"):
        access_key = "vip"
    elif data.endswith("_compound"):
        access_key = "compound"
    elif data.endswith("_tournament"):
        access_key = "tournament"
    elif data.endswith("_all"):
        access_key = "all"
    else:
        access_key = "vip"

    context.user_data["selected_access_key"] = access_key
    context.user_data["awaiting_trader_id"] = True
    if query.from_user:
        set_trader_record(query.from_user.id, "SELECTING", access_key)

    target_label = ACCESS_TARGETS[access_key]["label"]

    text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_SHIELD_BLUE, "🔐")} 𝐕𝐄𝐑𝐈𝐅𝐘 𝐘𝐎𝐔𝐑 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃 {ce(E_SHIELD_BLUE, "🔐")}\n\n'
        f'{ce(E_DIAMOND, "💎")} <b>Selected Access:</b> <b>{html.escape(target_label)}</b>\n\n'
        f'<b>Please reply to this message with your 8-digit Quotex Trader ID.</b>\n\n'
        f'<i>(Example: <code>12345678</code>)</i>'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    sent = await context.bot.send_message(chat_id=query.message.chat.id, text=text, reply_markup=kb, parse_mode="HTML")
    context.user_data["verify_prompt_msg_id"] = sent.message_id


async def receive_trader_id_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or not update.message or not update.message.text:
        return
    text_input = update.message.text.strip()

    if not text_input.isdigit() or len(text_input) < 5:
        return

    save_user_permanent(user, "interaction")
    context.user_data.pop("awaiting_trader_id", None)
    access_key = context.user_data.get("selected_access_key") or get_trader_access_key(user.id)
    if access_key not in ACCESS_TARGETS:
        access_key = "vip"
    target_label = ACCESS_TARGETS[access_key]["label"]
    set_trader_record(user.id, "PENDING", access_key)
    trader_id = html.escape(text_input)

    try:
        await update.message.delete()
    except Exception as e:
        logging.error(f"Delete user message error: {e}")

    prompt_msg_id = context.user_data.pop("verify_prompt_msg_id", None)
    if prompt_msg_id:
        try:
            await context.bot.delete_message(chat_id=user.id, message_id=prompt_msg_id)
        except Exception:
            pass

    verify_channel_msg = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_SIREN_RED, "🚨")} {ce(E_FOUR_STARS, "✨")} 𝐍𝐄𝐖 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃 𝐒𝐔𝐁𝐌𝐈𝐓𝐓𝐄𝐃 {ce(E_FOUR_STARS, "✨")} {ce(E_SIREN_RED, "🚨")}\n\n'
        f'{ce(E_PEOPLE_GROUP, "👤")} 𝐍𝐚𝐦𝐞: <b>{html.escape(str(user.full_name))}</b>\n'
        f'{ce(E_BOT_ICON, "🕵🏻‍♂️")} 𝐔𝐬𝐞𝐫𝐧𝐚𝐦𝐞: @{html.escape(str(user.username if user.username else "No Username"))}\n'
        f'{ce(E_LOCK_BLUE, "🆔")} 𝐔𝐬𝐞𝐫 𝐈𝐃: <code>{user.id}</code>\n'
        f'{ce(E_DOLLAR_GREEN, "🔢")} 𝐓𝐫𝐚𝐝𝐞𝐫 𝐈𝐃: <code>{trader_id}</code>\n'
        f'{ce(E_DIAMOND, "💎")} 𝐑𝐞𝐪𝐮𝐞𝐬𝐭𝐞𝐝 𝐀𝐜𝐜𝐞𝐬𝐬: <b>{html.escape(target_label)}</b>\n'
        f'{ce(E_STOPWATCH, "⏳")} 𝐒𝐭𝐚𝐭𝐮𝐬: 𝐏𝐄𝐍𝐃𝐈𝐍𝐆 𝐑𝐄𝐕𝐈𝐄𝐖\n'
        f'{ce(E_CHECK_GREEN, "✅")} <b>Approve ({html.escape(target_label)}):</b> <code>/approve {user.id}</code>\n'
        f'{ce(E_WARN_TRIANGLE, "❌")} <b>Reject User:</b> <code>/reject {user.id}</code>\n\n'
        f'{ce(E_PIN_DOT, "👇")} <b>Click below to chat with user or open bot:</b>'
    )

    admin_kb = InlineKeyboardMarkup([
        [btn("💬 𝐂𝐇𝐀𝐓 𝐖𝐈𝐓𝐇 𝐔𝐒𝐄𝐑", "primary", E_CHAT_BUBBLE, url=f"tg://user?id={user.id}")],
        [btn("🤖 𝐎𝐏𝐄𝐍 𝐓𝐇𝐄 𝐁𝐎𝐓", "success", E_BOT_ICON, url=f"https://t.me/{BOT_USERNAME.lstrip('@')}")],
    ])

    try:
        photos = await context.bot.get_user_profile_photos(user_id=user.id, limit=1)
        if photos.total_count > 0:
            file_id = photos.photos[0][-1].file_id
            await context.bot.send_photo(chat_id=VERIFY_CHANNEL_ID, photo=file_id, caption=verify_channel_msg, reply_markup=admin_kb, parse_mode="HTML")
        else:
            await context.bot.send_message(chat_id=VERIFY_CHANNEL_ID, text=verify_channel_msg, reply_markup=admin_kb, parse_mode="HTML")
    except Exception as e:
        logging.error(f"Verify channel send error: {e}")

    user_success_text = (
        f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_RAINBOW, "🌈")} {ce(E_FOUR_STARS, "✨")} 𝐕𝐄𝐑𝐈𝐅𝐈𝐂𝐀𝐓𝐈𝐎𝐍 𝐈𝐍 𝐏𝐑𝐎𝐆𝐑𝐄𝐒𝐒 {ce(E_FOUR_STARS, "✨")} {ce(E_RAINBOW, "🌈")}\n\n'
        f'{ce(E_ROCKET_BLAST, "🚀")} <b>Your submission has been successfully received!</b>\n\n'
        f'{ce(E_DIAMOND, "💎")} 𝐒𝐔𝐁𝐌𝐈𝐒𝐒𝐈𝐎𝐍 𝐃𝐄𝐓𝐀𝐈𝐋𝐒\n\n'
        f'{ce(E_DOLLAR_GREEN, "💲")} <b>Trader ID:</b> <code>{trader_id}</code>\n'
        f'{ce(E_DIAMOND, "💎")} <b>Requested Access:</b> <b>{html.escape(target_label)}</b>\n'
        f'{ce(E_STOPWATCH, "⏱")} <b>Review Status:</b> 𝐏𝐄𝐍𝐃𝐈𝐍𝐆\n'
        f'{ce(E_HEART_RED, "❤️")} <b>Verification:</b> <b>Admin Review</b>\n\n'
        f'{ce(E_FOUR_STARS, "✨")} <b>Your details are now awaiting admin review. You will receive an update once the verification process is complete.</b>\n\n'
        f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐀𝐒𝐒𝐈𝐒𝐓𝐀𝐍𝐂𝐄?\n\n'
        f'<b>Want direct support from the owner? Tap the button below to get in touch!</b> {ce(E_CROWN, "👑")}\n\n'
        f'{ce(E_SOON_BADGE, "🔜")} 𝐖𝐀𝐈𝐓𝐈𝐍𝐆 𝐅𝐎𝐑 𝐑𝐄𝐕𝐈𝐄𝐖 {ce(E_HEART_RED, "❤️")}'
    )

    user_kb = InlineKeyboardMarkup([
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
    ])

    await context.bot.send_message(chat_id=user.id, text=user_success_text, reply_markup=user_kb, parse_mode="HTML")


async def global_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    user = update.effective_user
    if user:
        save_user_permanent(user, "interaction")
    text = update.message.text.strip()

    # Reply keyboard dock button: LAUNCH OFFICIAL BOT -> clear pending, remove dock, open dashboard + pending_kb
    if "𝐋𝐀𝐔𝐍𝐂𝐇 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓" in text or "LAUNCH OFFICIAL BOT" in text.upper():
        if user:
            await clear_pending_join_message(context, user.id)
        await update.message.reply_text(
            f'{ce(E_BTN_AI_ROCKET, "🚀")} <b>Official Bot Activated!</b>',
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="HTML",
        )
        welcome_text = build_welcome_message(get_user_display_name(update))
        await update.message.reply_text(
            welcome_text,
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        await update.message.reply_text(
            f'{ce(E_PIN_DOT, "👇")} <b>Direct Sync Link:</b>',
            reply_markup=pending_kb,
            parse_mode="HTML",
        )
        return

    # Admin replying with Btn1/Btn2/Btn3 for Broadcast 3
    if user and user.id == ADMIN_USER_ID and ("btn1:" in text.lower() or "btn2:" in text.lower()):
        draft_id, draft = get_pending_draft()
        if draft:
            parsed = parse_custom_buttons_input(text)
            if len(parsed) < 2:
                await update.message.reply_text(
                    f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Kam se kam 2 buttons dein:</b>\n<code>Btn1: 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋 | {CHANNEL_LINK} | green\nBtn2: 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 | {ADMIN_USERNAME} | red</code>',
                    parse_mode="HTML"
                )
                return
            draft["buttons"] = parsed
            save_pending_draft(draft_id, draft)
            preview_kb = build_markup_from_buttons_spec(parsed)
            summary = "\n".join(f'• <b>{b["label"]}</b> ({b["style"]}) ➔ {html.escape(b["url"])}' for b in parsed)
            ctrl_kb = InlineKeyboardMarkup([
                [btn("𝐂𝐎𝐍𝐅𝐈𝐑𝐌 & 𝐒𝐄𝐍𝐃", "success", E_CHECK_GREEN, callback_data=f"bcast3_send:{draft_id}")],
                [btn("𝐂𝐀𝐍𝐂𝐄𝐋", "danger", E_BTN_DEL_CROSS, callback_data=f"bcast3_cancel:{draft_id}")],
            ])
            await update.message.reply_text(
                f'{ce(E_FOUR_STARS, "✨")} <b>Preview Ready ({len(parsed)} Buttons):</b>\n{summary}',
                reply_markup=preview_kb, parse_mode="HTML", disable_web_page_preview=True
            )
            await update.message.reply_text(f'{ce(E_PIN_DOT, "👇")} <b>Confirm to broadcast:</b>', reply_markup=ctrl_kb, parse_mode="HTML")
            return

    if text.isdigit() and len(text) >= 5:
        await receive_trader_id_handler(update, context)


async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    if user:
        save_user_permanent(user, "interaction")

    chat_id = query.message.chat.id
    message_id = query.message.message_id
    data = query.data
    user_display = get_user_display_name(update)

    if data == "dismiss_join_notice":
        if user:
            await clear_pending_join_message(context, user.id, fallback_message_id=message_id)
        else:
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
            except Exception:
                pass
        return

    if data and data.startswith("bcast3_send:"):
        if not user or user.id != ADMIN_USER_ID:
            return
        draft_id = data.split(":", 1)[1]
        _, draft = get_pending_draft(draft_id)
        if not draft:
            await context.bot.edit_message_text("Draft expired/missing.", chat_id=chat_id, message_id=message_id)
            return
        kb = build_markup_from_buttons_spec(draft.get("buttons", []))
        channel_title = draft.get("channel_title") or "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓 𝐏𝐎𝐒𝐓𝐈𝐍𝐆𝐒"
        res = await deliver_to_users(
            context,
            from_chat_id=int(draft["from_chat_id"]),
            message_id=int(draft["message_id"]),
            fallback_text=draft.get("text_or_caption") if not draft.get("is_sticker") else None,
            reply_markup=None if draft.get("is_sticker") else kb,
            photo_file_id=draft.get("photo_file_id"),
            sticker_file_id=draft.get("sticker_file_id") if draft.get("is_sticker") else None,
            plain_text=draft.get("plain_text") if not draft.get("is_sticker") else None,
        )
        get_next_count(CHANNEL_POST_COUNTER_KEY)
        delete_pending_draft(draft_id)
        await context.bot.edit_message_text(
            build_broadcast_report_text(channel_title, res),
            chat_id=chat_id, message_id=message_id, parse_mode="HTML"
        )
        return

    if data and data.startswith("bcast3_cancel:"):
        if not user or user.id != ADMIN_USER_ID:
            return
        draft_id = data.split(":", 1)[1]
        delete_pending_draft(draft_id)
        await context.bot.edit_message_text(f'{ce(E_BTN_DEL_CROSS, "❌")} <b>Draft</b> <code>{draft_id}</code> <b>cancelled.</b>', chat_id=chat_id, message_id=message_id, parse_mode="HTML")
        return

    if data == "my_profile":
        await context.bot.edit_message_text(
            build_my_profile_text(user),
            chat_id=chat_id, message_id=message_id, reply_markup=my_profile_keyboard(), parse_mode="HTML"
        )
        return

    if data == "admin_refresh_stats":
        if not user or user.id != ADMIN_USER_ID:
            return
        st = get_full_activity_stats()
        stats_text = build_stats_message(st)
        try:
            await context.bot.edit_message_text(
                stats_text,
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=_stats_refresh_keyboard(),
                parse_mode="HTML"
            )
        except Exception:
            pass

    elif data == "pending_open_dashboard":
        if user:
            await clear_pending_join_message(context, user.id, fallback_message_id=message_id)
        else:
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
            except Exception as e:
                logging.error(f"Delete pending message error: {e}")

        welcome_text = build_welcome_message(user_display)
        await context.bot.send_message(chat_id=chat_id, text=welcome_text, reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)

    elif data == "otc_live":
        if user:
            increment_user_signal_usage(user.id, "otc")
        loading_msg = await context.bot.send_message(
            chat_id=chat_id,
            text=f'{ce(E_SWIRL_BLUE, "🔄")} 𝐀𝐧𝐚𝐥𝐲𝐳𝐢𝐧𝐠 𝐎𝐓𝐂 𝐌𝐚𝐫𝐤𝐞𝐭 𝐓𝐫𝐞𝐧𝐝𝐬 & 𝐏𝐫𝐢𝐜𝐞 𝐀𝐜𝐭𝐢𝐨𝐧... <b>Please Wait</b> {ce(E_STOPWATCH, "⏱")}',
            parse_mode="HTML"
        )
        await asyncio.sleep(2)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=loading_msg.message_id)
        except Exception:
            pass

        sig = analyze_market_setup("otc")
        acc = get_accuracy_summary()
        bars_ico = ce(E_BTN_OTC_BARS, "📊")

        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{bars_ico} 𝐎𝐓𝐂 𝐋𝐈𝐕𝐄 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐄𝐍𝐆𝐈𝐍𝐄 {bars_ico}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} 𝐖𝐞𝐥𝐜𝐨𝐦𝐞 𝐭𝐨 𝐭𝐡𝐞 𝐩𝐫𝐨𝐟𝐞𝐬𝐬𝐢𝐨𝐧𝐚𝐥 𝐎𝐓𝐂 𝐥𝐢𝐯𝐞 𝐭𝐫𝐚𝐝𝐢𝐧𝐠 𝐡𝐮𝐛. 𝐇𝐞𝐫𝐞 𝐲𝐨𝐮 𝐫𝐞𝐜𝐞𝐢𝐯𝐞 𝐡𝐢𝐠𝐡-𝐚𝐜𝐜𝐮𝐫𝐚𝐜𝐲 𝐫𝐞𝐚𝐥-𝐭𝐢𝐦𝐞 𝐬𝐢𝐠𝐧𝐚𝐥𝐬 𝐨𝐩𝐭𝐢𝐦𝐢𝐳𝐞𝐝 𝐟𝐨𝐫 𝐜𝐮𝐫𝐫𝐞𝐧𝐭 𝐦𝐚𝐫𝐤𝐞𝐭 𝐬𝐞𝐬𝐬𝐢𝐨𝐧.\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐀𝐬𝐬𝐞𝐭: <b>{html.escape(sig["asset"])}</b>\n'
            f'{sig["badge_icon"]} 𝐃𝐢𝐫𝐞𝐜𝐭𝐢𝐨𝐧: <b>{sig["dir_label"]}</b> {sig["dir_icon"]}\n'
            f'{ce(E_STOPWATCH, "🕒")} 𝐄𝐧𝐭𝐫𝐲 𝐓𝐢𝐦𝐞: <b>{sig["entry_str"]} / 1 Minute Expiry</b>\n'
            f'{ce(E_TARGET_RING, "🎯")} 𝐂𝐨𝐧𝐟𝐢𝐝𝐞𝐧𝐜𝐞: <b>{sig["confidence"]}%</b> | <b>{sig["session_tag"]}</b>\n'
            f'{ce(E_LIGHT_BULB, "💡")} 𝐂𝐨𝐧𝐟𝐢𝐫𝐦𝐚𝐭𝐢𝐨𝐧: <b>{html.escape(sig["reason"])}</b>\n'
            f'{ce(E_SHOOTING_STAR, "🌐")} 𝐓𝐢𝐦𝐞𝐳𝐨𝐧𝐞: <b>Pakistan Standard Time (UTC+05:00)</b>\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} 𝐑𝐮𝐥𝐞: <b>1 Step MTG Allowed</b>\n'
            f'{ce(E_CHECK_GREEN, "✅")} 𝐋𝐢𝐯𝐞 𝐀𝐜𝐜𝐮𝐫𝐚𝐜𝐲: <b>{acc["win_rate"]}% ({acc["wins"]}W / {acc["losses"]}L)</b>\n\n'
            f'{ce(E_CROWN, "👤")} 𝐀𝐧𝐚𝐥𝐲𝐬𝐭: @MK_TRADER586 {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_PIN_DOT, "👇")} <b>Rate your trade performance below:</b>'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐖𝐈𝐍 (𝐈𝐓𝐌)", "success", E_CHECK_GREEN, callback_data="signal_win"),
                btn("𝐋𝐎𝐒𝐒 (𝐎𝐓𝐌)", "danger", E_WARN_TRIANGLE, callback_data="signal_loss"),
            ],
            [btn("𝐆𝐄𝐍𝐄𝐑𝐀𝐓𝐄 𝐍𝐄𝐖 𝐒𝐈𝐆𝐍𝐀𝐋", "primary", E_LIGHTNING, callback_data="otc_live")],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.send_message(chat_id=chat_id, text=resp_text, reply_markup=kb, parse_mode="HTML")

    elif data == "analysis_signals":
        if user:
            increment_user_signal_usage(user.id, "live")
        loading_msg = await context.bot.send_message(
            chat_id=chat_id,
            text=f'{ce(E_SWIRL_BLUE, "🔄")} 𝐀𝐧𝐚𝐥𝐲𝐳𝐢𝐧𝐠 𝐎𝐓𝐂 𝐌𝐚𝐫𝐤𝐞𝐭 𝐓𝐫𝐞𝐧𝐝𝐬 & 𝐏𝐫𝐢𝐜𝐞 𝐀𝐜𝐭𝐢𝐨𝐧... <b>Please Wait</b> {ce(E_STOPWATCH, "⏱")}',
            parse_mode="HTML"
        )
        await asyncio.sleep(2)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=loading_msg.message_id)
        except Exception:
            pass

        sig = analyze_market_setup("analysis")
        acc = get_accuracy_summary()

        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_FOUR_STARS, "📈")} 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐇𝐔𝐁 {ce(E_FOUR_STARS, "📈")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} 𝐃𝐞𝐭𝐚𝐢𝐥𝐞𝐝 𝐭𝐞𝐜𝐡𝐧𝐢𝐜𝐚𝐥 𝐚𝐧𝐝 𝐩𝐫𝐢𝐜𝐞 𝐚𝐜𝐭𝐢𝐨𝐧 𝐦𝐚𝐫𝐤𝐞𝐭 𝐚𝐧𝐚𝐥𝐲𝐬𝐢𝐬 𝐬𝐢𝐠𝐧𝐚𝐥𝐬 𝐟𝐨𝐫 𝐝𝐢𝐠𝐢𝐭𝐚𝐥 𝐨𝐩𝐭𝐢𝐨𝐧𝐬 𝐭𝐫𝐚𝐝𝐢𝐧𝐠.\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐀𝐬𝐬𝐞𝐭: <b>{html.escape(sig["asset"])}</b>\n'
            f'{sig["badge_icon"]} 𝐃𝐢𝐫𝐞𝐜𝐭𝐢𝐨𝐧: <b>{sig["dir_label"]}</b> {sig["dir_icon"]}\n'
            f'{ce(E_STOPWATCH, "🕒")} 𝐄𝐧𝐭𝐫𝐲: <b>{sig["entry_str"]} / 1 Minute Expiry</b>\n'
            f'{ce(E_TARGET_RING, "🎯")} 𝐂𝐨𝐧𝐟𝐢𝐝𝐞𝐧𝐜𝐞: <b>{sig["confidence"]}%</b> | <b>{sig["session_tag"]}</b>\n'
            f'{ce(E_SHOOTING_STAR, "🌐")} 𝐓𝐢𝐦𝐞𝐳𝐨𝐧𝐞: <b>Pakistan Standard Time (UTC+05:00)</b>\n'
            f'{ce(E_MEDAL_RIBBON, "💡")} 𝐒𝐞𝐭𝐮𝐩 𝐄𝐱𝐩𝐥𝐚𝐧𝐚𝐭𝐢𝐨𝐧: <b>{html.escape(sig["reason"])}</b>\n'
            f'{ce(E_CHECK_GREEN, "✅")} 𝐋𝐢𝐯𝐞 𝐀𝐜𝐜𝐮𝐫𝐚𝐜𝐲: <b>{acc["win_rate"]}% ({acc["wins"]}W / {acc["losses"]}L)</b>\n\n'
            f'{ce(E_CROWN, "👤")} 𝐀𝐧𝐚𝐥𝐲𝐬𝐭: @MK_TRADER586 {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_PIN_DOT, "👇")} <b>Rate your trade performance below:</b>'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐖𝐈𝐍 (𝐈𝐓𝐌)", "success", E_CHECK_GREEN, callback_data="signal_win"),
                btn("𝐋𝐎𝐒𝐒 (𝐎𝐓𝐌)", "danger", E_WARN_TRIANGLE, callback_data="signal_loss"),
            ],
            [btn("𝐆𝐄𝐍𝐄𝐑𝐀𝐓𝐄 𝐍𝐄𝐖 𝐒𝐈𝐆𝐍𝐀𝐋", "primary", E_LIGHTNING, callback_data="analysis_signals")],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.send_message(chat_id=chat_id, text=resp_text, reply_markup=kb, parse_mode="HTML")

    elif data == "future_signals":
        if user:
            increment_user_signal_usage(user.id, "future")
        loading_msg = await context.bot.send_message(
            chat_id=chat_id,
            text=f'{ce(E_SWIRL_BLUE, "🔄")} 𝐀𝐧𝐚𝐥𝐲𝐳𝐢𝐧𝐠 𝐎𝐓𝐂 𝐌𝐚𝐫𝐤𝐞𝐭 𝐓𝐫𝐞𝐧𝐝𝐬 & 𝐏𝐫𝐢𝐜𝐞 𝐀𝐜𝐭𝐢𝐨𝐧... <b>Please Wait</b> {ce(E_STOPWATCH, "⏱")}',
            parse_mode="HTML"
        )
        await asyncio.sleep(2)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=loading_msg.message_id)
        except Exception:
            pass

        now_pkt = get_pkt_now()
        offsets = [5, 15, 25, 35, 45, 55, 65, 75]
        picked = random.sample(FUTURE_ASSETS_POOL, k=8)

        up_ico = ce(E_UP_TREND, "📈")
        dn_ico = ce(E_DOWN_TREND, "📉")
        tm_ico = ce(E_STOPWATCH, "🕒")
        dm_ico = ce(E_DIAMOND, "💎")

        lines = []
        for idx, (mins, (pair, direction, note)) in enumerate(zip(offsets, picked), start=1):
            slot_time = (now_pkt + datetime.timedelta(minutes=mins)).strftime("%I:%M %p")
            d_ico = up_ico if "UP" in direction else dn_ico
            lines.append(
                f'<b>{idx}.</b> {tm_ico} <b>{slot_time}</b> | {dm_ico} <b>{pair}</b> | {d_ico} <b>{direction}</b>\n'
                f'    <i>({html.escape(note)})</i>'
            )

        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SHOOTING_STAR, "🔮")} 𝟖 𝐅𝐔𝐓𝐔𝐑𝐄 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐒𝐂𝐇𝐄𝐃𝐔𝐋𝐄 {ce(E_SHOOTING_STAR, "🔮")}\n\n'
            f'{ce(E_SHOOTING_STAR, "📅")} 𝐃𝐚𝐭𝐞: <b>Today\'s Live Active Session</b>\n'
            f'{ce(E_SHOOTING_STAR, "🌐")} 𝐓𝐢𝐦𝐞𝐳𝐨𝐧𝐞: <b>Pakistan Standard Time (UTC+05:00)</b>\n\n'
            + "\n".join(lines)
            + f'\n\n{ce(E_CROWN, "👤")} 𝐀𝐧𝐚𝐥𝐲𝐬𝐭: @MK_TRADER586 {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} 𝐍𝐨𝐭𝐞: <b>Follow strict risk management and prepare your entries ahead of time.</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐑𝐄𝐅𝐑𝐄𝐒𝐇 𝐒𝐂𝐇𝐄𝐃𝐔𝐋𝐄", "primary", E_LIGHTNING, callback_data="future_signals")],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.send_message(chat_id=chat_id, text=resp_text, reply_markup=kb, parse_mode="HTML")

    elif data == "compound_calc":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_DOLLAR_GREEN, "💲")} 𝟑-𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆 & $𝟑𝟎 ➔ $𝟓𝟎𝟎 𝐏𝐋𝐀𝐍 {ce(E_DOLLAR_GREEN, "💲")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Disciplined capital scaling guide for serious traders:</b>\n\n'
            + format_compounding_breakdown(10.0, 85.0)
            + f'\n\n<i>(Custom Amount: Send <code>/calc 30 85</code> anytime)</i>'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐃𝐀𝐈𝐋𝐘 𝟑-𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆", "success", E_BTN_COMPOUND_BOLT, callback_data="daily_compounding"),
                btn("$𝟑𝟎 𝐓𝐎 $𝟓𝟎𝟎 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓", "primary", E_MEDAL_RIBBON, callback_data="tour_challenge"),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data in ["accuracy_alerts_hub", "toggle_session_alerts"]:
        uid = query.from_user.id if query.from_user else chat_id
        if data == "toggle_session_alerts":
            toggle_user_alerts(uid)

        alerts_on = is_alerts_enabled(uid)
        acc = get_accuracy_summary()
        alert_status_text = (
            f'{ce(E_CHECK_GREEN, "✅")} <b>ON (Session Reminders Active)</b>'
            if alerts_on
            else f'{ce(E_BTN_DEL_CROSS, "❌")} <b>OFF (Session Reminders Paused)</b>'
        )
        toggle_btn_label = "𝐓𝐔𝐑𝐍 𝐀𝐋𝐄𝐑𝐓𝐒 𝐎𝐅𝐅" if alerts_on else "𝐓𝐔𝐑𝐍 𝐀𝐋𝐄𝐑𝐓𝐒 𝐎𝐍"
        toggle_btn_style = "danger" if alerts_on else "success"
        toggle_btn_ico = E_BTN_DEL_CROSS if alerts_on else E_BELL_GOLD

        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_BELL_GOLD, "🔔")} 𝐒𝐈𝐆𝐍𝐀𝐋 𝐀𝐂𝐂𝐔𝐑𝐀𝐂𝐘 & 𝐒𝐄𝐒𝐒𝐈𝐎𝐍 𝐀𝐋𝐄𝐑𝐓𝐒 {ce(E_BELL_GOLD, "🔔")}\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} <b>Recorded Wins (ITM):</b> <code>{acc["wins"]}</code>\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Recorded Losses (OTM):</b> <code>{acc["losses"]}</code>\n'
            f'{ce(E_TARGET_RING, "🎯")} <b>Calculated Win Rate:</b> <b>{acc["win_rate"]}%</b>\n'
            f'{ce(E_BELL_GOLD, "🔔")} <b>Session Alerts Status:</b> {alert_status_text}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Your alert preference and win/loss stats are saved permanently in Upstash Redis.</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn(toggle_btn_label, toggle_btn_style, toggle_btn_ico, callback_data="toggle_session_alerts")],
            [btn("𝐌.𝐊 𝐃𝐀𝐈𝐋𝐘 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 𝐓𝐈𝐌𝐈𝐍𝐆𝐒", "primary", E_BTN_SESSION_CAL, callback_data="session_timings")],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "ai_signals_pro":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_BTN_AI_ROCKET, "🚀")} 𝐌.𝐊 𝐀𝐈 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐏𝐑𝐎 {ce(E_BTN_AI_ROCKET, "🚀")}\n\n'
            f'{ce(E_FOUR_STARS, "🚀")} 𝐄𝐋𝐄𝐕𝐀𝐓𝐄 𝐘𝐎𝐔𝐑 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐆𝐀𝐌𝐄!\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} <b>Explore AI-assisted trading signals and market insights with our premium signals bot, designed for traders who want a smarter trading experience.</b> {ce(E_LIGHTNING, "⚡")}\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐀𝐂𝐂𝐄𝐒𝐒:\n'
            f'{ce(E_MEDAL_RIBBON, "💵")} 𝐒𝐔𝐁𝐒𝐂𝐑𝐈𝐏𝐓𝐈𝐎𝐍 𝐅𝐄𝐄: <b>$20 ONLY</b> {ce(E_DIAMOND, "💎")}\n\n'
            f'{ce(E_PIN_DOT, "📌")} 𝐇𝐎𝐖 𝐓𝐎 𝐉𝐎𝐈𝐍:\n'
            f'1. {ce(E_MEDAL_RIBBON, "💳")} <b>Complete your $20 subscription payment.</b>\n'
            f'2. {ce(E_SEND_PLANE, "🧾")} <b>Send your payment receipt to the owner.</b>\n'
            f'3. {ce(E_CHECK_GREEN, "✅")} <b>Wait for instant payment verification.</b>\n'
            f'4. {ce(E_LIGHTNING, "🔓")} <b>Receive full instructions to access the bot!</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐌.𝐊 𝐀𝐈 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐏𝐑𝐎\n'
            f'{ce(E_FOUR_STARS, "✨")} 𝐒𝐌𝐀𝐑𝐓 𝐈𝐍𝐒𝐈𝐆𝐇𝐓𝐒 • 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐀𝐂𝐂𝐄𝐒𝐒 {ce(E_FOUR_STARS, "✨")}\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏 𝐎𝐑 𝐑𝐄𝐀𝐃𝐘 𝐓𝐎 𝐏𝐀𝐘?\n'
            f'<b>Tap the "𝐏𝐀𝐘𝐌𝐄𝐍𝐓" or "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 𝐋𝐈𝐍𝐊", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐏𝐀𝐘𝐌𝐄𝐍𝐓", "primary", E_MEDAL_RIBBON, url=ADMIN_USERNAME),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "future_list":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_TARGET_RING, "📋")} 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐈𝐍𝐅𝐎𝐑𝐌𝐀𝐓𝐈𝐎𝐍 & 𝐅𝐔𝐓𝐔𝐑𝐄 𝐋𝐈𝐒𝐓 {ce(E_TARGET_RING, "📋")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Everything you need to master the market — essential insights, asset analysis, and pro guidance all in one place:</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐀𝐒𝐒𝐄𝐓 𝐃𝐈𝐑𝐄𝐂𝐓𝐎𝐑𝐘:\n<b>Explore major currency pairs, OTC assets, and high-yield market instruments.</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "🌍")} 𝐌𝐀𝐑𝐊𝐄𝐓 𝐓𝐈𝐌𝐈𝐍𝐆𝐒:\n<b>Optimize your setups across Asian, London, and New York trading sessions.</b>\n\n'
            f'{ce(E_FOUR_STARS, "📈")} 𝐏𝐑𝐈𝐂𝐄 𝐀𝐂𝐓𝐈𝐎𝐍 𝐆𝐔𝐈𝐃𝐄:\n<b>Master key chart patterns, market trends, and high-probability price movements.</b>\n\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} 𝐑𝐈𝐒𝐊 𝐀𝐖𝐀𝐑𝐄𝐍𝐄𝐒𝐒:\n<b>Implement strict capital protection rules and disciplined decision-making.</b>\n\n'
            f'{ce(E_STOPWATCH, "⏱")} 𝐄𝐗𝐏𝐈𝐑𝐘 𝐓𝐈𝐌𝐄 𝐆𝐔𝐈𝐃𝐄:\n<b>Understand 1-minute and 5-minute execution strategies and key differences.</b>\n\n'
            f'{ce(E_MIC_STAGE, "📚")} 𝐏𝐑𝐎 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐓𝐄𝐑𝐌𝐒:\n<b>Learn essential market vocabulary, technical terms, and core definitions.</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐑𝐄𝐆𝐈𝐒𝐓𝐑𝐀𝐓𝐈𝐎𝐍 𝐋𝐈𝐍𝐊:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏?\n<b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below for direct assistance!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄", "primary", E_MIC_STAGE, callback_data="trading_guidance")],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "personal_sessions":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_CROWN, "👤")} 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 & 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_CROWN, "👤")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Get exclusive one-to-one personal sessions with M.K TRADER and experience direct mentorship, individual attention & personalized market guidance.</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐎𝐍𝐄-𝐓𝐎-𝐎𝐍𝐄 𝐌𝐄𝐍𝐓𝐎𝐑𝐒𝐇𝐈𝐏\n<b>Enjoy private sessions with direct interaction and personal guidance.</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} 𝐈𝐍𝐃𝐈𝐕𝐈𝐃𝐔𝐀𝐋 𝐌𝐀𝐑𝐊𝐄𝐓 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒\n<b>Discuss chart patterns, market movements & trading strategies personally.</b>\n\n'
            f'{ce(E_TARGET_RING, "🎯")} 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋𝐈𝐙𝐄𝐃 𝐒𝐄𝐒𝐒𝐈𝐎𝐍 𝐏𝐋𝐀𝐍\n<b>Sessions arranged according to your availability and learning requirements.</b>\n\n'
            f'{ce(E_MEDAL_RIBBON, "🧠")} 𝐃𝐈𝐑𝐄𝐂𝐓 𝐏𝐑𝐎𝐅𝐄𝐒𝐒𝐈𝐎𝐍𝐀𝐋 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄\n<b>Get personal attention on trading psychology, discipline & risk management.</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐄𝐗𝐂𝐋𝐔𝐒𝐈𝐕𝐄 𝐕𝐈𝐏 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐀𝐂𝐂𝐄𝐒𝐒\n<b>A private learning experience with direct communication and dedicated mentorship.</b>\n\n'
            f'{ce(E_FIRE, "🔥")} 𝐘𝐎𝐔𝐑 𝐒𝐄𝐒𝐒𝐈𝐎𝐍. 𝐘𝐎𝐔𝐑 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄. 𝐘𝐎𝐔𝐑 𝐋𝐄𝐀𝐑𝐍𝐈𝐍𝐆.\n\n'
            f'{ce(E_PIN_DOT, "👇")} 𝐂𝐋𝐈𝐂𝐊 𝐁𝐄𝐋𝐎𝐖 𝐓𝐎 𝐔𝐍𝐋𝐎𝐂𝐊 𝐕𝐈𝐏 𝐃𝐄𝐓𝐀𝐈𝐋𝐒 𝐎𝐑 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐅𝐎𝐑 𝐘𝐎𝐔𝐑 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐒𝐄𝐒𝐒𝐈𝐎𝐍:'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_choose"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐅𝐎𝐑 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐒𝐄𝐒𝐒𝐈𝐎𝐍", "primary", E_CHAT_BUBBLE, url=ADMIN_USERNAME)],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "loss_recovery":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SHIELD_BADGE, "💸")} 𝐋𝐎𝐒𝐒 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 & 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_SHIELD_BADGE, "💸")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Faced trading losses? Get dedicated one-to-one recovery guidance with M.K TRADER. Review previous trades, understand what went wrong & learn a more disciplined approach before making your next decision.</b>\n\n'
            f'{ce(E_WARN_TRIANGLE, "📉")} 𝐏𝐑𝐄𝐕𝐈𝐎𝐔𝐒 𝐋𝐎𝐒𝐒 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒\n<b>• Detailed review of previous trades and mistakes.</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘 𝐏𝐋𝐀𝐍𝐍𝐈𝐍𝐆\n<b>• Individual guidance to review your situation and plan your next steps responsibly.</b>\n\n'
            f'{ce(E_MEDAL_RIBBON, "🧠")} 𝐄𝐌𝐎𝐓𝐈𝐎𝐍𝐀𝐋 𝐂𝐎𝐍𝐓𝐑𝐎𝐋 & 𝐃𝐈𝐒𝐂𝐈𝐏𝐋𝐈𝐍𝐄\n<b>• Learn to avoid revenge trading and impulsive decisions.</b>\n\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} 𝐑𝐈𝐒𝐊 𝐌𝐀𝐍𝐀𝐆𝐄𝐌𝐄𝐍𝐓\n<b>• Understand risk limits and protect yourself from further unnecessary exposure.</b>\n\n'
            f'{ce(E_CROWN, "👤")} 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐕𝐈𝐏 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄\n<b>• Get one-to-one educational support and individual trade reviews.</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 — 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄\n\n'
            f'{ce(E_PIN_DOT, "👇")} 𝐂𝐋𝐈𝐂𝐊 𝐁𝐄𝐋𝐎𝐖 𝐓𝐎 𝐄𝐗𝐏𝐋𝐎𝐑𝐄 𝐕𝐈𝐏 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 𝐎𝐑 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐓𝐇𝐄 𝐎𝐖𝐍𝐄𝐑'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_choose"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "how_to_create":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SEND_PLANE, "🎩")} 𝐇𝐎𝐖 𝐓𝐎 𝐂𝐑𝐄𝐀𝐓𝐄 𝐀𝐍𝐃 𝐕𝐄𝐑𝐈𝐅𝐘 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓 {ce(E_SEND_PLANE, "🎩")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Follow these simple steps to activate your VIP access:</b>\n\n'
            f'1. {ce(E_CHECK_GREEN, "✅")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐀𝐂𝐂𝐎𝐔𝐍𝐓: <b>Register your new account using the secure link provided below.</b>\n\n'
            f'2. {ce(E_CHECK_GREEN, "✅")} 𝐂𝐎𝐌𝐏𝐋𝐄𝐓𝐄 𝐒𝐄𝐓𝐔𝐏: <b>Finish your profile setup and complete your KYC identity verification.</b>\n\n'
            f'3. {ce(E_CHECK_GREEN, "✅")} 𝐂𝐎𝐏𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃: <b>Go to your account dashboard and copy your official 8-digit Trader ID.</b>\n\n'
            f'4. {ce(E_CHECK_GREEN, "✅")} 𝐒𝐔𝐁𝐌𝐈𝐓 𝐅𝐎𝐑 𝐕𝐄𝐑𝐈𝐅𝐈𝐂𝐀𝐓𝐈𝐎𝐍: <b>Tap "𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃" below and submit your ID to the bot.</b>\n\n'
            f'5. {ce(E_DIAMOND, "💎")} 𝐔𝐍𝐋𝐎𝐂𝐊 𝐕𝐈𝐏 𝐀𝐂𝐂𝐄𝐒𝐒: <b>Once verified by the team, your full VIP membership will be activated automatically!</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐑𝐄𝐆𝐈𝐒𝐓𝐑𝐀𝐓𝐈𝐎𝐍 𝐋𝐈𝐍𝐊:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below to message support directly!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_choose"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "vip_joining":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆 & 𝐄𝐋𝐈𝐆𝐈𝐁𝐈𝐋𝐈𝐓𝐘 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_DIAMOND, "💎")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Unlock elite financial benefits with M.K VIP Membership:</b>\n\n'
            f'{ce(E_TARGET_RING, "🎯")} <b>24/7 Private High-Accuracy Signals Feed</b>\n'
            f'{ce(E_LIGHTNING, "🤖")} <b>Automated AI Trading Bot Full Access</b>\n'
            f'{ce(E_FOUR_STARS, "📈")} <b>Exclusive Compound Sessions & Mentorship</b>\n\n'
            f'{ce(E_PIN_DOT, "📌")} 𝐒𝐓𝐄𝐏-𝐁𝐘-𝐒𝐓𝐄𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆 𝐆𝐔𝐈𝐃𝐄:\n\n'
            f'1. {ce(E_CHECK_GREEN, "✅")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐀𝐂𝐂𝐎𝐔𝐍𝐓: <b>Register your new account using the secure link provided below.</b>\n\n'
            f'2. {ce(E_CHECK_GREEN, "✅")} 𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃: <b>Complete profile setup, then tap "𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃" below to submit your 8-digit ID.</b>\n\n'
            f'3. {ce(E_DIAMOND, "💎")} 𝐈𝐍𝐒𝐓𝐀𝐍𝐓 𝐀𝐂𝐂𝐄𝐒𝐒: <b>Get instant approval and unlock full VIP trading privileges!</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐑𝐄𝐆𝐈𝐒𝐓𝐑𝐀𝐓𝐈𝐎𝐍 𝐋𝐈𝐍𝐊:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below for direct assistance!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "success", E_CHECK_GREEN, callback_data="verify_id_vip"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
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
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below for direct assistance!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
                btn("𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "success", E_DIAMOND, callback_data="vip_joining"),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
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
            f'{ce(E_PIN_DOT, "📌")} 𝐒𝐓𝐄𝐏-𝐁𝐘-𝐒𝐓𝐄𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆 𝐆𝐔𝐈𝐃𝐄:\n\n'
            f'1. {ce(E_CHECK_GREEN, "✅")} 𝐂𝐑𝐄𝐀𝐓𝐄 𝐀𝐂𝐂𝐎𝐔𝐍𝐓: <b>Register your new account using the secure link provided below.</b>\n\n'
            f'2. {ce(E_CHECK_BLUE, "✅")} 𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃: <b>Complete profile setup, then tap "𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃" below to submit your 8-digit ID.</b>\n\n'
            f'3. {ce(E_DIAMOND, "💎")} 𝐈𝐍𝐒𝐓𝐀𝐍𝐓 𝐀𝐂𝐂𝐄𝐒𝐒: <b>Get instant approval and unlock full VIP trading privileges!</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐑𝐄𝐆𝐈𝐒𝐓𝐑𝐀𝐓𝐈𝐎𝐍 𝐋𝐈𝐍𝐊:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below for direct assistance!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "success", E_CHECK_GREEN, callback_data="verify_id_vip"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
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
            f'{ce(E_SHOOTING_STAR, "📊")} 𝐖𝐇𝐀𝐓 𝐘𝐎𝐔 𝐖𝐈𝐋𝐋 𝐆𝐄𝐓:\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Daily high-accuracy signal setups</b>\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Professional risk control protocols</b>\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Structured step-by-step compounding plan</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} <b>VIP access to private compounding group included</b>\n'
            f'{ce(E_FIRE, "🔥")} <b>Only serious traders should join this project</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "🌐")} 𝐇𝐎𝐖 𝐓𝐎 𝐉𝐎𝐈𝐍 𝐓𝐇𝐈𝐒 𝐏𝐑𝐎𝐉𝐄𝐂𝐓:\n\n'
            f'1. {ce(E_LINK_CHAIN, "🔗")} 𝐑𝐄𝐆𝐈𝐒𝐓𝐄𝐑 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'2. {ce(E_CHECK_GREEN, "✅")} 𝐃𝐄𝐏𝐎𝐒𝐈𝐓 & 𝐒𝐄𝐍𝐃 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃: <b>Tap the "𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃" button below!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_compound"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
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
            f'{ce(E_STOPWATCH, "⏱")} <b>Duration: 7 days</b>\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} <b>Screenshot proof of progress required</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} 𝐖𝐇𝐀𝐓 𝐘𝐎𝐔 𝐖𝐈𝐋𝐋 𝐆𝐄𝐓:\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Exclusive 7-day challenge signals</b>\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Direct account growth guidance</b>\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Private community support</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} <b>VIP access to private signals included</b>\n'
            f'{ce(E_FIRE, "🔥")} <b>Only serious traders should join this challenge</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "🌐")} 𝐇𝐎𝐖 𝐓𝐎 𝐉𝐎𝐈𝐍 𝐓𝐇𝐈𝐒 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓:\n\n'
            f'1. {ce(E_LINK_CHAIN, "🔗")} 𝐑𝐄𝐆𝐈𝐒𝐓𝐄𝐑 𝐘𝐎𝐔𝐑 𝐀𝐂𝐂𝐎𝐔𝐍𝐓:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'2. {ce(E_CHECK_GREEN, "✅")} 𝐃𝐄𝐏𝐎𝐒𝐈𝐓 $𝟑𝟎 & 𝐒𝐄𝐍𝐃 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃: <b>Tap the "𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃" button below!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_tournament"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "session_timings":
        tm_ico = ce(E_STOPWATCH, "🕒")
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_BEACON_RED, "🗓")} 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐃𝐀𝐈𝐋𝐘 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 𝐓𝐈𝐌𝐈𝐍𝐆𝐒 {ce(E_BEACON_RED, "🗓")}\n\n'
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
            f'{tm_ico} 𝐓𝐈𝐌𝐄: <b>11:00 PM</b>\n<b>• Late Night VIP Signal Blast & Account Support</b>\n\n'
            f'{ce(E_BEACON_RED, "🔔")} 𝐍𝐎𝐓𝐈𝐅𝐈𝐂𝐀𝐓𝐈𝐎𝐍 𝐀𝐋𝐄𝐑𝐓: <b>Turn on channel notifications to receive instant alerts before each session goes live!</b>\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below for direct support!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
                btn("𝐉𝐎𝐈𝐍 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "primary", E_TARGET_RING, url=CHANNEL_LINK),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "acc_deleting":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_WARN_TRIANGLE, "🗑️")} 𝐀𝐂𝐂𝐎𝐔𝐍𝐓 𝐃𝐄𝐋𝐄𝐓𝐈𝐎𝐍 & 𝐑𝐄𝐒𝐄𝐓 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_WARN_TRIANGLE, "🗑️")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Follow these secure steps to close or reset your trading account:</b>\n\n'
            f'1. {ce(E_CHECK_GREEN, "✅")} 𝐂𝐋𝐄𝐀𝐑 𝐁𝐀𝐋𝐀𝐍𝐂𝐄: <b>Check your active balance and clear all pending financial transactions.</b>\n\n'
            f'2. {ce(E_SHOOTING_STAR, "📊")} 𝐑𝐄𝐕𝐈𝐄𝐖 𝐃𝐀𝐓𝐀: <b>Note that closing your account will permanently reset your trading history.</b>\n\n'
            f'3. {ce(E_WARN_TRIANGLE, "❌")} 𝐃𝐄𝐋𝐄𝐓𝐄 𝐀𝐂𝐂𝐎𝐔𝐍𝐓: <b>Go to Profile Settings {ce(E_PIN_DOT, "➡️")} Delete Account, or contact official platform support if unavailable.</b>\n\n'
            f'{ce(E_WARN_TRIANGLE, "⚠️")} 𝐒𝐄𝐂𝐔𝐑𝐈𝐓𝐘 𝐖𝐀𝐑𝐍𝐈𝐍𝐆: <b>Never share your passwords or verification codes with anyone under any circumstances!</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐑𝐄𝐆𝐈𝐒𝐓𝐑𝐀𝐓𝐈𝐎𝐍 𝐋𝐈𝐍𝐊:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below for direct assistance!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_choose"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐇𝐎𝐖 𝐓𝐎 𝐉𝐎𝐈𝐍 𝐕𝐈𝐏", "primary", E_DIAMOND, callback_data="vip_joining")],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "acc_creation_guidance":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_SHOOTING_STAR, "📖")} 𝐀𝐂𝐂𝐎𝐔𝐍𝐓 𝐂𝐑𝐄𝐀𝐓𝐈𝐎𝐍 𝐖𝐀𝐋𝐊𝐓𝐇𝐑𝐎𝐔𝐆𝐇 {ce(E_SHOOTING_STAR, "📖")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Follow this detailed guide to ensure seamless identity verification:</b>\n\n'
            f'1. {ce(E_CHECK_GREEN, "✅")} 𝐀𝐂𝐂𝐄𝐒𝐒 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐏𝐎𝐑𝐓𝐀𝐋: <b>Open the official registration page using the secure link provided below.</b>\n\n'
            f'2. {ce(E_CHECK_GREEN, "✅")} 𝐄𝐍𝐓𝐄𝐑 𝐀𝐂𝐂𝐔𝐑𝐀𝐓𝐄 𝐃𝐄𝐓𝐀𝐈𝐋𝐒: <b>Input your real details matching your legal government ID to prevent verification issues.</b>\n\n'
            f'3. {ce(E_CHECK_GREEN, "✅")} 𝐒𝐀𝐕𝐄 𝐘𝐎𝐔𝐑 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃: <b>Complete your profile confirmation and copy your unique 8-digit Trader ID.</b>\n\n'
            f'4. {ce(E_CHECK_GREEN, "✅")} 𝐒𝐔𝐁𝐌𝐈𝐓 𝐅𝐎𝐑 𝐕𝐄𝐑𝐈𝐅𝐈𝐂𝐀𝐓𝐈𝐎𝐍: <b>Tap the "𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃" below and send your ID directly into the bot.</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐑𝐄𝐆𝐈𝐒𝐓𝐑𝐀𝐓𝐈𝐎𝐍 𝐋𝐈𝐍𝐊:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below for direct assistance!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_choose"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "trading_guidance":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_MIC_STAGE, "📚")} 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐄𝐃𝐔𝐂𝐀𝐓𝐈𝐎𝐍 & 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 𝐇𝐔𝐁 {ce(E_MIC_STAGE, "📚")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Master the fundamentals of digital trading with professional insights:</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} 𝐌𝐀𝐑𝐊𝐄𝐓 𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒 & 𝐎𝐓𝐂 𝐒𝐈𝐆𝐍𝐀𝐋𝐒: <b>Master candlestick patterns, market trends, support/resistance, and live OTC setups.</b>\n\n'
            f'{ce(E_SHIELD_BLUE, "🛡️")} 𝐑𝐈𝐒𝐊 𝐌𝐀𝐍𝐀𝐆𝐄𝐌𝐄𝐍𝐓 & 𝐋𝐎𝐒𝐒 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘: <b>Apply strict capital protection rules, loss recovery strategies, and emotional discipline.</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} 𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆 & 𝐄𝐋𝐈𝐓𝐄 𝐀𝐂𝐂𝐄𝐒𝐒: <b>Unlock 24/7 high-accuracy signals, automated AI bot access, and exclusive trading setups.</b>\n\n'
            f'{ce(E_CROWN, "👤")} 𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 & 𝐌𝐄𝐍𝐓𝐎𝐑𝐒𝐇𝐈𝐏: <b>Get private 1-on-1 guidance, customized session planning, and direct account support.</b>\n\n'
            f'{ce(E_CHECK_GREEN, "💡")} 𝐃𝐄𝐌𝐎 𝐏𝐑𝐀𝐂𝐓𝐈𝐂𝐄 & 𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐓𝐑𝐀𝐏𝐒: <b>Refine strategies safely while avoiding revenge trading, greed, and market pitfalls.</b>\n\n'
            f'{ce(E_STOPWATCH, "🔮")} 𝐅𝐔𝐓𝐔𝐑𝐄 𝐋𝐈𝐒𝐓 & 𝐀𝐃𝐕𝐀𝐍𝐂𝐄𝐃 𝐓𝐎𝐎𝐋𝐒: <b>Explore market session timings, OTC asset directories, and technical expiry strategies.</b>\n\n'
            f'{ce(E_PIN_DOT, "👇")} 𝐒𝐄𝐋𝐄𝐂𝐓 𝐀𝐍𝐘 𝐎𝐏𝐓𝐈𝐎𝐍 𝐅𝐑𝐎𝐌 𝐓𝐇𝐄 𝐌𝐄𝐍𝐔 𝐁𝐄𝐋𝐎𝐖:'
        )
        kb = InlineKeyboardMarkup([
            [
                btn("𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "success", E_DIAMOND, callback_data="vip_joining"),
                btn("𝐏𝐄𝐑𝐒𝐎𝐍𝐀𝐋 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒", "primary", E_CROWN, callback_data="personal_sessions"),
            ],
            [
                btn("𝐋𝐎𝐒𝐒 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘", "danger", E_SHIELD_BADGE, callback_data="loss_recovery"),
                btn("𝐎𝐓𝐂 𝐒𝐈𝐆𝐍𝐀𝐋𝐒", "primary", E_FIRE, callback_data="otc_live"),
            ],
            [
                btn("𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒", "success", E_FOUR_STARS, callback_data="analysis_signals"),
                btn("𝐅𝐔𝐓𝐔𝐑𝐄", "primary", E_STOPWATCH, callback_data="future_signals"),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "tournament_joining":
        resp_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{ce(E_TROPHY_CUP, "🏆")} 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓 𝐉𝐎𝐈𝐍𝐈𝐍𝐆 & 𝐏𝐑𝐈𝐙𝐄𝐒 𝐆𝐔𝐈𝐃𝐀𝐍𝐂𝐄 {ce(E_TROPHY_CUP, "🏆")}\n\n'
            f'{ce(E_FOUR_STARS, "✨")} <b>Participate in official platform trading tournaments to win massive cash prizes:</b>\n\n'
            f'{ce(E_CHECK_GREEN, "✅")} 𝐄𝐋𝐈𝐆𝐈𝐁𝐈𝐋𝐈𝐓𝐘 & 𝐑𝐄𝐆𝐈𝐒𝐓𝐑𝐀𝐓𝐈𝐎𝐍: <b>Check requirements and register your account via our official broker link.</b>\n\n'
            f'{ce(E_SHOOTING_STAR, "📊")} 𝐒𝐓𝐑𝐀𝐓𝐄𝐆𝐘 & 𝐀𝐃𝐌𝐈𝐍 𝐒𝐔𝐏𝐏𝐎𝐑𝐓: <b>Get direct guidance, specialized tournament setups, and competition tips.</b>\n\n'
            f'{ce(E_MEDAL_RIBBON, "🏆")} 𝐂𝐀𝐒𝐇 𝐏𝐑𝐈𝐙𝐄 𝐏𝐎𝐎𝐋: <b>Compete on leaderboards and secure top positions for exclusive reward distribution.</b>\n\n'
            f'{ce(E_LINK_CHAIN, "🔗")} 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐑𝐄𝐆𝐈𝐒𝐓𝐑𝐀𝐓𝐈𝐎𝐍 𝐋𝐈𝐍𝐊:\n{QUOTEX_LINK} {ce(E_SHOOTING_STAR, "🌐")}\n\n'
            f'{ce(E_CHAT_BUBBLE, "💬")} 𝐍𝐄𝐄𝐃 𝐇𝐄𝐋𝐏? <b>Tap the "𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑" button below for direct assistance!</b> {ce(E_CHECK_GREEN, "✅")}'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
            [
                btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_tournament"),
                btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
            ],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(resp_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data in ["signal_win", "signal_loss"]:
        if data == "signal_win":
            get_next_count(WIN_COUNTER_KEY)
            result_title = f'{ce(E_TROPHY_CUP, "🎉")} 𝐂𝐎𝐍𝐆𝐑𝐀𝐓𝐔𝐋𝐀𝐓𝐈𝐎𝐍𝐒! 𝐏𝐑𝐎𝐅𝐈𝐓 𝐑𝐄𝐂𝐎𝐑𝐃𝐄𝐃 (𝐖𝐈𝐍 {ce(E_CHECK_GREEN, "🏆")})'
        else:
            get_next_count(LOSS_COUNTER_KEY)
            result_title = f'{ce(E_WARN_TRIANGLE, "⚠️")} 𝐋𝐎𝐒𝐒 𝐑𝐄𝐂𝐎𝐕𝐄𝐑𝐘 𝐍𝐄𝐄𝐃𝐄𝐃 - 𝐑𝐄𝐂𝐎𝐕𝐄𝐑 𝐈𝐍 𝐍𝐄𝐗𝐓 𝐒𝐄𝐒𝐒𝐈𝐎𝐍'

        acc = get_accuracy_summary()
        feedback_text = (
            f'{ce(E_CROWN, "👑")} {html.escape(str(BOT_NAME))} {ce(E_CROWN, "👑")}\n\n'
            f'{result_title}\n\n'
            f'{ce(E_CHECK_GREEN, "✅")} 𝐅𝐄𝐄𝐃𝐁𝐀𝐂𝐊 𝐑𝐄𝐂𝐄𝐈𝐕𝐄𝐃 𝐒𝐔𝐂𝐂𝐄𝐒𝐒𝐅𝐔𝐋𝐋𝐘!\n'
            f'<b>Updated Accuracy:</b> <b>{acc["win_rate"]}% ({acc["wins"]}W / {acc["losses"]}L)</b>\n'
            f'<b>Thank you for helping us track signal accuracy and improve community performance.</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.edit_message_text(feedback_text, chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)

    elif data == "back_home":
        welcome_text = build_welcome_message(user_display)
        await context.bot.edit_message_text(welcome_text, chat_id=chat_id, message_id=message_id, reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)

    elif data == "back_home_delete":
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
        except Exception as e:
            logging.error(f"Delete message error: {e}")


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)

        try:
            json_data = json.loads(post_data.decode('utf-8'))

            async def process():
                application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

                application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, global_text_handler))
                application.add_handler(ChatJoinRequestHandler(handle_join_request))
                application.add_handler(CommandHandler("start", start_command))
                application.add_handler(CommandHandler("profile", profile_command))
                application.add_handler(CommandHandler("reset_blocked", reset_blocked_command))
                application.add_handler(CommandHandler("set_hook", set_hook_command))
                application.add_handler(CommandHandler("channel", channel_command))
                application.add_handler(CommandHandler("signals", signals_command))
                application.add_handler(CommandHandler("vip", vip_command))
                application.add_handler(CommandHandler("contact", contact_command))
                application.add_handler(CommandHandler("calc", calc_command))
                application.add_handler(CommandHandler("approve", approve_command))
                application.add_handler(CommandHandler("reject", reject_command))
                application.add_handler(CommandHandler("session_alert", session_alert_command))
                application.add_handler(CommandHandler("stats", stats_command))
                application.add_handler(CommandHandler("broadcast", broadcast_command))
                application.add_handler(CommandHandler("send_btn", send_btn_command))
                application.add_handler(CallbackQueryHandler(verify_id_choose_handler, pattern="^verify_id_choose$"))
                application.add_handler(CallbackQueryHandler(verify_id_start_handler, pattern="^verify_id_(vip|compound|tournament|all)$"))
                application.add_handler(CallbackQueryHandler(button_callback_handler))
                application.add_handler(
                    MessageHandler(
                        filters.UpdateType.CHANNEL_POST | filters.UpdateType.EDITED_CHANNEL_POST,
                        forward_channel_posts
                    )
                )

                async with application:
                    await sync_menu_commands(application)
                    await application.process_update(
                        Update.de_json(json_data, application.bot)
                    )

            asyncio.run(process())

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'OK')
        except Exception as e:
            logging.error(f"Webhook error: {e}")
            self.send_response(500)
            self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()

        self.wfile.write(f"{BOT_NAME} Data Log Bot is active on Vercel!".encode('utf-8'))
