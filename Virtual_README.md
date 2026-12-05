# Virtual Assistant

An AI-powered desktop assistant written in Python. Type commands in plain English and it fetches real-time information, manages reminders and alarms, controls system volume, finds files and holds a friendly conversation, all from one command prompt.

## Features

| Feature | Example commands |
|---|---|
| **Weather** (real-time) | `what's the weather in Mumbai`, `will it rain tomorrow in Pune` |
| **Wikipedia summaries** | `who is Alan Turing`, `tell me about black holes` |
| **News headlines** | `latest news`, `news about cricket` |
| **Reminders and alarms** | `remind me to drink water in 10 minutes`, `set alarm for 6:30 am`, `set a timer for 25 minutes` |
| **System volume** | `volume up`, `mute`, `set volume to 40` |
| **File lookups** | `find file resume in documents` |
| **Open apps / sites** | `open youtube`, `open notepad`, `play arijit singh songs`, `google python tutorials` |
| **Math** | `what is 25 * 4 + 10`, `20% of 500`, `square root of 144` |
| **Conversational feedback** | greetings, jokes, time and date, study/stress/focus advice |
| **Multi-task automation** | `weather in Delhi; latest news; remind me to stretch in 1 hour` |

Type `help` inside the assistant to see this list, and `exit` to quit.

## Requirements

- Python 3.9 or newer
- `requests` library
- Internet connection for weather, Wikipedia and news

Optional:
- `plyer` for native desktop notifications (reminders still work without it)

## Installation

```bash
# 1. (Optional) create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# 2. Install dependencies
pip install requests
pip install plyer               # optional
```

## Usage

```bash
python virtual_assistant.py
```

Example session:

```
> what's the weather in Pune
Weather in Pune, India: partly cloudy, 27°C ...
> who is Alan Turing
📖 Alan Turing: Alan Mathison Turing was an English mathematician ...
> remind me to drink water in 2 minutes
✅ Okay, I'll remind you at 07:52:43 PM: drink water
> weather in Delhi; what is 2^10; thanks
[1/3] weather in Delhi ...
[2/3] what is 2^10 -> 1024
[3/3] thanks -> Happy to help!
```

## How it works

- **Intent matching:** each message is checked against flexible patterns (weather, news, reminders, volume, files and so on), so exact phrasing is not required.
- **Weather:** [Open-Meteo](https://open-meteo.com/) geocoding and forecast APIs (no API key needed).
- **Wikipedia:** Wikipedia search and REST summary APIs through the `requests` library.
- **News:** Google News RSS feed.
- **Facts fallback:** DuckDuckGo Instant Answer API, then Wikipedia.
- **Reminders and alarms:** a background thread checks the clock every second and shows a notification with a beep.
- **Volume:** Windows media keys, `osascript` on macOS, `amixer`/`pactl` on Linux.
- **Math:** a safe expression evaluator (no use of `eval`).
- **Multi-task:** commands separated by `;` or `then` run one after another.

## Optional: AI mode

For open-ended answers to any question, with conversation memory, set an Anthropic API key before running. This is optional and not free (API usage is billed); the assistant works fully without it.

```powershell
$env:ANTHROPIC_API_KEY="your-key-here"   # Windows PowerShell
python virtual_assistant.py
```

```bash
export ANTHROPIC_API_KEY="your-key-here"  # macOS / Linux
python virtual_assistant.py
```

## Project structure

```
virtual_assistant.py   # the whole assistant
README.md
```

## Limitations

- Free mode answers factual questions from Wikipedia and DuckDuckGo and has built-in advice for a few topics (study, stress, focus, sleep). It cannot chat about everything unless AI mode is enabled.
- Reminders and alarms live in memory, so they are lost when the program closes.
- Volume control on Windows is approximate (it steps in 2% increments).

## Resources

- [Python Wikipedia API and Requests Library](https://requests.readthedocs.io/)
- [Open-Meteo API](https://open-meteo.com/en/docs)
