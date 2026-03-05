import telebot
from telebot import types
import sqlite3
import os
from PIL import Image, ImageDraw, ImageFont
import threading
import time
from datetime import datetime
import random
import math

# ================= НАСТРОЙКИ =================
TOKEN = '8755680538:AAGRz7VRDKuYMVWRmFicXkxL-bQXZNn8YKg'  # <-- ВСТАВЬТЕ СЮДА ТОКЕН ОТ @BotFather
bot = telebot.TeleBot(TOKEN)

DB_NAME = 'users.db'
quiz_sessions = {}


# ================= БАЗА ДАННЫХ =================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute('DROP TABLE IF EXISTS users')
    cursor.execute('DROP TABLE IF EXISTS user_progress')

    cursor.execute('''
        CREATE TABLE users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            water_cert INTEGER DEFAULT 0,
            fire_cert INTEGER DEFAULT 0
        )
    ''')

    cursor.execute('''
        CREATE TABLE user_progress (
            user_id INTEGER,
            chapter_id INTEGER,
            topic_id INTEGER,
            completed INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, chapter_id, topic_id)
        )
    ''')

    conn.commit()
    conn.close()
    print("✅ База данных инициализирована")


def add_user(user_id, username):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)', (user_id, username))
    conn.commit()
    conn.close()


def get_user_certs(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT water_cert, fire_cert FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result if result else (0, 0)


def mark_cert_complete(user_id, chapter_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    if chapter_id == 0:
        cursor.execute('UPDATE users SET water_cert = 1 WHERE user_id = ?', (user_id,))
    else:
        cursor.execute('UPDATE users SET fire_cert = 1 WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()


def is_topic_completed(user_id, chapter_id, topic_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT completed FROM user_progress WHERE user_id = ? AND chapter_id = ? AND topic_id = ?',
                   (user_id, chapter_id, topic_id))
    result = cursor.fetchone()
    conn.close()
    return result and result[0] == 1


def mark_topic_completed(user_id, chapter_id, topic_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        'INSERT OR REPLACE INTO user_progress (user_id, chapter_id, topic_id, completed) VALUES (?, ?, ?, 1)',
        (user_id, chapter_id, topic_id))
    conn.commit()
    conn.close()


def get_username(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT username FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else "Участник"


# ================= ГЕНЕРАЦИЯ НАГРАД =================
def draw_star(draw, center_x, center_y, size, color):
    """Рисует звезду"""
    points = []
    for i in range(10):
        angle = math.pi / 2 + i * math.pi / 5
        if i % 2 == 0:
            radius = size
        else:
            radius = size // 2
        x = center_x + radius * math.cos(angle)
        y = center_y - radius * math.sin(angle)
        points.append((x, y))
    draw.polygon(points, fill=color, outline='#DAA520')


def generate_medal_image(username, chapter_name, topic_name):
    # Очищаем от эмодзи
    chapter_name = chapter_name.replace('🌊 ', '').replace('🔥 ', '')

    img = Image.new('RGB', (600, 600), color='#FFFFFF')
    draw = ImageDraw.Draw(img)

    # Золотые круги
    draw.ellipse([20, 20, 580, 580], fill='#FFD700', outline='#DAA520', width=10)
    draw.ellipse([40, 40, 560, 560], fill='#FFF8DC', outline='#FFD700', width=4)
    draw.ellipse([70, 70, 530, 530], fill='#FFFACD', outline='#DAA520', width=2)

    # Лента
    draw.polygon([(220, 15), (380, 15), (360, 55), (240, 55)], fill='#DC143C', outline='#8B0000', width=2)

    try:
        font_title = ImageFont.truetype("arial.ttf", 44)
        font_subtitle = ImageFont.truetype("arial.ttf", 30)
        font_text = ImageFont.truetype("arial.ttf", 26)
        font_small = ImageFont.truetype("arial.ttf", 20)
    except:
        font_title = ImageFont.load_default()
        font_subtitle = ImageFont.load_default()
        font_text = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Заголовок
    draw.text((300, 100), "МЕДАЛЬ", fill='#8B0000', anchor="mm", font=font_title)

    # Звезда
    draw_star(draw, 300, 190, 45, '#FFD700')

    # Имя
    draw.text((300, 260), username, fill='#000000', anchor="mm", font=font_subtitle)

    # За тему
    draw.text((300, 310), "За тему:", fill='#555555', anchor="mm", font=font_small)

    # Тема
    draw.text((300, 355), topic_name, fill='#000080', anchor="mm", font=font_subtitle)

    # Глава
    draw.text((300, 405), chapter_name, fill='#228B22', anchor="mm", font=font_text)

    # Линия
    draw.line([(180, 450), (420, 450)], fill='#DAA520', width=2)

    # Дата
    today = datetime.now().strftime("%d.%m.%Y")
    draw.text((300, 480), today, fill='#888888', anchor="mm", font=font_small)

    filename = f"medal_{username}_{int(time.time())}.png"
    img.save(filename)
    return filename


def generate_certificate_image(username, chapter_name):
    # Очищаем от эмодзи
    chapter_name = chapter_name.replace('🌊 ', '').replace('🔥 ', '')

    img = Image.new('RGB', (1000, 700), color='#FFFFFF')
    draw = ImageDraw.Draw(img)

    # Фон и рамки
    draw.rectangle([15, 15, 985, 685], fill='#FFF8DC', outline='#DAA520', width=10)
    draw.rectangle([30, 30, 970, 670], outline='#FFD700', width=3)
    draw.rectangle([45, 45, 955, 655], outline='#DAA520', width=1)

    # Углы
    draw.rectangle([45, 45, 105, 105], fill='#FFD700', outline='#DAA520')
    draw.rectangle([895, 45, 955, 105], fill='#FFD700', outline='#DAA520')
    draw.rectangle([45, 595, 105, 655], fill='#FFD700', outline='#DAA520')
    draw.rectangle([895, 595, 955, 655], fill='#FFD700', outline='#DAA520')

    try:
        font_main_title = ImageFont.truetype("arial.ttf", 60)
        font_subtitle = ImageFont.truetype("arial.ttf", 32)
        font_text = ImageFont.truetype("arial.ttf", 36)
        font_name = ImageFont.truetype("arial.ttf", 44)
        font_small = ImageFont.truetype("arial.ttf", 22)
    except:
        font_main_title = ImageFont.load_default()
        font_subtitle = ImageFont.load_default()
        font_text = ImageFont.load_default()
        font_name = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Заголовок СЕРТИФИКАТ
    draw.text((500, 85), "СЕРТИФИКАТ", fill='#8B0000', anchor="mm", font=font_main_title)

    # Линия под заголовком
    draw.line([(300, 120), (700, 120)], fill='#DAA520', width=2)

    # Награждается
    draw.text((500, 165), "Награждается:", fill='#333333', anchor="mm", font=font_subtitle)

    # Имя
    draw.text((500, 220), username, fill='#000080', anchor="mm", font=font_name)

    # Текст
    draw.text((500, 275), "за успешное освоение курса", fill='#555555', anchor="mm", font=font_small)

    # Название главы
    draw.text((500, 330), chapter_name, fill='#228B22', anchor="mm", font=font_text)

    # Печать с галочкой (справа по центру) - ИСПРАВЛЕНО
    draw.ellipse([750, 420, 900, 570], fill='#FFF8DC', outline='#DAA520', width=3)
    # Галочка
    draw.line([(780, 490), (810, 520), (870, 460)], fill='#228B22', width=6)
    draw.text((825, 540), "одобрено", fill='#8B0000', anchor="mm", font=font_small)

    # Статус (слева внизу) - ИСПРАВЛЕНО
    draw.text((400, 600), "Статус: Эксперт безопасности", fill='#228B22', anchor="mm", font=font_text)

    # Дата (по центру внизу)
    today = datetime.now().strftime("%d.%m.%Y")
    draw.text((400, 635), f"Дата выдачи: {today}", fill='#666666', anchor="mm", font=font_subtitle)

    # Подпись (справа внизу)
    draw.text((750, 635), "Подпись: ______", fill='#666666', anchor="mm", font=font_small)

    filename = f"cert_{username}_{int(time.time())}.png"
    img.save(filename)
    return filename

# ================= ДАННЫЕ ТЕСТА =================
CHAPTERS = {
    0: "🌊 Безопасность на воде",
    1: "🔥 Пожарная безопасность"
}

TOPICS = {
    0: [
        "Общие правила",
        "Поведение в лодке",
        "Спасение утопающего",
        "Опасности водоемов",
        "Первая помощь"
    ],
    1: [
        "Причины пожаров",
        "Действия при пожаре",
        "Огнетушители",
        "Эвакуация",
        "Профилактика"
    ]
}

QUIZ_DATABASE = {
    0: [
        [
            {"q": "Можно ли купаться в одиночестве?", "a": ["Да, если умеешь", "Нет, опасно", "Только утром"],
             "correct": 1},
            {"q": "Где лучше загорать?", "a": ["На камнях", "В тени/зонтом", "На солнцепеке"], "correct": 1},
            {"q": "Что делать при судороге?", "a": ["Паниковать", "На спину и звать", "Нырнуть"], "correct": 1},
            {"q": "Можно ли нырять в незнакомом месте?", "a": ["Нет, риск травмы", "Да, если глубоко", "Только днем"],
             "correct": 0},
            {"q": "Нужно ли заплывать за буйки?", "a": ["Можно чуть-чуть", "Категорически нельзя", "Только на матрасе"],
             "correct": 1},
        ],
        [
            {"q": "Нужен ли жилет в лодке?", "a": ["Только детям", "Всем обязательно", "Только капитану"],
             "correct": 1},
            {"q": "Можно ли раскачивать лодку?", "a": ["Да, весело", "Нет, перевернется", "Только на мелководье"],
             "correct": 1},
            {"q": "Лодка перевернулась?", "a": ["Плыть под лодкой", "Держаться за борт", "Плыть к берегу"],
             "correct": 1},
            {"q": "Можно ли садиться на борт?", "a": ["Да, удобно", "Нет, опасно", "Только взрослым"], "correct": 1},
            {"q": "Как садиться в лодку?", "a": ["Быстро прыгать", "По центру", "С разбега"], "correct": 1},
        ],
        [
            {"q": "Первое действие при виде тонущего?", "a": ["Прыгнуть", "Позвать 112", "Снять видео"], "correct": 1},
            {"q": "Чем помочь с берега?", "a": ["Веревкой/палкой", "Криком", "Ничем"], "correct": 0},
            {"q": "Подплывать к тонущему спереди?", "a": ["Да", "Нет, утянет", "Только если не видит"], "correct": 1},
            {"q": "Как подплывать?", "a": ["Сзади", "Спереди", "Сбоку"], "correct": 0},
            {"q": "Если устал спасать?", "a": ["Отпустить", "На спину отдохнуть", "Плыть быстрее"], "correct": 1},
        ],
        [
            {"q": "Чем опасна тина?", "a": ["Запутаться", "Холодная", "Кусается"], "correct": 0},
            {"q": "Где нельзя купаться?", "a": ["Оборудованные места", "Заброшенные карьеры", "Бассейн"], "correct": 1},
            {"q": "Опасны ли водовороты?", "a": ["Нет", "Да, очень", "Только большие"], "correct": 1},
            {"q": "Что делать в водовороте?", "a": ["Против течения", "Нырнуть", "Кричать"], "correct": 1},
            {"q": "Купаться в шторм?", "a": ["Да", "Нет", "В гидрокостюме"], "correct": 1},
        ],
        [
            {"q": "Как согреть после воды?", "a": ["Снегом", "Сухой одеждой", "Оставить мокрым"], "correct": 1},
            {"q": "Не дышит после воды?", "a": ["Ждать врачей", "Искусственное дыхание", "Дать воды"], "correct": 1},
            {"q": "Удалять воду из легких?", "a": ["Да, сразу", "Нет, главное дыхание", "Только если много"],
             "correct": 1},
            {"q": "Положение при транспортировке?", "a": ["На животе", "На спине, голова повернута", "Сидя"],
             "correct": 1},
            {"q": "Куда звонить при ЧП на воде?", "a": ["101", "112", "01"], "correct": 1},
        ]
    ],
    1: [
        [
            {"q": "Основная причина пожаров?", "a": ["Неосторожность", "Молния", "Вулканы"], "correct": 0},
            {"q": "Оставлять утюг включенным?", "a": ["На пару минут", "Нет, никогда", "Под присмотром"], "correct": 1},
            {"q": "Опасны ли неисправные розетки?", "a": ["Нет", "Да, искрят", "Только старые"], "correct": 1},
            {"q": "Сушить вещи над газом?", "a": ["Да", "Нет, категорически", "Только носки"], "correct": 1},
            {"q": "Бенгальские огни дома?", "a": ["Везде", "На улице/балконе", "В комнате"], "correct": 1},
        ],
        [
            {"q": "Первое действие при пожаре?", "a": ["Спрятаться", "Звонить 101/112", "Открыть окна"], "correct": 1},
            {"q": "Тушить загоревшееся масло?", "a": ["Водой", "Крышкой/тряпкой", "Дуть"], "correct": 1},
            {"q": "Выход из задымленного помещения?", "a": ["В полный рост", "Ползком, рот прикрыт", "Бегом"],
             "correct": 1},
            {"q": "Лифт при пожаре?", "a": ["Да, быстро", "Нет, отключится", "С пожарными"], "correct": 1},
            {"q": "Куда звонить с мобильного?", "a": ["01", "101 или 112", "911"], "correct": 1},
        ],
        [
            {"q": "Как пользоваться огнетушителем?", "a": ["Сорвать пломбу, нажать", "Потрясти", "Дуть"], "correct": 0},
            {"q": "Куда направлять струю?", "a": ["На пламя", "В основание огня", "В потолок"], "correct": 1},
            {"q": "Огнетушитель для электричества?", "a": ["Пенный", "Углекислотный", "Водный"], "correct": 1},
            {"q": "Где висит огнетушитель?", "a": ["В шкафу", "На видном месте", "Под кроватью"], "correct": 1},
            {"q": "Расстояние для тушения?", "a": ["1 метр", "2-3 метра", "10 метров"], "correct": 1},
        ],
        [
            {"q": "Цвет знака выхода?", "a": ["Красный", "Зеленый", "Синий"], "correct": 1},
            {"q": "Если дверь горячая?", "a": ["Открыть резко", "Не открывать", "Полить и открыть"], "correct": 1},
            {"q": "Брать вещи при эвакуации?", "a": ["Да, все", "Нет, документы", "Только еду"], "correct": 1},
            {"q": "Движение в толпе?", "a": ["Быстрее всех", "Спокойно", "Толкаться"], "correct": 1},
            {"q": "Где встречаться после?", "a": ["У подъезда", "Дома", "В магазине"], "correct": 0},
        ],
        [
            {"q": "Играть со спичками?", "a": ["Да", "Нет", "Взрослым"], "correct": 1},
            {"q": "План эвакуации дома?", "a": ["Нет", "Да, полезно", "Только в школе"], "correct": 1},
            {"q": "Газ перед уходом?", "a": ["Оставить", "Выключить", "Прикрыть"], "correct": 1},
            {"q": "Свечи без присмотра?", "a": ["Нет", "Да, очень опасно", "Только большие"], "correct": 1},
            {"q": "Кто отвечает за безопасность?", "a": ["Пожарные", "Каждый человек", "Полиция"], "correct": 1},
        ]
    ]
}

TIPS_LIST = [
    "🌊 Не купайся сразу после еды, подожди 1.5 часа.",
    "☀️ Используй крем от загара даже в облачную погоду.",
    "🦺 На лодке спасательный жилет обязателен для всех!",
    "🚫 Не заплывай за буйки — там могут проходить лодки.",
    "👀 Всегда следи за детьми у воды, не отвлекаясь на телефон.",
    "🔥 Никогда не оставляйте включенные электроприборы без присмотра.",
    "🚒 Знайте номер 112 наизусть.",
    "🧯 Проверяйте срок годности огнетушителя дома раз в год.",
    "🚬 Не курите в постели — это частая причина пожаров.",
    "🔌 Не перегружайте удлинители множеством приборов.",
    "🌊 Если увидели знак «Купание запрещено» — не заходите в воду.",
    "🏊‍♂️ Перед заходом в воду обязательно разомнитесь.",
    "🛶 В лодке распределяйте вес равномерно.",
    "🆘 Если тонете — не барахтайтесь, перевернитесь на спину.",
    "🌡️ Не входите в воду, если температура ниже 18 градусов.",
    "🕯️ Держите свечи подальше от штор и бумаги.",
    "🍳 Если загорелось масло на сковороде — накройте крышкой!",
    "🏃‍♂️ При пожаре не пользуйтесь лифтом.",
    "🚪 Проверяйте, не заблокированы ли пожарные выходы.",
    "👨‍👩‍‍👦 Проведите с детьми урок о том, что спички — не игрушка.",
    "🔋 Не заряжайте телефоны под подушкой.",
    "🌲 В лесу не разжигайте костры в сухую погоду.",
    "🚗 В машине всегда должен быть огнетушитель.",
    "🏠 Установите датчик дыма в квартире.",
    "🧠 Главное при пожаре — не паниковать и быстро выйти."
]


# ================= КЛАВИАТУРЫ =================
def get_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_water = types.KeyboardButton("🌊 Глава: Вода")
    btn_fire = types.KeyboardButton("🔥 Глава: Огонь")
    btn_tip = types.KeyboardButton("💡 Совет дня")
    btn_sos = types.KeyboardButton("🆘 SOS")
    btn_cert = types.KeyboardButton("🏆 Награды")

    markup.add(btn_water, btn_fire)
    markup.add(btn_tip, btn_sos)
    markup.add(btn_cert)
    return markup


def get_topics_keyboard(chapter_id, user_id):
    markup = types.InlineKeyboardMarkup(row_width=1)
    topics = TOPICS[chapter_id]

    for i, topic in enumerate(topics):
        # Проверяем, пройдена ли тема
        if is_topic_completed(user_id, chapter_id, i):
            btn_text = f"✅ {topic}"
        else:
            btn_text = f"⬜ {topic}"

        btn = types.InlineKeyboardButton(btn_text, callback_data=f"topic_{chapter_id}_{i}")
        markup.add(btn)

    btn_back = types.InlineKeyboardButton("🔙 Назад в меню", callback_data="back_to_menu")
    markup.add(btn_back)
    return markup


def get_cancel_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    btn_cancel = types.KeyboardButton("❌ Отменить тест")
    markup.add(btn_cancel)
    return markup


def get_answer_keyboard(answers):
    markup = types.InlineKeyboardMarkup(row_width=1)
    for i, ans in enumerate(answers):
        btn = types.InlineKeyboardButton(ans, callback_data=f"ans_{i}")
        markup.add(btn)
    return markup


# ================= ОБРАБОТЧИКИ =================

@bot.message_handler(commands=['start'])
def start_command(message):
    add_user(message.chat.id, message.from_user.first_name)
    bot.send_message(
        message.chat.id,
        f"👋 Привет, {message.from_user.first_name}!\nВыбери главу для обучения:",
        reply_markup=get_main_keyboard()
    )


@bot.message_handler(func=lambda message: message.text == "💡 Совет дня")
def handle_tip(message):
    tip = random.choice(TIPS_LIST)
    bot.send_message(message.chat.id, tip, reply_markup=get_main_keyboard())


@bot.message_handler(func=lambda message: message.text == "🆘 SOS")
def handle_sos(message):
    sos_text = "🆘 **ЭКСТРЕННЫЕ СЛУЖБЫ:**\n\n📞 112 - Единый\n🚑 103 - Скорая\n🔥 101 - Пожарные\n👮 102 - Полиция"
    bot.send_message(message.chat.id, sos_text, parse_mode="Markdown", reply_markup=get_main_keyboard())


@bot.message_handler(func=lambda message: message.text == "🏆 Награды")
def handle_check_awards(message):
    user_id = message.chat.id
    w_cert, f_cert = get_user_certs(user_id)

    msg = "🏆 **Ваши награды:**\n\n"

    msg += "**Медали:**\n"
    for ch_id in [0, 1]:
        chapter_clean = CHAPTERS[ch_id].replace('🌊 ', '').replace('🔥 ', '')
        for t_id in range(5):
            if is_topic_completed(user_id, ch_id, t_id):
                topic_name = TOPICS[ch_id][t_id]
                msg += f"✅ {chapter_clean} — {topic_name}\n"

    msg += "\n**Сертификаты:**\n"
    if w_cert:
        msg += "✅ Сертификат «Безопасность на воде»\n"
    else:
        msg += "⬜ Сертификат «Безопасность на воде»\n"
    if f_cert:
        msg += "✅ Сертификат «Пожарная безопасность»\n"
    else:
        msg += "⬜ Сертификат «Пожарная безопасность»\n"

    bot.send_message(user_id, msg, reply_markup=get_main_keyboard())


@bot.message_handler(func=lambda message: message.text == "🌊 Глава: Вода")
def select_water_chapter(message):
    markup = get_topics_keyboard(0, message.chat.id)
    bot.send_message(message.chat.id, "🌊 **Безопасность на воде**\nВыберите тему:", parse_mode="Markdown",
                     reply_markup=markup)


@bot.message_handler(func=lambda message: message.text == "🔥 Глава: Огонь")
def select_fire_chapter(message):
    markup = get_topics_keyboard(1, message.chat.id)
    bot.send_message(message.chat.id, "🔥 **Пожарная безопасность**\nВыберите тему:", parse_mode="Markdown",
                     reply_markup=markup)


@bot.message_handler(func=lambda message: message.text == "❌ Отменить тест")
def cancel_test(message):
    user_id = message.chat.id
    if user_id in quiz_sessions:
        del quiz_sessions[user_id]
    bot.send_message(user_id, "Тест отменен.", reply_markup=get_main_keyboard())


@bot.callback_query_handler(func=lambda call: call.data.startswith("topic_"))
def select_topic(call):
    user_id = call.message.chat.id
    parts = call.data.split("_")
    chapter_id = int(parts[1])
    topic_id = int(parts[2])

    if is_topic_completed(user_id, chapter_id, topic_id):
        bot.answer_callback_query(call.id, "✅ Эта тема уже пройдена!", show_alert=True)
        return

    bot.answer_callback_query(call.id)

    quiz_sessions[user_id] = {
        'chapter': chapter_id,
        'topic': topic_id,
        'q_index': 0,
        'score': 0,
        'active': True
    }

    topic_name = TOPICS[chapter_id][topic_id]
    bot.send_message(
        user_id,
        f"📝 **Тема:** {topic_name}\nВопросов: 5\n\nНажмите ❌ Отменить тест для выхода.",
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard()
    )
    send_next_question(user_id)


@bot.callback_query_handler(func=lambda call: call.data == "back_to_menu")
def back_to_menu(call):
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "Возвращаемся в меню.", reply_markup=get_main_keyboard())


@bot.callback_query_handler(func=lambda call: call.data.startswith("ans_"))
def handle_answer(call):
    user_id = call.message.chat.id

    if user_id not in quiz_sessions or not quiz_sessions[user_id].get('active', False):
        bot.answer_callback_query(call.id, "Тест не активен", show_alert=True)
        return

    session = quiz_sessions[user_id]
    chapter_id = session['chapter']
    topic_id = session['topic']
    q_id = session['q_index']

    correct_idx = QUIZ_DATABASE[chapter_id][topic_id][q_id]['correct']
    selected_idx = int(call.data.split("_")[1])

    if selected_idx == correct_idx:
        session['score'] += 1
        bot.answer_callback_query(call.id, "✅ Верно!", show_alert=False)
    else:
        bot.answer_callback_query(call.id, "❌ Ошибка", show_alert=False)

    session['q_index'] += 1

    if session['q_index'] >= 5:
        finish_topic(user_id)
        return

    send_next_question(user_id)


def send_next_question(user_id):
    session = quiz_sessions[user_id]
    chapter_id = session['chapter']
    topic_id = session['topic']
    q_id = session['q_index']

    q_data = QUIZ_DATABASE[chapter_id][topic_id][q_id]
    markup = get_answer_keyboard(q_data['a'])

    bot.send_message(
        user_id,
        f"📝 **Вопрос {q_id + 1}/5**\n\n{q_data['q']}",
        reply_markup=markup,
        parse_mode="Markdown"
    )


def finish_topic(user_id):
    session = quiz_sessions[user_id]
    chapter_id = session['chapter']
    topic_id = session['topic']
    score = session['score']

    del quiz_sessions[user_id]
    topic_name = TOPICS[chapter_id][topic_id]
    chapter_name = CHAPTERS[chapter_id]

    if score == 5:
        mark_topic_completed(user_id, chapter_id, topic_id)
        bot.send_message(user_id, f"🎉 Тема пройдена! {score}/5\nГенерирую медаль...")

        try:
            username = get_username(user_id)
            medal_path = generate_medal_image(username, chapter_name, topic_name)
            with open(medal_path, 'rb') as photo:
                bot.send_photo(user_id, photo, caption=f"🏅 Медаль за тему: {topic_name}")
            os.remove(medal_path)
        except Exception as e:
            bot.send_message(user_id, f"Ошибка: {e}")

        # Проверка на сертификат
        all_completed = True
        for t_id in range(5):
            if not is_topic_completed(user_id, chapter_id, t_id):
                all_completed = False
                break

        if all_completed and not get_user_certs(user_id)[chapter_id]:
            mark_cert_complete(user_id, chapter_id)
            bot.send_message(user_id, f"🎊 ПОЗДРАВЛЯЮ! Все темы главы пройдены!\nГенерирую сертификат...")
            try:
                username = get_username(user_id)
                cert_path = generate_certificate_image(username, chapter_name)
                with open(cert_path, 'rb') as photo:
                    bot.send_photo(user_id, photo,
                                   caption=f"📜 СЕРТИФИКАТ: {chapter_name.replace('🌊 ', '').replace('🔥 ', '')}")
                os.remove(cert_path)
            except Exception as e:
                bot.send_message(user_id, f"Ошибка: {e}")
    else:
        bot.send_message(user_id, f"Вы набрали {score}/5.\nНужно 5/5 для медали. Попробуйте снова!")

    # Обновляем кнопки с галочками
    markup = get_topics_keyboard(chapter_id, user_id)
    bot.send_message(user_id, "Выберите следующую тему:", reply_markup=markup)


# ================= РАССЫЛЬКА =================
def daily_scheduler():
    while True:
        now = datetime.now()
        if now.hour == 10 and now.minute == 0 and now.second < 10:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute('SELECT user_id FROM users')
            users = [row[0] for row in cursor.fetchall()]
            conn.close()

            msg = f"☀️ **Доброе утро!**\n\n{random.choice(TIPS_LIST)}"

            for uid in users:
                try:
                    bot.send_message(uid, msg, parse_mode="Markdown")
                except:
                    pass
            time.sleep(60)
        time.sleep(30)


# ================= ЗАПУСК =================
if __name__ == '__main__':
    init_db()
    print("🤖 Бот запущен...")

    thread = threading.Thread(target=daily_scheduler)
    thread.daemon = True
    thread.start()

    # Установка/проверка webhook (один раз при запуске)
    try:
        bot.delete_webhook(drop_pending_updates=True)  # очищаем старый, если был
        print("Старый webhook удалён")

        webhook_url = f"https://schipach.pythonanywhere.com/{TOKEN}"
        bot.set_webhook(url=webhook_url)
        print(f"Webhook установлен на: {webhook_url}")
    except Exception as e:
        print(f"Ошибка установки webhook: {e}")