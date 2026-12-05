"""
Virtual Assistant - AI-powered desktop assistant (text commands)

Type ANYTHING in plain English and it will answer:
  * Weather            "what's the weather like in Mumbai today?", "will it rain tomorrow in Pune"
  * Wikipedia / facts  "who is Alan Turing", "tell me about black holes", "capital of France"
  * News headlines     "latest news", "news about cricket"
  * Reminders/alarms   "remind me to drink water in 10 minutes", "wake me up at 6:30 am"
  * System volume      "volume up", "mute", "set volume to 40"
  * File lookups       "find file resume in documents"
  * Open / play / web  "open youtube", "play arijit singh songs", "google python tutorials"
  * Math               "what is 25 * 4 + 10", "20% of 500", "square root of 144"
  * Small talk, jokes, time and date
  * Multi-task         chain with ';' or 'then':  "weather in Delhi; news; remind me to stretch in 1 hour"

Setup:  pip install requests          (optional: pip install plyer for native notifications)
AI mode (answers literally anything, with memory of the conversation):
  set the environment variable ANTHROPIC_API_KEY before running.
  Without a key, unknown questions are answered from DuckDuckGo + Wikipedia.
"""

import ast
import math
import operator
import os
import platform
import random
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

import requests

try:  # optional native notifications
    from plyer import notification as _plyer_notification
except Exception:  # pragma: no cover
    _plyer_notification = None

OS = platform.system()
HEADERS = {"User-Agent": "VirtualAssistant/2.0 (learning project)"}
TIMEOUT = 10
LLM_MODEL = os.environ.get("ASSISTANT_MODEL", "claude-haiku-5-5")
LLM_SYSTEM = ("You are a friendly, accurate desktop virtual assistant. Answer clearly and "
              "concisely (at most a short paragraph unless asked for more). If you are not "
              "sure or the answer needs live data, say so honestly.")

WEATHER_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "foggy with rime", 51: "light drizzle", 53: "drizzle",
    55: "heavy drizzle", 61: "light rain", 63: "rain", 65: "heavy rain",
    71: "light snow", 73: "snow", 75: "heavy snow", 80: "rain showers",
    81: "heavy rain showers", 82: "violent rain showers", 95: "thunderstorm",
    96: "thunderstorm with hail", 99: "severe thunderstorm with hail",
}

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "I would tell you a UDP joke, but you might not get it.",
    "Why did the developer go broke? Because he used up all his cache.",
    "There are 10 kinds of people: those who understand binary and those who don't.",
    "A SQL query walks into a bar, walks up to two tables and asks: 'Can I join you?'",
    "Why was the Python script so calm? It had no exceptions to handle.",
]

SITES = {
    "youtube": "https://www.youtube.com", "google": "https://www.google.com",
    "gmail": "https://mail.google.com", "github": "https://github.com",
    "whatsapp": "https://web.whatsapp.com", "instagram": "https://www.instagram.com",
    "linkedin": "https://www.linkedin.com", "twitter": "https://twitter.com",
    "facebook": "https://www.facebook.com", "maps": "https://maps.google.com",
    "wikipedia": "https://www.wikipedia.org", "netflix": "https://www.netflix.com",
}
APPS_WIN = {"calculator": "calc", "notepad": "notepad", "paint": "mspaint", "cmd": "cmd",
            "command prompt": "cmd", "chrome": "chrome", "edge": "msedge", "word": "winword",
            "excel": "excel", "powerpoint": "powerpnt", "vscode": "code", "vs code": "code",
            "explorer": "explorer", "file explorer": "explorer", "task manager": "taskmgr",
            "settings": "ms-settings:"}
SPECIAL_FOLDERS = ("documents", "downloads", "desktop", "pictures", "music", "videos")


# --------------------------------------------------------------------------
# Desktop helpers: notifications, volume, file search
# --------------------------------------------------------------------------
def notify(title: str, message: str) -> None:
    """Show a desktop notification (falls back to console + beep)."""
    print(f"\n🔔 {title}: {message}\n> ", end="", flush=True)
    if _plyer_notification:
        try:
            _plyer_notification.notify(title=title, message=message, timeout=10)
        except Exception:
            pass
    try:
        if OS == "Windows":
            import winsound
            winsound.Beep(1000, 500)
        else:
            print("\a", end="", flush=True)
    except Exception:
        pass


def _run(cmd) -> bool:
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        return True
    except Exception:
        return False


def _win_key(vk: int, times: int = 1) -> None:
    import ctypes
    for _ in range(times):
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
        time.sleep(0.01)


VK_MUTE, VK_DOWN, VK_UP = 0xAD, 0xAE, 0xAF  # each Windows key press = 2%


def set_volume(level: int) -> bool:
    level = max(0, min(100, level))
    if OS == "Windows":
        _win_key(VK_DOWN, 50)
        _win_key(VK_UP, level // 2)
        return True
    if OS == "Darwin":
        return _run(["osascript", "-e", f"set volume output volume {level}"])
    return _run(["amixer", "-q", "sset", "Master", f"{level}%"]) or \
        _run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{level}%"])


def change_volume(delta: int) -> bool:
    if OS == "Windows":
        _win_key(VK_UP if delta > 0 else VK_DOWN, abs(delta) // 2)
        return True
    if OS == "Darwin":
        return _run(["osascript", "-e",
                     f"set volume output volume ((output volume of (get volume settings)) + ({delta}))"])
    sign = "+" if delta > 0 else "-"
    return _run(["amixer", "-q", "sset", "Master", f"{abs(delta)}%{sign}"]) or \
        _run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{sign}{abs(delta)}%"])


def toggle_mute() -> bool:
    if OS == "Windows":
        _win_key(VK_MUTE)
        return True
    if OS == "Darwin":
        return _run(["osascript", "-e", "set volume output muted not (output muted of (get volume settings))"])
    return _run(["amixer", "-q", "sset", "Master", "toggle"]) or \
        _run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"])


def find_files(name: str, folder: str, limit: int = 10, max_seconds: float = 10.0):
    name = name.lower()
    deadline = time.time() + max_seconds
    results = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d.lower() not in ("node_modules", "appdata", "__pycache__")]
        for f in files:
            if name in f.lower():
                results.append(os.path.join(root, f))
                if len(results) >= limit:
                    return results
        if time.time() > deadline:
            break
    return results


# --------------------------------------------------------------------------
# Math (safe evaluator)
# --------------------------------------------------------------------------
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
        ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUNCS = {"sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
          "log": math.log10, "ln": math.log, "abs": abs, "round": round,
          "factorial": math.factorial}
_CONSTS = {"pi": math.pi, "e": math.e}


def _safe_eval(expr: str):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            left, right = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("exponent too large")
            return _OPS[type(n.op)](left, right)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FUNCS and not n.keywords:
            return _FUNCS[n.func.id](*[ev(a) for a in n.args])
        if isinstance(n, ast.Name) and n.id in _CONSTS:
            return _CONSTS[n.id]
        raise ValueError("unsupported")
    return ev(ast.parse(expr, mode="eval"))


def _fmt_num(x) -> str:
    if isinstance(x, float):
        if x == int(x) and abs(x) < 1e15:
            return str(int(x))
        return f"{x:.6g}"
    return str(x)


def try_math(text: str):
    t = text.lower().strip(" ?!.=")
    m = re.search(r"(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)", t)
    if m:
        return f"{m.group(1)}% of {m.group(2)} = {_fmt_num(float(m.group(1)) * float(m.group(2)) / 100)}"
    t = re.sub(r"^(what is|what's|whats|calculate|calc|compute|solve|how much is|find|evaluate)\s+", "", t)
    t = re.sub(r"square root of\s*(\d+(?:\.\d+)?)", r"sqrt(\1)", t)
    t = re.sub(r"(\d+(?:\.\d+)?)\s*(?:squared)", r"(\1)**2", t)
    t = re.sub(r"(\d+(?:\.\d+)?)\s*(?:cubed)", r"(\1)**3", t)
    for word, sym in (("multiplied by", "*"), ("divided by", "/"), ("to the power of", "**"),
                      ("times", "*"), ("plus", "+"), ("minus", "-"), ("modulo", "%"), ("into", "*")):
        t = re.sub(rf"\b{word}\b", f" {sym} ", t)
    t = t.replace("^", "**").replace("×", "*").replace("÷", "/")
    t = re.sub(r"(?<=\d)\s*x\s*(?=\d)", "*", t)
    if not re.fullmatch(r"[\d\s+\-*/().%,a-z]+", t) or not re.search(r"\d", t):
        return None
    if not re.search(r"[+\-*/%]|sqrt|sin|cos|tan|log|ln|factorial", t):
        return None
    try:
        return f"{t.strip()} = {_fmt_num(_safe_eval(t))}"
    except Exception:
        return None


# --------------------------------------------------------------------------
# Online services: weather, Wikipedia, DuckDuckGo, news
# --------------------------------------------------------------------------
def get_weather(city: str, tomorrow: bool = False) -> str:
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1}, headers=HEADERS, timeout=TIMEOUT,
    ).json()
    if not geo.get("results"):
        return f"I couldn't find a place called '{city}'. Try the city name only, like 'weather in Pune'."
    place = geo["results"][0]
    data = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": place["latitude"], "longitude": place["longitude"],
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "forecast_days": 2, "timezone": "auto",
        }, headers=HEADERS, timeout=TIMEOUT,
    ).json()
    where = f"{place['name']}, {place.get('country', '')}".strip(", ")
    daily = data["daily"]
    if tomorrow:
        desc = WEATHER_CODES.get(daily["weather_code"][1], "unknown conditions")
        return (f"Tomorrow in {where}: {desc}, {daily['temperature_2m_min'][1]}°C to "
                f"{daily['temperature_2m_max'][1]}°C, chance of rain "
                f"{daily['precipitation_probability_max'][1]}%.")
    cur = data["current"]
    desc = WEATHER_CODES.get(cur["weather_code"], "unknown conditions")
    return (f"Weather in {where}: {desc}, {cur['temperature_2m']}°C (feels like "
            f"{cur['apparent_temperature']}°C), humidity {cur['relative_humidity_2m']}%, wind "
            f"{cur['wind_speed_10m']} km/h. Today's high/low: {daily['temperature_2m_max'][0]}°C / "
            f"{daily['temperature_2m_min'][0]}°C, chance of rain {daily['precipitation_probability_max'][0]}%.")


def get_wikipedia_summary(topic: str, sentences: int = 3):
    """Return a summary string or None if nothing good was found."""
    found = requests.get(
        "https://en.wikipedia.org/w/api.php",
        params={"action": "query", "list": "search", "srsearch": topic, "srlimit": 3, "format": "json"},
        headers=HEADERS, timeout=TIMEOUT,
    ).json().get("query", {}).get("search", [])
    stop = {"the", "a", "an", "of", "in", "on", "and", "is", "are", "to", "for", "with"}
    wanted = set(re.findall(r"\w+", topic.lower())) - stop
    for hit in found:
        title = hit["title"]
        if wanted and not (wanted & set(re.findall(r"\w+", title.lower()))):
            continue  # result isn't actually about what was asked
        resp = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title.replace(" ", "_")),
            headers=HEADERS, timeout=TIMEOUT,
        ).json()
        extract = resp.get("extract", "")
        if resp.get("type") == "disambiguation" or not extract or "may refer to" in extract[:200]:
            continue
        parts = re.split(r"(?<=[.!?])\s+", extract)
        return f"📖 {title}: " + " ".join(parts[:sentences])
    return None


def get_duckduckgo_answer(query: str):
    data = requests.get(
        "https://api.duckduckgo.com/",
        params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
        headers=HEADERS, timeout=TIMEOUT,
    ).json()
    text = data.get("Answer") or data.get("AbstractText") or data.get("Definition")
    if isinstance(text, str) and text.strip():
        return f"🔎 {text.strip()}"
    return None


def get_news(topic: str = "", count: int = 5) -> str:
    if topic:
        url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(topic) + "&hl=en-IN&gl=IN&ceid=IN:en"
    else:
        url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    root = ET.fromstring(requests.get(url, headers=HEADERS, timeout=TIMEOUT).content)
    items = root.findall(".//item")[:count]
    if not items:
        return "I couldn't find any headlines right now."
    heading = f"📰 Top headlines{' on ' + topic if topic else ''}:"
    return heading + "\n" + "\n".join(f"  {i}. {it.findtext('title')}" for i, it in enumerate(items, 1))


def clean_query(text: str) -> str:
    t = text.lower().strip(" ?!.")
    for _ in range(2):
        t = re.sub(r"^(please |hey |hi |ok |okay |can you |could you |would you |tell me |do you know |i want to know |i wanna know |search |google |find )+", "", t)
        t = re.sub(r"^(who is|who was|who are|who's|what is|what's|what are|what was|where is|where are|when was|when did|why is|why do|why does|how does|how do|how to|how many|how much|define|meaning of|explain|about|information about|info on|search wikipedia for|wikipedia|wiki)\s+", "", t)
        t = re.sub(r"^(a|an|the)\s+", "", t)
    return t.strip() or text


# --------------------------------------------------------------------------
# Assistant
# --------------------------------------------------------------------------
class Assistant:
    def __init__(self):
        self.items = []          # reminders / alarms
        self.lock = threading.Lock()
        self.running = True
        self.pending = None      # waiting for a follow-up answer (e.g. a city name)
        self.last_city = None
        self.history = []        # conversation memory for AI mode
        threading.Thread(target=self._scheduler, daemon=True).start()

    # ---- scheduler -------------------------------------------------------
    def _scheduler(self):
        while self.running:
            now = datetime.now()
            with self.lock:
                due = [i for i in self.items if not i["done"] and i["when"] <= now]
                for i in due:
                    i["done"] = True
            for i in due:
                if i["kind"] == "alarm":
                    notify("⏰ Alarm", f"It's {i['when'].strftime('%I:%M %p')}! {i['text']}".strip())
                else:
                    notify("Reminder", i["text"])
            time.sleep(1)

    def _add(self, kind, text, when):
        with self.lock:
            self.items.append({"kind": kind, "text": text, "when": when, "done": False})

    @staticmethod
    def _parse_delay(text):
        m = re.search(r"(?:in|for|after)\s+(\d+|an?|half an?)\s*(second|sec|minute|min|hour|hr)s?\b", text)
        if not m:
            return None, None
        qty = m.group(1)
        n = 0.5 if qty.startswith("half") else 1 if qty in ("a", "an") else int(qty)
        unit = m.group(2)
        seconds = n * (3600 if unit in ("hour", "hr") else 60 if unit in ("minute", "min") else 1)
        return datetime.now() + timedelta(seconds=seconds), m.group(0)

    @staticmethod
    def _parse_clock(text):
        m = re.search(r"(?:at|for|by)\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?", text)
        if not m:
            return None, None
        hour, minute = int(m.group(1)), int(m.group(2) or 0)
        meridian = (m.group(3) or "").replace(".", "")
        if meridian == "pm" and hour < 12:
            hour += 12
        if meridian == "am" and hour == 12:
            hour = 0
        if hour > 23 or minute > 59:
            return None, None
        when = datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0)
        if when <= datetime.now():
            when += timedelta(days=1)
        return when, m.group(0)

    def _when(self, cmd):
        when, span = self._parse_delay(cmd)
        if when:
            return when, span
        return self._parse_clock(cmd)

    def set_reminder(self, cmd):
        when, span = self._when(cmd)
        if not when:
            self.pending = "reminder_time:" + cmd
            return "Sure! When should I remind you? (e.g. 'in 15 minutes' or 'at 5 pm')"
        text = cmd.replace(span, " ")
        text = re.sub(r"\b(please|set a reminder|set reminder|remind me|reminder)\b", " ", text)
        text = re.sub(r"^\s*(to|about|that)\s+", "", re.sub(r"\s+", " ", text).strip())
        text = text.strip(" ,.") or "Time's up!"
        self._add("reminder", text, when)
        return f"✅ Okay, I'll remind you at {when.strftime('%I:%M:%S %p')}: {text}"

    def set_alarm(self, cmd):
        when, _ = self._when(cmd)
        if not when:
            self.pending = "alarm_time"
            return "What time should I set it for? (e.g. '6:30 am' or 'in 10 minutes')"
        self._add("alarm", "", when)
        return f"⏰ Done! Alarm set for {when.strftime('%I:%M %p')} ({when.strftime('%a %d %b')})."

    def list_items(self):
        with self.lock:
            pending = sorted((i for i in self.items if not i["done"]), key=lambda i: i["when"])
        if not pending:
            return "You have no pending reminders or alarms."
        return "Pending items:\n" + "\n".join(
            f"  • [{i['kind']}] {i['when'].strftime('%I:%M %p')} {i['text']}".rstrip() for i in pending)

    def clear_items(self):
        with self.lock:
            for i in self.items:
                i["done"] = True
        return "All reminders and alarms cleared."

    # ---- individual skills -----------------------------------------------
    def _volume(self, cmd):
        if "unmute" in cmd or "mute" in cmd:
            ok, msg = toggle_mute(), "🔇 Toggled mute."
        elif m := re.search(r"(\d{1,3})", cmd):
            lvl = min(100, int(m.group(1)))
            ok, msg = set_volume(lvl), f"🔊 Volume set to about {lvl}%."
        elif any(w in cmd for w in ("up", "increase", "raise", "louder", "higher")):
            ok, msg = change_volume(10), "🔊 Volume increased."
        elif any(w in cmd for w in ("down", "decrease", "lower", "quieter", "reduce")):
            ok, msg = change_volume(-10), "🔉 Volume decreased."
        else:
            return "Try 'volume up', 'volume down', 'mute' or 'set volume to 40'."
        return msg if ok else "I couldn't control the volume on this system."

    def _file_search(self, cmd):
        folder = "~"
        m = re.search(r"\b(?:in|inside|under|within)\s+(.+)$", cmd)
        if m:
            folder = re.sub(r"^(my|the)\s+|\s+(folder|directory)$", "", m.group(1).strip())
            cmd = cmd[:m.start()].strip()
            if folder in SPECIAL_FOLDERS:
                folder = os.path.join("~", folder.capitalize())
        folder = os.path.expanduser(folder.strip("\"'"))
        if not os.path.isdir(folder):
            return f"I couldn't find the folder '{folder}'."
        name = re.sub(r"^(please\s+|can you\s+|could you\s+)?(find|search|locate|look for|where is|show)\s+(me\s+)?(for\s+)?"
                      r"(a\s+|the\s+|my\s+)?(files?|folders?)?\s*(named\s+|called\s+|with name\s+)?", "", cmd)
        name = re.sub(r"\s+(files?|folders?)$", "", name).strip(" \"'")
        if not name:
            return "Which file? Try: 'find file report in documents'."
        found = find_files(name, folder)
        if not found:
            return f"No files matching '{name}' in {folder}."
        return f"📁 Found {len(found)} file(s):\n" + "\n".join(f"  • {p}" for p in found)

    def _open(self, target):
        target = target.strip(" .")
        if target in SITES:
            webbrowser.open(SITES[target])
            return f"🌐 Opening {target}..."
        if re.fullmatch(r"[\w-]+(\.[\w-]+)+(/\S*)?", target):
            webbrowser.open(target if target.startswith("http") else "https://" + target)
            return f"🌐 Opening {target}..."
        if not re.fullmatch(r"[\w .-]+", target):
            return "I can't open that."
        try:
            if OS == "Windows":
                exe = APPS_WIN.get(target, target)
                subprocess.Popen(f'start "" {exe}', shell=True)
            elif OS == "Darwin":
                subprocess.Popen(["open", "-a", target])
            else:
                subprocess.Popen([target.replace(" ", "-")])
            return f"🖥️ Opening {target}..."
        except Exception:
            return f"I couldn't open '{target}'."

    def _smalltalk(self, low):
        if re.fullmatch(r"(hi|hello|hey|hii+|namaste|yo|good (morning|afternoon|evening|night))( there| assistant| buddy)?", low):
            return random.choice(["Hello! How can I help you today?", "Hey there! What can I do for you?"])
        if re.search(r"\bhow are you\b|\bhow('s| is) it going\b|\bwhat'?s up\b", low):
            return "I'm doing great and ready to help. What would you like to do?"
        if re.search(r"\b(your name|who are you|introduce yourself)\b", low):
            return "I'm your Virtual Assistant, built in Python. Ask me about weather, news, facts, reminders, volume, files and more."
        if re.search(r"\bwho (made|created|built) you\b", low):
            return "I was built as a Python project, using Wikipedia, DuckDuckGo, Open-Meteo and Google News for live information."
        if re.search(r"\b(joke|make me laugh|funny)\b", low):
            return "😄 " + random.choice(JOKES)
        if re.search(r"\b(thanks?|thank you|thx|ty)\b", low):
            return random.choice(["You're welcome!", "Happy to help!", "Anytime!"])
        if re.fullmatch(r"(ok|okay|cool|nice|great|good|awesome|fine)", low):
            return "👍 Anything else I can help with?"
        if re.search(r"\b(help|what can you do|commands|features)\b", low) and len(low.split()) <= 5:
            return ("I can answer in plain English:" +
                    __doc__.split("Type ANYTHING in plain English and it will answer:")[1].split("Setup:")[0].rstrip())
        if re.search(r"\b(what('?s| is)? the time|current time|time now|what time)\b", low):
            return "🕒 It's " + datetime.now().strftime("%I:%M %p") + "."
        if re.search(r"\b(today'?s date|what('?s| is) the date|what day|which day|current date|date today)\b", low):
            return "📅 Today is " + datetime.now().strftime("%A, %d %B %Y") + "."
        return None

    @staticmethod
    def _advice(low):
        """Built-in answers for everyday advice / personal messages (no internet needed)."""
        if re.search(r"\b(study|studying|exams?|revision|revise|prepare for (a |an |the )?(test|exam))\b", low):
            return ("📚 Good luck with your exams! Here's a plan that works:\n"
                    "  1. Make a timetable: list subjects by exam date and difficulty, and start with the hardest.\n"
                    "  2. Study in 25-minute sessions with 5-minute breaks (Pomodoro), and a longer break every 4 rounds.\n"
                    "  3. Practice instead of just re-reading: solve past papers and quiz yourself.\n"
                    "  4. Write short notes, flashcards or mind maps for quick revision.\n"
                    "  5. Keep your phone away, sleep 7-8 hours and drink water.\n"
                    "  Tip: say 'set a timer for 25 minutes' and I'll time a study session for you!")
        if re.search(r"\b(bored|boring|nothing to do)\b", low):
            return ("😄 Let's fix that! Try: learn something new, go for a walk, listen to music, "
                    "start a small coding project, or ask me for a joke. I can also open YouTube for you.")
        if re.search(r"\b(stress(ed)?|anxious|anxiety|sad|depressed|lonely|overwhelmed|worried|tension)\b", low):
            return ("💙 I'm sorry you're feeling this way. Take a few slow deep breaths, take a short break, "
                    "and break what's worrying you into small steps. Talking to a friend, family member or "
                    "teacher can really help too. If it feels heavy for a long time, please reach out to someone you trust or a counsellor.")
        if re.search(r"\b(tired|sleepy|can'?t sleep|insomnia|sleep)\b", low):
            return ("😴 For better sleep: keep a fixed bedtime, avoid screens for 30 minutes before bed, "
                    "skip caffeine in the evening, and keep your room dark and cool. If you're tired now, a 15-20 minute nap or a short walk helps.")
        if re.search(r"\b(focus|concentrate|concentration|procrastinat\w*|distract\w*|lazy)\b", low):
            return ("🎯 To focus better: pick one task, put your phone in another room, work in 25-minute blocks, "
                    "and start with just 5 minutes, since starting is the hardest part.")
        if re.search(r"\b(motivat\w*|inspire|inspiration|give up|demotivated)\b", low):
            return ("💪 Remember why you started. Break your goal into small daily wins, track your progress, "
                    "and be kind to yourself. Consistency beats intensity. You've got this!")
        if re.search(r"\b(learn|learning)\b.*\b(coding|programming|python|java|web development)\b|\bhow to (code|program)\b", low):
            return ("💻 To learn programming: pick one language (Python is great), practice a little every day, "
                    "build small projects (like this assistant!), read other people's code, and don't fear errors since they're how you learn.")
        if re.search(r"\b(healthy|fitness|exercise|workout|lose weight|diet)\b", low):
            return ("🏃 Basics: walk or exercise 30 minutes a day, eat more fruits, vegetables and protein, "
                    "drink enough water and sleep well. For a personal plan, a doctor or trainer is best.")
        return None

    @staticmethod
    def _looks_factual(low):
        if re.search(r"\b(i|i'm|im|my|me|we|our|you|your)\b", low):
            return False
        return bool(re.match(
            r"^(who|what|where|when|which|define|meaning of|tell me about|explain|capital of|population of|"
            r"history of|full form of|how (does|do|many|much|far|tall|old|long)|why (is|do|does|are))\b", low)
            or len(low.split()) <= 3)

    def _knowledge(self, text):
        """Answer anything else: Claude AI mode if a key exists, else advice / DuckDuckGo / Wikipedia."""
        reply = self._ask_llm(text)
        if reply:
            return "🤖 " + reply
        low = text.lower().strip(" ?!.")
        if (advice := self._advice(low)):
            return advice
        if not self._looks_factual(low):
            return ("I'm not fully sure how to answer that one. I'm best at facts ('who is...', 'what is...'), "
                    "weather, news, reminders, math, files and quick advice on studying, focus, sleep and stress. "
                    f"I can also search it for you: say 'google {clean_query(text)}'.")
        query = clean_query(text)
        for lookup in (get_duckduckgo_answer, get_wikipedia_summary):
            try:
                answer = lookup(query)
            except Exception:
                answer = None
            if answer:
                return answer
        return ("I couldn't find a good answer to that. Try rephrasing it, or set ANTHROPIC_API_KEY "
                "so I can answer any question using AI.")

    def _ask_llm(self, text):
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            return None
        self.history.append({"role": "user", "content": text})
        msgs = self.history[-12:]
        while msgs and msgs[0]["role"] != "user":
            msgs.pop(0)
        try:
            r = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": LLM_MODEL, "max_tokens": 500, "system": LLM_SYSTEM, "messages": msgs},
                timeout=30,
            )
            r.raise_for_status()
            reply = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text").strip()
        except Exception:
            self.history.pop()
            return None
        if not reply:
            self.history.pop()
            return None
        self.history.append({"role": "assistant", "content": reply})
        return reply

    # ---- weather helper ---------------------------------------------------
    def _weather(self, low, original):
        tomorrow = "tomorrow" in low
        m = re.search(r"\b(?:in|at|for|of)\s+([a-z][a-z .'-]*?)(?:\s+(?:today|now|tomorrow|tonight|right now|currently|please|outside))*$", low)
        city = m.group(1).strip() if m else None
        if city in (None, "", "the", "my area", "my city", "here"):
            city = self.last_city
        if not city:
            self.pending = "weather_city" + (":tomorrow" if tomorrow else "")
            return "Which city's weather would you like?"
        self.last_city = city
        return get_weather(city, tomorrow)

    # ---- main router -------------------------------------------------------
    def handle(self, raw: str) -> str:
        text = raw.strip()
        if not text:
            return ""
        low = re.sub(r"(?<=\S)[?!.,]+$", "", re.sub(r"\s+", " ", text.lower()).strip())
        try:
            # follow-up answers to earlier questions
            if self.pending:
                pending, self.pending = self.pending, None
                if pending.startswith("weather_city"):
                    self.last_city = low
                    return get_weather(low, pending.endswith("tomorrow"))
                if pending.startswith("reminder_time:"):
                    return self.set_reminder(pending.split(":", 1)[1] + " " + low)
                if pending == "alarm_time":
                    return self.set_alarm("alarm " + low)

            if (r := self._smalltalk(low)):
                return r
            if re.search(r"\b(clear|cancel|delete|remove)\b.*\b(reminders?|alarms?)\b", low):
                return self.clear_items()
            if re.search(r"\b(reminders?|alarms?)\b", low) and re.search(r"\b(list|show|view|what|my|pending|any)\b", low) \
                    and not re.search(r"\b(set|remind me|add|create)\b", low):
                return self.list_items()
            if re.search(r"\b(alarm|timer|wake me)\b", low):
                return self.set_alarm(low)
            if re.search(r"\bremind", low):
                return self.set_reminder(low)
            if re.search(r"\b(volume|mute|unmute|louder|quieter)\b", low):
                return self._volume(low)
            if re.search(r"\b(files?|folders?)\b", low) and re.search(r"\b(find|search|locate|look|where|show)\b", low):
                return self._file_search(low)
            if (m := re.match(r"^(?:please )?(?:open|launch|start|go to)\s+(.+)$", low)):
                return self._open(m.group(1))
            if (m := re.match(r"^(?:please )?play\s+(.+?)(?:\s+on youtube)?$", low)):
                webbrowser.open("https://www.youtube.com/results?search_query=" + urllib.parse.quote(m.group(1)))
                return f"▶️ Opening YouTube results for '{m.group(1)}'..."
            if (m := re.match(r"^(?:google|search google for|search on google for|search web for)\s+(.+)$", low)):
                webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(m.group(1)))
                return f"🔍 Searching Google for '{m.group(1)}'..."
            if re.search(r"\b(weather|temperature|forecast|will it rain|is it raining|how hot|how cold)\b", low):
                return self._weather(low, text)
            if re.search(r"\b(news|headlines?)\b", low):
                m = re.search(r"\b(?:about|on|for|regarding)\s+(.+)$", low)
                return get_news(m.group(1).strip() if m else "")
            if (r := try_math(text)):
                return "🧮 " + r
            return self._knowledge(text)
        except requests.RequestException:
            return "I couldn't reach the internet right now. Please check your connection and try again."
        except Exception as exc:
            return f"Hmm, I ran into a problem ({type(exc).__name__}). Could you rephrase that?"

    # ---- multi-task automation -------------------------------------------
    def run(self, raw: str) -> str:
        tasks = [t.strip() for t in re.split(r";|\band then\b|\bthen\b", raw) if t.strip()]
        if len(tasks) <= 1 or self.pending:
            return self.handle(raw)
        out = [f"[{n}/{len(tasks)}] {t}\n{self.handle(t)}" for n, t in enumerate(tasks, 1)]
        return "\n\n".join(out) + f"\n\n✅ Finished {len(tasks)} tasks."


def main():
    bot = Assistant()
    mode = "AI mode (Claude) ON" if os.environ.get("ANTHROPIC_API_KEY") else \
        "Free mode (Wikipedia + DuckDuckGo). Set ANTHROPIC_API_KEY for full AI answers"
    print("=" * 66)
    print(" 🤖 Virtual Assistant — ask me anything. Type 'help' or 'exit'.")
    print(f" {mode}")
    print("=" * 66)
    hour = datetime.now().hour
    print(f"Good {'morning' if hour < 12 else 'afternoon' if hour < 18 else 'evening'}! How can I help?")
    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            text = "exit"
        if text.lower() in ("exit", "quit", "bye", "goodbye", "stop"):
            print("Goodbye! Have a productive day. 👋")
            bot.running = False
            sys.exit(0)
        reply = bot.run(text)
        if reply:
            print(reply)


if __name__ == "__main__":
    main()