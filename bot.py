import copy
import hashlib
import html
import json
import logging
import os
import re
import tempfile
import threading
from urllib.parse import urlparse

from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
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

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("linkbot")

# ================= ការកំណត់ (Configuration) =================
# ដាក់តម្លៃក្នុង Environment Variable (កុំដាក់ Token ក្នុងកូដ)
#   export BOT_TOKEN="123456:ABC..."
#   export ADMIN_IDS="123456789,987654321"
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_IDS = {int(x) for x in os.environ.get("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
BACKUP_CHANNEL_URL = os.environ.get("BACKUP_CHANNEL_URL", "https://t.me/your_channel")
CONTACT_ADMIN_URL = os.environ.get("CONTACT_ADMIN_URL", "https://t.me/your_username")

DATA_FILE = "links.json"
COUNT_FILE = "search_counts.json"
SYNONYMS_FILE = "synonyms.json"
USERS_FILE = "users.json"

MAX_RESULTS = 20
MAX_MESSAGE_LEN = 3800  # ទាបជាងកំណត់ 4096 របស់ Telegram ដើម្បីសុវត្ថិភាព
ALLOWED_URL_HOSTS = {"t.me", "telegram.me", "telegram.dog"}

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


# ================= Storage (cache + atomic write + lock) =================
_lock = threading.RLock()
_cache: dict[str, object] = {}
_users_set: set[int] | None = None


def save_json(path: str, obj) -> None:
    """សរសេរបែប atomic៖ សរសេរចូលឯកសារបណ្តោះអាសន្នសិន រួចជំនួស ដើម្បីកុំឲ្យឯកសារខូច។"""
    with _lock:
        directory = os.path.dirname(os.path.abspath(path))
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
        except Exception:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise
        _cache[path] = obj


def load_json(path: str, fallback):
    """អានពី cache មុន។ បើឯកសារខូច ឬមិនមាន ប្រើ fallback (ហើយ backup ឯកសារខូច)។"""
    with _lock:
        if path in _cache:
            return _cache[path]

        if not os.path.exists(path):
            obj = copy.deepcopy(fallback)
            save_json(path, obj)
            return obj

        try:
            with open(path, "r", encoding="utf-8") as f:
                obj = json.load(f)
        except (json.JSONDecodeError, OSError):
            logger.exception("ឯកសារ %s ខូច — បង្កើត backup ហើយប្រើតម្លៃលំនាំដើម", path)
            try:
                os.replace(path, path + ".corrupt")
            except OSError:
                pass
            obj = copy.deepcopy(fallback)
            save_json(path, obj)
            return obj

        _cache[path] = obj
        return obj


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def track_user(user_id: int) -> None:
    global _users_set
    with _lock:
        if _users_set is None:
            _users_set = set(load_json(USERS_FILE, []))
        if user_id not in _users_set:
            _users_set.add(user_id)
            save_json(USERS_FILE, sorted(_users_set))


def bump_counts(keywords: list[str]) -> None:
    """បន្ថែមចំនួនស្វែងរក — សរសេរឯកសារតែម្តងសម្រាប់ keyword ទាំងអស់។"""
    if not keywords:
        return
    with _lock:
        counts = load_json(COUNT_FILE, {})
        for kw in keywords:
            counts[kw] = counts.get(kw, 0) + 1
        save_json(COUNT_FILE, counts)


# ================= Search logic =================
def term_in(term: str, text: str) -> bool:
    """ពាក្យអង់គ្លេស/លេខ ត្រូវមានព្រំដែនពាក្យ (កុំឲ្យ 'it' ត្រូវក្នុង 'wait')។
    ភាសាខ្មែរគ្មានដកឃ្លា ដូច្នេះប្រើ substring។"""
    if not term:
        return False
    if term.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text


def find_semantic_matches(query_text: str, data: dict):
    q = query_text.strip().lower()
    if not q:
        return [], []

    synonyms_db = load_json(SYNONYMS_FILE, DEFAULT_SYNONYMS)
    scored, matched_kws = [], []

    for kw, items in data.items():
        kw_l = kw.lower()
        merged = list(dict.fromkeys(DEFAULT_SYNONYMS.get(kw, []) + synonyms_db.get(kw, [])))
        syns = [s.lower().strip() for s in merged if s and s.strip()]

        has_kw = kw_l == q or term_in(kw_l, q)
        has_syn = any(q == s or (len(s) >= 2 and term_in(s, q)) for s in syns)
        title_hits = [
            item for item in items
            if (len(q) >= 2 and q in item["title"].lower())
            or any(len(s) >= 2 and term_in(s, q) and s in item["title"].lower() for s in syns)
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


# ================= UI helpers =================
def kw_id(kw: str) -> str:
    """ID ខ្លីនិងថេរសម្រាប់ callback_data (ជៀសវាងកំណត់ 64 bytes ជាមួយអក្សរខ្មែរ)។"""
    return hashlib.sha1(kw.encode("utf-8")).hexdigest()[:10]


def kw_from_id(data: dict, kid: str) -> str | None:
    for kw in data:
        if kw_id(kw) == kid:
            return kw
    return None


def build_grid_keyboard(keywords: list[str], columns: int = 4) -> InlineKeyboardMarkup:
    kb = []
    for i in range(0, len(keywords), columns):
        kb.append([
            InlineKeyboardButton(text=kw, callback_data=f"kw:{kw_id(kw)}")
            for kw in keywords[i : i + columns]
        ])
    kb.append([
        InlineKeyboardButton("🔗 ឆានែលជំនួយ", url=BACKUP_CHANNEL_URL),
        InlineKeyboardButton("📁 ប្រភេទ", callback_data="menu:type"),
        InlineKeyboardButton("‹ ត្រឡប់", callback_data="menu:start"),
    ])
    return InlineKeyboardMarkup(kb)


def format_haisou_links_html(heading: str, items: list[dict]) -> str:
    """heading ត្រូវជា plain text (មិនទាន់ escape) — function នេះ escape ឲ្យ។"""
    lines = [
        f"<blockquote>{html.escape(heading)}</blockquote>",
        f'ពាណិជ្ជកម្ម 🌐 <a href="{html.escape(CONTACT_ADMIN_URL, quote=True)}">ដាក់ Link Channel ឬ Group របស់អ្នកនៅទីនេះ</a>',
        "",
    ]
    if not items:
        lines.append("រកមិនឃើញ Link ដែលមានអត្ថន័យត្រូវនឹងពាក្យនេះទេ។")
    else:
        for item in items[:MAX_RESULTS]:
            line = f'<a href="{html.escape(item["url"], quote=True)}">{html.escape(item["title"])}</a>'
            if len("\n".join(lines)) + len(line) > MAX_MESSAGE_LEN:
                break
            lines.append(line)
    return "\n".join(lines)


def nav_buttons() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🔥 អ្នកមើលច្រើន", callback_data="menu:hot"),
        InlineKeyboardButton("📁 ប្រភេទ", callback_data="menu:type"),
        InlineKeyboardButton("‹ ត្រឡប់", callback_data="menu:start"),
    ]])


NO_PREVIEW = LinkPreviewOptions(is_disabled=True)

HOT_TEXT = (
    "<blockquote>🔥 អ្នកមើលច្រើន</blockquote>\n"
    "ប៊ូតុងតូចៗខាងក្រោមត្រូវបានតម្រៀបតាមចំនួនស្វែងរកច្រើនជាងគេ៖"
)
TYPE_TEXT = (
    "<blockquote>📁 ប្រភេទធនធានទាំងអស់</blockquote>\n"
    "ចុចលើប្រភេទខាងក្រោមដើម្បីមើលគ្រុបតេឡេក្រាមពាក់ព័ន្ធ៖"
)
START_TEXT = (
    "<blockquote>👋 សូមស្វាគមន៍មកកាន់ Bot ស្វែងរក Link</blockquote>\n"
    "ផ្ញើពាក្យគន្លឹះ ឬចុចលើប៊ូតុងខាងក្រោមដើម្បីចូលមើលគ្រុប/ឆានែលតេឡេក្រាម៖"
)


def hot_keywords(data: dict) -> list[str]:
    counts = load_json(COUNT_FILE, {})
    return sorted(data.keys(), key=lambda k: counts.get(k, 0), reverse=True)


# ================= Commands =================
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type == "private":
        track_user(update.effective_user.id)
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    await update.message.reply_text(
        START_TEXT, parse_mode=ParseMode.HTML,
        reply_markup=build_grid_keyboard(list(data.keys())),
    )


async def hot_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    await update.message.reply_text(
        HOT_TEXT, parse_mode=ParseMode.HTML,
        reply_markup=build_grid_keyboard(hot_keywords(data)),
    )


async def type_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    await update.message.reply_text(
        TYPE_TEXT, parse_mode=ParseMode.HTML,
        reply_markup=build_grid_keyboard(list(data.keys())),
    )


async def pc_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    username = f"@{html.escape(user.username)}" if user.username else "គ្មាន"
    text = (
        "<blockquote>👤 គណនីផ្ទាល់ខ្លួន</blockquote>\n"
        f"• ឈ្មោះ៖ {html.escape(user.full_name)}\n"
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


def valid_telegram_url(url: str) -> bool:
    try:
        p = urlparse(url)
    except ValueError:
        return False
    return p.scheme in ("http", "https") and (p.hostname or "").lower() in ALLOWED_URL_HOSTS


async def addlink_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ មុខងារនេះសម្រាប់តែ Admin ប៉ុណ្ណោះ។")
        return

    parts = [p.strip() for p in " ".join(context.args).split("|")]
    if len(parts) != 3 or not all(parts) or not valid_telegram_url(parts[2]):
        await update.message.reply_text(
            "របៀបប្រើ៖\n<code>/addlink ភាពយន្ត | 🎬 ឆានែលរឿងថ្មី | https://t.me/channel</code>\n"
            "(ត្រូវតែជា Link t.me ហើយគ្មានផ្នែកណាទទេ)",
            parse_mode=ParseMode.HTML,
        )
        return

    keyword, title, url = parts
    with _lock:
        data = load_json(DATA_FILE, DEFAULT_LINKS)
        items = data.setdefault(keyword, [])
        if any(i["url"] == url for i in items):
            await update.message.reply_text("ℹ️ Link នេះមានរួចហើយក្នុងប្រភេទនេះ។")
            return
        items.append({"title": title, "url": url})
        save_json(DATA_FILE, data)

    await update.message.reply_text(
        f'✅ បានបន្ថែមចូល <b>{html.escape(keyword)}</b> រួចរាល់!\n'
        f'<a href="{html.escape(url, quote=True)}">{html.escape(title)}</a>',
        parse_mode=ParseMode.HTML,
        link_preview_options=NO_PREVIEW,
    )


async def listlinks_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin៖ បង្ហាញ Link ក្នុងប្រភេទមួយ ជាមួយលេខ ដើម្បីប្រើជាមួយ /dellink"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ មុខងារនេះសម្រាប់តែ Admin ប៉ុណ្ណោះ។")
        return

    keyword = " ".join(context.args).strip()
    data = load_json(DATA_FILE, DEFAULT_LINKS)
    if keyword not in data:
        await update.message.reply_text(
            "ប្រភេទដែលមាន៖ " + ", ".join(data.keys()) + "\n\nរបៀបប្រើ៖ /listlinks ភាពយន្ត"
        )
        return

    lines = [f"<b>{html.escape(keyword)}</b>"]
    for n, item in enumerate(data[keyword], start=1):
        lines.append(f'{n}. <a href="{html.escape(item["url"], quote=True)}">{html.escape(item["title"])}</a>')
    await update.message.reply_text(
        "\n".join(lines), parse_mode=ParseMode.HTML, link_preview_options=NO_PREVIEW
    )


async def dellink_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/dellink ភាពយន្ត        → លុបទាំងប្រភេទ
    /dellink ភាពយន្ត | 2     → លុបតែ Link លេខ 2"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ មុខងារនេះសម្រាប់តែ Admin ប៉ុណ្ណោះ។")
        return

    parts = [p.strip() for p in " ".join(context.args).split("|")]
    keyword = parts[0] if parts else ""
    if not keyword:
        await update.message.reply_text(
            "របៀបប្រើ៖\n<code>/dellink ភាពយន្ត</code> (លុបទាំងប្រភេទ)\n"
            "<code>/dellink ភាពយន្ត | 2</code> (លុប Link លេខ 2)",
            parse_mode=ParseMode.HTML,
        )
        return

    with _lock:
        data = load_json(DATA_FILE, DEFAULT_LINKS)
        if keyword not in data:
            await update.message.reply_text(f"រកមិនឃើញពាក្យគន្លឹះ «{keyword}» ទេ។")
            return

        if len(parts) >= 2:
            if not parts[1].isdigit() or not (1 <= int(parts[1]) <= len(data[keyword])):
                await update.message.reply_text("លេខមិនត្រឹមត្រូវ។ ប្រើ /listlinks ដើម្បីមើលលេខ។")
                return
            removed = data[keyword].pop(int(parts[1]) - 1)
            if not data[keyword]:
                del data[keyword]
            save_json(DATA_FILE, data)
            await update.message.reply_text(f"🗑 បានលុប «{removed['title']}» រួចរាល់។")
        else:
            del data[keyword]
            save_json(DATA_FILE, data)
            await update.message.reply_text(f"🗑 បានលុបប្រភេទ «{keyword}» រួចរាល់។")


async def addsyn_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/addsyn ភាពយន្ត | ពាក្យ១, ពាក្យ២ — បន្ថែមពាក្យអត្ថន័យដូចគ្នា"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ មុខងារនេះសម្រាប់តែ Admin ប៉ុណ្ណោះ។")
        return

    parts = [p.strip() for p in " ".join(context.args).split("|")]
    if len(parts) != 2 or not all(parts):
        await update.message.reply_text(
            "របៀបប្រើ៖\n<code>/addsyn ភាពយន្ត | ហូលីវូដ, netflix</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    keyword = parts[0]
    new_terms = [t.strip().lower() for t in parts[1].split(",") if t.strip()]
    with _lock:
        data = load_json(DATA_FILE, DEFAULT_LINKS)
        if keyword not in data:
            await update.message.reply_text(f"រកមិនឃើញប្រភេទ «{keyword}» ទេ។")
            return
        syn = load_json(SYNONYMS_FILE, DEFAULT_SYNONYMS)
        syn[keyword] = list(dict.fromkeys(syn.get(keyword, []) + new_terms))
        save_json(SYNONYMS_FILE, syn)
    await update.message.reply_text(f"✅ បានបន្ថែម {len(new_terms)} ពាក្យចូល «{keyword}»។")


# ================= Handlers =================
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    action = query.data or ""
    data = load_json(DATA_FILE, DEFAULT_LINKS)

    try:
        if action == "menu:hot":
            await query.answer()
            await query.edit_message_text(
                HOT_TEXT, parse_mode=ParseMode.HTML,
                reply_markup=build_grid_keyboard(hot_keywords(data)),
            )
        elif action in ("menu:type", "menu:start"):
            await query.answer()
            await query.edit_message_text(
                TYPE_TEXT, parse_mode=ParseMode.HTML,
                reply_markup=build_grid_keyboard(list(data.keys())),
            )
        elif action.startswith("kw:"):
            kw = kw_from_id(data, action[3:])
            if kw is None:
                await query.answer("ប្រភេទនេះត្រូវបានលុប ឬប្តូររួចហើយ។ សូមចុច /start ម្តងទៀត។", show_alert=True)
                return
            await query.answer()
            bump_counts([kw])
            await query.edit_message_text(
                format_haisou_links_html(f"🔍 ស្វែងរក៖ {kw}", data.get(kw, [])),
                parse_mode=ParseMode.HTML,
                link_preview_options=NO_PREVIEW,
                reply_markup=nav_buttons(),
            )
        else:
            await query.answer()
    except BadRequest as e:
        # "message is not modified" ជាករណីធម្មតា (ចុចប៊ូតុងដដែល) — ignore; ករណីផ្សេង log ទុក
        if "not modified" not in str(e).lower():
            logger.exception("BadRequest ក្នុង button_callback (action=%s)", action)


async def search_any_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    if update.effective_chat.type == "private":
        track_user(update.effective_user.id)

    text = update.message.text.strip()
    if not text or text.startswith("/"):
        return
    text = text[:100]  # កំណត់ប្រវែង query

    data = load_json(DATA_FILE, DEFAULT_LINKS)
    results, matched_kws = find_semantic_matches(text, data)
    bump_counts(matched_kws)

    heading = f"🔍 ស្វែងរក៖ {text}"
    if matched_kws:
        heading += f" ({', '.join(matched_kws[:3])})"

    await update.message.reply_text(
        format_haisou_links_html(heading, results),
        parse_mode=ParseMode.HTML,
        link_preview_options=NO_PREVIEW,
        reply_markup=nav_buttons(),
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Exception while handling an update:", exc_info=context.error)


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
    if not BOT_TOKEN:
        raise SystemExit("សូមកំណត់ Environment Variable BOT_TOKEN ជាមុនសិន។")
    if not ADMIN_IDS:
        logger.warning("មិនទាន់កំណត់ ADMIN_IDS — មុខងារ Admin នឹងមិនអាចប្រើបាន។")

    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("hot", hot_cmd))
    app.add_handler(CommandHandler("type", type_cmd))
    app.add_handler(CommandHandler("pc", pc_cmd))
    app.add_handler(CommandHandler("ad", ad_cmd))
    app.add_handler(CommandHandler("addlink", addlink_cmd))
    app.add_handler(CommandHandler("listlinks", listlinks_cmd))
    app.add_handler(CommandHandler("dellink", dellink_cmd))
    app.add_handler(CommandHandler("addsyn", addsyn_cmd))
    app.add_handler(CallbackQueryHandler(button_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_any_message))
    app.add_error_handler(error_handler)

    logger.info("Bot កំពុងដំណើរការ...")
    app.run_polling()


if __name__ == "__main__":
    main()
