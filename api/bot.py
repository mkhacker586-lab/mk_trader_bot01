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
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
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
# ⚙ ADMIN & BOT SETTINGS (M.K TRADER BOT 01):
# ==========================================
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "8675031763:AAEsL37hYCs0hMcRdbKzMtqgzyK0AIU6_Bw").strip()
BRAND_NAME = "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑"
BOT_NAME = "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓"
BOT_USERNAME = "@MK_TRADER01_BOT"
BOT_1_START = "https://t.me/MK_TRADER01_BOT?start=join_sync"
BOT_2_START = "https://t.me/MK_TRADER_OFFICIAL_BOT?start=join_sync"
BOT_START_URL = BOT_1_START
BOT_KEY_PREFIX = os.environ.get("BOT_KEY_PREFIX", "mk_trader01_bot").strip()
SHARED_KEY_PREFIX = os.environ.get("SHARED_KEY_PREFIX", "mk_shared_all_bots").strip()
WEBHOOK_URL = _clean_webhook_url(os.environ.get("WEBHOOK_URL", "https://mk-trader-bot01.vercel.app/api/bot"))
LOG_CHANNEL_ID = _env_int("LOG_CHANNEL_ID", -1003724080321)
VERIFY_CHANNEL_ID = _env_int("VERIFY_CHANNEL_ID", -1003873965542)

# Broadcast Channels (4-mode support)
BROADCAST_CHANNEL_PLAIN_ID = _env_int("BROADCAST_CHANNEL_PLAIN_ID", -1003770321016)
BROADCAST_CHANNEL_FIXED_ID = _env_int("BROADCAST_CHANNEL_FIXED_ID", -1005894897239)
BROADCAST_CHANNEL_ASK_ID = _env_int("BROADCAST_CHANNEL_ASK_ID", -1005775616527)
BROADCAST_CHANNEL_ID = _env_int("BROADCAST_CHANNEL_ID", BROADCAST_CHANNEL_PLAIN_ID)

CHANNEL_LINK = "https://t.me/+Tn5svHBaxFpiMzc8"
QUOTEX_LINK = "https://broker-qx.pro/?lid=2428520"
ADMIN_USERNAME = "https://t.me/MK_TRADER586"
ADMIN_USER_ID = _env_int("ADMIN_USER_ID", 7588675873)
OTHER_BOT_LINK = BOT_2_START
PHOTO_URL = "https://i.postimg.cc/4nRdvZ79/file-00000000f56082118b205bedf79869e1.png"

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

UPSTASH_REDIS_REST_URL = _clean_webhook_url(os.environ.get("UPSTASH_REDIS_REST_URL", "")).rstrip("/")
UPSTASH_REDIS_REST_TOKEN = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "").strip().strip('"').strip("'")
LAST_REDIS_ERROR = ""
MENU_COMMANDS_SYNCED = False
# ==========================================

E_CHECK_BLUE = "5208727996315220567"
E_LIGHTNING_RED = "5224607267797606837"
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

# Shared cross-bot DB keys + Per-bot keys
SHARED_USERS_SET_KEY = f"{SHARED_KEY_PREFIX}:users_set"
SHARED_USERS_META_HASH_KEY = f"{SHARED_KEY_PREFIX}:users_meta"
SHARED_BLOCKED_SET_KEY = f"{SHARED_KEY_PREFIX}:blocked_users_set"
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

JOIN_COUNTER_FILE = f"/tmp/join_counter_{BOT_KEY_PREFIX}.txt"
START_COUNTER_FILE = f"/tmp/start_counter_{BOT_KEY_PREFIX}.txt"
USERS_DB_FILE = f"/tmp/users_db_{SHARED_KEY_PREFIX}.json"
BLOCKED_DB_FILE = f"/tmp/blocked_db_{SHARED_KEY_PREFIX}.json"
WIN_COUNTER_FILE = f"/tmp/win_counter_{BOT_KEY_PREFIX}.txt"
LOSS_COUNTER_FILE = f"/tmp/loss_counter_{BOT_KEY_PREFIX}.txt"
ALERTS_OFF_FILE = f"/tmp/alerts_off_{BOT_KEY_PREFIX}.json"
VERIFIED_USERS_FILE = f"/tmp/verified_traders_{BOT_KEY_PREFIX}.json"
PERIOD_COUNTS_FILE = f"/tmp/period_counts_{BOT_KEY_PREFIX}.json"
PENDING_BCAST_FILE = f"/tmp/pending_bcast_{BOT_KEY_PREFIX}.json"
USER_SIG_USAGE_FILE = f"/tmp/user_sig_usage_{BOT_KEY_PREFIX}.json"

OTC_ASSETS = [
    "USD/PHP (OTC)", "GBP/USD (OTC)", "USD/BDT (OTC)", "AUD/CAD (OTC)",
    "EUR/USD (OTC)", "USD/JPY (OTC)", "NZD/USD (OTC)",
]
LIVE_ASSETS = [
    "EUR/USD (Live Market)", "GBP/USD (Live Market)", "EUR/JPY (Live Market)",
    "USD/CHF (Live Market)", "AUD/USD (Live Market)", "EUR/GBP (Live Market)",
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
    payload = json.dumps(args).encode("utf-8")
    req = urllib.request.Request(
        UPSTASH_REDIS_REST_URL,
        data=payload,
        headers={"Authorization": f"Bearer {UPSTASH_REDIS_REST_TOKEN}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict) and data.get("error"):
                LAST_REDIS_ERROR = str(data["error"])
                return None
            LAST_REDIS_ERROR = ""
            return data.get("result") if isinstance(data, dict) else data
    except Exception as e:
        LAST_REDIS_ERROR = str(e)
        return None


def redis_pipeline(commands: list):
    global LAST_REDIS_ERROR
    if not redis_enabled():
        LAST_REDIS_ERROR = "Set UPSTASH_REDIS_REST_URL & UPSTASH_REDIS_REST_TOKEN in Vercel Env Vars"
        return None
    payload = json.dumps(commands).encode("utf-8")
    req = urllib.request.Request(
        f"{UPSTASH_REDIS_REST_URL}/pipeline",
        data=payload,
        headers={"Authorization": f"Bearer {UPSTASH_REDIS_REST_TOKEN}", "Content-Type": "application/json"},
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
    return btn(text, style, emoji_id, url=url)


def build_pending_join_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [cbtn("𝐒𝐓𝐀𝐑𝐓 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓", "success", E_ROCKET_BLAST, BOT_1_START)],
        [cbtn("𝐒𝐓𝐀𝐑𝐓 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓", "primary", E_CROWN, BOT_2_START)],
        [cbtn("𝐉𝐎𝐈𝐍 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "danger", E_DIAMOND, CHANNEL_LINK)],
        [btn("𝐎𝐏𝐄𝐍 𝐁𝐎𝐓 𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃", "success", E_FOUR_STARS, callback_data="pending_open_dashboard")],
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
    except Exception:
        pass
    return 0


def _write_local_int(file_path: str, val: int):
    try:
        with open(file_path, "w") as f:
            f.write(str(int(val)))
    except Exception:
        pass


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
        res = redis_pipeline([["INCR", life_key], ["INCR", month_key], ["INCR", day_key]])
        if isinstance(res, list) and len(res) == 3 and all(x is not None for x in res):
            return {
                "lifetime": int(res[0]), "monthly": int(res[1]), "daily": int(res[2]),
                "day_str": day_str, "month_str": month_str,
            }

    p = _read_local_period_dict()
    p[life_key] = int(p.get(life_key, 0)) + 1
    p[month_key] = int(p.get(month_key, 0)) + 1
    p[day_key] = int(p.get(day_key, 0)) + 1
    _write_local_period_dict(p)
    return {
        "lifetime": p[life_key], "monthly": p[month_key], "daily": p[day_key],
        "day_str": day_str, "month_str": month_str,
    }


def get_blocked_users() -> set:
    blocked = _read_local_set(BLOCKED_DB_FILE)
    if redis_enabled():
        res = redis_pipeline([["SMEMBERS", SHARED_BLOCKED_SET_KEY], ["SMEMBERS", BLOCKED_USERS_SET_KEY]])
        if isinstance(res, list):
            for bucket in res:
                if isinstance(bucket, list):
                    for x in bucket:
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
        redis_pipeline([
            ["SADD", SHARED_BLOCKED_SET_KEY, str(int(uid))],
            ["SADD", BLOCKED_USERS_SET_KEY, str(int(uid))],
        ])


def reset_blocked_users() -> int:
    blocked = get_blocked_users()
    count = len(blocked)
    _write_local_set(BLOCKED_DB_FILE, set())
    if redis_enabled():
        redis_pipeline([["DEL", SHARED_BLOCKED_SET_KEY], ["DEL", BLOCKED_USERS_SET_KEY]])
    return count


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
            ["SREM", SHARED_BLOCKED_SET_KEY, str(uid)],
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
            cmds.append(["HSET", SHARED_USERS_META_HASH_KEY, str(uid), meta_obj])

        redis_pipeline(cmds)


def get_all_users() -> set:
    users = _read_local_users()
    if redis_enabled():
        res = redis_pipeline([["SMEMBERS", SHARED_USERS_SET_KEY], ["SMEMBERS", USERS_SET_KEY]])
        if isinstance(res, list):
            for bucket in res:
                if isinstance(bucket, list):
                    for item in bucket:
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


def get_full_activity_stats() -> dict:
    now_pkt = get_pkt_now()
    day_str = now_pkt.strftime("%Y-%m-%d")
    month_str = now_pkt.strftime("%Y-%m")

    keys = [
        START_COUNTER_KEY, f"{BOT_KEY_PREFIX}:start_monthly:{month_str}", f"{BOT_KEY_PREFIX}:start_daily:{day_str}",
        JOIN_COUNTER_KEY, f"{BOT_KEY_PREFIX}:join_monthly:{month_str}", f"{BOT_KEY_PREFIX}:join_daily:{day_str}",
        WIN_COUNTER_KEY, LOSS_COUNTER_KEY, CHANNEL_POST_COUNTER_KEY,
    ]

    if redis_enabled():
        res = redis_pipeline([["GET", k] for k in keys] + [
            ["SCARD", SHARED_USERS_SET_KEY], ["SCARD", START_USERS_SET_KEY],
            ["SCARD", JOIN_USERS_SET_KEY], ["SCARD", ALERTS_OPT_OUT_KEY],
            ["SCARD", SHARED_BLOCKED_SET_KEY],
        ])
        if isinstance(res, list) and len(res) == len(keys) + 5:
            vals = [int(x) if (x is not None and str(x).strip().isdigit()) else 0 for x in res]
            total_u = max(vals[9], len(_read_local_users()))
            wins, losses = vals[6], vals[7]
            win_rate = round((wins / (wins + losses)) * 100, 1) if (wins + losses) > 0 else 88.5
            return {
                "day_str": day_str, "month_str": month_str, "total_users": total_u,
                "blocked_users": vals[13], "start_unique_users": vals[10], "join_unique_users": vals[11],
                "alerts_active_users": max(0, total_u - vals[12]),
                "start_lifetime": vals[0], "start_monthly": vals[1], "start_daily": vals[2],
                "join_lifetime": vals[3], "join_monthly": vals[4], "join_daily": vals[5],
                "wins": wins, "losses": losses, "win_rate": win_rate, "channel_posts_sent": vals[8],
            }

    p = _read_local_period_dict()
    local_u = _read_local_users()
    wins = _read_local_int(WIN_COUNTER_FILE)
    losses = _read_local_int(LOSS_COUNTER_FILE)
    win_rate = round((wins / (wins + losses)) * 100, 1) if (wins + losses) > 0 else 88.5
    return {
        "day_str": day_str, "month_str": month_str, "total_users": len(local_u),
        "blocked_users": len(get_blocked_users()), "start_unique_users": 0, "join_unique_users": 0,
        "alerts_active_users": len(local_u),
        "start_lifetime": int(p.get(START_COUNTER_KEY, _read_local_int(START_COUNTER_FILE))),
        "start_monthly": int(p.get(f"{BOT_KEY_PREFIX}:start_monthly:{month_str}", 0)),
        "start_daily": int(p.get(f"{BOT_KEY_PREFIX}:start_daily:{day_str}", 0)),
        "join_lifetime": int(p.get(JOIN_COUNTER_KEY, _read_local_int(JOIN_COUNTER_FILE))),
        "join_monthly": int(p.get(f"{BOT_KEY_PREFIX}:join_monthly:{month_str}", 0)),
        "join_daily": int(p.get(f"{BOT_KEY_PREFIX}:join_daily:{day_str}", 0)),
        "wins": wins, "losses": losses, "win_rate": win_rate, "channel_posts_sent": 0,
    }


def _stats_refresh_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[btn("𝐑𝐄𝐅𝐑𝐄𝐒𝐇 𝐒𝐓𝐀𝐓𝐒", "primary", E_SWIRL_BLUE, callback_data="admin_refresh_stats")]])


def build_stats_message(st: dict) -> str:
    redis_ok = redis_enabled()
    storage_mode = "Upstash Redis (Shared Permanent)" if redis_ok else "Temporary (/tmp)"
    err_line = f'\n{ce(E_WARN_TRIANGLE, "⚠️")} <b>Error:</b> <code>{html.escape(LAST_REDIS_ERROR)}</code>' if LAST_REDIS_ERROR else ""
    day_fmt = to_bold_serif(f"{st['day_str']} PKT")
    month_fmt = to_bold_serif(st["month_str"])

    return (
        f'{ce(E_SHOOTING_STAR, "📊")} 𝐁𝐎𝐓 𝐒𝐓𝐀𝐓𝐈𝐒𝐓𝐈𝐂𝐒 & 𝐀𝐍𝐀𝐋𝐘𝐓𝐈𝐂𝐒 {ce(E_SHOOTING_STAR, "📊")}\n\n'
        f'{ce(E_DIAMOND, "💎")} 𝐏𝐄𝐑𝐌𝐀𝐍𝐄𝐍𝐓 𝐃𝐀𝐓𝐀𝐁𝐀𝐒𝐄\n'
        f'{ce(E_PEOPLE_GROUP, "👥")} <b>Saved Users (Shared):</b> <code>{st["total_users"]}</code>\n'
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
            return {"otc": int(res[0] or 0), "live": int(res[1] or 0), "future": int(res[2] or 0)}
    data = _read_local_json(USER_SIG_USAGE_FILE, {})
    u = data.get(uid_str, {})
    return {"otc": int(u.get("otc", 0)), "live": int(u.get("live", 0)), "future": int(u.get("future", 0))}


def set_trader_record(user_id: int, status: str, access_key: str = None):
    uid_str = str(int(user_id))
    existing_key = access_key
    raw_existing = redis_cmd(["HGET", VERIFIED_USERS_HASH_KEY, uid_str]) if redis_enabled() else _read_local_json(VERIFIED_USERS_FILE, {}).get(uid_str)
    if not existing_key and raw_existing:
        try:
            prev = json.loads(raw_existing) if isinstance(raw_existing, str) else raw_existing
            existing_key = prev.get("access_key")
        except Exception:
            existing_key = None

    payload = json.dumps({"status": status, "access_key": existing_key or "vip", "updated_at": datetime.datetime.utcnow().isoformat()})
    if redis_enabled():
        redis_cmd(["HSET", VERIFIED_USERS_HASH_KEY, uid_str, payload])
        return
    data = _read_local_json(VERIFIED_USERS_FILE, {})
    data[uid_str] = payload
    _write_local_json(VERIFIED_USERS_FILE, data)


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
    return int(user_id) not in _read_local_set(ALERTS_OFF_FILE)


def toggle_user_alerts(user_id: int) -> bool:
    new_on = not is_alerts_enabled(user_id)
    uid_str = str(int(user_id))
    if redis_enabled():
        redis_cmd(["SREM" if new_on else "SADD", ALERTS_OPT_OUT_KEY, uid_str])
        return new_on
    s = _read_local_set(ALERTS_OFF_FILE)
    s.discard(int(user_id)) if new_on else s.add(int(user_id))
    _write_local_set(ALERTS_OFF_FILE, s)
    return new_on


def get_accuracy_summary() -> dict:
    wins = get_current_count(WIN_COUNTER_KEY)
    losses = get_current_count(LOSS_COUNTER_KEY)
    total = wins + losses
    return {"wins": wins, "losses": losses, "total": total, "win_rate": round((wins / total) * 100, 1) if total > 0 else 88.5}


def save_pending_draft(draft_id: str, draft_data: dict):
    raw = json.dumps(draft_data)
    if redis_enabled():
        redis_pipeline([["HSET", PENDING_BCAST_HASH_KEY, draft_id, raw], ["SET", ADMIN_ACTIVE_DRAFT_KEY, draft_id]])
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
    return str(draft_id), store.get("drafts", {}).get(str(draft_id))


def delete_pending_draft(draft_id: str):
    if redis_enabled():
        redis_pipeline([["HDEL", PENDING_BCAST_HASH_KEY, str(draft_id)], ["DEL", ADMIN_ACTIVE_DRAFT_KEY]])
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
    clean_plain = plain_text.strip() if has_plain_text else html.unescape(re.sub(r"<[^>]+>", "", fallback_text or "")).strip()

    for uid in targets:
        sent_ok = False
        for attempt in range(2):
            try:
                if photo_file_id:
                    caption_val = fallback_text if has_html_text else (clean_plain or None)
                    try:
                        await context.bot.send_photo(
                            chat_id=uid, photo=photo_file_id, caption=caption_val or None,
                            reply_markup=reply_markup, parse_mode="HTML" if (caption_val and has_html_text) else None,
                        )
                    except Exception:
                        await context.bot.copy_message(chat_id=uid, from_chat_id=from_chat_id, message_id=message_id, reply_markup=reply_markup)
                elif sticker_file_id:
                    await context.bot.copy_message(chat_id=uid, from_chat_id=from_chat_id, message_id=message_id)
                elif has_html_text or clean_plain:
                    txt = fallback_text if has_html_text else clean_plain
                    try:
                        await context.bot.send_message(
                            chat_id=uid, text=txt, reply_markup=reply_markup,
                            parse_mode="HTML" if has_html_text else None, disable_web_page_preview=True,
                        )
                    except Exception:
                        try:
                            await context.bot.send_message(chat_id=uid, text=clean_plain or txt, reply_markup=reply_markup, disable_web_page_preview=True)
                        except Exception:
                            await context.bot.copy_message(chat_id=uid, from_chat_id=from_chat_id, message_id=message_id, reply_markup=reply_markup)
                else:
                    await context.bot.copy_message(chat_id=uid, from_chat_id=from_chat_id, message_id=message_id, reply_markup=reply_markup)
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
            BotCommand("calc", "💲 𝟑-𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃 𝐂𝐀𝐋𝐂"),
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

    asset = random.choice(LIVE_ASSETS if mode == "analysis" else OTC_ASSETS)
    direction_code = random.choice(["CALL", "PUT"])
    reason = (
        "Strong support floor bounce + bullish engulfing candle + RSI(7) rising from 28"
        if direction_code == "CALL"
        else "Strong resistance ceiling rejection + shooting star wick + RSI(7) cooling from 74"
    )
    confidence = min(94, max(86, base_conf + random.randint(-1, 3)))
    entry_str = (pkt_now + datetime.timedelta(minutes=1)).replace(second=0, microsecond=0).strftime("%I:%M %p")
    return {
        "asset": asset,
        "direction_code": direction_code,
        "dir_label": "CALL (BUY)" if direction_code == "CALL" else "PUT (SELL)",
        "dir_icon": ce(E_UP_TREND, "📈") if direction_code == "CALL" else ce(E_DOWN_TREND, "📉"),
        "badge_icon": ce(E_CHECK_GREEN, "✅") if direction_code == "CALL" else ce(E_WARN_TRIANGLE, "⚠️"),
        "entry_str": entry_str,
        "confidence": confidence,
        "session_tag": session_tag,
        "reason": reason,
    }


def get_user_display_name(update: Update) -> str:
    user = update.effective_user if update and update.effective_user else getattr(update.chat_join_request, 'from_user', None)
    if user:
        full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()
        return full_name or (f"@{user.username}" if user.username else BRAND_NAME)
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

        channel_name = "N/A"
        if update.chat_join_request:
            channel_name = update.chat_join_request.chat.title or "Unknown Channel"
        elif update.effective_chat and update.effective_chat.type in ['group', 'supergroup', 'channel']:
            channel_name = update.effective_chat.title or "Unknown Channel"

        label_title = "𝐑𝐞𝐪𝐮𝐞𝐬𝐭𝐬" if is_join else "𝐒𝐭𝐚𝐫𝐭𝐬"
        current_time = get_pkt_now().strftime("%d %b %Y, %I:%M %p")
        username = f"@{user.username}" if user.username else "No Username"
        full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "Trader"

        log_msg = (
            f'{ce(E_FOUR_STARS, "⭐")} 𝐍𝐄𝐖 𝐔𝐒𝐄𝐑 𝐃𝐀𝐓𝐀 𝐂𝐀𝐏𝐓𝐔𝐑𝐄𝐃 {ce(E_FOUR_STARS, "⭐")}\n'
            f'━━━━━━•❅•°•❈•°•❅•━━━━━━\n'
            f'{ce(E_BOT_ICON, "🤖")} 𝐁𝐨𝐭 𝐍𝐚𝐦𝐞: {html.escape(str(BOT_NAME))}\n'
            f'{ce(E_CROWN, "👑")} 𝐁𝐫𝐚𝐧𝐝: {html.escape(str(BRAND_NAME))}\n'
            f'{ce(E_LOCK_BLUE, "🆔")} 𝐔𝐬𝐞𝐫 𝐈𝐃: <code>{user.id}</code>\n'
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
            [btn("💬 𝐂𝐇𝐀𝐓 𝐖𝐈𝐓𝐇 𝐔𝐒𝐄𝐑", "primary", E_CHAT_BUBBLE, url=f"tg://user?id={user.id}")],
            [btn("🤖 𝐎𝐏𝐄𝐍 𝐓𝐇𝐄 𝐁𝐎𝐓", "success", E_BOT_ICON, url=BOT_1_START)],
        ])
        try:
            photos = await context.bot.get_user_profile_photos(user_id=user.id, limit=1)
            if photos.total_count > 0:
                await context.bot.send_photo(chat_id=LOG_CHANNEL_ID, photo=photos.photos[0][-1].file_id, caption=log_msg, reply_markup=log_kb, parse_mode="HTML")
            else:
                await context.bot.send_message(chat_id=LOG_CHANNEL_ID, text=log_msg + '\n\n⚠️ 𝐔𝐒𝐄𝐑 𝐇𝐀𝐒 𝐍𝐎 𝐏𝐑𝐎𝐅𝐈𝐋𝐄 𝐏𝐇𝐎𝐓𝐎 ☠️', reply_markup=log_kb, parse_mode="HTML")
        except Exception:
            await context.bot.send_message(chat_id=LOG_CHANNEL_ID, text=log_msg, reply_markup=log_kb, parse_mode="HTML")
    except Exception as e:
        logging.error(f"Log error: {e}")


def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [btn("𝐌𝐘 𝐏𝐑𝐎𝐅𝐈𝐋𝐄", "danger", E_CROWN, callback_data="my_profile"), btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "success", E_CHECK_GREEN, callback_data="verify_id_choose")],
        [btn("𝐎𝐓𝐂 𝐋𝐢𝐯𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_BTN_OTC_BARS, callback_data="otc_live"), btn("𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "success", E_FOUR_STARS, callback_data="analysis_signals")],
        [btn("𝐅𝐮𝐭𝐮𝐫𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_STOPWATCH, callback_data="future_signals"), btn("𝐅𝐮𝐭𝐮𝐫𝐞 𝐋𝐢𝐬𝐭", "primary", E_TARGET_RING, callback_data="future_list")],
        [btn("𝐏𝐞𝐫𝐬𝐨𝐧𝐚𝐥 𝐒𝐞𝐬𝐬𝐢𝐨𝐧𝐬", "primary", E_CROWN, callback_data="personal_sessions"), btn("𝐋𝐨𝐬𝐬 𝐑𝐞𝐜𝐨𝐯𝐞𝐫𝐲 𝐒𝐞𝐬𝐬𝐢𝐨𝐧𝐬", "danger", E_SHIELD_BADGE, callback_data="loss_recovery")],
        [btn("𝐇𝐨𝐰 𝐓𝐨 𝐂𝐑𝐄𝐀𝐓𝐄 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_SEND_PLANE, callback_data="how_to_create"), btn("𝐕𝐈𝐏 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "primary", E_DIAMOND, callback_data="vip_joining")],
        [btn("𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐑𝐔𝐋𝐄𝐒", "primary", E_BTN_RULES_PIN, callback_data="trading_rules"), btn("𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", "danger", E_TROPHY_CUP, callback_data="mk_premium_vip")],
        [btn("𝐃𝐀𝐈𝐋𝐘 𝟑-𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆", "success", E_BTN_COMPOUND_BOLT, callback_data="daily_compounding"), btn("$𝟑𝟎 𝐓𝐎 $𝟓𝟎𝟎 𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓", "primary", E_MEDAL_RIBBON, callback_data="tour_challenge")],
        [btn("𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃 𝐂𝐀𝐋𝐂𝐔𝐋𝐀𝐓𝐎𝐑", "success", E_DOLLAR_GREEN, callback_data="compound_calc"), btn("𝐀𝐂𝐂𝐔𝐑𝐀𝐂𝐘 & 𝐀𝐋𝐄𝐑𝐓𝐒", "primary", E_BELL_GOLD, callback_data="accuracy_alerts_hub")],
        [btn("𝐀𝐂𝐂𝐎𝐔𝐍𝐓 𝐃𝐄𝐋𝐄𝐓𝐈𝐎𝐍", "danger", E_BTN_DEL_CROSS, callback_data="acc_deleting"), btn("𝐀𝐂𝐂𝐎𝐔𝐍𝐓 𝐂𝐑𝐄𝐀𝐓𝐈𝐎𝐍", "primary", E_SHOOTING_STAR, callback_data="acc_creation_guidance")],
        [btn("𝐓𝐑𝐀𝐃𝐈𝐍𝐆 𝐄𝐃𝐔𝐂𝐀𝐓𝐈𝐎𝐍", "primary", E_MIC_STAGE, callback_data="trading_guidance"), btn("𝐓𝐎𝐔𝐑𝐍𝐀𝐌𝐄𝐍𝐓 𝐉𝐎𝐈𝐍𝐈𝐍𝐆", "success", E_PARTY_POPPER, callback_data="tournament_joining")],
        [btn("𝐌.𝐊 𝐃𝐀𝐈𝐋𝐘 𝐒𝐄𝐒𝐒𝐈𝐎𝐍𝐒 𝐓𝐈𝐌𝐈𝐍𝐆𝐒", "primary", E_BTN_SESSION_CAL, callback_data="session_timings")],
        [btn("𝐌.𝐊 𝐀𝐈 𝐒𝐈𝐆𝐍𝐀𝐋𝐒 𝐏𝐑𝐎", "success", E_BTN_AI_ROCKET, callback_data="ai_signals_pro")],
        [btn("𝐌.𝐊 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓", "primary", E_CROWN, url=OTHER_BOT_LINK)],
        [btn("𝐉𝐎𝐈𝐍 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "success", E_DIAMOND, url=CHANNEL_LINK)],
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
    ])


async def handle_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    if not req or not req.from_user:
        return
    user = req.from_user
    save_user_permanent(user, "join")
    await send_data_to_log_channel(update, context, "Channel Join Request")

    safe_user = html.escape(get_user_display_name(update))
    pending_msg = (
        f'{ce(E_LIGHTNING_RED, "⚡")} 𝟏𝟎,𝟎𝟎𝟎% 𝐏𝐑𝐎𝐅𝐈𝐓 𝐁𝐎𝐎𝐒𝐓 — 𝐕𝐈𝐏 𝐎𝐏𝐄𝐍 {ce(E_LIGHTNING_RED, "⚡")}\n\n'
        f'{ce(E_CHAT_BUBBLE, "💬")} 𝐋𝐞𝐭’𝐬 𝐆𝐨, {safe_user}!\n'
        f'{ce(E_CROWN, "👑")} 𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 — 𝐒𝐦𝐚𝐥𝐥 𝐒𝐭𝐚𝐫𝐭, 𝐁𝐢𝐠 𝐏𝐮𝐬𝐡 {ce(E_HEART_RED, "❤️")}\n\n'
        f'{ce(E_FIRE, "🔥")} 𝐈𝐍𝐒𝐈𝐃𝐄 𝐕𝐈𝐏:\n'
        f'{ce(E_CHECK_GREEN, "✅")} 𝟏𝟎 𝐅𝐫𝐞𝐞 𝐐𝐮𝐨𝐭𝐞𝐱 𝐒𝐢𝐠𝐧𝐚𝐥𝐬 𝐓𝐨 𝐊𝐢𝐜𝐤 𝐎𝐟𝐟 {ce(E_SHOOTING_STAR, "🌟")}\n'
        f'{ce(E_FOUR_STARS, "✨")} 𝟏𝟎,𝟎𝟎𝟎% 𝐏𝐫𝐨𝐟𝐢𝐭 𝐏𝐮𝐬𝐡 & 𝐍𝐨𝐧-𝐒𝐭𝐨𝐩 𝐒𝐮𝐫𝐞𝐬𝐡𝐨𝐭𝐬 {ce(E_DIAMOND, "💎")}\n'
        f'{ce(E_SHIELD_BLUE, "🛡️")} 𝐒𝐦𝐚𝐫𝐭 𝐑𝐢𝐬𝐤 𝐂𝐨𝐧𝐭𝐫𝐨𝐥 & 𝐐𝐮𝐢𝐜𝐤 𝐑𝐞𝐜𝐨𝐯𝐞𝐫𝐲 {ce(E_FOUR_STARS, "✨")}\n'
        f'{ce(E_MEDAL_RIBBON, "🏅")} 𝐋𝐢𝐯𝐞 𝐕𝐈𝐏 𝐒𝐞𝐬𝐬𝐢𝐨𝐧𝐬 & 𝐂𝐥𝐞𝐚𝐧 𝐄𝐧𝐭𝐫𝐢𝐞𝐬 {ce(E_TARGET_RING, "🎯")}\n\n'
        f'{ce(E_SIREN_RED, "🚨")} 𝐒𝐩𝐨𝐭𝐬 𝐀𝐫𝐞 𝐂𝐥𝐨𝐬𝐢𝐧𝐠 — 𝐒𝐭𝐚𝐫𝐭 𝐁𝐨𝐭𝐬 & 𝐉𝐨𝐢𝐧 𝐍𝐨𝐰! {ce(E_LIGHTNING, "⚡")}'
    )
    kb = build_pending_join_keyboard()
    try:
        if PHOTO_URL:
            await context.bot.send_photo(chat_id=user.id, photo=PHOTO_URL, caption=pending_msg, reply_markup=kb, parse_mode="HTML")
        else:
            await context.bot.send_message(chat_id=user.id, text=pending_msg, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)
    except Forbidden:
        mark_user_blocked(user.id)
    except Exception as e:
        logging.error(f"Join request message error: {e}")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "start")
    context.user_data.pop("awaiting_trader_id", None)
    src = "Bot /start (join_sync)" if (context.args and "join_sync" in context.args) else "Bot /start Command"
    await send_data_to_log_channel(update, context, src)
    await update.message.reply_text(
        build_welcome_message(get_user_display_name(update)),
        reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True,
    )


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or not update.message:
        return
    save_user_permanent(update.effective_user, "interaction")
    await update.message.reply_text(build_my_profile_text(update.effective_user), reply_markup=my_profile_keyboard(), parse_mode="HTML")


async def reset_blocked_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != ADMIN_USER_ID:
        return
    restored = reset_blocked_users()
    await update.message.reply_text(f'{ce(E_CHECK_GREEN, "✅")} <b>Restored</b> <code>{restored}</code> <b>blocked users.</b>', parse_mode="HTML")


async def set_hook_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != ADMIN_USER_ID:
        return
    target_url = _clean_webhook_url(" ".join(context.args).strip() if context.args else WEBHOOK_URL)
    if not (target_url.startswith("https://") or target_url.startswith("http://")):
        target_url = WEBHOOK_URL
    allowed_updates = ["message", "callback_query", "chat_join_request", "channel_post", "edited_channel_post"]
    ok = await context.bot.set_webhook(url=target_url, allowed_updates=allowed_updates)
    await update.message.reply_text(f'{ce(E_CHECK_GREEN, "✅")} <b>Webhook Updated:</b> <code>{html.escape(target_url)}</code> ({ok})', parse_mode="HTML")


async def channel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    kb = InlineKeyboardMarkup([[btn("𝐉𝐎𝐈𝐍 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "success", E_DIAMOND, url=CHANNEL_LINK)], [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")]])
    await update.message.reply_text(f'{ce(E_TARGET_RING, "📢")} <b>Official Channel:</b>\n{CHANNEL_LINK}', reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def signals_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    kb = InlineKeyboardMarkup([
        [btn("𝐎𝐓𝐂 𝐋𝐢𝐯𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_BTN_OTC_BARS, callback_data="otc_live"), btn("𝐀𝐧𝐚𝐥𝐲𝐬𝐢𝐬 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "success", E_FOUR_STARS, callback_data="analysis_signals")],
        [btn("𝐅𝐮𝐭𝐮𝐫𝐞 𝐒𝐢𝐠𝐧𝐚𝐥𝐬", "primary", E_STOPWATCH, callback_data="future_signals")],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(f'{ce(E_SHOOTING_STAR, "📊")} <b>Select Signal Engine:</b>', reply_markup=kb, parse_mode="HTML")


async def vip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    kb = InlineKeyboardMarkup([
        [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK)],
        [btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_vip")],
        [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
    ])
    await update.message.reply_text(f'{ce(E_DIAMOND, "💎")} <b>VIP Program:</b>\n{QUOTEX_LINK}', reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def contact_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    kb = InlineKeyboardMarkup([[btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 𝐍𝐎𝐖", "danger", E_CROWN, url=ADMIN_USERNAME)], [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")]])
    await update.message.reply_text(f'{ce(E_CHAT_BUBBLE, "💬")} <b>Direct Support:</b>\n{ADMIN_USERNAME}', reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


async def calc_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        save_user_permanent(update.effective_user, "interaction")
    base_amt = float(context.args[0]) if context.args else 10.0
    payout = float(context.args[1]) if len(context.args) >= 2 else 85.0
    await update.message.reply_text(format_compounding_breakdown(max(1.0, base_amt), min(99.0, max(50.0, payout))), reply_markup=InlineKeyboardMarkup([[btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")]]), parse_mode="HTML")


async def approve_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != ADMIN_USER_ID or not context.args or not context.args[0].isdigit():
        return
    target_uid = int(context.args[0])
    access_key = get_trader_access_key(target_uid)
    target_info = ACCESS_TARGETS.get(access_key, ACCESS_TARGETS["vip"])
    set_trader_record(target_uid, "APPROVED", access_key)
    rows = [[btn(t, s, e, url=u) for t, u, s, e in target_info["links"]]]
    rows.append([btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "danger", E_FOUR_STARS, callback_data="back_home")])
    await context.bot.send_message(chat_id=target_uid, text=f'{ce(E_CHECK_GREEN, "✅")} <b>Approved:</b> <b>{html.escape(target_info["label"])}</b>', reply_markup=InlineKeyboardMarkup(rows), parse_mode="HTML")
    await update.message.reply_text(f'{ce(E_CHECK_GREEN, "✅")} Approved <code>{target_uid}</code>', parse_mode="HTML")


async def reject_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != ADMIN_USER_ID or not context.args or not context.args[0].isdigit():
        return
    target_uid = int(context.args[0])
    reason = html.escape(" ".join(context.args[1:]).strip() or "Please verify your Trader ID under our official link.")
    set_trader_record(target_uid, "REJECTED")
    await context.bot.send_message(chat_id=target_uid, text=f'{ce(E_WARN_TRIANGLE, "⚠️")} <b>Not Approved:</b> <b>{reason}</b>', parse_mode="HTML")
    await update.message.reply_text(f'{ce(E_CHECK_GREEN, "✅")} Rejected <code>{target_uid}</code>', parse_mode="HTML")


async def session_alert_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != ADMIN_USER_ID:
        return
    title = html.escape(" ".join(context.args).strip() if context.args else "Live Trading Session Starting Soon!")
    time_str = get_pkt_now().strftime("%I:%M %p PKT")
    alert_text = f'{ce(E_BELL_GOLD, "🔔")} <b>SESSION ALERT ({time_str})</b>\n\n<b>{title}</b>'
    kb = InlineKeyboardMarkup([[btn("𝐉𝐎𝐈𝐍 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "success", E_DIAMOND, url=CHANNEL_LINK)], [btn("𝐎𝐓𝐂 𝐋𝐢𝐯𝐞", "primary", E_BTN_OTC_BARS, callback_data="otc_live")]])
    sent = skipped_off = failed = 0
    for uid in [u for u in get_all_users() if u not in get_blocked_users()]:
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
    await update.message.reply_text(f'{ce(E_CHECK_GREEN, "✅")} Sent: <code>{sent}</code> | OFF: <code>{skipped_off}</code> | Failed: <code>{failed}</code>', parse_mode="HTML")


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != ADMIN_USER_ID:
        return
    await update.message.reply_text(build_stats_message(get_full_activity_stats()), reply_markup=_stats_refresh_keyboard(), parse_mode="HTML")


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != ADMIN_USER_ID:
        return
    users = [u for u in get_all_users() if u not in get_blocked_users()]
    reply_msg = update.message.reply_to_message
    raw_text = update.message.text.partition(" ")[2].strip() if " " in (update.message.text or "") else ""
    if not users or (not raw_text and not reply_msg):
        await update.message.reply_text(f'{ce(E_WARN_TRIANGLE, "⚠️")} Reply or pass text to <code>/broadcast</code>', parse_mode="HTML")
        return
    success = failed = 0
    for uid in users:
        try:
            if reply_msg:
                await context.bot.copy_message(chat_id=uid, from_chat_id=reply_msg.chat.id, message_id=reply_msg.message_id, reply_markup=reply_msg.reply_markup)
            else:
                await context.bot.send_message(chat_id=uid, text=raw_text, parse_mode="HTML", disable_web_page_preview=True)
            success += 1
            await asyncio.sleep(0.03)
        except Forbidden:
            mark_user_blocked(uid)
            failed += 1
        except Exception:
            failed += 1
    await update.message.reply_text(f'{ce(E_CHECK_GREEN, "✅")} Success: <code>{success}</code> | Failed: <code>{failed}</code>', parse_mode="HTML")


async def send_btn_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or update.effective_user.id != ADMIN_USER_ID:
        return
    users = [u for u in get_all_users() if u not in get_blocked_users()]
    payload_str = update.message.text.partition(" ")[2].strip() if " " in (update.message.text or "") else ""
    parts = [p.strip() for p in payload_str.split("|")] if payload_str else []
    if len(parts) < 3 or not parts[0]:
        await update.message.reply_text(f'{ce(E_WARN_TRIANGLE, "⚠️")} Usage: <code>/send_btn Text | BTN | https://...</code>', parse_mode="HTML")
        return
    btn_rows = [[btn(parts[i], "success", E_DIAMOND, url=parts[i + 1])] for i in range(1, len(parts) - 1, 2) if parts[i + 1].startswith(("https://", "http://", "tg://"))]
    kb = InlineKeyboardMarkup(btn_rows)
    success = failed = 0
    for uid in users:
        try:
            await context.bot.send_message(chat_id=uid, text=parts[0], reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)
            success += 1
            await asyncio.sleep(0.03)
        except Forbidden:
            mark_user_blocked(uid)
            failed += 1
        except Exception:
            failed += 1
    await update.message.reply_text(f'{ce(E_CHECK_GREEN, "✅")} Success: <code>{success}</code> | Failed: <code>{failed}</code>', parse_mode="HTML")


async def forward_channel_posts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        message = update.channel_post or update.edited_channel_post
        if not message:
            return
        chat_id = int(message.chat.id)
        channel_title = message.chat.title or "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓 𝐏𝐎𝐒𝐓𝐈𝐍𝐆𝐒"
        post_key = f"{chat_id}:{message.message_id}:{message.edit_date or 'new'}"
        if redis_enabled() and redis_cmd(["SADD", PROCESSED_POSTS_SET_KEY, post_key]) == 0:
            return

        photo_id = message.photo[-1].file_id if message.photo else None
        is_sticker = bool(message.sticker)
        text_or_caption = message.caption_html or message.text_html or message.caption or message.text or ""
        plain_raw = message.caption or message.text or ""

        if chat_id in (int(BROADCAST_CHANNEL_PLAIN_ID), int(BROADCAST_CHANNEL_ID)):
            res = await deliver_to_users(
                context, from_chat_id=chat_id, message_id=message.message_id,
                fallback_text=text_or_caption if not is_sticker else None, reply_markup=None,
                photo_file_id=photo_id, sticker_file_id=message.sticker.file_id if is_sticker else None,
                plain_text=plain_raw if not is_sticker else None,
            )
            get_next_count(CHANNEL_POST_COUNTER_KEY)
            try:
                await context.bot.send_message(chat_id=ADMIN_USER_ID, text=build_broadcast_report_text(channel_title, res), parse_mode="HTML")
            except Exception:
                pass
            return

        if chat_id == int(BROADCAST_CHANNEL_FIXED_ID):
            res = await deliver_to_users(
                context, from_chat_id=chat_id, message_id=message.message_id,
                fallback_text=text_or_caption if not is_sticker else None,
                reply_markup=None if is_sticker else build_fixed_broadcast_2_keyboard(),
                photo_file_id=photo_id, sticker_file_id=message.sticker.file_id if is_sticker else None,
                plain_text=plain_raw if not is_sticker else None,
            )
            get_next_count(CHANNEL_POST_COUNTER_KEY)
            try:
                await context.bot.send_message(chat_id=ADMIN_USER_ID, text=build_broadcast_report_text(channel_title, res), parse_mode="HTML")
            except Exception:
                pass
            return

        if chat_id == int(BROADCAST_CHANNEL_ASK_ID):
            draft_id = uuid.uuid4().hex[:8]
            save_pending_draft(draft_id, {
                "from_chat_id": chat_id, "channel_title": channel_title, "message_id": message.message_id,
                "photo_file_id": photo_id, "is_sticker": is_sticker,
                "sticker_file_id": message.sticker.file_id if is_sticker else None,
                "text_or_caption": text_or_caption, "plain_text": plain_raw, "buttons": [],
            })
            kb = InlineKeyboardMarkup([[btn("𝐂𝐀𝐍𝐂𝐄𝐋 𝐃𝐑𝐀𝐅𝐓", "danger", E_BTN_DEL_CROSS, callback_data=f"bcast3_cancel:{draft_id}")]])
            try:
                await context.bot.send_message(
                    chat_id=ADMIN_USER_ID,
                    text=f'{ce(E_BELL_GOLD, "🔔")} <b>Broadcast 3 Pending Draft</b> (<code>{draft_id}</code>)\nReply with Btn1/Btn2/Btn3.',
                    reply_markup=kb, parse_mode="HTML",
                )
            except Exception:
                pass
    except Exception as e:
        logging.error(f"Channel forward handler error: {e}")


async def verify_id_choose_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.from_user:
        save_user_permanent(q.from_user, "interaction")
    kb = InlineKeyboardMarkup([
        [btn("𝐀𝐋𝐋 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐆𝐑𝐎𝐔𝐏𝐒", "danger", E_CROWN, callback_data="verify_id_all")],
        [btn("𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", "success", E_DIAMOND, callback_data="verify_id_vip")],
        [btn("𝐃𝐀𝐈𝐋𝐘 𝟑 𝐒𝐓𝐄𝐏 𝐂𝐎𝐌𝐏𝐎𝐔𝐍𝐃𝐈𝐍𝐆", "primary", E_BTN_COMPOUND_BOLT, callback_data="verify_id_compound")],
        [btn("𝟑𝟎$ 𝐓𝐎 𝟓𝟎𝟎$ 𝐂𝐇𝐀𝐋𝐋𝐄𝐍𝐆𝐄", "success", E_TROPHY_CUP, callback_data="verify_id_tournament")],
        [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "danger", E_FOUR_STARS, callback_data="back_home")],
    ])
    await context.bot.edit_message_text(f'{ce(E_TARGET_RING, "🎯")} <b>Select Target:</b>', chat_id=q.message.chat.id, message_id=q.message.message_id, reply_markup=kb, parse_mode="HTML")


async def verify_id_start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    key = q.data.replace("verify_id_", "")
    if key not in ACCESS_TARGETS:
        key = "vip"
    context.user_data["selected_access_key"] = key
    context.user_data["awaiting_trader_id"] = True
    if q.from_user:
        set_trader_record(q.from_user.id, "SELECTING", key)
    sent = await context.bot.send_message(chat_id=q.message.chat.id, text=f'{ce(E_SHIELD_BLUE, "🔐")} <b>Send 8-digit Quotex Trader ID for</b> <b>{html.escape(ACCESS_TARGETS[key]["label"])}</b>', parse_mode="HTML")
    context.user_data["verify_prompt_msg_id"] = sent.message_id


async def global_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text or not update.effective_user:
        return
    user = update.effective_user
    save_user_permanent(user, "interaction")
    text = update.message.text.strip()

    if user.id == ADMIN_USER_ID and ("btn1:" in text.lower() or "btn2:" in text.lower()):
        draft_id, draft = get_pending_draft()
        if draft:
            parsed = parse_custom_buttons_input(text)
            if len(parsed) < 2:
                await update.message.reply_text(f'{ce(E_WARN_TRIANGLE, "⚠️")} Kam se kam 2 buttons dein.', parse_mode="HTML")
                return
            draft["buttons"] = parsed
            save_pending_draft(draft_id, draft)
            ctrl_kb = InlineKeyboardMarkup([
                [btn("𝐂𝐎𝐍𝐅𝐈𝐑𝐌 & 𝐒𝐄𝐍𝐃", "success", E_CHECK_GREEN, callback_data=f"bcast3_send:{draft_id}")],
                [btn("𝐂𝐀𝐍𝐂𝐄𝐋", "danger", E_BTN_DEL_CROSS, callback_data=f"bcast3_cancel:{draft_id}")],
            ])
            await update.message.reply_text(f'{ce(E_FOUR_STARS, "✨")} <b>Preview Ready:</b>', reply_markup=build_markup_from_buttons_spec(parsed), parse_mode="HTML")
            await update.message.reply_text(f'{ce(E_PIN_DOT, "👇")} <b>Confirm broadcast:</b>', reply_markup=ctrl_kb, parse_mode="HTML")
            return

    if text.isdigit() and len(text) >= 5:
        key = context.user_data.get("selected_access_key") or get_trader_access_key(user.id)
        set_trader_record(user.id, "PENDING", key)
        try:
            await update.message.delete()
        except Exception:
            pass
        await context.bot.send_message(
            chat_id=VERIFY_CHANNEL_ID,
            text=f'{ce(E_SIREN_RED, "🚨")} <b>Trader ID:</b> <code>{html.escape(text)}</code> | <b>User:</b> <code>{user.id}</code>\n<code>/approve {user.id}</code> | <code>/reject {user.id}</code>',
            parse_mode="HTML",
        )
        await context.bot.send_message(chat_id=user.id, text=f'{ce(E_CHECK_GREEN, "✅")} <b>Submitted</b> <code>{html.escape(text)}</code> <b>for review.</b>', parse_mode="HTML")


async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    if user:
        save_user_permanent(user, "interaction")
    chat_id, message_id, data = q.message.chat.id, q.message.message_id, q.data
    user_display = get_user_display_name(update)

    if data and data.startswith("bcast3_send:") and user and user.id == ADMIN_USER_ID:
        draft_id = data.split(":", 1)[1]
        _, draft = get_pending_draft(draft_id)
        if not draft:
            return
        res = await deliver_to_users(
            context, from_chat_id=int(draft["from_chat_id"]), message_id=int(draft["message_id"]),
            fallback_text=draft.get("text_or_caption") if not draft.get("is_sticker") else None,
            reply_markup=None if draft.get("is_sticker") else build_markup_from_buttons_spec(draft.get("buttons", [])),
            photo_file_id=draft.get("photo_file_id"), sticker_file_id=draft.get("sticker_file_id") if draft.get("is_sticker") else None,
            plain_text=draft.get("plain_text") if not draft.get("is_sticker") else None,
        )
        get_next_count(CHANNEL_POST_COUNTER_KEY)
        delete_pending_draft(draft_id)
        await context.bot.edit_message_text(build_broadcast_report_text(draft.get("channel_title") or "Broadcast 3", res), chat_id=chat_id, message_id=message_id, parse_mode="HTML")
        return

    if data and data.startswith("bcast3_cancel:") and user and user.id == ADMIN_USER_ID:
        draft_id = data.split(":", 1)[1]
        delete_pending_draft(draft_id)
        await context.bot.edit_message_text(f'{ce(E_BTN_DEL_CROSS, "❌")} Draft <code>{draft_id}</code> cancelled.', chat_id=chat_id, message_id=message_id, parse_mode="HTML")
        return

    if data == "my_profile":
        await context.bot.edit_message_text(build_my_profile_text(user), chat_id=chat_id, message_id=message_id, reply_markup=my_profile_keyboard(), parse_mode="HTML")
    elif data == "admin_refresh_stats" and user and user.id == ADMIN_USER_ID:
        await context.bot.edit_message_text(build_stats_message(get_full_activity_stats()), chat_id=chat_id, message_id=message_id, reply_markup=_stats_refresh_keyboard(), parse_mode="HTML")
    elif data == "pending_open_dashboard":
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
        except Exception:
            pass
        await context.bot.send_message(chat_id=chat_id, text=build_welcome_message(user_display), reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)
    elif data in ("otc_live", "analysis_signals"):
        if user:
            increment_user_signal_usage(user.id, "live" if data == "analysis_signals" else "otc")
        sig = analyze_market_setup("analysis" if data == "analysis_signals" else "otc")
        acc = get_accuracy_summary()
        txt = (
            f'{ce(E_CROWN, "👑")} <b>{html.escape(BOT_NAME)}</b>\n\n'
            f'{ce(E_DIAMOND, "💎")} <b>Asset:</b> <b>{html.escape(sig["asset"])}</b>\n'
            f'{sig["badge_icon"]} <b>Direction:</b> <b>{sig["dir_label"]}</b> {sig["dir_icon"]}\n'
            f'{ce(E_STOPWATCH, "🕒")} <b>Entry:</b> <b>{sig["entry_str"]}</b> | <b>Conf:</b> <b>{sig["confidence"]}%</b>\n'
            f'{ce(E_CHECK_GREEN, "✅")} <b>Accuracy:</b> <b>{acc["win_rate"]}% ({acc["wins"]}W/{acc["losses"]}L)</b>'
        )
        kb = InlineKeyboardMarkup([
            [btn("𝐖𝐈𝐍 (𝐈𝐓𝐌)", "success", E_CHECK_GREEN, callback_data="signal_win"), btn("𝐋𝐎𝐒𝐒 (𝐎𝐓𝐌)", "danger", E_WARN_TRIANGLE, callback_data="signal_loss")],
            [btn("𝐆𝐄𝐍𝐄𝐑𝐀𝐓𝐄 𝐍𝐄𝐖 𝐒𝐈𝐆𝐍𝐀𝐋", "primary", E_LIGHTNING, callback_data=data)],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")],
        ])
        await context.bot.send_message(chat_id=chat_id, text=txt, reply_markup=kb, parse_mode="HTML")
    elif data == "future_signals":
        if user:
            increment_user_signal_usage(user.id, "future")
        now_pkt = get_pkt_now()
        lines = [
            f'<b>{i}.</b> <code>{(now_pkt + datetime.timedelta(minutes=i*10)).strftime("%I:%M %p")}</code> — <b>{p}</b> ({d})'
            for i, (p, d, _) in enumerate(random.sample(FUTURE_ASSETS_POOL, 8), 1)
        ]
        await context.bot.send_message(
            chat_id=chat_id, text=f'{ce(E_STOPWATCH, "🔮")} <b>Future Schedule</b>\n\n' + "\n".join(lines),
            reply_markup=InlineKeyboardMarkup([[btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")]]), parse_mode="HTML",
        )
    elif data == "compound_calc":
        await context.bot.edit_message_text(format_compounding_breakdown(10.0, 85.0), chat_id=chat_id, message_id=message_id, reply_markup=InlineKeyboardMarkup([[btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")]]), parse_mode="HTML")
    elif data in ("accuracy_alerts_hub", "toggle_session_alerts"):
        uid = user.id if user else chat_id
        if data == "toggle_session_alerts":
            toggle_user_alerts(uid)
        on = is_alerts_enabled(uid)
        acc = get_accuracy_summary()
        kb = InlineKeyboardMarkup([
            [btn("𝐓𝐔𝐑𝐍 𝐀𝐋𝐄𝐑𝐓𝐒 𝐎𝐅𝐅" if on else "𝐓𝐔𝐑𝐍 𝐀𝐋𝐄𝐑𝐓𝐒 𝐎𝐍", "danger" if on else "success", E_BELL_GOLD, callback_data="toggle_session_alerts")],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(f'{ce(E_BELL_GOLD, "🔔")} <b>Win Rate:</b> <b>{acc["win_rate"]}%</b> | <b>Alerts:</b> <b>{"ON" if on else "OFF"}</b>', chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML")
    elif data in ("signal_win", "signal_loss"):
        get_next_count(WIN_COUNTER_KEY if data == "signal_win" else LOSS_COUNTER_KEY)
        acc = get_accuracy_summary()
        await context.bot.edit_message_text(f'{ce(E_CHECK_GREEN, "✅")} <b>{acc["win_rate"]}% ({acc["wins"]}W/{acc["losses"]}L)</b>', chat_id=chat_id, message_id=message_id, reply_markup=InlineKeyboardMarkup([[btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home_delete")]]), parse_mode="HTML")
    elif data == "back_home":
        await context.bot.edit_message_text(build_welcome_message(user_display), chat_id=chat_id, message_id=message_id, reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)
    elif data == "back_home_delete":
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
        except Exception:
            pass
    else:
        kb = InlineKeyboardMarkup([
            [btn("𝐂𝐑𝐄𝐀𝐓𝐄 𝐐𝐔𝐎𝐓𝐄𝐗 𝐀𝐂𝐂𝐎𝐔𝐍𝐓", "success", E_DIAMOND, url=QUOTEX_LINK), btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK_GREEN, callback_data="verify_id_choose")],
            [btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME)],
            [btn("𝐁𝐀𝐂𝐊 𝐌𝐄𝐍𝐔", "primary", E_FOUR_STARS, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(f'{ce(E_CROWN, "👑")} <b>{html.escape(BOT_NAME)}</b>\n\n<b>Section:</b> <code>{html.escape(data)}</code>\n{CHANNEL_LINK}', chat_id=chat_id, message_id=message_id, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(length)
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
                application.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POST | filters.UpdateType.EDITED_CHANNEL_POST, forward_channel_posts))

                async with application:
                    await sync_menu_commands(application)
                    await application.process_update(Update.de_json(json_data, application.bot))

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
