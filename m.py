
import os
import re
import json
import time
import html
import threading
import requests
import telebot

from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = "9260191247:AAEj91tyqkUbboqaEBrc_pCaEJhz04B-SIs"

ROOT_IDS = [8987133011, 6464857808]
CHANNEL_ID = "@hmzahjrjjvvhdh"
CHANNEL_LINK = "https://t.me/hmzahjrjjvvhdh"
OWNER = "@Hmza645"

API_URL = "http://127.0.0.1:8000/join"

DEVELOPERS_FILE = "developers.json"
ADMINS_FILE = "admins.json"
GROUPS_FILE = "active_groups.json"
GLOBAL_FILE = "global_status.json"

VIDEO_PRIVATE = "vd1.mp4"
VIDEO_HELP = "vd2.mp4"
VIDEO_INPUT_ERROR = "vd3.mp4"
VIDEO_SUB = "vd4.mp4"
VIDEO_SUCCESS = "vd4.mp4"
VIDEO_SID_SUCCESS = "vd5.mp4"
VIDEO_ADMIN_SUCCESS = "vd6.mp4"
VIDEO_API_ERROR = "vd7.mp4"
VIDEO_XN = "vd9.mp4"
VIDEO_TEAM_ERROR = "vd10.mp4"
VIDEO_XOFF = "vd11.mp4"
VIDEO_ADMIN_ONLY = "vd12.mp4"
VIDEO_INACTIVE = "vd13.mp4"
VIDEO_SID_ERROR = "vd15.mp4"

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

ROOTS = ROOT_IDS.copy()
OWNER_IDS = ROOT_IDS.copy()
SIMPLE_ADMINS = []

ACTIVE_GROUPS = {}
BOT_ENABLED = True

DATA_LOCK = threading.RLock()


def load_json(filename, default):
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def save_json(filename, data):
    with DATA_LOCK:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def load_data():
    global OWNER_IDS, SIMPLE_ADMINS
    global ACTIVE_GROUPS, BOT_ENABLED

    OWNER_IDS = ROOTS.copy()

    for uid in load_json(DEVELOPERS_FILE, []):
        try:
            uid = int(uid)
            if uid not in OWNER_IDS:
                OWNER_IDS.append(uid)
        except (ValueError, TypeError):
            pass

    SIMPLE_ADMINS = []

    for uid in load_json(ADMINS_FILE, []):
        try:
            uid = int(uid)
            if uid not in SIMPLE_ADMINS:
                SIMPLE_ADMINS.append(uid)
        except (ValueError, TypeError):
            pass

    ACTIVE_GROUPS = load_json(GROUPS_FILE, {})

    if not isinstance(ACTIVE_GROUPS, dict):
        ACTIVE_GROUPS = {}

    BOT_ENABLED = load_json(
        GLOBAL_FILE, {"enabled": True}
    ).get("enabled", True)


def save_developers():
    save_json(
        DEVELOPERS_FILE,
        [uid for uid in OWNER_IDS if uid not in ROOTS]
    )


def save_admins():
    save_json(ADMINS_FILE, SIMPLE_ADMINS)


def save_groups():
    save_json(GROUPS_FILE, ACTIVE_GROUPS)


def save_global():
    save_json(GLOBAL_FILE, {"enabled": BOT_ENABLED})


def is_root(uid):
    return uid in ROOTS


def is_developer(uid):
    return uid in OWNER_IDS


def is_admin(uid):
    return uid in OWNER_IDS or uid in SIMPLE_ADMINS


def is_private(message):
    return message.chat.type == "private"


def get_name(uid):
    try:
        user = bot.get_chat(uid)
        if user.username:
            return "@" + user.username
        return user.first_name or str(uid)
    except Exception:
        return str(uid)


def show_loading(chat_id, reply_id=None):
    return bot.send_message(
        chat_id,
        "🔹💠🔷",
        reply_to_message_id=reply_id
    )


def delete_loading(chat_id, msg_id):
    try:
        bot.delete_message(chat_id, msg_id)
    except Exception:
        pass


def send_response(
    chat_id,
    video,
    text,
    reply_id=None,
    markup=None
):
    loading = show_loading(chat_id, reply_id)

    try:
        with open(video, "rb") as f:
            return bot.send_video(
                chat_id,
                f,
                caption=text,
                parse_mode="HTML",
                reply_to_message_id=reply_id,
                reply_markup=markup
            )
    finally:
        delete_loading(chat_id, loading.message_id)


def subscription_buttons():
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(
            "تم الاشتراك ✅",
            callback_data="check_sub"
        )
    )
    return markup


def check_subscription(uid):
    try:
        member = bot.get_chat_member(CHANNEL_ID, uid)

        if member.status in ("left", "kicked"):
            return False

        if member.status == "restricted":
            return bool(getattr(member, "is_member", False))

        return True

    except Exception as e:
        print("SUBSCRIPTION ERROR:", repr(e))
        return False


def subscription_required(message):
    uid = message.from_user.id

    if is_admin(uid):
        return True

    if check_subscription(uid):
        return True

    send_response(
        message.chat.id,
        VIDEO_SUB,
        f"""<b>عذراً 🫣

يجب عليك الدخول أولاً إلى القناة الخاصة بنا !

رابط القناة :
{CHANNEL_LINK}

⚡Owner : {OWNER}⚡</b>""",
        message.message_id,
        subscription_buttons()
    )

    return False


def group_active(chat_id):
    key = str(chat_id)

    with DATA_LOCK:
        expiry = ACTIVE_GROUPS.get(key)

        if not expiry:
            return False

        try:
            expiry = float(expiry)
        except (ValueError, TypeError):
            ACTIVE_GROUPS.pop(key, None)
            save_groups()
            return False

        if time.time() >= expiry:
            ACTIVE_GROUPS.pop(key, None)
            save_groups()
            return False

        return True


def group_access(message):
    if is_private(message):
        if is_admin(message.from_user.id):
            return True

        send_response(
            message.chat.id,
            VIDEO_PRIVATE,
            """<b>البوت يشتغل فقط في الكروب الأساسي 🫤

رابط الكروب :
https://t.me/hmzahjrjjvvhdh

انضم الآن 🔥

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return False

    if not BOT_ENABLED:
        send_response(
            message.chat.id,
            VIDEO_XOFF,
            """<b>عذرا 👀

البوت حاليا مطفي من قبل المطور لدى جميع المجموعات 😐

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return False

    if not group_active(message.chat.id):
        send_response(
            message.chat.id,
            VIDEO_INACTIVE,
            """<b>عذرا 🗿

البوت غير مفعل في هذه المجموعة 🙃

الرجاء تواصل مع صاحب البوت لكي يفعل البوت لك 👍

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return False

    return True


def check_access(message):
    if not group_access(message):
        return False

    if not subscription_required(message):
        return False

    return True


def get_args(message):
    parts = (message.text or "").split()
    return parts[1:]


def help_text(uid):
    return """<b>Welcome the to like music 🔥

🫴 Command list :

/music teamcod

- لإرسال البوت إلى فريقك !

⚡Owner : @Hmza645⚡</b>"""


@bot.message_handler(commands=["start", "help", "hi"])
def start_command(message):
    if not check_access(message):
        return

    send_response(
        message.chat.id,
        VIDEO_HELP,
        help_text(message.from_user.id),
        message.message_id
    )


@bot.message_handler(commands=["music"])
def music_command(message):
    if not check_access(message):
        return

    args = get_args(message)

    if len(args) != 1 or not args[0].isdigit():
        send_response(
            message.chat.id,
            VIDEO_INPUT_ERROR,
            """<b>Sorry 🫣❌

الرجاء إدخال الاوامر بشكل صحيح :

/music teamcod

🌑example :

/music 1234567

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    team_code = args[0]

    loading = show_loading(
        message.chat.id,
        message.message_id
    )

    try:
        response = requests.get(
            API_URL,
            params={"team_code": team_code},
            timeout=30
        )

        response.raise_for_status()

        try:
            data = response.json()
        except ValueError:
            data = response.text

        if isinstance(data, dict):

            if data.get("success") is False:
                delete_loading(
                    message.chat.id,
                    loading.message_id
                )

                send_response(
                    message.chat.id,
                    VIDEO_TEAM_ERROR,
                    f"""<b>عذرا 🫣❌

الرجاء إدخال الاوامر بشكل صحيح :

/music teamcod

🌑example :

/music {html.escape(team_code)}

⚡Owner : @Hmza645⚡</b>""",
                    message.message_id
                )
                return

            success = data.get("success") is True
            returned_code = str(
                data.get("team_code", team_code)
            )

        else:
            raw = str(data)

            success = bool(
                re.search(
                    r"success\s*[:)=]+\s*true",
                    raw,
                    re.IGNORECASE
                )
            )

            match = re.search(
                r"team_code[\"'\s:=)]*(\d+)",
                raw,
                re.IGNORECASE
            )

            returned_code = (
                match.group(1) if match else team_code
            )

        if not success:
            delete_loading(
                message.chat.id,
                loading.message_id
            )

            send_response(
                message.chat.id,
                VIDEO_TEAM_ERROR,
                f"""<b>عذرا 🫣❌

الرجاء إدخال الاوامر بشكل صحيح :

/music teamcod

🌑example :

/music {html.escape(team_code)}

⚡Owner : @Hmza645⚡</b>""",
                message.message_id
            )
            return

        delete_loading(
            message.chat.id,
            loading.message_id
        )

        send_response(
            message.chat.id,
            VIDEO_SUCCESS,
            f"""<b>DONE JOIN IN TEAMCOD 🔥

🌬️TEAM COD :
{html.escape(returned_code)}

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )

    except requests.RequestException as e:
        print("API CONNECTION ERROR:", repr(e))

        delete_loading(
            message.chat.id,
            loading.message_id
        )

        send_response(
            message.chat.id,
            VIDEO_API_ERROR,
            """<b>عذراً يا صديقي 🫠❌

فشل الاتصــال بالــ Api
الرجاء المحاولة فيما بعد 😶‍🌫️

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )

    except Exception as e:
        print("MUSIC ERROR:", repr(e))

        delete_loading(
            message.chat.id,
            loading.message_id
        )

        send_response(
            message.chat.id,
            VIDEO_API_ERROR,
            """<b>عذراً يا صديقي 🫠❌

فشل الاتصــال بالــ Api
الرجاء المحاولة فيما بعد 😶‍🌫️

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )


@bot.message_handler(commands=["sid"])
def sid_command(message):
    uid = message.from_user.id

    if not is_admin(uid):
        send_response(
            message.chat.id,
            VIDEO_ADMIN_ONLY,
            """<b>عذرا 😑

الأمر مخصص فقط للادمن 🫢

الرجاء تواصل مع الادمن لكي يتم اضافتك ضمن الادمنات 🤓

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    if is_private(message):
        send_response(
            message.chat.id,
            VIDEO_SID_ERROR,
            """<b>هذا الأمر يعمل داخل المجموعات فقط.

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    args = get_args(message)

    if len(args) != 1 or not args[0].isdigit() or int(args[0]) < 1:
        send_response(
            message.chat.id,
            VIDEO_SID_ERROR,
            """<b>الرجاء كتابة عدد الايام 😗

🌑example :

/sid 10

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    days = int(args[0])
    expiry = time.time() + days * 86400

    with DATA_LOCK:
        ACTIVE_GROUPS[str(message.chat.id)] = expiry
        save_groups()

    send_response(
        message.chat.id,
        VIDEO_SID_SUCCESS,
        f"""<b>تم تفعيل البوت في هذه المجموعة بنجاح ✅

مدة التفعيل : {days} يوم

⚡Owner : @Hmza645⚡</b>""",
        message.message_id
    )


@bot.message_handler(commands=["xn"])
def turn_on_all(message):
    global BOT_ENABLED

    if not is_root(message.from_user.id):
        return

    BOT_ENABLED = True
    save_global()

    send_response(
        message.chat.id,
        VIDEO_XN,
        """<b>تم تشغيل البوت في جميع المجموعات بنجاح ✅

يمكنك الان استخدام الاوامر 💘

⚡Owner : @Hmza645⚡</b>""",
        message.message_id
    )


@bot.message_handler(commands=["xoff"])
def turn_off_all(message):
    global BOT_ENABLED

    if not is_root(message.from_user.id):
        return

    BOT_ENABLED = False
    save_global()

    send_response(
        message.chat.id,
        VIDEO_XOFF,
        """<b>تم اطفاء البوت في جميع الكروبات بنجاح 🌸

⚡Owner : @Hmza645⚡</b>""",
        message.message_id
    )


@bot.message_handler(commands=["add"])
def add_simple_admin(message):
    if not is_root(message.from_user.id):
        return

    args = get_args(message)

    if len(args) != 1 or not args[0].isdigit():
        send_response(
            message.chat.id,
            VIDEO_INPUT_ERROR,
            """<b>الاستخدام الصحيح :

/add ID

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    uid = int(args[0])

    if uid in ROOTS or uid in OWNER_IDS or uid in SIMPLE_ADMINS:
        send_response(
            message.chat.id,
            VIDEO_SUCCESS,
            """<b>هذا الشخص موجود بالفعل ضمن الادمنات 👻

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    SIMPLE_ADMINS.append(uid)
    save_admins()

    name = html.escape(get_name(uid))

    send_response(
        message.chat.id,
        VIDEO_ADMIN_SUCCESS,
        f"""<b>تمت إضافة {name} إلى قائمة الادمنات بنجاح ✅

يمكنه استخدام /sid وإدارة تفعيل مجموعته.

⚡Owner : @Hmza645⚡</b>""",
        message.message_id
    )


@bot.message_handler(commands=["admin"])
def add_developer(message):
    if not is_root(message.from_user.id):
        return

    args = get_args(message)

    if len(args) != 1 or not args[0].isdigit():
        send_response(
            message.chat.id,
            VIDEO_INPUT_ERROR,
            """<b>الاستخدام الصحيح :

/admin ID

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    uid = int(args[0])

    if uid in OWNER_IDS:
        send_response(
            message.chat.id,
            VIDEO_SUCCESS,
            """<b>هذا الشخص موجود بالفعل ضمن المطورين 👻

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    OWNER_IDS.append(uid)

    if uid in SIMPLE_ADMINS:
        SIMPLE_ADMINS.remove(uid)
        save_admins()

    save_developers()

    send_response(
        message.chat.id,
        VIDEO_ADMIN_SUCCESS,
        f"""<b>تمت إضافة {html.escape(get_name(uid))} إلى قائمة المطورين بنجاح 👻

⚡Owner : @Hmza645⚡</b>""",
        message.message_id
    )


@bot.message_handler(commands=["nadmin"])
def remove_developer(message):
    if not is_root(message.from_user.id):
        return

    args = get_args(message)

    if len(args) != 1 or not args[0].isdigit():
        send_response(
            message.chat.id,
            VIDEO_INPUT_ERROR,
            """<b>الاستخدام الصحيح :

/nadmin ID

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    uid = int(args[0])

    if uid in ROOTS:
        send_response(
            message.chat.id,
            VIDEO_SUCCESS,
            """<b>لا يمكن حذف المطور الأساسي ❌

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    if uid not in OWNER_IDS:
        send_response(
            message.chat.id,
            VIDEO_SUCCESS,
            """<b>هذا الشخص ليس ضمن قائمة المطورين.

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    OWNER_IDS.remove(uid)
    save_developers()

    send_response(
        message.chat.id,
        VIDEO_ADMIN_SUCCESS,
        f"""<b>تم حذف {html.escape(get_name(uid))} من قائمة المطورين بنجاح ✅

⚡Owner : @Hmza645⚡</b>""",
        message.message_id
    )


@bot.callback_query_handler(func=lambda c: c.data == "check_sub")
def subscription_callback(call):
    uid = call.from_user.id

    if not check_subscription(uid):
        bot.answer_callback_query(
            call.id,
            "❌ لم يتم العثور على اشتراكك",
            show_alert=True
        )
        return

    bot.answer_callback_query(
        call.id,
        "✅ تم التحقق من الاشتراك"
    )

    if call.message.chat.type != "private":
        if not BOT_ENABLED or not group_active(call.message.chat.id):
            return

    send_response(
        call.message.chat.id,
        VIDEO_HELP,
        help_text(uid),
        call.message.message_id
    )


@bot.message_handler(
    content_types=[
        "text",
        "photo",
        "video",
        "document",
        "audio",
        "voice",
        "sticker",
        "animation",
        "contact",
        "location"
    ],
    func=lambda m: m.chat.type == "private"
)
def private_messages(message):
    if is_admin(message.from_user.id):
        return

    send_response(
        message.chat.id,
        VIDEO_PRIVATE,
        """<b>البوت يشتغل فقط في الكروب الأساسي 🫤

رابط الكروب :
https://t.me/hmzahjrjjvvhdh

انضم الآن 🔥

⚡Owner : @Hmza645⚡</b>""",
        message.message_id
    )


@bot.message_handler(
    content_types=[
        "text",
        "photo",
        "video",
        "document",
        "audio",
        "voice",
        "sticker",
        "animation",
        "contact",
        "location"
    ],
    func=lambda m: (
        m.chat.type in ("group", "supergroup")
        and (
            not BOT_ENABLED
            or not group_active(m.chat.id)
        )
    )
)
def inactive_group_messages(message):
    if not BOT_ENABLED:
        send_response(
            message.chat.id,
            VIDEO_XOFF,
            """<b>عذرا 👀

البوت حاليا مطفي من قبل المطور لدى جميع المجموعات 😐

⚡Owner : @Hmza645⚡</b>""",
            message.message_id
        )
        return

    send_response(
        message.chat.id,
        VIDEO_INACTIVE,
        """<b>عذرا 🗿

البوت غير مفعل في هذه المجموعة 🙃

الرجاء تواصل مع صاحب البوت لكي يفعل البوت لك 👍

⚡Owner : @Hmza645⚡</b>""",
        message.message_id
    )


load_data()

print("BOT STARTED")
print("ROOT ADMINS:", ROOTS)
print("DEVELOPERS:", OWNER_IDS)
print("SIMPLE ADMINS:", SIMPLE_ADMINS)

bot.infinity_polling(
    skip_pending=True,
    timeout=30,
    long_polling_timeout=30
)

# برا نيك وش عندك في اخر سورس



# ههه نيكك يزح




# يا قحبه شو مكمل







# اير بيك يزم اطلع 






# خراي عليك يزبي خلص روح نيك 








# بقولك روح يوصل ملف 1000 سطر اترك









# يا قحبه بدي نيكك بقولك روح يازبي











# قلت هذا قحبه يزم روح 













# نيكك يزبي خلص روح



# وهي 1000 سطر لعيونك يا قحبه