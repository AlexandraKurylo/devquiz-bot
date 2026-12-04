import asyncio
import html
import json
import os
import random
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart, or_f
from aiogram.types import BotCommand, Message, PollAnswer
from aiogram.utils.formatting import (
    Bold,
    Italic,
    as_key_value,
    as_list,
    as_marked_section,
)
from aiohttp import web
from dotenv import find_dotenv, load_dotenv
from google import genai
from google.genai import types

import keyboards as kb
import storage

load_dotenv(find_dotenv())

BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
DEFAULT_TIMEZONE = os.getenv("DEFAULT_TIMEZONE", "Europe/Kyiv")
PROXY_URL = os.getenv("PROXY_URL")
PORT = os.getenv("PORT")

ALLOWED_UPDATES = ["message", "edited_message", "poll_answer"]

TELEGRAM_MESSAGE_LIMIT = 4096
AI_TIMEOUT_SECONDS = 60

AI_INSTRUCTION = (
    "You are DevQuiz, a friendly programming tutor in a Telegram bot. "
    "You help students learn Python, JavaScript, React, SQL and Node.js. "
    "Answer in the language of the question, briefly and clearly, "
    "with a short code example when it helps. "
    "Write plain text without Markdown: no asterisks, no # headings and no ``` around code. "
    "If the question is not about programming, politely say that you only help with programming."
)

BOT_COMMANDS = [
    BotCommand(command="start", description="Start the bot and choose a topic"),
    BotCommand(command="menu", description="Show the main menu"),
    BotCommand(command="quiz", description="Quiz question"),
    BotCommand(command="theory", description="Theory card"),
    BotCommand(command="stats", description="Success rate"),
    BotCommand(command="progress", description="Progress by topics"),
    BotCommand(command="topics", description="Choose a topic"),
    BotCommand(command="profile", description="Your profile"),
    BotCommand(command="help", description="How to use the bot"),
    BotCommand(command="about", description="About the bot"),
]

QUIZ_WORDS = {"quiz", "test", "квіз", "тест"}
THEORY_WORDS = {"theory", "теорія"}
TOPICS_WORDS = {"topics", "теми"}
GREETING_WORDS = {"hi", "hello", "hey", "привіт"}

QUESTIONS_FILE = Path(__file__).parent / "questions.json"


def load_questions():
    """Reads the quiz questions from questions.json and gives each one an id."""
    with open(QUESTIONS_FILE, encoding="utf-8") as file:
        questions = json.load(file)
    for question in questions:
        question["id"] = f"{question['topic']}-{question['number']}"
    return questions


QUESTIONS = load_questions()
QUESTIONS_BY_ID = {question["id"]: question for question in QUESTIONS}
TOPICS = list(dict.fromkeys(question["topic"] for question in QUESTIONS))

TOPIC_WORDS = {topic.lower(): topic for topic in TOPICS}
TOPIC_WORDS.update(
    {
        "js": "JavaScript",
        "sql": "SQL / Databases",
        "databases": "SQL / Databases",
        "node": "Node.js",
        "nodejs": "Node.js",
    }
)

START_TIME = time.time()

dp = Dispatcher()
ai_client = None
active_polls = {}


def get_now(user):
    """Returns the current time of the user: by the shared location or by the default time zone."""
    if user["utc_offset"] is not None:
        return datetime.now(timezone(timedelta(hours=user["utc_offset"])))
    try:
        return datetime.now(ZoneInfo(DEFAULT_TIMEZONE))
    except Exception:
        return datetime.now()


def get_greeting(user):
    """Returns a greeting that depends on the user's time of day."""
    hour = get_now(user).hour
    if 5 <= hour < 12:
        return "Good morning"
    if 12 <= hour < 18:
        return "Good afternoon"
    return "Good evening"


def pick_question(topic=None):
    """Returns a random question, from one topic or from all of them."""
    if topic is None:
        return random.choice(QUESTIONS)
    return random.choice([q for q in QUESTIONS if q["topic"] == topic])


def topic_title(user):
    return user["topic"] or "All topics"


def get_memory_mb():
    """Returns the memory used by the bot process in MB (Linux), or None."""
    try:
        with open("/proc/self/status") as file:
            for line in file:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) / 1024
    except OSError:
        return None
    return None


def get_status_lines():
    """Collects the numbers about the bot and the server resources."""
    uptime = int(time.time() - START_TIME)
    hours, rest = divmod(uptime, 3600)
    minutes, seconds = divmod(rest, 60)
    memory = get_memory_mb()
    answers = sum(u["correct"] + u["wrong"] for u in storage.users.values())
    return [
        f"Uptime: {hours} h {minutes} min {seconds} s",
        (
            f"Memory (RSS): {memory:.1f} MB"
            if memory is not None
            else "Memory (RSS): not available on this OS"
        ),
        f"CPU time used: {time.process_time():.2f} s",
        f"Users: {len(storage.users)}",
        f"Quiz answers: {answers}",
        f"Server time (UTC): {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}",
    ]


async def send_quiz(message: Message, question):
    """Sends a question as a Telegram quiz poll and remembers which question it is."""
    poll_message = await message.answer_poll(
        question=f"[{question['topic']}] {question['question']}",
        options=question["options"],
        type="quiz",
        correct_option_id=question["correct_option"],
        explanation=question["explanation"],
        is_anonymous=False,
    )
    active_polls[poll_message.poll.id] = question["id"]


@dp.message(CommandStart())
async def start(message: Message):
    """Greets the sender by name and asks for a topic."""
    user = storage.get_user(message.from_user.id)
    await message.answer(
        f"{get_greeting(user)}, <b>{html.escape(message.from_user.first_name)}</b>! 👋\n\n"
        "<b>What are we studying today?</b>\n"
        "Choose a topic on the keyboard below 👇\n\n"
        "<i>You can also ask me any programming question at any time.</i>",
        reply_markup=kb.topics_keyboard(TOPICS),
    )


@dp.message(or_f(Command("menu"), F.text == kb.BACK_BUTTON))
async def menu(message: Message):
    """Shows the main menu keyboard."""
    user = storage.get_user(message.from_user.id)
    await message.answer(
        f"🏠 <b>Main menu</b>\nTopic: <u>{html.escape(topic_title(user))}</u>",
        reply_markup=kb.main_menu,
    )


@dp.message(F.text == kb.HIDE_BUTTON)
async def hide_keyboard(message: Message):
    """Removes the keyboard from the screen."""
    await message.answer(
        "The keyboard is hidden. Send /menu to bring it back.",
        reply_markup=kb.remove_keyboard,
    )


@dp.message(F.contact)
async def get_contact(message: Message):
    """Saves the phone number the user shared."""
    contact = message.contact
    if contact.user_id != message.from_user.id:
        await message.answer("Please share <b>your own</b> number with the 📱 button.")
        return

    user = storage.get_user(message.from_user.id)
    user["phone"] = contact.phone_number
    storage.save_users()
    await message.answer(
        f"📱 Thank you, <b>{html.escape(message.from_user.first_name)}</b>! "
        f"Your number <code>{html.escape(contact.phone_number)}</code> is saved in your profile.",
        reply_markup=kb.main_menu,
    )


@dp.message(F.location)
async def get_location(message: Message):
    """Finds the user's time zone by the shared location."""
    longitude = message.location.longitude
    offset = max(-12, min(14, round(longitude / 15)))

    user = storage.get_user(message.from_user.id)
    user["utc_offset"] = offset
    storage.save_users()

    local_time = get_now(user)
    await message.answer(
        f"📍 Thank you! Your time zone is about <b>UTC{offset:+d}</b>, "
        f"it's <b>{local_time:%H:%M}</b> for you now.\n"
        f"From now on I'll greet you by your local time: <i>{get_greeting(user)}!</i>",
        reply_markup=kb.main_menu,
    )


@dp.message(Command("help"))
async def help_command(message: Message):
    """Lists the commands, the buttons and the words the bot understands."""
    text = as_list(
        as_marked_section(
            Bold("Commands"),
            "/menu — main menu",
            "/quiz — quiz question",
            "/theory — theory card",
            "/stats — success rate",
            "/progress — progress by topics",
            "/topics — choose a topic",
            "/profile — your profile",
            "/about — about the bot",
            marker="• ",
        ),
        as_marked_section(
            Bold("Words I understand"),
            "quiz, test, квіз, тест — quiz question",
            "theory, теорія — theory card",
            "topics, теми — choose a topic",
            "python, js, react, sql, node — quiz on this topic",
            marker="• ",
        ),
        Italic("Any other text is a question for the AI tutor."),
        sep="\n\n",
    )
    await message.answer(text.as_html())


@dp.message(Command("about"))
async def about(message: Message):
    """Tells what the bot does and where the content comes from."""
    await message.answer(
        "<b>DevQuiz Bot</b> helps you practise programming: "
        "<i>Python, JavaScript, React, SQL</i> and <i>Node.js</i>.\n\n"
        f"Answers to your questions are generated by <b>Google Gemini</b> (<code>{GEMINI_MODEL}</code>).\n"
        "The quiz questions are inspired by "
        "<a href='https://www.devlovers.net'>DevLovers</a>."
    )


@dp.message(
    or_f(
        Command("topics"), F.text == kb.TOPICS_BUTTON, F.text.lower().in_(TOPICS_WORDS)
    )
)
async def topics(message: Message):
    """Shows the topics on a keyboard built with ReplyKeyboardBuilder."""
    counts = {topic: 0 for topic in TOPICS}
    for question in QUESTIONS:
        counts[question["topic"]] += 1

    text = as_marked_section(
        Bold("📚 Topics"),
        *[f"{topic}: {count} questions" for topic, count in counts.items()],
        marker="▫️ ",
    )
    await message.answer(text.as_html(), reply_markup=kb.topics_keyboard(TOPICS))


@dp.message(F.text == kb.ALL_TOPICS_BUTTON)
async def all_topics(message: Message):
    """Lets the user study all topics together."""
    user = storage.get_user(message.from_user.id)
    user["topic"] = None
    storage.save_users()
    await message.answer(
        "🔀 Now you study <b>all topics</b>. Press <b>📝 Quiz</b> or <b>📖 Theory</b>.",
        reply_markup=kb.main_menu,
    )


@dp.message(F.text.lower().in_(set(TOPIC_WORDS)))
async def choose_topic(message: Message):
    """Saves the chosen topic and sends the first question on it."""
    topic = TOPIC_WORDS[message.text.lower()]
    user = storage.get_user(message.from_user.id)
    user["topic"] = topic
    storage.save_users()

    await message.answer(
        f"📚 Topic: <b>{html.escape(topic)}</b>. Here is your first question 👇",
        reply_markup=kb.main_menu,
    )
    await send_quiz(message, pick_question(topic))


@dp.message(
    or_f(Command("quiz"), F.text == kb.QUIZ_BUTTON, F.text.lower().in_(QUIZ_WORDS))
)
async def quiz(message: Message):
    """Sends a quiz question on the user's topic."""
    user = storage.get_user(message.from_user.id)
    await send_quiz(message, pick_question(user["topic"]))


@dp.message(
    or_f(
        Command("theory"), F.text == kb.THEORY_BUTTON, F.text.lower().in_(THEORY_WORDS)
    )
)
async def theory(message: Message):
    """Shows a question with the answer hidden under a spoiler."""
    user = storage.get_user(message.from_user.id)
    question = pick_question(user["topic"])
    answer = question["options"][question["correct_option"]]
    await message.answer(
        f"📖 <b>{html.escape(question['topic'])}</b>\n\n"
        f"<b>Question:</b> {html.escape(question['question'])}\n\n"
        f"<b>Answer:</b> <tg-spoiler>{html.escape(answer)}</tg-spoiler>\n\n"
        f"<blockquote>{html.escape(question['explanation'])}</blockquote>\n"
        "<i>Tap the hidden answer to see it.</i>"
    )


@dp.message(or_f(Command("stats"), F.text == kb.SUCCESS_BUTTON))
async def success_rate(message: Message):
    """Shows how many quiz answers were correct and wrong."""
    user = storage.get_user(message.from_user.id)
    total = user["correct"] + user["wrong"]
    if total == 0:
        await message.answer(
            "You haven't answered any quiz yet. Press <b>📝 Quiz</b> to start!"
        )
        return

    accuracy = round(user["correct"] / total * 100)
    text = as_list(
        as_marked_section(
            Bold("✅ Success rate"),
            as_key_value("Correct answers", user["correct"]),
            as_key_value("Wrong answers", user["wrong"]),
            as_key_value("Accuracy", f"{accuracy}%"),
            marker="• ",
        ),
        Italic(
            "Great job! 🎉"
            if accuracy >= 80
            else "Keep practising, you're getting better! 💪"
        ),
        sep="\n\n",
    )
    await message.answer(text.as_html())


@dp.message(or_f(Command("progress"), F.text == kb.PROGRESS_BUTTON))
async def progress(message: Message):
    """Shows how many questions of each topic are completed."""
    user = storage.get_user(message.from_user.id)
    lines = []
    for topic in TOPICS:
        topic_ids = [q["id"] for q in QUESTIONS if q["topic"] == topic]
        done = len([qid for qid in topic_ids if qid in user["answered"]])
        filled = round(done / len(topic_ids) * 10)
        lines.append(
            f"{topic}: {done} of {len(topic_ids)}  {'▓' * filled}{'░' * (10 - filled)}"
        )

    text = as_list(
        as_marked_section(Bold("📈 Progress"), *lines, marker="▫️ "),
        as_key_value(
            "Completed", f"{len(user['answered'])} of {len(QUESTIONS)} questions"
        ),
        sep="\n\n",
    )
    await message.answer(text.as_html())


@dp.message(or_f(Command("profile"), F.text == kb.PROFILE_BUTTON))
async def profile(message: Message):
    """Shows the profile and the keyboard that asks for the phone or the location."""
    user = storage.get_user(message.from_user.id)
    if user["utc_offset"] is None:
        time_zone = f"{DEFAULT_TIMEZONE} (default)"
    else:
        time_zone = f"UTC{user['utc_offset']:+d} (by your location)"

    text = as_list(
        as_marked_section(
            Bold("👤 Profile"),
            as_key_value("Name", message.from_user.first_name),
            as_key_value("Phone", user["phone"] or "not shared"),
            as_key_value("Time zone", time_zone),
            as_key_value("Topic", topic_title(user)),
            marker="• ",
        ),
        Italic("Share your location so I greet you by your local time 👇"),
        sep="\n\n",
    )
    await message.answer(text.as_html(), reply_markup=kb.profile_keyboard())


@dp.message(Command("status"))
async def status(message: Message):
    """Shows how the bot uses the server resources."""
    lines = "\n".join(get_status_lines())
    await message.answer(f"🖥 <b>Server status</b>\n<pre>{html.escape(lines)}</pre>")


@dp.message(F.text.lower().in_(GREETING_WORDS))
async def greeting(message: Message):
    """Answers a greeting word."""
    user = storage.get_user(message.from_user.id)
    await message.answer(
        f"{get_greeting(user)}, <b>{html.escape(message.from_user.first_name)}</b>! "
        "What are we studying today?"
    )


@dp.message(F.text.lower().contains("thank") | F.text.lower().contains("дякую"))
async def thanks(message: Message):
    """Answers a thank-you message."""
    await message.answer("You're welcome! Keep coding 💙")


@dp.message(F.text.startswith("/"))
async def unknown_command(message: Message):
    """Answers a command the bot does not know."""
    await message.answer("I don't know this command. Open /help to see what I can do.")


@dp.poll_answer()
async def quiz_answer(poll_answer: PollAnswer):
    """Counts the user's answer to a quiz poll for Success rate and Progress."""
    question_id = active_polls.get(poll_answer.poll_id)
    if question_id is None or not poll_answer.option_ids or poll_answer.user is None:
        return

    question = QUESTIONS_BY_ID[question_id]
    is_correct = poll_answer.option_ids[0] == question["correct_option"]
    storage.save_answer(poll_answer.user.id, question_id, is_correct)


async def ask_ai(question):
    """Sends the question to Gemini and returns the text of the answer."""
    response = await ai_client.aio.models.generate_content(
        model=GEMINI_MODEL,
        contents=question,
        config=types.GenerateContentConfig(system_instruction=AI_INSTRUCTION),
    )
    return response.text


async def reply_with_ai(message: Message, intro=""):
    """Sends the message text to the AI and replies with its answer."""
    print(f"Question from {message.from_user.first_name}: {message.text}")
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        answer = await asyncio.wait_for(
            ask_ai(message.text), timeout=AI_TIMEOUT_SECONDS
        )
    except asyncio.TimeoutError:
        print(f"AI error: no answer in {AI_TIMEOUT_SECONDS} s")
        answer = "The AI is taking too long to answer. Please try again a bit later."
    except Exception as error:
        print(f"AI error ({error.__class__.__name__}): {error}")
        answer = "Sorry, I can't answer right now. Please try again a bit later."
    else:
        print("AI answered successfully")
        if not answer:
            answer = "I have nothing to say about this!"

    answer = intro + answer
    for start_index in range(0, len(answer), TELEGRAM_MESSAGE_LIMIT):
        await message.reply(
            answer[start_index : start_index + TELEGRAM_MESSAGE_LIMIT], parse_mode=None
        )


@dp.edited_message(F.text)
async def edited_question(message: Message):
    """Answers again when the user edits a question."""
    await reply_with_ai(
        message, intro="✏️ You edited the question, here is the new answer:\n\n"
    )


@dp.message(F.text)
async def chat_with_ai(message: Message):
    """Any other text is a question for the AI tutor."""
    await reply_with_ai(message)


async def status_page(request):
    """Web page with the server status: Render checks it, cron-job.org opens it to keep the bot awake."""
    return web.Response(
        text="DevQuiz Bot is running\n\n" + "\n".join(get_status_lines())
    )


async def start_web_server():
    """Starts a small web server on the port that the hosting gives."""
    app = web.Application()
    app.router.add_get("/", status_page)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(PORT)).start()
    print(f"Status page is running on port {PORT}")


async def main():
    global ai_client

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN is not set. Add it to the .env file")
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set. Add it to the .env file")

    ai_client = genai.Client(api_key=GEMINI_API_KEY)
    session = AiohttpSession(proxy=PROXY_URL) if PROXY_URL else None
    bot = Bot(
        token=BOT_TOKEN,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    await bot.delete_webhook(drop_pending_updates=True)
    await bot.set_my_commands(BOT_COMMANDS)

    if PORT:
        await start_web_server()

    print(f"Bot is running with the model {GEMINI_MODEL}. Press Ctrl+C to stop.")
    await dp.start_polling(bot, allowed_updates=ALLOWED_UPDATES)


if __name__ == "__main__":
    asyncio.run(main())
