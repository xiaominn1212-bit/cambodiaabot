import json
import os
from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ================= ការកំណត់ (Configuration) =================
BOT_TOKEN = "ដាក់_BOT_TOKEN_របស់អ្នកនៅទីនេះ"
ADMIN_IDS = [123456789]  # ប្តូរទៅជា Telegram User ID របស់អ្នកពី @userinfobot
BACKUP_CHANNEL_URL = "https://t.me/your_channel"
CONTACT_ADMIN_URL = "https://t.me/your_username"

DATA_FILE = "links.json"
COUNT_FILE = "search_counts.json"
SYNONYMS_FILE = "synonyms.json"
USERS_FILE = "users.json"

DEFAULT_LINKS = {
    "ភាពយន្ត": [
        {"title": "🎬 ឆានែលភាពយន្តខ្មែរ", "url": "https://t.me/telegram"},
        {"title": "🍿 ឆានែលភាពយន្តបរទេស", "url": "https://t.me/durov"},
        {"title": "📺 សេរីរឿងភាគថ្មីៗ", "url": "https://t.me/telegram"},
    ],
    "តន្ត្រី": [
        {"title": "🎵 បទចម្រៀងខ្មែរថ្មីៗ", "url": "https://t.me/telegram"},
        {"title": "🎧 Lo-Fi & Chill Music", "url": "https://t.me/telegram"},
        {"title": "🎸 គ្រុបអ្នកចូលចិត្តតន្ត្រី", "url": "https://t.me/durov"},
    ],
    "ព័ត៌មាន": [
        {"title": "📰 ព័ត៌មានជាតិប្រចាំថ្ងៃ", "url": "https://t.me/telegram"},
        {"title": "🌍 ព័ត៌មានអន្តរជាតិ", "url": "https://t.me/telegram"},
        {"title": "📢 គ្រុបព័ត៌មានទាន់ហេតុការណ៍", "url": "https://t.me/durov"},
    ],
    "បច្ចេកវិទ្យា": [
        {"title": "💻 ចំណេះដឹង IT & Coding", "url": "https://t.me/telegram"},
        {"title": "🤖 ព័ត៌មាន AI ថ្មីៗ", "url": "https://t.me/telegram"},
        {"title": "📱 គ្រុបទូរស័ព្ទ & Gadget", "url": "https://t.me/durov"},
    ],
    "សៀវភៅ": [
        {"title": "📚 បណ្ណាល័យសៀវភៅ PDF", "url": "https://t.me/telegram"},
        {"title": "📖 សៀវភៅអភិវឌ្ឍន៍ខ្លួន", "url": "https://t.me/telegram"},
        {"title": "📝 គ្រុបចែករំលែកសៀវភៅ", "url": "https://t.me/durov"},
    ],
    "អប់រំ": [
        {"title": "🎓 វគ្គសិក្សាឥតគិតថ្លៃ", "url": "https://t.me/telegram"},
        {"title": "📝 ឯកសារត្រៀមប្រឡង", "url": "https://t.me/telegram"},
        {"title": "🏫 គ្រុបពិភាក្សាមេរៀន", "url": "https://t.me/durov"},
    ],
    "ភាសាអង់គ្លេស": [
        {"title": "🇬🇧 រៀនភាសាអង់គ្លេស", "url": "https://t.me/telegram"},
        {"title": "🗣 គ្រុបហាត់និយាយអង់គ្លេស", "url": "https://t.me/durov"},
    ],
    "ភាសាចិន": [
        {"title": "🇨🇳 រៀនភាសាចិន", "url": "https://t.me/telegram"},
        {"title": "💬 គ្រុបសន្ទនាភាសាចិន", "url": "https://t.me/durov"},
    ],
    "ហ្គេម": [
        {"title": "🎮 ព័ត៌មានហ្គេម & Esports", "url": "https://t.me/telegram"},
        {"title": "🕹 គ្រុបសហគមន៍ Mobile Gamer", "url": "https://t.me/durov"},
    ],
    "រចនា": [
        {"title": "🎨 ធនធាន Graphic Design", "url": "https://t.me/telegram"},
        {"title": "🖼 Font ខ្មែរស្អាតៗ", "url": "https://t.me/telegram"},
    ],
    "កីឡា": [
        {"title": "⚽ ព័ត៌មានបាល់ទាត់", "url": "https://t.me/telegram"},
        {"title": "🏅 គ្រុបអ្នកគាំទ្រកីឡា", "url": "https://t.me/durov"},
    ],
    "ការងារ": [
        {"title": "💼 ដំណឹងជ្រើសរើសបុគ្គលិក", "url": "https://t.me/telegram"},
        {"title": "📄 គ្រុបចែករំលែក CV & ឱកាស", "url": "https://t.me/durov"},
    ],
    "ទីផ្សារ": [
        {"title": "🛍 ទិញលក់អនឡាញ", "url": "https://t.me/telegram"},
        {"title": "🏷 គ្រុបប្រូម៉ូសិន & បញ្ចុះតម្លៃ", "url": "https://t.me/durov"},
    ],
    "ទេសចរណ៍": [
        {"title": "✈️ តំបន់ទេសចរណ៍កម្ពុជា", "url": "https://t.me/telegram"},
        {"title": "🏕 គ្រុបអ្នកចូលចិត្តដើរលេង", "url": "https://t.me/durov"},
    ],
    "ម្ហូបអាហារ": [
        {"title": "🍜 រូបមន្តធ្វើម្ហូបខ្មែរ", "url": "https://t.me/telegram"},
        {"title": "☕ គ្រុបណែនាំហាងកាហ្វេ & អាហារ", "url": "https://t.me/durov"},
    ],
    "សុខភាព": [
        {"title": "💪 គន្លឹះថែទាំសុខភាព", "url": "https://t.me/telegram"},
        {"title": "🏃 គ្រុបហាត់ប្រាណប្រចាំថ្ងៃ", "url": "https://t.me/durov"},
    ],
    "អចលនទ្រព្យ": [
        {"title": "🏠 ទិញលក់ដី & ផ្ទះ", "url": "https://t.me/telegram"},
        {"title": "🏢 គ្រុបជួលបន្ទប់ & ខុនដូ", "url": "https://t.me/durov"},
    ],
    "រថយន្ត": [
        {"title": "🚗 ទីផ្សាររថយន្ត & ម៉ូតូ", "url": "https://t.me/telegram"},
        {"title": "🔧 គ្រុបចែករំលែកបច្ចេកទេសឡាន", "url": "https://t.me/durov"},
    ],
    "ថតរូប": [
        {"title": "📷 គន្លឹះថតរូប & កាត់ត", "url": "https://t.me/telegram"},
        {"title": "🎬 គ្រុបកាត់តវីដេអូ & CapCut", "url": "https://t.me/durov"},
    ],
    "ធុរកិច្ច": [
        {"title": "📈 គំនិតអាជីវកម្ម & ទីផ្សារ", "url": "https://t.me/telegram"},
        {"title": "🤝 គ្រុបបណ្តាញអ្នករកស៊ី", "url": "https://t.me/durov"},
    ],
}

DEFAULT_SYNONYMS = {
    "ភាពយន្ត": ["រឿង", "កុន", "វីដេអូ", "ភាគ", "សេរី", "cinema", "movie", "movies", "film", "drama", "series", "video", "anime", "tv", "show"],
    "តន្ត្រី": ["ចម្រៀង", "ភ្លេង", "បទ", "មនោសញ្ចេតនា", "រ៉ក", "music", "song", "songs", "audio", "mp3", "playlist", "lofi", "remix", "singer"],
    "ព័ត៌មាន": ["ដំណឹង", "កាសែត", "ទាន់ហេតុការណ៍", "នយោបាយ", "សង្គម", "news", "breaking", "update", "daily", "media", "press"],
    "បច្ចេកវិទ្យា": ["it", "tech", "ai", "code", "coding", "programming", "software", "app", "phone", "computer", "ទូរស័ព្ទ", "កុំព្យូទ័រ", "កម្មវិធី", "កូដ", "អ៊ីនធឺណិត", "វិទ្យាសាស្ត្រ"],
    "សៀវភៅ": ["pdf", "book", "books", "ebook", "អាន", "ប្រលោមលោក", "រឿងនិទាន", "library", "បណ្ណាល័យ", "ឯកសារ", "novel"],
    "អប់រំ": ["រៀន", "សាលា", "មេរៀន", "សាកលវិទ្យាល័យ", "ប្រឡង", "បាក់ឌុប", "វគ្គសិក្សា", "study", "learn", "education", "school", "course", "class", "exam", "tutorial"],
    "ភាសាអង់គ្លេស": ["english", "ielts", "toefl", "grammar", "vocab", "អង់គ្លេស", "វេយ្យាករណ៍", "បកប្រែ", "ភាសា"],
    "ភាសាចិន": ["chinese", "china", "mandarin", "hsk", "pinyin", "ចិន", "ភាសាចិន"],
    "ហ្គេម": ["game", "games", "gaming", "gamer", "esport", "esports", "pubg", "mlbb", "freefire", "roblox", "minecraft", "លេង"],
    "រចនា": ["design", "graphic", "photoshop", "illustrator", "canva", "font", "logo", "poster", "art", "ពុម្ពអក្សរ", "ក្រាហ្វិក", "គំនូរ"],
    "កីឡា": ["បាល់", "បាល់ទាត់", "បាល់ទះ", "ប្រដាល់", "គុនខ្មែរ", "sport", "sports", "football", "soccer", "nba", "ufc", "boxing", "fitness", "gym"],
    "ការងារ": ["រកការងារ", "បុគ្គលិក", "ជ្រើសរើស", "cv", "job", "jobs", "career", "hiring", "work", "freelance", "remote", "salary", "ប្រាក់ខែ"],
    "ទីផ្សារ": ["លក់", "ទិញ", "ហាង", "ទំនិញ", "អនឡាញ", "ប្រូម៉ូសិន", "បញ្ចុះតម្លៃ", "shop", "store", "buy", "sell", "market", "promo", "sale", "deal"],
    "ទេសចរណ៍": ["ដើរលេង", "ដំណើរ", "កម្សាន្ត", "សណ្ឋាគារ", "រីសត", "សមុទ្រ", "ភ្នំ", "travel", "tour", "trip", "hotel", "resort", "camping", "beach"],
    "ម្ហូបអាហារ": ["ម្ហូប", "អាហារ", "ញ៉ាំ", "ហូប", "កាហ្វេ", "បង្អែម", "ភេសជ្ជៈ", "food", "eat", "cafe", "coffee", "restaurant", "recipe", "drink", "cooking"],
    "សុខភាព": ["ពេទ្យ", "ថ្នាំ", "ហាត់ប្រាណ", "សម្រកទម្ងន់", "ជំងឺ", "health", "medical", "doctor", "workout", "diet", "yoga", "wellness"],
    "អចលនទ្រព្យ": ["ដី", "ផ្ទះ", "ខុនដូ", "បន្ទប់", "ជួល", "វីឡា", "land", "house", "home", "condo", "rent", "room", "property", "realestate", "apartment"],
    "រថយន្ត": ["ឡាន", "ម៉ូតូ", "កង់", "យានយន្ត", "car", "cars", "auto", "moto", "motorbike", "bike", "vehicle", "toyota", "honda", "ford"],
    "ថតរូប": ["រូបថត", "កាមេរ៉ា", "កាត់ត", "capcut", "photo", "photography", "camera", "edit", "editing", "videography", "preset"],
    "ធុរកិច្ច": ["រកស៊ី", "អាជីវកម្ម", "វិនិយោគ", "ហិរញ្ញវត្ថុ", "លុយ", "business", "startup", "invest", "money", "finance", "marketing", "crypto"],
}


def load_json(path: str, fallback):
    if not os.path.exists(path):
        save_json(path, fallback)
        return json.loads(json.dumps(fallback))
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, obj) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def track_user(user_id: int) -> None:
    users = load_json(USERS_FILE, [])
    if user_id not in users:
        users.append(user_id)
        save_json(USERS_FILE, users)


def bump_count(keyword: str) -> None:
    counts = load_json(COUNT_FILE, {})
    counts[keyword] = counts.get(keyword, 0) + 1
    save_json(COUNT_FILE, counts)


def find_semantic_matches(query_text: str, data: dict):
    q = query_text.strip().lower()
    if not q:
        return [], []

    synonyms_db = load_json(SYNONYMS_FILE, DEFAULT_SYNONYMS)
    scored, matched_kws = [], []

    for kw, items in data.items():
        kw_l = kw.lower()
        merged_syns = list(dict.fromkeys(DEFAULT_SYNONYMS.get(kw, []) + synonyms_db.get(kw, [])))
        syns = [s.lower().strip() for s in merged_syns]

        has_kw = (kw_l == q) or (kw_l in q)
        has_syn = any(s and (q == s or (len(s) >= 2 and s in q)) for s in syns)
        title_hits = [
            item for item in items
            if q in item["title"].lower()
            or any(s and len(s) >= 2 and s in q and s in item["title"].lower() for s in syns)
        ]

        if has_kw or has_syn:
            matched_kws.append(kw)
            scored.append((100 if kw_l == q else 90, items))
        elif title_hits:
            matched_kws.append(kw)
            scored.append((70, title_hits))

    scored.sort(key=lambda x: x[0], reverse=True)

    results, seen = [], set()
    for _, items in scored:
        for item in items:
            key = f'{item["title"]}|{item["url"]}'
            if key not in seen:
                seen.add(key)
                results.append(item)

    return results, matched_kws


def build_grid_keyboard(keywords: list[str], columns: int = 4) -> InlineKeyboardMarkup:
    kb = []
    for i in range(0, len(keywords), columns):
        kb.append([
            InlineKeyboardButton(text=kw, callback_data=f"kw:{kw}"[:64])
            for kw in keywords[i : i + columns]
        ])
    kb.append([
        InlineKeyboardButton("🔗 ឆានែលជំនួយ", url=BACKUP_CHANNEL_URL),
        InlineKeyboardButton("📁 ប្រភេទ", callback_data="menu:type"),
        InlineKeyboardButton("‹ ត្រឡប់", callback_data="menu:start"),
    ])
    return InlineKeyboardMarkup(kb)


def format_haisou_links_html(heading: str, items: list[dict]) -> str:
    lines = [
        f"<blockquote>{heading}</blockquote>",
        f'ពាណិជ្ជកម្ម 🌐 <a href="{CONTACT_ADMIN_URL}">ដាក់ Link Channel ឬ Group របស់អ្នកនៅទីនេះ</a>',
        "",
    ]
    if not items:
        lines.append("រកមិនឃើញ Link ដែលមានអត្ថន័យត្រូវនឹងពាក្យនេះទេ។")
    else:
        for item in items[:20]:
            lines.append(f'<a href="{item["url"]}">{item["title"]}</a>')
    return "\n".join(lines)


def nav_buttons() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🔥 អ្នកមើលច្រើន", callback_data="menu:hot"),
        InlineKeyboardButton("📁 ប្រភេទ", callback_data="menu:type"),
        InlineKeyboardButton("‹ ត្រឡប់", callback_data="menu:start"),
    ]])


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type == "private":
        track_user(update.effective_user.id)
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    text = (
        "<blockquote>👋 សូមស្វាគមន៍មកកាន់ Bot ស្វែងរក Link</blockquote>\n"
        "ផ្ញើពាក្យគន្លឹះ ឬចុចលើប៊ូតុងខាងក្រោមដើម្បីចូលមើលគ្រុប/ឆានែលតេឡេក្រាម៖"
    )
    await update.message.reply_text(
        text, parse_mode=ParseMode.HTML, reply_markup=build_grid_keyboard(list(data.keys()), columns=4)
    )


async def hot_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    counts = load_json(COUNT_FILE, {})
    hot_kws = sorted(data.keys(), key=lambda k: counts.get(k, 0), reverse=True)
    text = (
        "<blockquote>🔥 អ្នកមើលច្រើន</blockquote>\n"
        "ប៊ូតុងតូចៗខាងក្រោមត្រូវបានតម្រៀបតាមចំនួនស្វែងរកច្រើនជាងគេ៖"
    )
    await update.message.reply_text(
        text, parse_mode=ParseMode.HTML, reply_markup=build_grid_keyboard(hot_kws, columns=4)
    )


async def type_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    text = (
        "<blockquote>📁 ប្រភេទធនធានទាំងអស់</blockquote>\n"
        "ចុចលើប្រភេទខាងក្រោមដើម្បីមើលគ្រុបតេឡេក្រាមពាក់ព័ន្ធ៖"
    )
    await update.message.reply_text(
        text, parse_mode=ParseMode.HTML, reply_markup=build_grid_keyboard(list(data.keys()), columns=4)
    )


async def pc_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    username = f"@{user.username}" if user.username else "គ្មាន"
    text = (
        "<blockquote>👤 គណនីផ្ទាល់ខ្លួន</blockquote>\n"
        f"• ឈ្មោះ៖ {user.full_name}\n"
        f"• Username៖ {username}\n"
        f"• User ID៖ <code>{user.id}</code>"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


async def ad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "<blockquote>📢 ផ្សាយពាណិជ្ជកម្ម / ដាក់ Link ថ្មី</blockquote>\n"
        "ចង់ដាក់ Link Channel ឬ Group របស់អ្នក? សូមទាក់ទង Admin៖"
    )
    markup = InlineKeyboardMarkup([[InlineKeyboardButton("💬 ទាក់ទង Admin", url=CONTACT_ADMIN_URL)]])
    await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=markup)


async def addlink_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ មុខងារនេះសម្រាប់តែ Admin ប៉ុណ្ណោះ។")
        return

    parts = [p.strip() for p in " ".join(context.args).split("|")]
    if len(parts) != 3 or not parts[2].startswith(("https://t.me/", "http://t.me/", "https://")):
        await update.message.reply_text(
            "របៀបប្រើ៖\n<code>/addlink ភាពយន្ត | 🎬 ឆានែលរឿងថ្មី | https://t.me/channel</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    keyword, title, url = parts
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    data.setdefault(keyword, []).append({"title": title, "url": url})
    save_json(DATA_FILE, data)

    await update.message.reply_text(
        f'✅ បានបន្ថែមចូល <b>{keyword}</b> រួចរាល់!\n<a href="{url}">{title}</a>',
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


async def dellink_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ មុខងារនេះសម្រាប់តែ Admin ប៉ុណ្ណោះ។")
        return

    keyword = " ".join(context.args).strip()
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    if keyword in data:
        del data[keyword]
        save_json(DATA_FILE, data)
        await update.message.reply_text(f"🗑 បានលុប «{keyword}» រួចរាល់។")
    else:
        await update.message.reply_text(f"រកមិនឃើញពាក្យគន្លឹះ «{keyword}» ទេ។")


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    counts = load_json(COUNT_FILE, {})
    action = query.data

    try:
        if action == "menu:hot":
            hot_kws = sorted(data.keys(), key=lambda k: counts.get(k, 0), reverse=True)
            await query.edit_message_text(
                "<blockquote>🔥 អ្នកមើលច្រើន</blockquote>\nប៊ូតុងតូចៗខាងក្រោមត្រូវបានតម្រៀបតាមចំនួនស្វែងរកច្រើនជាងគេ៖",
                parse_mode=ParseMode.HTML,
                reply_markup=build_grid_keyboard(hot_kws, columns=4),
            )
        elif action in ("menu:type", "menu:start"):
            await query.edit_message_text(
                "<blockquote>📁 ប្រភេទធនធានទាំងអស់</blockquote>\nចុចលើប្រភេទខាងក្រោមដើម្បីមើលគ្រុបតេឡេក្រាមពាក់ព័ន្ធ៖",
                parse_mode=ParseMode.HTML,
                reply_markup=build_grid_keyboard(list(data.keys()), columns=4),
            )
        elif action.startswith("kw:"):
            kw = action[3:]
            bump_count(kw)
            items = data.get(kw, [])
            await query.edit_message_text(
                format_haisou_links_html(f"🔍 ស្វែងរក៖ {kw}", items),
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
                reply_markup=nav_buttons(),
            )
    except BadRequest:
        pass


async def search_any_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    if update.effective_chat.type == "private":
        track_user(update.effective_user.id)

    text = update.message.text.strip()
    if not text or text.startswith("/"):
        return

    data = load_json(DATA_FILE, DEFAULT_LINKS)
    results, matched_kws = find_semantic_matches(text, data)

    if matched_kws:
        for kw in matched_kws:
            bump_count(kw)

    heading = f"🔍 ស្វែងរក៖ {text}"
    if matched_kws:
        heading += f" ({', '.join(matched_kws[:3])})"

    await update.message.reply_text(
        format_haisou_links_html(heading, results),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
        reply_markup=nav_buttons(),
        reply_to_message_id=update.message.message_id,
    )


async def post_init(application: Application) -> None:
    load_json(DATA_FILE, DEFAULT_LINKS)
    load_json(SYNONYMS_FILE, DEFAULT_SYNONYMS)
    load_json(COUNT_FILE, {})
    load_json(USERS_FILE, [])
    await application.bot.set_my_commands([
        BotCommand("start", "ចាប់ផ្តើមប្រើប្រាស់"),
        BotCommand("pc", "គណនីផ្ទាល់ខ្លួន"),
        BotCommand("ad", "ផ្សាយពាណិជ្ជកម្ម"),
        BotCommand("hot", "អ្នកមើលច្រើន"),
        BotCommand("type", "ប្រភេទធនធាន"),
    ])


def main() -> None:
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("hot", hot_cmd))
    app.add_handler(CommandHandler("type", type_cmd))
    app.add_handler(CommandHandler("pc", pc_cmd))
    app.add_handler(CommandHandler("ad", ad_cmd))
    app.add_handler(CommandHandler("addlink", addlink_cmd))
    app.add_handler(CommandHandler("dellink", dellink_cmd))
    app.add_handler(CallbackQueryHandler(button_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_any_message))

    print("Bot កំពុងដំណើរការ...")
    app.run_polling()


if __name__ == "__main__":
    main()
