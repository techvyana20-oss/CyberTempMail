"""
╔══════════════════════════════════════════════════╗
║   ADVANCED TEMP MAIL TOOL — v3.0                 ║
║   Fully menu-driven · Secure config · Multi-acct ║
╚══════════════════════════════════════════════════╝

Install:  pip install requests rich pyperclip
Run:      python tempmail.py
"""

import requests
import json
import os
import sys
import re
import time
import random
import string
import smtplib
import getpass
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# ── Auto-install rich if missing ──────────────────
for pkg in ["rich", "pyperclip"]:
    try:
        __import__(pkg)
    except ImportError:
        os.system(f"{sys.executable} -m pip install {pkg} -q")

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt
from rich.text import Text
from rich import box
from rich.align import Align
from rich.rule import Rule
from rich.columns import Columns

try:
    import pyperclip
    HAS_CLIPBOARD = True
except Exception:
    HAS_CLIPBOARD = False

console = Console()

# ── File paths ─────────────────────────────────────
SESSION_FILE = "temp_email_session.json"
CONFIG_FILE  = "temp_mail_config.json"

# ── API ────────────────────────────────────────────
BASE    = "https://api.mail.tm"
HEADERS = {"Accept": "application/json", "Content-Type": "application/json"}

# ── Color theme ────────────────────────────────────
ACCENT  = "bright_cyan"
WARN    = "bright_yellow"
SUCCESS = "bright_green"
ERR     = "bright_red"
DIM     = "dim white"
BOLD    = "bold white"
INFO    = "bright_blue"

# ══════════════════════════════════════════════════
#  CONFIG  (stores API keys — never hardcoded)
# ══════════════════════════════════════════════════

def load_config() -> dict:
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)
    console.print(f"  [{SUCCESS}]✓ Config saved to {CONFIG_FILE}[/]")


def get_cfg(key: str, default=""):
    return load_config().get(key, default)


def set_cfg(key: str, value: str):
    cfg = load_config()
    cfg[key] = value
    save_config(cfg)


# ══════════════════════════════════════════════════
#  MAIL.TM API LAYER
# ══════════════════════════════════════════════════

def _get(url, token=None):
    h = dict(HEADERS)
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = requests.get(url, headers=h, timeout=12)
    r.raise_for_status()
    return r.json()


def _post(url, data, token=None):
    h = dict(HEADERS)
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = requests.post(url, json=data, headers=h, timeout=12)
    r.raise_for_status()
    return r.json()


def _delete(url, token):
    h = dict(HEADERS)
    h["Authorization"] = f"Bearer {token}"
    r = requests.delete(url, headers=h, timeout=12)
    return r.status_code in (200, 204)


def get_domains() -> list:
    data = _get(f"{BASE}/domains")
    members = (
        data if isinstance(data, list)
        else data.get("hydra:member") or data.get("member") or data.get("domains") or []
    )
    result = [
        (d.get("domain") or d.get("name") or d.get("id") or d)
        if isinstance(d, dict) else d
        for d in members
    ]
    return [x for x in result if x] or ["mail.tm"]


# ══════════════════════════════════════════════════
#  USERNAME GENERATOR
# ══════════════════════════════════════════════════

_ADJ = ["swift","dark","silent","bold","cosmic","neon","phantom","solar","frozen",
        "wild","lucky","blazing","stormy","secret","rapid","golden","crimson",
        "electric","shadow","silver","furious","mystic","hollow","iron","velvet",
        "dusty","shiny","brutal","cyber","noble","savage","calm","toxic","glowing",
        "ancient","lunar","roaring","hidden","fallen","bright","sneaky","turbo",
        "quantum","hyper","atomic","ultra","mega","epic","zero","alpha"]

_NOUN = ["wolf","hawk","fox","viper","comet","titan","raven","shark","tiger","ghost",
         "rider","pixel","storm","blade","spark","orbit","nebula","cipher","dagger",
         "falcon","hunter","baron","ninja","pirate","wizard","echo","pulse","coder",
         "archer","monk","beast","flame","frost","drift","lotus","lynx","panda",
         "crow","cobra","mamba","wren","buck","crane","finch","drake","rex","zed"]

def _random_username() -> str:
    return f"{random.choice(_ADJ)}{random.choice(_NOUN)}{random.randint(10,999)}"


# ══════════════════════════════════════════════════
#  ACCOUNT MANAGEMENT
# ══════════════════════════════════════════════════

DEFAULT_PASS = "Secure@Pass#2025"


def create_account(username=None, password=DEFAULT_PASS, retries=3) -> dict:
    domains  = get_domains()
    domain   = domains[0]
    for _ in range(retries):
        uname = username or _random_username()
        email = f"{uname}@{domain}"
        try:
            _post(f"{BASE}/accounts", {"address": email, "password": password})
        except requests.HTTPError as e:
            if e.response.status_code == 422 and not username:
                continue   # name taken — retry with new random name
            elif e.response.status_code != 422:
                raise
        tok = _post(f"{BASE}/token", {"address": email, "password": password})
        return {
            "email": email, "username": uname, "domain": domain,
            "password": password, "id": tok.get("id", ""),
            "token": tok["token"],
            "created_at": datetime.now().isoformat()
        }
    raise RuntimeError("Could not create account after retries.")


def refresh_token(session: dict) -> dict | None:
    try:
        tok = _post(f"{BASE}/token",
                    {"address": session["email"], "password": session["password"]})
        session["token"] = tok["token"]
        return session
    except Exception:
        return None


def get_inbox(token: str) -> list:
    data = _get(f"{BASE}/messages?page=1", token=token)
    return data if isinstance(data, list) else data.get("hydra:member", data.get("messages", []))


def read_message(token: str, msg_id: str) -> dict:
    return _get(f"{BASE}/messages/{msg_id}", token=token)


def delete_message(token: str, msg_id: str) -> bool:
    return _delete(f"{BASE}/messages/{msg_id}", token=token)


def delete_account(token: str, account_id: str) -> bool:
    return _delete(f"{BASE}/accounts/{account_id}", token=token)


# ══════════════════════════════════════════════════
#  SESSION FILE  (supports multiple saved emails)
# ══════════════════════════════════════════════════

def load_all_sessions() -> list:
    if not os.path.exists(SESSION_FILE):
        return []
    with open(SESSION_FILE) as f:
        data = json.load(f)
    return data if isinstance(data, list) else [data]


def save_all_sessions(sessions: list):
    with open(SESSION_FILE, "w") as f:
        json.dump(sessions, f, indent=2)


def save_session(session: dict):
    sessions = load_all_sessions()
    for i, s in enumerate(sessions):
        if s.get("email") == session.get("email"):
            sessions[i] = session
            save_all_sessions(sessions)
            return
    sessions.append(session)
    save_all_sessions(sessions)


def remove_session(email: str):
    sessions = [s for s in load_all_sessions() if s.get("email") != email]
    save_all_sessions(sessions)


def get_or_create_session() -> dict:
    sessions = load_all_sessions()
    if sessions:
        s = sessions[-1]   # use most recent
        refreshed = refresh_token(s)
        if refreshed:
            save_session(refreshed)
            return refreshed
    # Create fresh
    s = create_account()
    save_session(s)
    return s


# ══════════════════════════════════════════════════
#  SEND EMAIL  — Mailjet or SMTP2GO
# ══════════════════════════════════════════════════

def send_via_mailjet(to_email, subject, body_text, from_email, body_html=None):
    api_key = get_cfg("mailjet_api_key")
    secret  = get_cfg("mailjet_secret_key")
    if not api_key or not secret:
        return False, "Mailjet keys not configured. Use option [C] in Settings."
    msg = {
        "From": {"Email": from_email, "Name": get_cfg("sender_name", "TempMailBot")},
        "To":   [{"Email": to_email}],
        "Subject": subject, "TextPart": body_text,
    }
    if body_html:
        msg["HTMLPart"] = body_html
    r = requests.post("https://api.mailjet.com/v3.1/send",
                      auth=(api_key, secret),
                      json={"Messages": [msg]}, timeout=10)
    r.raise_for_status()
    return True, r.json()["Messages"][0]["Status"]


def send_via_smtp2go(to_email, subject, body_text, from_email):
    user = get_cfg("smtp2go_user")
    pwd  = get_cfg("smtp2go_pass")
    if not user or not pwd:
        return False, "SMTP2GO credentials not configured. Use option [C] in Settings."
    msg = MIMEMultipart()
    msg["From"]    = from_email
    msg["To"]      = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body_text, "plain"))
    with smtplib.SMTP("mail.smtp2go.com", 587) as s:
        s.starttls()
        s.login(user, pwd)
        s.sendmail(from_email, to_email, msg.as_string())
    return True, "sent"


# ══════════════════════════════════════════════════
#  UI HELPERS
# ══════════════════════════════════════════════════

def clear():
    os.system("cls" if os.name == "nt" else "clear")


def spin(msg, fn, *args, **kwargs):
    with console.status(f"[{ACCENT}]{msg}[/]", spinner="dots"):
        return fn(*args, **kwargs)


def press_enter():
    input("\n  Press Enter to continue...")


def print_banner():
    lines = [
        ("  ████████╗███████╗███╗   ███╗██████╗     ██╗   ██╗██████╗ \n",  "bright_cyan bold"),
        ("  ╚══██╔══╝██╔════╝████╗ ████║██╔══██╗    ██║   ██║╚════██╗\n", "cyan bold"),
        ("     ██║   █████╗  ██╔████╔██║██████╔╝    ██║   ██║ █████╔╝\n", "bright_cyan bold"),
        ("     ██║   ██╔══╝  ██║╚██╔╝██║██╔═══╝     ╚██╗ ██╔╝ ╚═══██╗\n","cyan bold"),
        ("     ██║   ███████╗██║ ╚═╝ ██║██║          ╚████╔╝ ██████╔╝\n", "bright_cyan bold"),
        ("     ╚═╝   ╚══════╝╚═╝     ╚═╝╚═╝           ╚═══╝  ╚═════╝ \n","cyan bold"),
        ("              Advanced Temp Email Tool  v3.0\n",                  "dim cyan"),
    ]
    t = Text(justify="center")
    for txt, style in lines:
        t.append(txt, style=style)
    console.print(Panel(Align.center(t), border_style="bright_cyan", padding=(0, 2)))


def show_session_panel(session):
    cfg         = load_config()
    has_mailjet = bool(cfg.get("mailjet_api_key"))
    has_smtp    = bool(cfg.get("smtp2go_user"))
    send_status = (f"[{SUCCESS}]✓ Mailjet[/]" if has_mailjet else
                   f"[{SUCCESS}]✓ SMTP2GO[/]" if has_smtp else
                   f"[{WARN}]⚠ Not configured[/]")
    t = Text()
    t.append("  Email    : ", style=DIM)
    t.append(session["email"] + "\n",         style=f"bold {ACCENT}")
    t.append("  Domain   : ", style=DIM)
    t.append(session["domain"] + "\n",        style=WARN)
    t.append("  Created  : ", style=DIM)
    t.append(session.get("created_at","—")[:19].replace("T"," ") + "\n", style=DIM)
    t.append("  Sending  : ", style=DIM)
    t.append(send_status)
    console.print(Panel(t, title="[bold]Active Session[/]",
                        border_style="cyan", padding=(0, 2)))


def show_menu(session):
    console.print()
    console.print(Rule(f"[{ACCENT}]Menu[/]"))
    options = [
        ("1", "📬", "Check Inbox",          "See all incoming messages"),
        ("2", "📖", "Read Message",          "Open and view full email body"),
        ("3", "🗑 ", "Delete Message",        "Remove a message from inbox"),
        ("4", "🔄", "New Random Email",      "Generate a fresh random address"),
        ("5", "✏ ", "Custom Username",       "Set your own email prefix"),
        ("6", "📋", "Switch / List Emails",  "Switch between saved addresses"),
        ("7", "📤", "Send Email",            "To → Subject → Body (no Gmail)"),
        ("8", "⚙ ", "Settings & API Keys",  "Configure Mailjet / SMTP2GO keys"),
        ("9", "🔁", "Refresh Token",         "Fix auth if inbox fails"),
        ("0", "💣", "Delete Account",        "Permanently remove this address"),
        ("Q", "🚪", "Quit",                  "Save & exit"),
    ]
    grid = Table.grid(padding=(0, 3))
    grid.add_column(style=f"bold {ACCENT}", justify="right", width=3)
    grid.add_column(width=3)
    grid.add_column(style=BOLD, width=26)
    grid.add_column(style=DIM,  width=38)
    for key, icon, label, desc in options:
        grid.add_row(f"[{key}]", icon, label, desc)
    console.print(Panel(grid, border_style="bright_black", padding=(0, 2)))
    console.print(f"  Active → [{ACCENT}]{session['email']}[/]\n")


def ask_choice():
    try:
        import msvcrt
        console.print(f"  [{ACCENT}]Press key (1-9, 0, Q)[/] : ", end="")
        ch = msvcrt.getwch()
        console.print(ch)
        return ch.strip().upper()
    except ImportError:
        pass
    try:
        import tty, termios
        fd  = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        console.print(f"  [{ACCENT}]Press key (1-9, 0, Q)[/] : {ch}")
        return ch.strip().upper()
    except Exception:
        pass
    return Prompt.ask(f"  [{ACCENT}]Choice[/]").strip().upper()


def copy_to_clipboard(text: str) -> bool:
    if HAS_CLIPBOARD:
        try:
            pyperclip.copy(text)
            return True
        except Exception:
            pass
    return False


def strip_html(html: str) -> str:
    text = re.sub(r"<style[^>]*>.*?</style>", " ", html, flags=re.S)
    text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;",  "&", text)
    text = re.sub(r"&lt;",   "<", text)
    text = re.sub(r"&gt;",   ">", text)
    return re.sub(r"\s{3,}", "\n\n", text).strip()


# ══════════════════════════════════════════════════
#  ACTION  1 — CHECK INBOX
# ══════════════════════════════════════════════════

def action_check_inbox(session):
    clear(); print_banner()
    console.print(Rule(f"[{ACCENT}]Inbox — {session['email']}[/]"))
    try:
        msgs = spin("Fetching inbox...", get_inbox, session["token"])
    except Exception as e:
        console.print(f"\n  [{ERR}]Error: {e}[/]")
        console.print(f"  [{WARN}]Try option 9 to refresh your token.[/]")
        press_enter(); return
    if not msgs:
        console.print(f"\n  [{WARN}]Inbox is empty.[/]")
        console.print(f"  Send any email to [{ACCENT}]{session['email']}[/] then press 1 again.")
        press_enter(); return
    t = Table(show_header=True, header_style=f"bold {ACCENT}",
              border_style="bright_black", box=box.ROUNDED,
              padding=(0, 1), expand=True)
    t.add_column("#",       width=4,  justify="right")
    t.add_column("From",    width=30)
    t.add_column("Subject", width=38)
    t.add_column("Date",    width=18)
    t.add_column("●",       width=4,  justify="center")
    for i, m in enumerate(msgs, 1):
        fa   = m.get("from", {})
        frm  = fa.get("address","?") if isinstance(fa, dict) else str(fa)
        new  = "●" if not m.get("seen") else " "
        col  = "white" if not m.get("seen") else DIM
        date = m.get("createdAt","")[:16].replace("T"," ") if m.get("createdAt") else "—"
        t.add_row(str(i),
                  f"[{col}]{frm[:28]}[/]",
                  f"[{col}]{m.get('subject','(no subject)')[:36]}[/]",
                  f"[{DIM}]{date}[/]",
                  f"[{ACCENT}]{new}[/]")
    console.print(t)
    unread = sum(1 for m in msgs if not m.get("seen"))
    console.print(f"\n  [{DIM}]{len(msgs)} total  ·  [{ACCENT}]{unread} unread[/][{DIM}][/]")
    session["_inbox"] = msgs
    press_enter()


# ══════════════════════════════════════════════════
#  ACTION  2 — READ MESSAGE
# ══════════════════════════════════════════════════

def action_read_message(session):
    clear(); print_banner()
    console.print(Rule(f"[{ACCENT}]Read Message[/]"))
    msgs = session.get("_inbox")
    if not msgs:
        try:
            msgs = spin("Fetching inbox...", get_inbox, session["token"])
            session["_inbox"] = msgs
        except Exception as e:
            console.print(f"  [{ERR}]{e}[/]"); press_enter(); return
    if not msgs:
        console.print(f"  [{WARN}]No messages.[/]"); press_enter(); return

    for i, m in enumerate(msgs, 1):
        dot = f"[{ACCENT}]●[/] " if not m.get("seen") else "  "
        console.print(f"  {dot}[{ACCENT}][{i}][/]  {m.get('subject','(no subject)')[:58]}")
    console.print()

    idx_str = Prompt.ask(f"  [{ACCENT}]Enter message number[/]", default="1")
    try:
        idx = int(idx_str) - 1
        assert 0 <= idx < len(msgs)
    except Exception:
        console.print(f"  [{ERR}]Invalid number.[/]"); press_enter(); return

    try:
        full = spin("Loading message...", read_message, session["token"], msgs[idx]["id"])
    except Exception as e:
        console.print(f"  [{ERR}]{e}[/]"); press_enter(); return

    fa       = full.get("from", {})
    from_str = fa.get("address","?") if isinstance(fa, dict) else str(fa)
    to_list  = full.get("to", [])
    to_str   = to_list[0].get("address","?") if to_list else "?"
    date_str = full.get("createdAt","")[:19].replace("T"," ")
    subject  = full.get("subject","(no subject)")
    body     = full.get("text","") or strip_html(full.get("html","") or "(empty body)")

    meta = Table.grid(padding=(0, 2))
    meta.add_column(style=DIM,  width=10)
    meta.add_column(style=BOLD, width=60)
    meta.add_row("From",    from_str)
    meta.add_row("To",      to_str)
    meta.add_row("Subject", subject)
    meta.add_row("Date",    date_str)
    console.print(Panel(meta, border_style="cyan", padding=(0, 1)))
    console.print(Panel(
        body[:4000] + ("…" if len(body) > 4000 else ""),
        title="[bold]Body[/]", border_style="bright_black", padding=(1, 2)
    ))

    # Clipboard copy option
    if HAS_CLIPBOARD:
        cp = Prompt.ask(f"\n  [{DIM}]Copy body to clipboard?[/]", choices=["y","n"], default="n")
        if cp == "y":
            if copy_to_clipboard(body):
                console.print(f"  [{SUCCESS}]✓ Copied![/]")
    press_enter()


# ══════════════════════════════════════════════════
#  ACTION  3 — DELETE MESSAGE
# ══════════════════════════════════════════════════

def action_delete_message(session):
    clear(); print_banner()
    console.print(Rule(f"[{ERR}]Delete Message[/]"))
    msgs = session.get("_inbox") or []
    if not msgs:
        try:
            msgs = spin("Fetching...", get_inbox, session["token"])
            session["_inbox"] = msgs
        except Exception as e:
            console.print(f"  [{ERR}]{e}[/]"); press_enter(); return
    if not msgs:
        console.print(f"  [{WARN}]No messages.[/]"); press_enter(); return
    for i, m in enumerate(msgs, 1):
        console.print(f"  [{ACCENT}][{i}][/]  {m.get('subject','(no subject)')[:58]}")
    console.print()
    idx_str = Prompt.ask(f"  [{ERR}]Number to delete[/]", default="1")
    try:
        idx = int(idx_str) - 1
        assert 0 <= idx < len(msgs)
    except Exception:
        console.print(f"  [{ERR}]Invalid.[/]"); press_enter(); return
    mid = msgs[idx]["id"]
    ok  = spin("Deleting...", delete_message, session["token"], mid)
    if ok:
        console.print(f"  [{SUCCESS}]✓ Message deleted.[/]")
        session["_inbox"] = [m for m in msgs if m["id"] != mid]
    else:
        console.print(f"  [{ERR}]Delete failed.[/]")
    press_enter()


# ══════════════════════════════════════════════════
#  ACTION  4 — NEW RANDOM EMAIL
# ══════════════════════════════════════════════════

def action_new_email(session):
    clear(); print_banner()
    console.print(Rule(f"[{ACCENT}]New Random Email[/]"))
    console.print(f"\n  [{WARN}]Creates a new random address (old one stays saved).[/]")
    console.print(f"  [{DIM}]Current: {session['email']}[/]\n")
    confirm = Prompt.ask(f"  [{ACCENT}]Continue?[/]", choices=["y","n"], default="y")
    if confirm != "y":
        return
    try:
        new = spin("Generating...", create_account)
        save_session(new)
        session.update(new)
        session.pop("_inbox", None)
        if copy_to_clipboard(new["email"]):
            console.print(f"\n  [{SUCCESS}]✓ New email (copied!):[/] [{ACCENT}]{session['email']}[/]")
        else:
            console.print(f"\n  [{SUCCESS}]✓ New email:[/] [{ACCENT}]{session['email']}[/]")
    except Exception as e:
        console.print(f"  [{ERR}]{e}[/]")
    press_enter()


# ══════════════════════════════════════════════════
#  ACTION  5 — CUSTOM USERNAME
# ══════════════════════════════════════════════════

def action_custom_username(session):
    clear(); print_banner()
    console.print(Rule(f"[{ACCENT}]Custom Username[/]"))
    console.print(f"\n  [{DIM}]Domain available: @{session['domain']}[/]")
    console.print(f"  [{DIM}]Example input: mycoolname  →  mycoolname@{session['domain']}[/]\n")
    username = Prompt.ask(f"  [{ACCENT}]Enter desired username[/]")
    username = username.strip().lower().replace(" ","_")
    if not username:
        console.print(f"  [{ERR}]Empty username.[/]"); press_enter(); return
    try:
        new = spin(f"Creating {username}@{session['domain']}...",
                   create_account, username=username, password=session["password"])
        save_session(new)
        session.update(new)
        session.pop("_inbox", None)
        if copy_to_clipboard(new["email"]):
            console.print(f"\n  [{SUCCESS}]✓ Email set (copied!):[/] [{ACCENT}]{session['email']}[/]")
        else:
            console.print(f"\n  [{SUCCESS}]✓ Email set:[/] [{ACCENT}]{session['email']}[/]")
    except Exception as e:
        console.print(f"  [{ERR}]{e}[/]")
    press_enter()


# ══════════════════════════════════════════════════
#  ACTION  6 — SWITCH / LIST SAVED EMAILS
# ══════════════════════════════════════════════════

def action_switch_email(session):
    clear(); print_banner()
    console.print(Rule(f"[{ACCENT}]Saved Email Addresses[/]"))
    sessions = load_all_sessions()
    if not sessions:
        console.print(f"  [{WARN}]No saved addresses.[/]"); press_enter(); return

    t = Table(show_header=True, header_style=f"bold {ACCENT}",
              border_style="bright_black", box=box.ROUNDED, padding=(0,1))
    t.add_column("#",       width=4, justify="right")
    t.add_column("Email",   width=42)
    t.add_column("Created", width=20)
    t.add_column("Active",  width=8, justify="center")
    for i, s in enumerate(sessions, 1):
        active = f"[{SUCCESS}]✓[/]" if s["email"] == session["email"] else ""
        date   = s.get("created_at","—")[:16].replace("T"," ")
        t.add_row(str(i), f"[{ACCENT}]{s['email']}[/]", f"[{DIM}]{date}[/]", active)
    console.print(t)
    console.print(f"\n  [{DIM}][D] Delete a saved address   [N] Create new   [Enter] Cancel[/]\n")

    choice = Prompt.ask(f"  [{ACCENT}]Switch to # / D / N[/]", default="")
    choice = choice.strip().upper()

    if choice == "N":
        try:
            new = spin("Creating new...", create_account)
            save_session(new)
            session.update(new)
            session.pop("_inbox", None)
            console.print(f"  [{SUCCESS}]✓ Switched to:[/] [{ACCENT}]{session['email']}[/]")
        except Exception as e:
            console.print(f"  [{ERR}]{e}[/]")

    elif choice == "D":
        num = Prompt.ask(f"  [{ERR}]Delete which #[/]", default="")
        try:
            idx = int(num) - 1
            assert 0 <= idx < len(sessions)
            target = sessions[idx]
            if target["email"] == session["email"]:
                console.print(f"  [{ERR}]Can't delete currently active session.[/]")
            else:
                remove_session(target["email"])
                console.print(f"  [{SUCCESS}]✓ Removed {target['email']}[/]")
        except Exception:
            console.print(f"  [{ERR}]Invalid.[/]")

    else:
        try:
            idx = int(choice) - 1
            assert 0 <= idx < len(sessions)
            target    = sessions[idx]
            refreshed = refresh_token(target)
            if refreshed:
                save_session(refreshed)
                session.update(refreshed)
                session.pop("_inbox", None)
                console.print(f"  [{SUCCESS}]✓ Switched to:[/] [{ACCENT}]{session['email']}[/]")
            else:
                console.print(f"  [{ERR}]Could not authenticate that session.[/]")
        except Exception:
            console.print(f"  [{DIM}]No change.[/]")

    press_enter()


# ══════════════════════════════════════════════════
#  ACTION  7 — SEND EMAIL  (To → Subject → Body)
# ══════════════════════════════════════════════════

def action_send_email(session):
    clear(); print_banner()
    console.print(Rule(f"[{ACCENT}]Send Email[/]"))

    cfg         = load_config()
    has_mailjet = bool(cfg.get("mailjet_api_key") and cfg.get("mailjet_secret_key"))
    has_smtp    = bool(cfg.get("smtp2go_user")    and cfg.get("smtp2go_pass"))

    if not has_mailjet and not has_smtp:
        console.print(Panel(
            f"[{WARN}]No email sending service configured.[/]\n\n"
            f"  Go to [{ACCENT}]Option 8 → Settings[/] to add your API keys.\n\n"
            f"  [{SUCCESS}]Mailjet[/]  [dim]→ 200 emails/day FREE — https://app.mailjet.com/signup[/]\n"
            f"  [{SUCCESS}]SMTP2GO[/]  [dim]→ 1000 emails/month FREE — https://www.smtp2go.com[/]\n",
            border_style=WARN, padding=(1,2)
        ))
        press_enter(); return

    # ── Choose provider if both configured ───────
    provider = "mailjet"
    if has_mailjet and has_smtp:
        console.print(f"  [{DIM}]Both Mailjet and SMTP2GO configured.[/]")
        p = Prompt.ask(f"  [{ACCENT}]Use[/]", choices=["mailjet","smtp2go"], default="mailjet")
        provider = p

    console.print()
    console.print(Panel(
        f"  [{DIM}]Sender (From): [/][{ACCENT}]{cfg.get('sender_email','not set')}[/]\n"
        f"  [{DIM}]Change it in Settings → Option 8.[/]",
        border_style="bright_black", padding=(0,1)
    ))
    console.print()

    # ── Input: To → Subject → Body ────────────────
    to_email = Prompt.ask(f"  [{ACCENT}]To[/]       (recipient email)")
    subject  = Prompt.ask(f"  [{ACCENT}]Subject[/]  ", default="Hello!")
    console.print(f"\n  [{ACCENT}]Body[/]     (type your message, press Enter twice when done):")
    lines = []
    empty_count = 0
    while True:
        line = input("           ")
        if line == "":
            empty_count += 1
            if empty_count >= 2:
                break
            lines.append("")
        else:
            empty_count = 0
            lines.append(line)
    body = "\n".join(lines).strip()
    if not body:
        body = "(no body)"

    from_email = cfg.get("sender_email", "")
    if not from_email:
        from_email = Prompt.ask(f"  [{ACCENT}]From email[/] (verified sender)")

    # ── Confirm before sending ─────────────────────
    console.print()
    console.print(Panel(
        f"  [bold]To[/]      : [{ACCENT}]{to_email}[/]\n"
        f"  [bold]From[/]    : [{DIM}]{from_email}[/]\n"
        f"  [bold]Subject[/] : {subject}\n"
        f"  [bold]Body[/]    : {body[:120]}{'…' if len(body)>120 else ''}",
        title="[bold]Confirm Send[/]", border_style="cyan", padding=(0,1)
    ))
    go = Prompt.ask(f"\n  [{ACCENT}]Send this email?[/]", choices=["y","n"], default="y")
    if go != "y":
        console.print(f"  [{WARN}]Cancelled.[/]"); press_enter(); return

    # ── Send ──────────────────────────────────────
    try:
        if provider == "mailjet":
            ok, status = spin("Sending via Mailjet...", send_via_mailjet,
                              to_email, subject, body, from_email)
        else:
            ok, status = spin("Sending via SMTP2GO...", send_via_smtp2go,
                              to_email, subject, body, from_email)
        if ok:
            console.print(f"\n  [{SUCCESS}]✓ Email sent![/]  Status: {status}")
        else:
            console.print(f"\n  [{ERR}]Failed: {status}[/]")
    except Exception as e:
        console.print(f"\n  [{ERR}]Error: {e}[/]")
    press_enter()


# ══════════════════════════════════════════════════
#  ACTION  8 — SETTINGS & API KEYS
# ══════════════════════════════════════════════════

def action_settings(session):
    while True:
        clear(); print_banner()
        console.print(Rule(f"[{ACCENT}]Settings & API Keys[/]"))
        cfg = load_config()

        def mask(v):
            return (v[:4] + "****" + v[-4:]) if len(v) > 8 else "****" if v else f"[{WARN}]not set[/]"

        rows = [
            ("A", "Mailjet API Key",    mask(cfg.get("mailjet_api_key",""))),
            ("B", "Mailjet Secret Key", mask(cfg.get("mailjet_secret_key",""))),
            ("C", "SMTP2GO Username",   cfg.get("smtp2go_user","") or f"[{WARN}]not set[/]"),
            ("D", "SMTP2GO Password",   mask(cfg.get("smtp2go_pass",""))),
            ("E", "Sender Email",       cfg.get("sender_email","")  or f"[{WARN}]not set[/]"),
            ("F", "Sender Name",        cfg.get("sender_name","TempMailBot")),
        ]
        t = Table(show_header=True, header_style=f"bold {ACCENT}",
                  border_style="bright_black", box=box.ROUNDED, padding=(0,2))
        t.add_column("Key", width=5, justify="center", style=f"bold {ACCENT}")
        t.add_column("Setting",  width=22)
        t.add_column("Value",    width=30)
        for key, label, val in rows:
            t.add_row(f"[{key}]", label, val)
        console.print(t)

        console.print(f"\n  [{DIM}]Press A-F to update · X to go back[/]\n")
        console.print(f"  [{DIM}]Mailjet free signup:  https://app.mailjet.com/signup[/]")
        console.print(f"  [{DIM}]SMTP2GO free signup:  https://www.smtp2go.com[/]\n")

        ch = ask_choice()
        if ch in ("X", "Q"):
            break

        prompts = {
            "A": ("mailjet_api_key",    "Mailjet API Key",    False),
            "B": ("mailjet_secret_key", "Mailjet Secret Key", True),
            "C": ("smtp2go_user",       "SMTP2GO Username",   False),
            "D": ("smtp2go_pass",       "SMTP2GO Password",   True),
            "E": ("sender_email",       "Sender Email",       False),
            "F": ("sender_name",        "Sender Name",        False),
        }
        if ch in prompts:
            ckey, label, is_secret = prompts[ch]
            console.print()
            if is_secret:
                val = getpass.getpass(f"  Enter {label} (hidden): ")
            else:
                val = Prompt.ask(f"  [{ACCENT}]{label}[/]",
                                 default=cfg.get(ckey, ""))
            if val.strip():
                set_cfg(ckey, val.strip())
        else:
            console.print(f"  [{WARN}]Unknown option.[/]")
            time.sleep(0.6)


# ══════════════════════════════════════════════════
#  ACTION  9 — REFRESH TOKEN
# ══════════════════════════════════════════════════

def action_refresh_token(session):
    try:
        updated = spin("Refreshing token...", refresh_token, session)
        if updated:
            session.update(updated)
            save_session(session)
            console.print(f"\n  [{SUCCESS}]✓ Token refreshed.[/]")
        else:
            console.print(f"  [{WARN}]Session expired. Creating new account...[/]")
            new = spin("Creating...", create_account)
            save_session(new)
            session.update(new)
    except Exception as e:
        console.print(f"  [{ERR}]{e}[/]")
    press_enter()


# ══════════════════════════════════════════════════
#  ACTION  0 — DELETE ACCOUNT
# ══════════════════════════════════════════════════

def action_delete_account(session) -> bool:
    clear(); print_banner()
    console.print(Rule(f"[{ERR}]Delete Account[/]"))
    console.print(f"\n  [{ERR}]⚠  Permanently deletes: {session['email']}[/]\n")
    confirm = Prompt.ask(f"  [{ERR}]Type DELETE to confirm[/]", default="no")
    if confirm == "DELETE":
        ok = spin("Deleting...", delete_account, session["token"], session["id"])
        if ok:
            remove_session(session["email"])
            console.print(f"  [{SUCCESS}]✓ Account deleted.[/]")
            press_enter()
            return True
        else:
            console.print(f"  [{ERR}]Failed.[/]")
    else:
        console.print(f"  [{WARN}]Cancelled.[/]")
    press_enter()
    return False


# ══════════════════════════════════════════════════
#  DISPATCH TABLE
# ══════════════════════════════════════════════════

DISPATCH = {
    "1": action_check_inbox,
    "2": action_read_message,
    "3": action_delete_message,
    "4": action_new_email,
    "5": action_custom_username,
    "6": action_switch_email,
    "7": action_send_email,
    "8": action_settings,
    "9": action_refresh_token,
    "0": action_delete_account,
}

# ══════════════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════════════

def main():
    clear()
    print_banner()
    console.print(f"\n  [{DIM}]Starting up...[/]\n")
    try:
        session = spin("Connecting to mail.tm...", get_or_create_session)
    except Exception as e:
        console.print(f"\n  [{ERR}]Connection failed: {e}[/]")
        console.print(f"  [{WARN}]Check your internet and try again.[/]\n")
        sys.exit(1)

    if copy_to_clipboard(session["email"]):
        console.print(f"  [{SUCCESS}]✓ Ready!  Email copied to clipboard:[/] [{ACCENT}]{session['email']}[/]")
    else:
        console.print(f"  [{SUCCESS}]✓ Ready![/]  [{ACCENT}]{session['email']}[/]")
    time.sleep(1.2)

    while True:
        clear()
        print_banner()
        show_session_panel(session)
        show_menu(session)
        choice = ask_choice()

        if choice in ("Q", "\x1b"):
            clear()
            console.print(f"\n  [{SUCCESS}]Session saved. Goodbye![/]")
            console.print(f"  [{ACCENT}]{session['email']}[/]  ← reloads next run.\n")
            break

        handler = DISPATCH.get(choice)
        if handler:
            result = handler(session)
            if result is True:
                # Account deleted — switch to another saved or create new
                sessions = load_all_sessions()
                if sessions:
                    try:
                        s = sessions[-1]
                        refreshed = refresh_token(s)
                        session.update(refreshed or s)
                        session.pop("_inbox", None)
                    except Exception:
                        pass
                else:
                    try:
                        new = spin("Creating new session...", create_account)
                        save_session(new)
                        session.update(new)
                    except Exception as e:
                        console.print(f"  [{ERR}]{e}[/]")
                        sys.exit(1)
        else:
            console.print(f"  [{WARN}]Invalid — press 1-9, 0, or Q.[/]")
            time.sleep(0.7)


if __name__ == "__main__":
    main()