import logging
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ConversationHandler, filters, ContextTypes
)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ── CONFIG ──────────────────────────────────────────
BOT_TOKEN  = os.getenv("BOT_TOKEN", "8770192447:AAHJwpuMFbY_6Aq1MAapF5u4f3yXPMqqx7U")
ADMIN_ID   = int(os.getenv("ADMIN_ID", "8770192447"))  # числовой ID

# ── CONVERSATION STATES ──────────────────────────────
NAME, PHONE, ADDRESS, SERVICE, TIME_SLOT, CONFIRM = range(6)

SERVICES = [
    "⚡ Электрика",
    "🚿 Сантехника",
    "🪑 Сборка мебели",
    "🔩 Монтаж и навес",
    "🚪 Двери и замки",
    "🧹 Клининг и химчистка",
    "❓ Другое",
]

TIME_SLOTS = [
    "🔥 Как можно быстрее",
    "🌅 Сегодня утром (9:00–12:00)",
    "☀️ Сегодня днём (12:00–17:00)",
    "🌆 Сегодня вечером (17:00–21:00)",
    "📅 Завтра — уточним по телефону",
]

# ── KEYBOARDS ────────────────────────────────────────
def kb_services():
    rows = [[KeyboardButton(s)] for s in SERVICES]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=True)

def kb_time():
    rows = [[KeyboardButton(t)] for t in TIME_SLOTS]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=True)

def kb_phone():
    return ReplyKeyboardMarkup(
        [[KeyboardButton("📱 Отправить мой номер", request_contact=True)]],
        resize_keyboard=True, one_time_keyboard=True
    )

def kb_confirm():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Всё верно, отправить", callback_data="confirm")],
        [InlineKeyboardButton("✏️ Изменить", callback_data="restart")],
    ])

def kb_admin(user_id, username):
    uname = f"@{username}" if username else f"tg://user?id={user_id}"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Принять заявку", callback_data=f"accept:{user_id}")],
        [InlineKeyboardButton("📞 Написать клиенту", url=f"tg://user?id={user_id}")],
    ])

# ── HANDLERS ─────────────────────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.clear()
    text = (
        "👋 Добро пожаловать в *ProMaster24*!\n\n"
        "Мы решаем бытовые проблемы в Ташкенте:\n"
        "электрика, сантехника, сборка мебели и многое другое.\n\n"
        "⚡ Выезд за *60 минут*\n"
        "🛡️ Гарантия *12 месяцев*\n"
        "💰 Цена известна *заранее*\n\n"
        "Чтобы вызвать мастера — нажмите кнопку ниже 👇"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔧 Вызвать мастера", callback_data="new_order")],
        [InlineKeyboardButton("📞 Позвонить: +998 99 515-44-51", url="tel:+998995154451")],
    ])
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)

async def new_order_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    ctx.user_data.clear()
    await query.message.reply_text(
        "👤 Как вас зовут?\n\n_Напишите ваше имя:_",
        parse_mode="Markdown"
    )
    return NAME

async def get_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["name"] = update.message.text.strip()
    await update.message.reply_text(
        f"Отлично, *{ctx.user_data['name']}*! 👍\n\n"
        "📞 Укажите ваш номер телефона:",
        parse_mode="Markdown",
        reply_markup=kb_phone()
    )
    return PHONE

async def get_phone(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.message.contact:
        phone = update.message.contact.phone_number
    else:
        phone = update.message.text.strip()
    ctx.user_data["phone"] = phone

    from telegram import ReplyKeyboardRemove
    await update.message.reply_text(
        "🏠 Укажите ваш адрес:\n\n_Например: Юнусабад, ул. Амира Темура 15_",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove()
    )
    return ADDRESS

async def get_address(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["address"] = update.message.text.strip()
    await update.message.reply_text(
        "🔧 Выберите услугу:",
        reply_markup=kb_services()
    )
    return SERVICE

async def get_service(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text not in SERVICES:
        await update.message.reply_text("Пожалуйста, выберите услугу из списка 👇", reply_markup=kb_services())
        return SERVICE
    ctx.user_data["service"] = text
    await update.message.reply_text(
        "🕐 Когда вам удобно принять мастера?",
        reply_markup=kb_time()
    )
    return TIME_SLOT

async def get_time(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text not in TIME_SLOTS:
        await update.message.reply_text("Пожалуйста, выберите время из списка 👇", reply_markup=kb_time())
        return TIME_SLOT
    ctx.user_data["time"] = text

    d = ctx.user_data
    summary = (
        "📋 *Проверьте вашу заявку:*\n\n"
        f"👤 Имя: {d['name']}\n"
        f"📞 Телефон: {d['phone']}\n"
        f"🏠 Адрес: {d['address']}\n"
        f"🔧 Услуга: {d['service']}\n"
        f"🕐 Время: {d['time']}\n\n"
        "Всё верно?"
    )
    await update.message.reply_text(summary, parse_mode="Markdown", reply_markup=kb_confirm())
    return CONFIRM

async def confirm_order(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "restart":
        await query.message.reply_text(
            "👤 Хорошо, начнём заново.\n\nКак вас зовут?",
        )
        ctx.user_data.clear()
        return NAME

    # ── Send to client ──
    await query.message.reply_text(
        "✅ *Заявка принята!*\n\n"
        "Мы перезвоним вам в течение *5 минут* и подтвердим время приезда мастера.\n\n"
        "📍 Мастер приедет по вашему адресу\n"
        "💰 Цена будет озвучена до начала работ\n"
        "🛡️ Гарантия на все работы — 12 месяцев\n\n"
        "Если нужно срочно — звоните:\n📞 *+998 99 515-44-51*",
        parse_mode="Markdown"
    )

    # ── Send to admin ──
    d = ctx.user_data
    user = query.from_user
    username = user.username or "—"
    order_text = (
        "🔔 *НОВАЯ ЗАЯВКА!*\n"
        "━━━━━━━━━━━━━━━━\n"
        f"👤 Имя: *{d['name']}*\n"
        f"📞 Телефон: *{d['phone']}*\n"
        f"🏠 Адрес: *{d['address']}*\n"
        f"🔧 Услуга: *{d['service']}*\n"
        f"🕐 Время: *{d['time']}*\n"
        "━━━━━━━━━━━━━━━━\n"
        f"👻 TG: @{username} | ID: `{user.id}`"
    )
    await ctx.bot.send_message(
        chat_id=ADMIN_ID,
        text=order_text,
        parse_mode="Markdown",
        reply_markup=kb_admin(user.id, user.username)
    )
    return ConversationHandler.END

async def accept_order_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin pressed 'Accept' button"""
    query = update.callback_query
    await query.answer("✅ Заявка принята!")
    client_id = int(query.data.split(":")[1])

    # Edit admin message
    await query.edit_message_reply_markup(reply_markup=None)
    await query.message.reply_text("✅ Заявка принята. Клиент уведомлён.")

    # Notify client
    try:
        await ctx.bot.send_message(
            chat_id=client_id,
            text=(
                "✅ *Ваша заявка принята!*\n\n"
                "Диспетчер подтвердил заявку. Мастер скоро свяжется с вами.\n\n"
                "Если срочно — звоните: 📞 *+998 99 515-44-51*"
            ),
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.warning(f"Could not notify client {client_id}: {e}")

async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    from telegram import ReplyKeyboardRemove
    ctx.user_data.clear()
    await update.message.reply_text(
        "Отменено. Напишите /start чтобы начать заново.",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END

async def unknown(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Напишите /start чтобы начать 👋"
    )

# ── MAIN ─────────────────────────────────────────────

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(new_order_callback, pattern="^new_order$")],
        states={
            NAME:      [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            PHONE:     [MessageHandler(filters.CONTACT | (filters.TEXT & ~filters.COMMAND), get_phone)],
            ADDRESS:   [MessageHandler(filters.TEXT & ~filters.COMMAND, get_address)],
            SERVICE:   [MessageHandler(filters.TEXT & ~filters.COMMAND, get_service)],
            TIME_SLOT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_time)],
            CONFIRM:   [CallbackQueryHandler(confirm_order, pattern="^(confirm|restart)$")],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv)
    app.add_handler(CallbackQueryHandler(accept_order_admin, pattern="^accept:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown))

    logger.info("🤖 ProMaster24 bot started!")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
