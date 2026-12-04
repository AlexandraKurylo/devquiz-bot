from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from aiogram.utils.keyboard import ReplyKeyboardBuilder

QUIZ_BUTTON = "📝 Quiz"
THEORY_BUTTON = "📖 Theory"
SUCCESS_BUTTON = "✅ Success rate"
PROGRESS_BUTTON = "📈 Progress"
TOPICS_BUTTON = "📚 Topics"
PROFILE_BUTTON = "👤 Profile"
HIDE_BUTTON = "❌ Hide keyboard"
ALL_TOPICS_BUTTON = "🔀 All topics"
BACK_BUTTON = "⬅️ Back to menu"
CONTACT_BUTTON = "📱 Share my phone"
LOCATION_BUTTON = "📍 Share my location"

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text=QUIZ_BUTTON), KeyboardButton(text=THEORY_BUTTON)],
        [KeyboardButton(text=SUCCESS_BUTTON), KeyboardButton(text=PROGRESS_BUTTON)],
        [KeyboardButton(text=TOPICS_BUTTON), KeyboardButton(text=PROFILE_BUTTON)],
        [KeyboardButton(text=HIDE_BUTTON)],
    ],
    resize_keyboard=True,
    input_field_placeholder="Choose a section or ask a question",
)

remove_keyboard = ReplyKeyboardRemove()


def topics_keyboard(topics):
    """Builds a keyboard with one button for every topic."""
    builder = ReplyKeyboardBuilder()
    for topic in topics:
        builder.button(text=topic)
    builder.button(text=ALL_TOPICS_BUTTON)
    builder.button(text=BACK_BUTTON)
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder="What are we studying today?",
    )


def profile_keyboard():
    """Builds a keyboard that asks for the phone number or the location."""
    builder = ReplyKeyboardBuilder()
    builder.button(text=CONTACT_BUTTON, request_contact=True)
    builder.button(text=LOCATION_BUTTON, request_location=True)
    builder.button(text=BACK_BUTTON)
    builder.adjust(2, 1)
    return builder.as_markup(
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Share your phone or location",
    )
