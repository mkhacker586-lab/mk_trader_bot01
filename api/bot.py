import asyncio
import datetime
import html
import json
import logging
import os
import random
import re
import uuid
from http.server import BaseHTTPRequestHandler
from telegram import (
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    Update,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    ChatJoinRequestHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from database_module import (
    CHANNEL_POST_COUNTER_KEY,
    LOSS_COUNTER_KEY,
    PROCESSED_POSTS_SET_KEY,
    WIN_COUNTER_KEY,
    btn,
    build_stats_message,
    ce,
    delete_pending_draft,
    get_all_users,
    get_blocked_users,
    get_current_count,
    get_full_activity_stats,
    get_next_count,
    get_pending_draft,
    get_pkt_now,
    get_total_users,
    increment_activity_counters,
    redis_cmd,
    redis_enabled,
    reset_blocked_users,
    save_pending_draft,
    save_user_permanent,
    stats_refresh_keyboard,
    strip_normal_emojis,
    to_bold_serif,
)
from mk_broadcast_core_kit import (
    build_broadcast_report_text,
    build_fixed_broadcast_keyboard,
    build_markup_from_buttons_spec,
    deliver_to_users,
    parse_custom_buttons_input,
)

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


# ==========================================
# ADMIN & BOT SETTINGS (𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓)
# ==========================================
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
BRAND_NAME = "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑"
BOT_NAME = "𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓"
BOT_USERNAME = "@MK_TRADER01_BOT"
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "https://mk-trader-bot01.vercel.app/api/bot").strip()

ADMIN_USER_ID = _env_int("ADMIN_USER_ID", 7588675873)
LOG_CHANNEL_ID = _env_int("LOG_CHANNEL_ID", -1003724080321)
VERIFY_CHANNEL_ID = _env_int("VERIFY_CHANNEL_ID", -1003873965542)

# 3 BROADCAST CHANNELS
BROADCAST_CHANNEL_PLAIN_ID = _env_int("BROADCAST_CHANNEL_PLAIN_ID", -1003770321016)
BROADCAST_CHANNEL_FIXED_ID = _env_int("BROADCAST_CHANNEL_FIXED_ID", -1005894897239)
BROADCAST_CHANNEL_ASK_ID = _env_int("BROADCAST_CHANNEL_ASK_ID", -1005775616527)

CHANNEL_LINK = "https://t.me/+Tn5svHBaxFpiMzc8"
QUOTEX_LINK = "https://broker-qx.pro/?lid=2428520"
ADMIN_USERNAME = "https://t.me/MK_TRADER586"
OTHER_BOT_LINK = "https://t.me/MK_TRADER_OFFICIAL_BOT?start=join_sync"
THIS_BOT_START_LINK = "https://t.me/MK_TRADER01_BOT?start=join_sync"
PHOTO_URL = "https://i.postimg.cc/4nRdvZ79/file-00000000f56082118b205bedf79869e1.png"

# PREMIUM LIVE CUSTOM EMOJI IDS
E_CROWN = "5217822164362739968"
E_DIAMOND = "5427168083074628963"
E_ROCKET = "5188481279963715781"
E_CHECK = "5206607081334906820"
E_CROSS = "5210952531676504517"
E_BELL = "6264510702329797113"
E_TARGET = "5424818078833715060"
E_PEOPLE = "5453957997418004470"
E_PLANE = "6276295766172502413"
E_WARN = "5420323339723881652"
E_STARS = "5990073381720953601"
E_FIRE = "5424972470023104089"
E_SHIELD = "5337080053119336309"
E_LIGHTNING = "5456140674028019486"
E_TROPHY = "6267149259653518704"
E_STATS = "5231200819986047254"
E_CLOCK = "5440621591387980068"
E_BOT = "5983534401386976295"
E_CHAT = "5443038326535759644"
E_LOCK = "5296369303661067030"
E_CAL = "5413879192267805083"
E_LINK = "5271604874419647061"
E_UP = "5449683594425410231"
E_DOWN = "5447183459602669338"

OTC_ASSETS = [
    "USD/PHP (OTC)", "GBP/USD (OTC)", "USD/BDT (OTC)",
    "AUD/CAD (OTC)", "EUR/USD (OTC)", "USD/JPY (OTC)", "NZD/USD (OTC)",
]
LIVE_ASSETS = [
    "EUR/USD (Live)", "GBP/USD (Live)", "EUR/JPY (Live)",
    "USD/CHF (Live)", "AUD/USD (Live)", "EUR/GBP (Live)",
]


async def sync_menu_button(bot, chat_id: int):
    try:
        await bot.set_chat_menu_button(chat_id=chat_id, menu_button={"type": "commands"})
    except Exception:
        pass


def bottom_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton("𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃"), KeyboardButton("𝐌𝐘 𝐏𝐑𝐎𝐅𝐈𝐋𝐄")],
            [KeyboardButton("𝐎𝐓𝐂 𝐒𝐈𝐆𝐍𝐀𝐋𝐒"), KeyboardButton("𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓")],
        ],
        resize_keyboard=True,
        input_field_placeholder="𝐒𝐞𝐥𝐞𝐜𝐭 𝐚𝐧 𝐨𝐩𝐭𝐢𝐨𝐧...",
    )


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn("𝐎𝐓𝐂 𝐋𝐈𝐕𝐄 𝐒𝐈𝐆𝐍𝐀𝐋𝐒", "primary", E_STATS, callback_data="otc_live"),
            btn("𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒 𝐒𝐈𝐆𝐍𝐀𝐋𝐒", "success", E_STARS, callback_data="analysis_signals"),
        ],
        [
            btn("𝐌𝐘 𝐏𝐑𝐎𝐅𝐈𝐋𝐄", "primary", E_PEOPLE, callback_data="my_profile"),
            btn("𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃", "success", E_CROWN, callback_data="back_home"),
        ],
        [
            btn("𝐌.𝐊 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏", "danger", E_TROPHY, callback_data="mk_premium_vip"),
            btn("𝐕𝐄𝐑𝐈𝐅𝐘 𝐓𝐑𝐀𝐃𝐄𝐑 𝐈𝐃", "primary", E_CHECK, callback_data="verify_id_choose"),
        ],
        [
            btn("𝐒𝐓𝐀𝐑𝐓 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓", "primary", E_BOT, url=OTHER_BOT_LINK),
        ],
        [
            btn("𝐉𝐎𝐈𝐍 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "success", E_DIAMOND, url=CHANNEL_LINK),
            btn("𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑", "danger", E_CROWN, url=ADMIN_USERNAME),
        ],
    ])


def get_accuracy_summary() -> dict:
    wins = get_current_count(WIN_COUNTER_KEY)
    losses = get_current_count(LOSS_COUNTER_KEY)
    total = wins + losses
    rate = round((wins / total) * 100, 1) if total > 0 else 88.5
    return {"wins": wins, "losses": losses, "total": total, "win_rate": rate}


def build_dashboard_text(user) -> str:
    name = html.escape((user.first_name or "") if user else BRAND_NAME)
    acc = get_accuracy_summary()
    return (
        f'{ce(E_CROWN, "")} <b>{BOT_NAME}</b> {ce(E_CROWN, "")}\n\n'
        f'{ce(E_STARS, "")} <b>𝐖𝐄𝐋𝐂𝐎𝐌𝐄 𝐁𝐀𝐂𝐊, {name}!</b>\n'
        f'{ce(E_DIAMOND, "")} <b>𝐀𝐜𝐜𝐮𝐫𝐚𝐜𝐲:</b> <code>{acc["win_rate"]}% ({acc["wins"]}𝐖 / {acc["losses"]}𝐋)</code>\n'
        f'{ce(E_LINK, "")} <b>𝐂𝐡𝐚𝐧𝐧𝐞𝐥:</b> {CHANNEL_LINK}\n\n'
        f'{ce(E_SHIELD, "")} <b>𝐒𝐞𝐥𝐞𝐜𝐭 𝐲𝐨𝐮𝐫 𝐨𝐩𝐭𝐢𝐨𝐧 𝐛𝐞𝐥𝐨𝐰:</b>'
    )


def build_profile_text(user) -> str:
    uid = user.id
    username = f"@{user.username}" if user.username else "No Username"
    full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "Trader"
    now_str = get_pkt_now().strftime("%d %b %Y, %I:%M %p PKT")
    return (
        f'{ce(E_CROWN, "")} <b>𝐌𝐘 𝐏𝐑𝐎𝐅𝐈𝐋𝐄 — {BOT_NAME}</b> {ce(E_CROWN, "")}\n\n'
        f'{ce(E_PEOPLE, "")} <b>𝐍𝐚𝐦𝐞:</b> {html.escape(full_name)}\n'
        f'{ce(E_LOCK, "")} <b>𝐔𝐬𝐞𝐫 𝐈𝐃:</b> <code>{uid}</code>\n'
        f'{ce(E_BOT, "")} <b>𝐔𝐬𝐞𝐫𝐧𝐚𝐦𝐞:</b> {html.escape(username)}\n'
        f'{ce(E_CLOCK, "")} <b>𝐓𝐢𝐦𝐞:</b> <b>{now_str}</b>\n\n'
        f'{ce(E_DIAMOND, "")} <b>𝐃𝐮𝐚𝐥-𝐁𝐨𝐭 𝐒𝐲𝐧𝐜:</b> <b>{BOT_USERNAME} & @MK_TRADER_OFFICIAL_BOT</b>'
    )


def analyze_setup(mode: str = "otc") -> dict:
    pkt = get_pkt_now()
    asset = random.choice(LIVE_ASSETS if mode == "analysis" else OTC_ASSETS)
    direction = random.choice(["CALL", "PUT"])
    entry = (pkt + datetime.timedelta(minutes=1)).replace(second=0, microsecond=0).strftime("%I:%M %p")
    return {
        "asset": asset,
        "direction": "𝐂𝐀𝐋𝐋 (𝐁𝐔𝐘)" if direction == "CALL" else "𝐏𝐔𝐓 (𝐒𝐄𝐋𝐋)",
        "icon": ce(E_UP if direction == "CALL" else E_DOWN, ""),
        "entry": entry,
        "conf": random.randint(88, 94),
    }


async def handle_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    req = update.chat_join_request
    if not req or not req.from_user:
        return
    user = req.from_user
    save_user_permanent(user, "join")
    increment_activity_counters("join")

    text = (
        f'{ce(E_LIGHTNING, "")} <b>{BRAND_NAME} 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐕𝐈𝐏 — 𝐄𝐋𝐈𝐓𝐄 𝐙𝐎𝐍𝐄</b> {ce(E_LIGHTNING, "")}\n\n'
        f'{ce(E_CHAT, "")} <b>𝐖𝐞𝐥𝐜𝐨𝐦𝐞, {html.escape(user.first_name or "Trader")}!</b>\n'
        f'{ce(E_CHECK, "")} <b>𝟏𝟎 𝐅𝐫𝐞𝐞 𝐐𝐮𝐨𝐭𝐞𝐱 𝐒𝐢𝐠𝐧𝐚𝐥𝐬 & 𝐋𝐢𝐯𝐞 𝐒𝐞𝐬𝐬𝐢𝐨𝐧𝐬</b>\n'
        f'{ce(E_FIRE, "")} <b>𝐒𝐭𝐚𝐫𝐭 𝐛𝐨𝐭𝐡 𝐛𝐨𝐭𝐬 𝐛𝐞𝐥𝐨𝐰 𝐟𝐨𝐫 𝐢𝐧𝐬𝐭𝐚𝐧𝐭 𝐚𝐜𝐜𝐞𝐬𝐬:</b>\n\n'
        f'{ce(E_LINK, "")} {CHANNEL_LINK}'
    )
    kb = InlineKeyboardMarkup([
        [btn("𝐒𝐓𝐀𝐑𝐓 𝐌.𝐊 𝐓𝐑𝐀𝐃𝐄𝐑 𝐁𝐎𝐓", "success", E_ROCKET, url=THIS_BOT_START_LINK)],
        [btn("𝐒𝐓𝐀𝐑𝐓 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓", "primary", E_CROWN, url=OTHER_BOT_LINK)],
        [btn("𝐉𝐎𝐈𝐍 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋", "danger", E_DIAMOND, url=CHANNEL_LINK)],
    ])
    try:
        if PHOTO_URL:
            await context.bot.send_photo(user.id, PHOTO_URL, caption=text, reply_markup=kb, parse_mode="HTML")
        else:
            await context.bot.send_message(user.id, text, reply_markup=kb, parse_mode="HTML", disable_web_page_preview=True)
    except Exception as e:
        logging.error(f"Join request DM error: {e}")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user:
        return
    save_user_permanent(user, "start")
    increment_activity_counters("start")
    await sync_menu_button(context.bot, user.id)

    await update.message.reply_text(
        build_dashboard_text(user),
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
    await update.message.reply_text(
        f'{ce(E_CHECK, "")} <b>𝐐𝐮𝐢𝐜𝐤 𝐊𝐞𝐲𝐛𝐨𝐚𝐫𝐝 𝐑𝐞𝐚𝐝𝐲</b>',
        reply_markup=bottom_reply_keyboard(),
        parse_mode="HTML",
    )


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user:
        return
    save_user_permanent(user, "interaction")
    await update.message.reply_text(
        build_profile_text(user),
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return
    await update.message.reply_text(
        build_stats_message(get_full_activity_stats()),
        reply_markup=stats_refresh_keyboard(),
        parse_mode="HTML",
    )


async def set_hook_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return
    target = (" ".join(context.args).strip() if context.args else WEBHOOK_URL)
    ok = await context.bot.set_webhook(
        url=target,
        allowed_updates=["message", "callback_query", "chat_join_request", "channel_post", "edited_channel_post"],
    )
    await update.message.reply_text(
        f'{ce(E_CHECK, "")} <b>𝐖𝐞𝐛𝐡𝐨𝐨𝐤 𝐒𝐞𝐭:</b> <code>{html.escape(target)}</code>\n<b>Result:</b> <code>{ok}</code>',
        parse_mode="HTML",
    )


async def reset_blocked_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or user.id != ADMIN_USER_ID:
        return
    cnt = reset_blocked_users()
    await update.message.reply_text(f'{ce(E_CHECK, "")} <b>Restored</b> <code>{cnt}</code> <b>users.</b>', parse_mode="HTML")


async def forward_channel_posts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.channel_post or update.edited_channel_post
    if not msg:
        return
    chat_id = int(msg.chat.id)
    title = msg.chat.title or BOT_NAME
    if redis_enabled() and redis_cmd(["SADD", PROCESSED_POSTS_SET_KEY, f"{chat_id}:{msg.message_id}:{msg.edit_date or 'new'}"]) == 0:
        return

    photo_id = msg.photo[-1].file_id if msg.photo else None
    is_sticker = bool(msg.sticker)
    html_txt = msg.caption_html or msg.text_html or msg.caption or msg.text or ""
    plain_txt = msg.caption or msg.text or ""

    if chat_id == BROADCAST_CHANNEL_PLAIN_ID:
        res = await deliver_to_users(context, chat_id, msg.message_id, None if is_sticker else html_txt, None, photo_id, msg.sticker.file_id if is_sticker else None, None if is_sticker else plain_txt)
    elif chat_id == BROADCAST_CHANNEL_FIXED_ID:
        res = await deliver_to_users(context, chat_id, msg.message_id, None if is_sticker else html_txt, None if is_sticker else build_fixed_broadcast_keyboard(), photo_id, msg.sticker.file_id if is_sticker else None, None if is_sticker else plain_txt)
    elif chat_id == BROADCAST_CHANNEL_ASK_ID:
        draft_id = uuid.uuid4().hex[:8]
        save_pending_draft(draft_id, {
            "from_chat_id": chat_id, "channel_title": title, "message_id": msg.message_id,
            "photo_file_id": photo_id, "is_sticker": is_sticker,
            "sticker_file_id": msg.sticker.file_id if is_sticker else None,
            "text_or_caption": html_txt, "plain_text": plain_txt, "buttons": [],
        })
        kb = InlineKeyboardMarkup([[btn("𝐂𝐀𝐍𝐂𝐄𝐋 𝐃𝐑𝐀𝐅𝐓", "danger", E_CROSS, callback_data=f"bcast3_cancel:{draft_id}")]])
        await context.bot.send_message(
            ADMIN_USER_ID,
            f'{ce(E_BELL, "")} <b>Broadcast 3 Draft</b> (<code>{draft_id}</code>)\n'
            f'<code>Btn1: 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐂𝐇𝐀𝐍𝐍𝐄𝐋 | {CHANNEL_LINK} | green\n'
            f'Btn2: 𝐂𝐎𝐍𝐓𝐀𝐂𝐓 𝐎𝐖𝐍𝐄𝐑 | {ADMIN_USERNAME} | red\n'
            f'Btn3: 𝐒𝐓𝐀𝐑𝐓 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓 | {OTHER_BOT_LINK} | blue</code>',
            reply_markup=kb,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        return
    else:
        return

    get_next_count(CHANNEL_POST_COUNTER_KEY)
    await context.bot.send_message(ADMIN_USER_ID, build_broadcast_report_text(title, res), parse_mode="HTML")


async def text_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text or not update.effective_user:
        return
    user = update.effective_user
    save_user_permanent(user, "interaction")
    text = update.message.text.strip()

    if text == "𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃":
        await update.message.reply_text(build_dashboard_text(user), reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)
        return
    if text == "𝐌𝐘 𝐏𝐑𝐎𝐅𝐈𝐋𝐄":
        await update.message.reply_text(build_profile_text(user), reply_markup=main_menu_keyboard(), parse_mode="HTML")
        return
    if text == "𝐎𝐓𝐂 𝐒𝐈𝐆𝐍𝐀𝐋𝐒":
        sig = analyze_setup("otc")
        kb = InlineKeyboardMarkup([
            [btn("𝐖𝐈𝐍 (𝐈𝐓𝐌)", "success", E_CHECK, callback_data="signal_win"), btn("𝐋𝐎𝐒𝐒 (𝐎𝐓𝐌)", "danger", E_WARN, callback_data="signal_loss")],
            [btn("𝐍𝐄𝐖 𝐒𝐈𝐆𝐍𝐀𝐋", "primary", E_LIGHTNING, callback_data="otc_live")],
        ])
        await update.message.reply_text(
            f'{ce(E_STATS, "")} <b>𝐎𝐓𝐂 𝐋𝐈𝐕𝐄 𝐒𝐈𝐆𝐍𝐀𝐋</b>\n\n'
            f'{ce(E_DIAMOND, "")} <b>𝐀𝐬𝐬𝐞𝐭:</b> {sig["asset"]}\n'
            f'{sig["icon"]} <b>𝐃𝐢𝐫𝐞𝐜𝐭𝐢𝐨𝐧:</b> {sig["direction"]}\n'
            f'{ce(E_CLOCK, "")} <b>𝐄𝐧𝐭𝐫𝐲:</b> {sig["entry"]} (1 Min)\n'
            f'{ce(E_TARGET, "")} <b>𝐂𝐨𝐧𝐟𝐢𝐝𝐞𝐧𝐜𝐞:</b> {sig["conf"]}%',
            reply_markup=kb,
            parse_mode="HTML",
        )
        return
    if text == "𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓":
        kb = InlineKeyboardMarkup([[btn("𝐎𝐏𝐄𝐍 𝐎𝐅𝐅𝐈𝐂𝐈𝐀𝐋 𝐁𝐎𝐓", "primary", E_CROWN, url=OTHER_BOT_LINK)]])
        await update.message.reply_text(f'{ce(E_BOT, "")} <b>𝐎𝐩𝐞𝐧 @MK_TRADER_OFFICIAL_BOT:</b>', reply_markup=kb, parse_mode="HTML")
        return

    if user.id == ADMIN_USER_ID and ("btn1:" in text.lower() or "btn2:" in text.lower()):
        draft_id, draft = get_pending_draft()
        if not draft:
            return
        parsed = parse_custom_buttons_input(text)
        if len(parsed) < 2:
            await update.message.reply_text(f'{ce(E_WARN, "")} <b>Kam se kam 2 buttons bhejein.</b>', parse_mode="HTML")
            return
        draft["buttons"] = parsed
        save_pending_draft(draft_id, draft)
        ctrl_kb = InlineKeyboardMarkup([
            [btn("𝐂𝐎𝐍𝐅𝐈𝐑𝐌 & 𝐒𝐄𝐍𝐃", "success", E_CHECK, callback_data=f"bcast3_send:{draft_id}")],
            [btn("𝐂𝐀𝐍𝐂𝐄𝐋", "danger", E_CROSS, callback_data=f"bcast3_cancel:{draft_id}")],
        ])
        await update.message.reply_text(
            f'{ce(E_STARS, "")} <b>Preview ({len(parsed)} Buttons)</b>',
            reply_markup=build_markup_from_buttons_spec(parsed),
            parse_mode="HTML",
        )
        await update.message.reply_text(f'{ce(E_CHECK, "")} <b>Confirm to broadcast:</b>', reply_markup=ctrl_kb, parse_mode="HTML")


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    data = query.data or ""
    chat_id = query.message.chat.id
    msg_id = query.message.message_id

    if data == "back_home":
        await context.bot.edit_message_text(build_dashboard_text(user), chat_id=chat_id, message_id=msg_id, reply_markup=main_menu_keyboard(), parse_mode="HTML", disable_web_page_preview=True)
    elif data == "my_profile":
        await context.bot.edit_message_text(build_profile_text(user), chat_id=chat_id, message_id=msg_id, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    elif data in ("otc_live", "analysis_signals"):
        sig = analyze_setup("analysis" if data == "analysis_signals" else "otc")
        kb = InlineKeyboardMarkup([
            [btn("𝐖𝐈𝐍 (𝐈𝐓𝐌)", "success", E_CHECK, callback_data="signal_win"), btn("𝐋𝐎𝐒𝐒 (𝐎𝐓𝐌)", "danger", E_WARN, callback_data="signal_loss")],
            [btn("𝐍𝐄𝐖 𝐒𝐈𝐆𝐍𝐀𝐋", "primary", E_LIGHTNING, callback_data=data)],
            [btn("𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃", "primary", E_CROWN, callback_data="back_home")],
        ])
        await context.bot.edit_message_text(
            f'{ce(E_STATS, "")} <b>{"𝐀𝐍𝐀𝐋𝐘𝐒𝐈𝐒" if data == "analysis_signals" else "𝐎𝐓𝐂 𝐋𝐈𝐕𝐄"} 𝐒𝐈𝐆𝐍𝐀𝐋</b>\n\n'
            f'{ce(E_DIAMOND, "")} <b>𝐀𝐬𝐬𝐞𝐭:</b> {sig["asset"]}\n'
            f'{sig["icon"]} <b>𝐃𝐢𝐫𝐞𝐜𝐭𝐢𝐨𝐧:</b> {sig["direction"]}\n'
            f'{ce(E_CLOCK, "")} <b>𝐄𝐧𝐭𝐫𝐲:</b> {sig["entry"]} (1 Min)\n'
            f'{ce(E_TARGET, "")} <b>𝐂𝐨𝐧𝐟𝐢𝐝𝐞𝐧𝐜𝐞:</b> {sig["conf"]}%',
            chat_id=chat_id, message_id=msg_id, reply_markup=kb, parse_mode="HTML",
        )
    elif data in ("signal_win", "signal_loss"):
        get_next_count(WIN_COUNTER_KEY if data == "signal_win" else LOSS_COUNTER_KEY)
        acc = get_accuracy_summary()
        await context.bot.edit_message_text(
            f'{ce(E_CHECK if data == "signal_win" else E_WARN, "")} <b>Updated Accuracy:</b> <code>{acc["win_rate"]}% ({acc["wins"]}W / {acc["losses"]}L)</code>',
            chat_id=chat_id, message_id=msg_id, reply_markup=main_menu_keyboard(), parse_mode="HTML",
        )
    elif data == "admin_refresh_stats" and user and user.id == ADMIN_USER_ID:
        await context.bot.edit_message_text(build_stats_message(get_full_activity_stats()), chat_id=chat_id, message_id=msg_id, reply_markup=stats_refresh_keyboard(), parse_mode="HTML")
    elif data.startswith("bcast3_send:") and user and user.id == ADMIN_USER_ID:
        draft_id = data.split(":", 1)[1]
        _, draft = get_pending_draft(draft_id)
        if not draft:
            await context.bot.edit_message_text("Draft expired.", chat_id=chat_id, message_id=msg_id)
            return
        res = await deliver_to_users(
            context, int(draft["from_chat_id"]), int(draft["message_id"]),
            None if draft.get("is_sticker") else draft.get("text_or_caption"),
            None if draft.get("is_sticker") else build_markup_from_buttons_spec(draft.get("buttons", [])),
            draft.get("photo_file_id"), draft.get("sticker_file_id") if draft.get("is_sticker") else None,
            None if draft.get("is_sticker") else draft.get("plain_text"),
        )
        get_next_count(CHANNEL_POST_COUNTER_KEY)
        delete_pending_draft(draft_id)
        await context.bot.edit_message_text(build_broadcast_report_text(draft.get("channel_title") or BOT_NAME, res), chat_id=chat_id, message_id=msg_id, parse_mode="HTML")
    elif data.startswith("bcast3_cancel:") and user and user.id == ADMIN_USER_ID:
        draft_id = data.split(":", 1)[1]
        delete_pending_draft(draft_id)
        await context.bot.edit_message_text(f'{ce(E_CROSS, "")} <b>Draft cancelled.</b>', chat_id=chat_id, message_id=msg_id, parse_mode="HTML")


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            payload = json.loads(raw.decode("utf-8"))

            async def run():
                app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
                app.add_handler(ChatJoinRequestHandler(handle_join_request))
                app.add_handler(CommandHandler("start", start_command))
                app.add_handler(CommandHandler("profile", profile_command))
                app.add_handler(CommandHandler("stats", stats_command))
                app.add_handler(CommandHandler("set_hook", set_hook_command))
                app.add_handler(CommandHandler("reset_blocked", reset_blocked_command))
                app.add_handler(CallbackQueryHandler(callback_handler))
                app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_router))
                app.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POST | filters.UpdateType.EDITED_CHANNEL_POST, forward_channel_posts))
                async with app:
                    await app.process_update(Update.de_json(payload, app.bot))

            asyncio.run(run())
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
        except Exception as e:
            logging.error(f"Webhook error: {e}")
            self.send_response(500)
            self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(f"{BOT_NAME} upgraded webhook active!".encode("utf-8"))
