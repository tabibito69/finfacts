"""Store recent history plus a small profile of facts for each browser conversation."""

import re
from dataclasses import dataclass, field
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

HISTORY_MESSAGES = 10
MAX_SESSIONS = 100
IDLE_SECONDS = 3600
RATE_LIMIT = 20          # messages allowed ...
RATE_WINDOW = 600        # ... per this many seconds, per session

FAVORITE = re.compile(r"favou?rite shark is (?:the |a )?([a-z][a-z ]{2,30}?)(?:[.,!?]|$| and | but )", re.I)
HEIGHT_M = re.compile(r"\b(\d\.\d{1,2}) ?m(?:eters?|etres?)?\b(?: tall)?", re.I)
HEIGHT_CM = re.compile(r"\b(\d{3}) ?cm\b", re.I)
ACTIVITY = re.compile(r"\b(scuba|snorkel\w*|diver|diving|freediv\w*|surfer|surfing)\b", re.I)
CITY = re.compile(r"\b(?:i|we) (?:live|stay) in ([A-Z][A-Za-z]+(?: City)?)|\b(?:i'm|i am|we're|we are) from ([A-Z][A-Za-z]+(?: City)?)")


def extract_profile(text):
    """Pull a few stable facts out of a user message (favorite shark, height, activity, city)."""
    found = {}
    if match := FAVORITE.search(text):
        found["favorite_shark"] = match.group(1).strip().lower()
    if match := HEIGHT_CM.search(text):
        value = int(match.group(1)) / 100
        if 0.5 <= value <= 2.5:
            found["height_m"] = round(value, 2)
    elif match := HEIGHT_M.search(text):
        value = float(match.group(1))
        if 0.5 <= value <= 2.5:
            found["height_m"] = value
    if match := ACTIVITY.search(text):
        found["water_activity"] = match.group(1).lower()
    if match := CITY.search(text):
        found["city"] = next(g for g in match.groups() if g)
    return found


@dataclass
class Conversation:
    messages: list[dict] = field(default_factory=list)
    touched: float = field(default_factory=monotonic)
    lock: Lock = field(default_factory=Lock)
    profile: dict = field(default_factory=dict)
    recent: list = field(default_factory=list)

    def allow(self):
        now = monotonic()
        self.recent = [t for t in self.recent if now - t < RATE_WINDOW]
        if len(self.recent) >= RATE_LIMIT:
            return False
        self.recent.append(now)
        return True

    def remember(self, user, reply):
        self.profile.update(extract_profile(user))  # long-lived facts survive the 10-message window
        self.messages.extend([
            {"role": "user", "content": user},
            {"role": "assistant", "content": reply[:1500]},
        ])
        del self.messages[:-HISTORY_MESSAGES]


sessions: dict[str, Conversation] = {}
sessions_lock = Lock()


def open_conversation(token, *, reset=False):
    with sessions_lock:
        now = monotonic()
        for expired in [key for key, chat in sessions.items() if now - chat.touched >= IDLE_SECONDS]:
            del sessions[expired]
        if reset:
            sessions.pop(token, None)
        elif token in sessions:
            sessions[token].touched = now
            return token, sessions[token]
        if len(sessions) >= MAX_SESSIONS:
            oldest = min(sessions, key=lambda key: sessions[key].touched)
            del sessions[oldest]
        token = token_urlsafe(32)
        sessions[token] = Conversation()
        return token, sessions[token]
