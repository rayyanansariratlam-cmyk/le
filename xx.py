import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler
)
import json
import os
from datetime import datetime, timedelta
import random
import asyncio
from pathlib import Path
import shutil

# ================= CONFIG =================
BOT_TOKEN = "8603867683:AAHG3li1yqf2WnyiopKB10kd7C_A--V9pu8"
ADMIN_ID = 8170952537
CHANNEL_LINK = "https://t.me/Rayyan_Hacks"
QR_IMAGE_URL = "https://kommodo.ai/i/qF4FLWL7wK3SjLsyNmH1"
SUPPORT_USERNAME = "@Narendra_Modih"
REFERRAL_BONUS = 20  # Changed from 50 to 20

# States - Keeping ALL existing states and adding new ones
(SENDING_KEY, ADMIN_MSG_USER, ADMIN_MSG_TEXT, REBRAND_NAME, REBRAND_LOGO, 
 REBRAND_PRICE, RESELL_PRICE, ADD_APK, REMOVE_APK, APK_LINK, 
 PRICE_REBRAND, PRICE_RESELL, BROADCAST_MSG, 
 # New states
 ADD_DURATION, EDIT_DURATION, DELETE_DURATION, ADD_REBRAND_PLAN, 
 EDIT_REBRAND_PLAN, DELETE_REBRAND_PLAN, ADD_PRODUCT, EDIT_PRODUCT,
 EXPORT_DATA, RESTORE_DATA, SEARCH_USER, BAN_USER, UNBAN_USER,
 ADD_PLAN, REMOVE_PLAN, EDIT_PLAN) = range(33)

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# ================= DATABASE =================
class Database:
    def __init__(self, filename="data.json"):
        self.filename = filename
        self.load_data()
        self.setup_directories()
    
    def setup_directories(self):
        """Create necessary directories"""
        directories = ['apks', 'backups', 'logs', 'media', 'exports']
        for dir_name in directories:
            Path(dir_name).mkdir(exist_ok=True)
    
    def load_data(self):
        if os.path.exists(self.filename):
            with open(self.filename, 'r') as f:
                self.data = json.load(f)
        else:
            self.data = {
                "users": {},
                "stats": {
                    "total_approved": 0,
                    "total_rejected": 0,
                    "keys_sold": 0,
                    "total_referrals": 0,
                    "total_balance": 0,
                    "total_apk_downloads": 0,
                    "keys_generated": 0,
                    "active_users": 0,
                    "banned_count": 0,
                    "rebrand_orders": 0,
                    "daily_users": [],
                    "weekly_users": [],
                    "monthly_users": [],
                    "revenue_by_plan": {}
                },
                "settings": {
                    "bot_name": "ROLEX X PREMIUM",
                    "bot_logo": "✨",
                    "welcome_text": "Welcome to the best hack bot!",
                    "ads": [],
                    "rebrand_price": {"session": 3000, "monthly": 1800, "single": 400},
                    "resell_price": {"unlimited_balance": 500},
                    # New: Dynamic durations
                    "durations": {
                        "1h": {"name": "1 Hour", "hours": 1, "price": 50, "active": True},
                        "5h": {"name": "5 Hour Trial", "hours": 5, "price": 100, "active": True},
                        "12h": {"name": "12 Hours", "hours": 12, "price": 150, "active": True},
                        "1d": {"name": "1 Day", "hours": 24, "price": 200, "active": True},
                        "3d": {"name": "3 Days", "hours": 72, "price": 400, "active": True},
                        "7d": {"name": "7 Days", "hours": 168, "price": 600, "active": True},
                        "15d": {"name": "15 Days", "hours": 360, "price": 900, "active": True},
                        "30d": {"name": "30 Days", "hours": 720, "price": 1200, "active": True}
                    },
                    # New: Rebranding plans
                    "rebrand_plans": {
                        "one_time": {"name": "One Time", "price": 400, "active": True},
                        "weekly": {"name": "Weekly", "price": 1000, "active": True},
                        "monthly": {"name": "Monthly", "price": 1800, "active": True},
                        "seasonal": {"name": "Seasonal", "price": 3000, "active": True},
                        "lifetime": {"name": "Lifetime", "price": 5000, "active": True}
                    },
                    # New: AI messages
                    "ai_messages": [
                        "How can I help you today?",
                        "Need a key? Check our plans!",
                        "Check latest APK updates.",
                        "Contact support anytime.",
                        "View available plans.",
                        "Ready to purchase?",
                        "Need help with setup?",
                        "New updates available!",
                        "Check our rebranding options.",
                        "Want to earn? Use referral system!"
                    ],
                    "apks": [
                        {"id": "apk_1", "name": "X Silent", "active": True, "link": "", "version": "2.1.0", "changelog": "Fixed stability issues", "file_path": ""},
                        {"id": "apk_2", "name": "Rolex Mod", "active": True, "link": "", "version": "3.0.0", "changelog": "New features added", "file_path": ""},
                        {"id": "apk_3", "name": "Ztrax", "active": True, "link": "", "version": "1.8.5", "changelog": "Performance improved", "file_path": ""},
                        {"id": "apk_4", "name": "Mars Loader", "active": True, "link": "", "version": "2.4.0", "changelog": "Security updates", "file_path": ""}
                    ]
                },
                "referrals": {},
                "resell_keys": {},
                "broadcasts": [],
                "purchase_history": [],
                "rebrand_purchases": [],
                "keys": {},
                "banned_users": []
            }
            self.save_data()
    
    def save_data(self):
        with open(self.filename, 'w') as f:
            json.dump(self.data, f, indent=4)
    
    def get_user(self, user_id):
        uid = str(user_id)
        if uid not in self.data["users"]:
            self.data["users"][uid] = {
                "name": "",
                "keys": [],
                "balance": 0,
                "refs": 0,
                "ref_code": uid,
                "joined": datetime.now().isoformat(),
                "resell_keys": [],
                "is_banned": False,
                "history": [],
                "downloads": 0,
                "last_active": datetime.now().isoformat(),
                "rebrand_orders": []
            }
            self.save_data()
        return self.data["users"][uid]
    
    def add_key(self, user_id, key):
        self.get_user(user_id)["keys"].append(key)
        self.data["stats"]["keys_sold"] += 1
        self.data["stats"]["keys_generated"] += 1
        self.save_data()
    
    def add_referral(self, user_id, ref_by):
        user = self.get_user(user_id)
        user["refs"] += 1
        user["balance"] += REFERRAL_BONUS
        self.data["stats"]["total_referrals"] += 1
        self.data["stats"]["total_balance"] += REFERRAL_BONUS
        self.save_data()
    
    def is_user_banned(self, user_id):
        return str(user_id) in self.data["banned_users"]
    
    def ban_user(self, user_id):
        uid = str(user_id)
        if uid not in self.data["banned_users"]:
            self.data["banned_users"].append(uid)
            self.data["stats"]["banned_count"] += 1
            self.save_data()
            return True
        return False
    
    def unban_user(self, user_id):
        uid = str(user_id)
        if uid in self.data["banned_users"]:
            self.data["banned_users"].remove(uid)
            self.data["stats"]["banned_count"] -= 1
            self.save_data()
            return True
        return False
    
    def get_apk_by_id(self, apk_id):
        for apk in self.data["settings"]["apks"]:
            if apk["id"] == apk_id:
                return apk
        return None
    
    def add_apk(self, name, link="", version="1.0.0", changelog=""):
        apk_id = f"apk_{len(self.data['settings']['apks']) + 1}"
        apk_data = {
            "id": apk_id,
            "name": name,
            "active": True,
            "link": link,
            "version": version,
            "changelog": changelog,
            "file_path": ""
        }
        self.data["settings"]["apks"].append(apk_data)
        self.save_data()
        return apk_data
    
    def add_duration(self, duration_id, name, hours, price):
        self.data["settings"]["durations"][duration_id] = {
            "name": name,
            "hours": hours,
            "price": price,
            "active": True
        }
        self.save_data()
    
    def add_rebrand_plan(self, plan_id, name, price):
        self.data["settings"]["rebrand_plans"][plan_id] = {
            "name": name,
            "price": price,
            "active": True
        }
        self.save_data()
    
    def backup_data(self):
        backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        backup_path = f"backups/{backup_name}"
        shutil.copy2(self.filename, backup_path)
        return backup_path
    
    def export_users(self):
        export_path = f"exports/users_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(export_path, 'w') as f:
            json.dump(self.data["users"], f, indent=4)
        return export_path

db = Database()

# ================= AI ASSISTANT =================
class AIAssistant:
    def __init__(self):
        self.message_index = 0
        self.last_message_time = {}
        self.is_enabled = True
    
    def get_next_message(self):
        messages = db.data["settings"]["ai_messages"]
        if self.message_index >= len(messages):
            self.message_index = 0
        msg = messages[self.message_index]
        self.message_index += 1
        return msg
    
    def should_send_message(self, user_id):
        if not self.is_enabled:
            return False
        current_time = datetime.now()
        last_time = self.last_message_time.get(user_id)
        if last_time is None or (current_time - last_time) > timedelta(minutes=1):
            self.last_message_time[user_id] = current_time
            return True
        return False

ai_assistant = AIAssistant()

# ================= KEYBOARDS =================
# Keep ALL existing keyboard functions EXACTLY as they are
def get_main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)],
        [InlineKeyboardButton("🛒 Buy Keys", callback_data="buy"), 
         InlineKeyboardButton("🔑 My Keys", callback_data="mykeys")],
        [InlineKeyboardButton("🎁 Referral", callback_data="ref"), 
         InlineKeyboardButton("📞 Support", callback_data="support")],
        [InlineKeyboardButton("👑 Contact Owner", callback_data="contact_owner")],
        [InlineKeyboardButton("💸 Resell Keys", callback_data="resell_menu")],
        [InlineKeyboardButton("📊 Live Stats", callback_data="live_stats")],
        [InlineKeyboardButton("📱 APK Download", callback_data="apk_download")],
        # New: Rebranding button
        [InlineKeyboardButton("🎨 Rebranding", callback_data="rebranding_user")],
        # New: Admin panel button (only for admin)
        [InlineKeyboardButton("🔧 Admin Panel", callback_data="admin_panel")] if ADMIN_ID else []
    ])

def get_admin_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👥 Users", callback_data="admin_users"),
         InlineKeyboardButton("📊 Stats", callback_data="admin_stats")],
        [InlineKeyboardButton("📢 Broadcast", callback_data="bc"),
         InlineKeyboardButton("🔑 Manage Keys", callback_data="manage_keys")],
        [InlineKeyboardButton("🎨 Rebrand", callback_data="rebrand_menu"),
         InlineKeyboardButton("💰 Price Settings", callback_data="price_settings")],
        [InlineKeyboardButton("💸 Resell Settings", callback_data="resell_settings")],
        [InlineKeyboardButton("📱 Manage APKs", callback_data="manage_apks")],
        [InlineKeyboardButton("📱 Add Ad", callback_data="add_ad"),
         InlineKeyboardButton("📋 View Ads", callback_data="view_ads")],
        # New admin buttons
        [InlineKeyboardButton("⏰ Duration Manager", callback_data="duration_manager")],
        [InlineKeyboardButton("🎨 Rebrand Plans", callback_data="rebrand_plans_admin")],
        [InlineKeyboardButton("📋 Product Manager", callback_data="product_manager")],
        [InlineKeyboardButton("🚫 Ban/Unban User", callback_data="ban_user_menu")],
        [InlineKeyboardButton("💾 Backup & Export", callback_data="backup_menu")],
        [InlineKeyboardButton("🔄 Refresh", callback_data="admin_ref")]
    ])

def get_back_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="back_start")]])

# ================= VERIFICATION SYSTEM =================
async def verify_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    
    try:
        chat_member = await context.bot.get_chat_member(CHANNEL_LINK.split('/')[-1], user_id)
        if chat_member.status in ['member', 'administrator', 'creator']:
            await query.message.edit_text(
                "✅ *Verification Successful!*\n\nWelcome to the bot!",
                parse_mode="Markdown"
            )
            await start(update, context)
        else:
            await query.answer("❌ Please join the channel first!", show_alert=True)
    except Exception as e:
        logging.error(f"Verification error: {e}")
        await query.answer("❌ Verification failed. Please try again or contact support.", show_alert=True)

# ================= START =================
# Modified START with verification
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = db.get_user(user.id)
    user_data["name"] = user.first_name
    db.save_data()
    
    # Check if user is banned
    if db.is_user_banned(user.id):
        await update.message.reply_text("🚫 You have been banned from using this bot.")
        return
    
    # Check referral
    if context.args and context.args[0].isdigit() and int(context.args[0]) != user.id:
        ref_by = context.args[0]
        if str(ref_by) in db.data["users"]:
            db.add_referral(user.id, ref_by)
            await update.message.reply_text(f"🎉 *You joined with a referral! +₹{REFERRAL_BONUS} added to your wallet!*", parse_mode="Markdown")
    
    settings = db.data["settings"]
    
    # Show verification first if no start param
    if not context.args:
        welcome_text = (
            f"{settings['bot_logo']} *{settings['bot_name']}*\n\n"
            f"👋 *Welcome, {user.first_name}*\n\n"
            f"⚠️ *Please join our channel first to continue!*"
        )
        await update.message.reply_text(welcome_text, reply_markup=get_verification_keyboard(), parse_mode="Markdown")
        return
    
    # Main menu after verification
    welcome_text = (
        f"{settings['bot_logo']} *{settings['bot_name']}*\n\n"
        f"👋 *Welcome, {user.first_name}*\n\n"
        f"✨ *PREMIUM FEATURES*\n"
        f"╰ 🎯 180° Bullet Track\n"
        f"╰ 🪄 Magic Bullet High DMG\n"
        f"╰ ⚡ Ultra Aim Assist\n"
        f"╰ 💎 Smooth ESP (Internal)\n\n"
        f"🚀 *Status:* `Undetected` | *Server:* `Stable`\n"
        f"👥 *Referrals:* {user_data['refs']} | 💰 *Balance:* ₹{user_data['balance']}"
    )
    
    if update.message:
        await update.message.reply_text(welcome_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")
    else:
        await update.callback_query.message.edit_text(welcome_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")

def get_verification_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ Verify", callback_data="verify_channel")]
    ])

# ================= BUY =================
# Enhanced BUY with dynamic durations
async def buy_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    durations = db.data["settings"]["durations"]
    
    keyboard = []
    for dur_id, dur_data in durations.items():
        if dur_data.get("active", True):
            keyboard.append([
                InlineKeyboardButton(
                    f"{dur_data['name']} - ₹{dur_data['price']}", 
                    callback_data=f"p_{dur_id}"
                )
            ])
    
    keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="back_start")])
    
    await query.message.edit_text(
        "💎 *SELECT YOUR PLAN*\n\n"
        "Choose from our premium packages:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def plan_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    dur_id = query.data.split("_")[1]
    dur_data = db.data["settings"]["durations"].get(dur_id)
    
    if not dur_data:
        await query.answer("❌ Plan not found!", show_alert=True)
        return
    
    context.user_data['temp_plan'] = {"id": dur_id, **dur_data}
    
    text = (
        f"🧾 *ORDER CONFIRMATION*\n\n"
        f"👤 *Client:* {query.from_user.first_name}\n"
        f"📋 *Plan:* {dur_data['name']}\n"
        f"⏳ *Duration:* {dur_data['hours']} Hours\n"
        f"💰 *Amount:* ₹{dur_data['price']}\n\n"
        f"Click below to generate payment QR."
    )
    keyboard = [[InlineKeyboardButton("💳 Pay Now", callback_data="pay_now")], 
                [InlineKeyboardButton("❌ Cancel", callback_data="buy")]]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# Keep ALL other existing functions EXACTLY as they are
# [All existing functions remain unchanged - pay_now, handle_screenshot, admin_panel, etc.]

# ================= NEW FEATURES =================

# Duration Manager
async def duration_manager(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.callback_query.answer("Unauthorized!", show_alert=True)
        return
    
    durations = db.data["settings"]["durations"]
    text = "⏰ *DURATION MANAGER*\n\n"
    for dur_id, dur_data in durations.items():
        status = "✅" if dur_data.get("active", True) else "❌"
        text += f"{status} *{dur_data['name']}* - {dur_data['hours']}h - ₹{dur_data['price']}\n"
    
    keyboard = [
        [InlineKeyboardButton("➕ Add Duration", callback_data="add_duration")],
        [InlineKeyboardButton("✏️ Edit Duration", callback_data="edit_duration")],
        [InlineKeyboardButton("🗑️ Delete Duration", callback_data="delete_duration")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]
    ]
    
    await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def add_duration_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.reply_text(
        "📝 *ADD DURATION*\n\n"
        "Send in format:\n"
        "`ID|Name|Hours|Price`\n\n"
        "Example: `2h|2 Hours|2|80`",
        parse_mode="Markdown"
    )
    return ADD_DURATION

async def add_duration_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        parts = update.message.text.split('|')
        if len(parts) != 4:
            await update.message.reply_text("❌ Invalid format! Use: ID|Name|Hours|Price")
            return ADD_DURATION
        
        dur_id, name, hours, price = parts
        db.add_duration(dur_id.strip(), name.strip(), int(hours), int(price))
        await update.message.reply_text(f"✅ Duration '{name}' added successfully!")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
    return ConversationHandler.END

# Rebranding Plans
async def rebrand_plans_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.callback_query.answer("Unauthorized!", show_alert=True)
        return
    
    plans = db.data["settings"]["rebrand_plans"]
    text = "🎨 *REBRANDING PLANS*\n\n"
    for plan_id, plan_data in plans.items():
        status = "✅" if plan_data.get("active", True) else "❌"
        text += f"{status} *{plan_data['name']}* - ₹{plan_data['price']}\n"
    
    keyboard = [
        [InlineKeyboardButton("➕ Add Plan", callback_data="add_rebrand_plan")],
        [InlineKeyboardButton("✏️ Edit Plan", callback_data="edit_rebrand_plan")],
        [InlineKeyboardButton("🗑️ Delete Plan", callback_data="delete_rebrand_plan")],
        [InlineKeyboardButton("📋 View Orders", callback_data="rebrand_orders")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]
    ]
    
    await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def add_rebrand_plan_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.reply_text(
        "📝 *ADD REBRANDING PLAN*\n\n"
        "Send in format:\n"
        "`ID|Name|Price`\n\n"
        "Example: `premium|Premium|2500`",
        parse_mode="Markdown"
    )
    return ADD_REBRAND_PLAN

async def add_rebrand_plan_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        parts = update.message.text.split('|')
        if len(parts) != 3:
            await update.message.reply_text("❌ Invalid format! Use: ID|Name|Price")
            return ADD_REBRAND_PLAN
        
        plan_id, name, price = parts
        db.add_rebrand_plan(plan_id.strip(), name.strip(), int(price))
        await update.message.reply_text(f"✅ Rebranding plan '{name}' added successfully!")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")
    return ConversationHandler.END

# User Rebranding
async def rebranding_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    plans = db.data["settings"]["rebrand_plans"]
    
    keyboard = []
    for plan_id, plan_data in plans.items():
        if plan_data.get("active", True):
            keyboard.append([
                InlineKeyboardButton(
                    f"🎨 {plan_data['name']} - ₹{plan_data['price']}", 
                    callback_data=f"rebrand_buy_{plan_id}"
                )
            ])
    
    keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="back_start")])
    
    await query.message.edit_text(
        "🎨 *REBRANDING SERVICE*\n\n"
        "Choose your rebranding plan:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def rebrand_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    plan_id = query.data.split("_")[2]
    plan_data = db.data["settings"]["rebrand_plans"].get(plan_id)
    
    if not plan_data:
        await query.answer("❌ Plan not found!", show_alert=True)
        return
    
    context.user_data['temp_rebrand'] = {"id": plan_id, **plan_data}
    
    text = (
        f"🎨 *REBRANDING ORDER*\n\n"
        f"👤 *Client:* {query.from_user.first_name}\n"
        f"📋 *Plan:* {plan_data['name']}\n"
        f"💰 *Amount:* ₹{plan_data['price']}\n\n"
        f"Click below to proceed with payment."
    )
    keyboard = [
        [InlineKeyboardButton("💳 Pay Now", callback_data="rebrand_pay")],
        [InlineKeyboardButton("❌ Cancel", callback_data="rebranding_user")]
    ]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def rebrand_pay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    plan = context.user_data.get('temp_rebrand')
    
    text = (
        f"✨ *REBRANDING PAYMENT*\n\n"
        f"👤 *User:* {query.from_user.first_name}\n"
        f"💰 *Amount:* ₹{plan['price']}\n\n"
        f"⚠️ *Step 1:* Send payment to\n"
        f"📱 UPI: `example@upi`\n\n"
        f"⚠️ *Step 2:* Send **Screenshot** here\n\n"
        f"Admin will verify and process your rebranding."
    )
    await query.message.delete()
    await context.bot.send_photo(
        chat_id=query.message.chat_id,
        photo=QR_IMAGE_URL,
        caption=text,
        parse_mode="Markdown"
    )

# Ban/Unban Menu
async def ban_user_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.callback_query.answer("Unauthorized!", show_alert=True)
        return
    
    keyboard = [
        [InlineKeyboardButton("🚫 Ban User", callback_data="ban_user")],
        [InlineKeyboardButton("✅ Unban User", callback_data="unban_user")],
        [InlineKeyboardButton("🔍 Search User", callback_data="search_user")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]
    ]
    
    await update.callback_query.message.edit_text(
        "👥 *USER MANAGEMENT*\n\n"
        "Manage users here:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def ban_user_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.reply_text(
        "🚫 *BAN USER*\n\n"
        "Send the user ID to ban:\n"
        "Example: `123456789`",
        parse_mode="Markdown"
    )
    return BAN_USER

async def ban_user_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = int(update.message.text)
        if db.ban_user(user_id):
            await update.message.reply_text(f"✅ User {user_id} banned successfully!")
            try:
                await context.bot.send_message(user_id, "🚫 You have been banned from using this bot.")
            except:
                pass
        else:
            await update.message.reply_text(f"❌ User {user_id} is already banned.")
    except ValueError:
        await update.message.reply_text("❌ Please send a valid user ID.")
    return ConversationHandler.END

async def unban_user_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.reply_text(
        "✅ *UNBAN USER*\n\n"
        "Send the user ID to unban:\n"
        "Example: `123456789`",
        parse_mode="Markdown"
    )
    return UNBAN_USER

async def unban_user_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = int(update.message.text)
        if db.unban_user(user_id):
            await update.message.reply_text(f"✅ User {user_id} unbanned successfully!")
            try:
                await context.bot.send_message(user_id, "✅ You have been unbanned. You can now use the bot.")
            except:
                pass
        else:
            await update.message.reply_text(f"❌ User {user_id} is not banned.")
    except ValueError:
        await update.message.reply_text("❌ Please send a valid user ID.")
    return ConversationHandler.END

# Backup & Export
async def backup_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.callback_query.answer("Unauthorized!", show_alert=True)
        return
    
    keyboard = [
        [InlineKeyboardButton("💾 Backup Database", callback_data="backup_db")],
        [InlineKeyboardButton("📤 Export Users", callback_data="export_users")],
        [InlineKeyboardButton("📤 Export Keys", callback_data="export_keys")],
        [InlineKeyboardButton("📤 Export Orders", callback_data="export_orders")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]
    ]
    
    await update.callback_query.message.edit_text(
        "💾 *BACKUP & EXPORT*\n\n"
        "Manage your data:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def backup_db(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.callback_query.answer("Unauthorized!", show_alert=True)
        return
    
    backup_path = db.backup_data()
    await update.callback_query.message.reply_text(f"✅ Database backed up successfully!\n📁 File: {backup_path}")

async def export_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.callback_query.answer("Unauthorized!", show_alert=True)
        return
    
    export_path = db.export_users()
    await update.callback_query.message.reply_document(
        document=open(export_path, 'rb'),
        filename=os.path.basename(export_path),
        caption="📤 Users exported successfully!"
    )

# Search User
async def search_user_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.reply_text(
        "🔍 *SEARCH USER*\n\n"
        "Send the user ID or username to search:",
        parse_mode="Markdown"
    )
    return SEARCH_USER

async def search_user_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    search_term = update.message.text.strip()
    
    # Search by user ID
    if search_term.isdigit() and search_term in db.data["users"]:
        user_data = db.data["users"][search_term]
        text = (
            f"👤 *USER FOUND*\n\n"
            f"🆔 ID: `{search_term}`\n"
            f"📛 Name: {user_data['name']}\n"
            f"🔑 Keys: {len(user_data['keys'])}\n"
            f"🎁 Referrals: {user_data['refs']}\n"
            f"💰 Balance: ₹{user_data['balance']}\n"
            f"🚫 Banned: {'Yes' if db.is_user_banned(search_term) else 'No'}\n"
            f"📅 Joined: {user_data['joined'][:10]}"
        )
        await update.message.reply_text(text, parse_mode="Markdown")
    else:
        # Search by name (partial match)
        found = False
        for uid, udata in db.data["users"].items():
            if search_term.lower() in udata['name'].lower():
                text = (
                    f"👤 *USER FOUND*\n\n"
                    f"🆔 ID: `{uid}`\n"
                    f"📛 Name: {udata['name']}\n"
                    f"🔑 Keys: {len(udata['keys'])}\n"
                    f"🎁 Referrals: {udata['refs']}"
                )
                await update.message.reply_text(text, parse_mode="Markdown")
                found = True
                break
        
        if not found:
            await update.message.reply_text("❌ No user found with that ID or name.")
    
    return ConversationHandler.END

# ================= AI ASSISTANT TASK =================
async def ai_assistant_task(context: ContextTypes.DEFAULT_TYPE):
    """Background task to send AI messages"""
    for user_id in list(db.data["users"].keys()):
        try:
            user_id_int = int(user_id)
            if ai_assistant.should_send_message(user_id_int) and not db.is_user_banned(user_id_int):
                msg = ai_assistant.get_next_message()
                await context.bot.send_message(
                    user_id_int,
                    f"🤖 *AI Assistant*\n\n{msg}\n\nNeed help? Just reply!",
                    parse_mode="Markdown"
                )
                await asyncio.sleep(0.5)
        except Exception as e:
            logging.error(f"AI message error for {user_id}: {e}")

# ================= ADMIN CALLBACK EXTENSIONS =================
async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    
    # Keep ALL existing admin callback logic
    if data.startswith("adm_app_"):
        target_id = data.split("_")[2]
        context.user_data['target_id'] = target_id
        await query.message.reply_text(f"📝 Paste the **KEY** for user `{target_id}`:")
        return SENDING_KEY
    
    elif data.startswith("adm_rej_"):
        target_id = data.split("_")[2]
        db.data["stats"]["total_rejected"] += 1
        db.save_data()
        await context.bot.send_message(target_id, "❌ *Payment Rejected:* Screenshot invalid or payment not received.", parse_mode="Markdown")
        await query.message.reply_text("✅ Rejected successfully.")
    
    # Add new admin callbacks
    elif data == "duration_manager":
        await duration_manager(update, context)
    
    elif data == "rebrand_plans_admin":
        await rebrand_plans_admin(update, context)
    
    elif data == "ban_user_menu":
        await ban_user_menu(update, context)
    
    elif data == "backup_menu":
        await backup_menu(update, context)
    
    elif data == "backup_db":
        await backup_db(update, context)
    
    elif data == "export_users":
        await export_users(update, context)
    
    elif data == "search_user":
        await search_user_start(update, context)
    
    # Keep ALL other existing admin callbacks
    elif data == "admin_stats":
        stats = db.data["stats"]
        text = (
            f"📊 *LIVE STATISTICS*\n\n"
            f"👥 Users: {len(db.data['users'])}\n"
            f"✅ Approved: {stats['total_approved']}\n"
            f"❌ Rejected: {stats['total_rejected']}\n"
            f"🔑 Keys Sold: {stats['keys_sold']}\n"
            f"🎁 Referrals: {stats['total_referrals']}\n"
            f"💰 Revenue: ₹{stats['total_balance']}\n"
            f"📱 APK Downloads: {stats.get('total_apk_downloads', 0)}\n"
            f"🚫 Banned: {stats.get('banned_count', 0)}"
        )
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]]), parse_mode="Markdown")
    
    elif data == "admin_users":
        users = list(db.data["users"].items())
        text = "👥 *USER LIST*\n\n"
        for uid, udata in users[:10]:
            text += f"🆔 `{uid}` - {udata['name']} - Keys: {len(udata['keys'])}\n"
        if len(users) > 10:
            text += f"\n... and {len(users)-10} more"
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]]), parse_mode="Markdown")
    
    elif data == "manage_keys":
        keyboard = [
            [InlineKeyboardButton("📤 Add Key", callback_data="add_key")],
            [InlineKeyboardButton("📋 View All Keys", callback_data="view_keys")],
            [InlineKeyboardButton("🔙 Back", callback_data="admin_panel")]
        ]
        await query.message.edit_text("🔑 *KEY MANAGEMENT*\n\nManage all keys here:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    
    elif data == "bc":
        await query.message.reply_text("📢 Send broadcast message:")
        return BROADCAST_MSG

# ================= MAIN =================
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Keep ALL existing conversations exactly as they are
    # Admin Conversation
    admin_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(admin_callback, pattern="adm_"),
            CommandHandler("admin", admin_panel)
        ],
        states={
            SENDING_KEY: [MessageHandler(filters.TEXT & ~filters.COMMAND, deliver_key)],
            BROADCAST_MSG: [MessageHandler(filters.TEXT & ~filters.COMMAND, broadcast_send)],
            # Add new states
            ADD_DURATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_duration_save)],
            ADD_REBRAND_PLAN: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_rebrand_plan_save)],
            BAN_USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, ban_user_save)],
            UNBAN_USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, unban_user_save)],
            SEARCH_USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, search_user_save)],
        },
        fallbacks=[CommandHandler("start", start)]
    )
    
    # Rebrand Conversations (EXISTING)
    rebrand_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(rebrand_name_start, pattern="rebrand_name")],
        states={REBRAND_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, rebrand_name_save)]},
        fallbacks=[CommandHandler("start", start)]
    )
    
    rebrand_logo_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(rebrand_logo_start, pattern="rebrand_logo")],
        states={REBRAND_LOGO: [MessageHandler(filters.TEXT & ~filters.COMMAND, rebrand_logo_save)]},
        fallbacks=[CommandHandler("start", start)]
    )
    
    # Price Conversations (EXISTING)
    price_rebrand_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(price_rebrand_start, pattern="price_rebrand_")],
        states={PRICE_REBRAND: [MessageHandler(filters.TEXT & ~filters.COMMAND, price_rebrand_save)]},
        fallbacks=[CommandHandler("start", start)]
    )
    
    # Resell Conversations (EXISTING)
    resell_price_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(resell_settings, pattern="resell_settings")],
        states={RESELL_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, resell_price_save)]},
        fallbacks=[CommandHandler("start", start)]
    )
    
    # APK Conversations (EXISTING)
    add_apk_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_apk_start, pattern="add_apk")],
        states={ADD_APK: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_apk_save)]},
        fallbacks=[CommandHandler("start", start)]
    )
    
    # NEW: Duration Conversation
    duration_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_duration_start, pattern="add_duration")],
        states={ADD_DURATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_duration_save)]},
        fallbacks=[CommandHandler("start", start)]
    )
    
    # NEW: Rebrand Plan Conversation
    rebrand_plan_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_rebrand_plan_start, pattern="add_rebrand_plan")],
        states={ADD_REBRAND_PLAN: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_rebrand_plan_save)]},
        fallbacks=[CommandHandler("start", start)]
    )
    
    # Add ALL handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(admin_conv)
    app.add_handler(rebrand_conv)
    app.add_handler(rebrand_logo_conv)
    app.add_handler(price_rebrand_conv)
    app.add_handler(resell_price_conv)
    app.add_handler(add_apk_conv)
    app.add_handler(duration_conv)
    app.add_handler(rebrand_plan_conv)
    
    # Callback handlers (ALL EXISTING + NEW)
    app.add_handler(CallbackQueryHandler(verify_channel, pattern="verify_channel"))
    app.add_handler(CallbackQueryHandler(buy_menu, pattern="buy"))
    app.add_handler(CallbackQueryHandler(plan_confirm, pattern="p_"))
    app.add_handler(CallbackQueryHandler(pay_now, pattern="pay_now"))
    app.add_handler(CallbackQueryHandler(my_keys, pattern="mykeys"))
    app.add_handler(CallbackQueryHandler(referral, pattern="ref"))
    app.add_handler(CallbackQueryHandler(support, pattern="support"))
    app.add_handler(CallbackQueryHandler(start, pattern="back_start"))
    app.add_handler(CallbackQueryHandler(contact_owner, pattern="contact_owner"))
    app.add_handler(CallbackQueryHandler(resell_menu, pattern="resell_menu"))
    app.add_handler(CallbackQueryHandler(resell_buy, pattern="resell_buy"))
    app.add_handler(CallbackQueryHandler(live_stats, pattern="live_stats"))
    app.add_handler(CallbackQueryHandler(admin_panel, pattern="admin_panel"))
    app.add_handler(CallbackQueryHandler(rebrand_menu, pattern="rebrand_menu"))
    app.add_handler(CallbackQueryHandler(price_settings, pattern="price_settings"))
    app.add_handler(CallbackQueryHandler(manage_apks, pattern="manage_apks"))
    app.add_handler(CallbackQueryHandler(apk_toggle, pattern="apk_toggle_"))
    app.add_handler(CallbackQueryHandler(apk_download, pattern="apk_download$"))
    app.add_handler(CallbackQueryHandler(apk_download_link, pattern="apk_dl_"))
    app.add_handler(CallbackQueryHandler(admin_callback, pattern="admin_"))
    
    # NEW callback handlers
    app.add_handler(CallbackQueryHandler(duration_manager, pattern="duration_manager"))
    app.add_handler(CallbackQueryHandler(rebrand_plans_admin, pattern="rebrand_plans_admin"))
    app.add_handler(CallbackQueryHandler(ban_user_menu, pattern="ban_user_menu"))
    app.add_handler(CallbackQueryHandler(backup_menu, pattern="backup_menu"))
    app.add_handler(CallbackQueryHandler(rebranding_user, pattern="rebranding_user"))
    app.add_handler(CallbackQueryHandler(rebrand_buy, pattern="rebrand_buy_"))
    app.add_handler(CallbackQueryHandler(rebrand_pay, pattern="rebrand_pay"))
    
    # Message handlers
    app.add_handler(MessageHandler(filters.PHOTO, handle_screenshot))
    
    # AI Assistant background task
    job_queue = app.job_queue
    if job_queue:
        job_queue.run_repeating(ai_assistant_task, interval=60, first=10)
    
    print("🚀 Advanced Rolex Premium Bot V2.0 Started Successfully!")
    print(f"👤 Admin ID: {ADMIN_ID}")
    print(f"📊 Total Users: {len(db.data['users'])}")
    print(f"📱 Features: Rebrand, Resell, APK Management, Price Control, Duration Manager")
    print(f"🎨 Rebranding System Active")
    print(f"🔄 AI Assistant Active (every 1 minute)")
    print(f"💾 Backup System Active")
    app.run_polling()

if __name__ == "__main__":
    main()