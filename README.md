# DevQuiz Bot

A Telegram bot for practising programming through short quizzes.
It greets you depending on the time of day, asks what you want to study today
and helps you learn with tests, theory cards and personal statistics.

The bot is developed as a course project for the **Cross-Platform Programming** discipline.

## Idea

Preparing for interviews and exams is easier in small steps. DevQuiz Bot lets you
pick a programming topic right in Telegram and choose how you want to study:

1. The bot greets you: **Good morning / Good afternoon / Good evening**, depending on your local time.
2. It asks: **What are we studying today?** and shows a keyboard with the topics.
3. After you choose a topic, the main menu keyboard opens with the sections below.

| Section             | What it does                                                                                                               |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| 📝 **Quiz**         | A question on your topic as a Telegram quiz poll. After the answer Telegram shows whether it was correct and explains why. |
| 📖 **Theory**       | A question with the answer hidden under a spoiler and an explanation.                                                      |
| ✅ **Success rate** | How many correct and wrong answers you gave in quizzes, with a percentage.                                                 |
| 📈 **Progress**     | How many questions of each topic you have already completed, e.g. _Python: 3 of 10_.                                       |
| 📚 **Topics**       | Choose another topic or all topics together.                                                                               |
| 👤 **Profile**      | Your data; share your phone or your location (the bot sets your time zone by it).                                          |

Besides the quizzes, you can simply write any programming question to the bot,
and the **AI tutor** (Google Gemini) will answer it.

### Topics

- Python
- JavaScript
- React
- SQL / Databases
- Node.js

## Features

| Feature                                                                                        | Status  |
| ---------------------------------------------------------------------------------------------- | ------- |
| Bot created and customised in BotFather (avatar, description)                                  | ✅ Done |
| `/start` — greeting with the user's name, depending on the time of day                         | ✅ Done |
| AI tutor — answers programming questions with Google Gemini                                    | ✅ Done |
| Menu of commands set from the code (`set_my_commands`)                                         | ✅ Done |
| Reactions to words in messages (magic filters)                                                 | ✅ Done |
| Only message, edited message and poll answer updates are received; missed messages are skipped | ✅ Done |
| Main menu keyboard (`ReplyKeyboardMarkup`)                                                     | ✅ Done |
| Topics and profile keyboards (`ReplyKeyboardBuilder`)                                          | ✅ Done |
| Sharing the phone number and the location                                                      | ✅ Done |
| Showing a new keyboard and hiding the keyboard                                                 | ✅ Done |
| Quiz mode — Telegram quiz polls                                                                | ✅ Done |
| Theory mode — answer under a spoiler                                                           | ✅ Done |
| Success rate and Progress                                                                      | ✅ Done |
| HTML markup, `as_list()` and `as_marked_section()`                                             | ✅ Done |
| Hosting on a free server with a status page                                                    | ✅ Done |

## Technologies

| Technology                                                                    | Purpose                                                                     |
| ----------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| [Python 3.11+](https://www.python.org/)                                       | Programming language                                                        |
| [aiogram 3](https://docs.aiogram.dev/)                                        | Asynchronous framework for Telegram bots                                    |
| [asyncio](https://docs.python.org/3/library/asyncio.html)                     | Asynchronous processing of user messages                                    |
| [python-dotenv](https://pypi.org/project/python-dotenv/)                      | Loading the bot token and the API key from the `.env` file                  |
| [Google Gemini API](https://ai.google.dev/) (`google-genai`)                  | AI tutor that answers programming questions                                 |
| [Reply keyboards](https://docs.aiogram.dev/en/dev-3.x/utils/keyboard.html)    | Main menu, topics and profile keyboards                                     |
| [Formatting utils](https://docs.aiogram.dev/en/dev-3.x/utils/formatting.html) | `as_list()`, `as_marked_section()` and HTML markup                          |
| [aiohttp](https://docs.aiohttp.org/)                                          | Status page with the server resources                                       |
| [Render](https://render.com/)                                                 | Free hosting of the bot                                                     |
| Telegram Bot API (long polling)                                               | Receiving updates (`allowed_updates`: message, edited_message, poll_answer) |

### Data

The project does not use a database:

- `questions.json` — quiz questions (5 topics, 10 questions each);
- `users.json` — chosen topic, phone, time zone and quiz answers of each user.
  It is created automatically and is not added to the repository.
  On free hosting it is reset after every restart of the server.

## Project structure

```
devquiz_bot/
├── main.py            # Bot entry point: handlers, AI tutor, status page and polling
├── keyboards.py       # Reply keyboards
├── storage.py         # Users' data in users.json
├── questions.json     # Quiz questions
├── requirements.txt   # Python dependencies
├── .env.example       # Example of the environment file
├── .gitignore
└── avatar.png         # Bot profile picture
```

## Getting started

1. Install Python 3.11 or newer.
2. Clone the repository:

   ```
   git clone https://github.com/AlexandraKurylo/devquiz-bot.git
   cd devquiz-bot
   ```

3. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

4. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
5. Get a free API key in [Google AI Studio](https://aistudio.google.com/apikey).
6. Create a `.env` file next to `main.py` (use `.env.example` as a template):

   ```
   BOT_TOKEN=your_token_from_BotFather
   GEMINI_API_KEY=your_key_from_Google_AI_Studio
   GEMINI_MODEL=gemini-3.1-flash-lite
   DEFAULT_TIMEZONE=Europe/Kyiv
   ```

7. Run the bot:

   ```
   python main.py
   ```

8. Open the bot in Telegram and press **Start**.

> The `.env` file contains the secret token and the API key and is excluded from the repository by `.gitignore`.
> Neither of them is written in the code: `main.py` reads them with `load_dotenv()` and `os.getenv()`.

## Deployment

The bot runs on a free **Render** Web Service:

| Setting               | Value                                                             |
| --------------------- | ----------------------------------------------------------------- |
| Build command         | `pip install -r requirements.txt`                                 |
| Start command         | `python main.py`                                                  |
| Environment variables | `BOT_TOKEN`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `DEFAULT_TIMEZONE` |

Render gives the service a `PORT`, and the bot starts a small status page on it.
The page shows uptime, memory, CPU time, users and quiz answers.
A free [cron-job.org](https://cron-job.org/) job opens the page every 10 minutes,
so the free service does not fall asleep.

For a PythonAnywhere free account, set `PROXY_URL=http://proxy.server:3128`:
the bot then connects to Telegram through the PythonAnywhere proxy.

## Commands

The commands appear in the bot's **Menu** button: the bot sets them itself on start.

| Command     | Description                                        |
| ----------- | -------------------------------------------------- |
| `/start`    | Greeting and the topics keyboard                   |
| `/menu`     | Main menu keyboard                                 |
| `/quiz`     | Quiz question on your topic                        |
| `/theory`   | Theory card on your topic                          |
| `/stats`    | Success rate                                       |
| `/progress` | Progress by topics                                 |
| `/topics`   | Choose a topic                                     |
| `/profile`  | Your profile, sharing the phone or the location    |
| `/help`     | Commands and words the bot understands             |
| `/about`    | About the bot                                      |
| `/status`   | Server resources used by the bot (not in the menu) |

## Words the bot understands

| Words in the message                                                 | What the bot does                         |
| -------------------------------------------------------------------- | ----------------------------------------- |
| quiz, test, квіз, тест                                               | Sends a quiz question                     |
| theory, теорія                                                       | Sends a theory card                       |
| topics, теми                                                         | Shows the topics keyboard                 |
| python, javascript, js, react, sql, databases, node, node.js, nodejs | Sets the topic and sends a question on it |
| hi, hello, hey, привіт                                               | Greets you                                |
| a message with _thank_ or _дякую_                                    | Says "You're welcome!"                    |
| an unknown command, e.g. `/hello`                                    | Suggests opening `/help`                  |
| any other text                                                       | The AI tutor answers it                   |
| an edited question                                                   | The AI tutor answers the new version      |

## Content and credits

All quiz questions are written for this project.
The idea and the format of the questions are inspired by
**[DevLovers](https://www.devlovers.net)** — a platform for preparing for technical interviews.

## Author

Oleksandra Kurylo
