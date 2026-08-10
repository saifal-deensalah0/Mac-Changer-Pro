#!/usr/bin/env python3

import subprocess
import optparse
import re
import sys
import os
import json
import time
import random
import signal
import atexit
import logging
import anthropic
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

console = Console()
LOG_FILE = os.path.expanduser("~/.mac_changer.log")
HISTORY_FILE = os.path.expanduser("~/.mac_changer_history.json")

logger = logging.getLogger("mac_changer")
logger.setLevel(logging.DEBUG)
handler = logging.FileHandler(LOG_FILE)
handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
logger.addHandler(handler)


def banner():
    art = r"""
███╗   ███╗ █████╗  ██████╗     ██████╗██╗  ██╗ █████╗ ███╗   ██╗ ██████╗ ███████╗██████╗
████╗ ████║██╔══██╗██╔════╝    ██╔════╝██║  ██║██╔══██╗████╗  ██║██╔════╝ ██╔════╝██╔══██╗
██╔████╔██║███████║██║         ██║     ███████║███████║██╔██╗ ██║██║  ███╗█████╗  ██████╔╝
██║╚██╔╝██║██╔══██║██║         ██║     ██╔══██║██╔══██║██║╚██╗██║██║   ██║██╔══╝  ██╔══██╗
██║ ╚═╝ ██║██║  ██║╚██████╗    ╚██████╗██║  ██║██║  ██║██║ ╚████║╚██████╔╝███████╗██║  ██║
╚═╝     ╚═╝╚═╝  ╚═╝ ╚═════╝     ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝
"""
    t = Text(art, style="bold bright_cyan")
    t.append("\nInterface MAC Spoofing Utility", style="bold white")
    t.append("\nby Saif Salah | Linkedin : https://www.linkedin.com/in/saifsalah/", style="bold yellow")
    console.print(Panel(t, title="[bold bright_cyan] MAC CHANGER PRO [/]",
                        subtitle="[bold magenta] Linux Network Utility [/]",
                        border_style="bright_cyan", box=box.DOUBLE))
    console.print("[bold green]● Logging enabled[/]\n")


def log(msg, kind="info"):
    icon, color = {
        "info": ("●", "bright_blue"),
        "success": ("✓", "bright_green"),
        "error": ("✗", "bright_red"),
        "warn": ("⚠", "bright_yellow")
    }[kind]
    console.print(f"[bold {color}]{icon}[/] {msg}")
    getattr(logger, {"success": "info", "warn": "warning"}.get(kind, kind))(msg)


def log_info(m): log(m)
def log_success(m): log(m, "success")
def log_error(m): log(m, "error")
def log_warn(m): log(m, "warn")


def load_history():
    if not os.path.exists(HISTORY_FILE): return []
    try:
        with open(HISTORY_FILE) as f: return json.load(f)
    except (json.JSONDecodeError, OSError): return []


def save_history(entry):
    history = load_history()
    history.append(entry)
    with open(HISTORY_FILE, "w") as f: json.dump(history, f, indent=2)


def show_history():
    history = load_history()
    if not history: return log_warn("No MAC change history found yet.")

    t = Table(title="[bold magenta]MAC CHANGE HISTORY[/]", box=box.ROUNDED,
              border_style="magenta", header_style="bold cyan")

    for name, style in [("#", "yellow"), ("Timestamp", "white"), ("Interface", "cyan"),
                        ("Old MAC", "yellow"), ("New MAC", "bright_green")]:
        t.add_column(name, style=style)

    for i, e in enumerate(history, 1):
        t.add_row(str(i), e["timestamp"], e["interface"], e["old_mac"], e["new_mac"])

    console.print(t)


def print_help():
    console.print(Panel("[bold white]sudo .venv/bin/python MacChanger.py [OPTIONS][/]",
                        title="[bold cyan] USAGE [/]", border_style="cyan"))

    groups = {
        "TARGET": ("bright_blue", [
            ("-i, --interface <iface>", "Interface to modify"),
            ("-m, --mac <address>", "Set MAC address"),
            ("-o, --original", "Show permanent MAC")
        ]),
        "AUTOMATION": ("bright_yellow", [
            ("-a, --auto", "Automatically rotate MAC"),
            ("--interval <seconds>", "Rotation interval (default: 6)"),
            ("--history", "Show MAC history")
        ]),
        "AI ASSISTANT": ("bright_magenta", [
            ("-c, --chatbot", "Start interactive AI assistant")
        ]),
        "GENERAL": ("bright_green", [
            ("-h, --help", "Show help menu")
        ])
    }

    for title, (color, rows) in groups.items():
        t = Table(title=f"[bold {color}]{title}[/]", show_header=False,
                  box=box.ROUNDED, border_style=color)
        t.add_column(style=f"bold {color}", width=27)
        t.add_column()

        for row in rows: t.add_row(*row)
        console.print(t)


def get_arguments():
    if {"-h", "--help"} & set(sys.argv):
        banner()
        print_help()
        sys.exit()

    p = optparse.OptionParser(add_help_option=False)

    options = [
        (("-i", "--interface"), {"dest": "network_interface"}),
        (("-m", "--mac"), {"dest": "new_mac"}),
        (("-o", "--original"), {"action": "store_true", "dest": "show_original"}),
        (("-a", "--auto"), {"action": "store_true", "dest": "auto_mode"}),
        (("--interval",), {"type": "int", "default": 6, "dest": "interval"}),
        (("--history",), {"action": "store_true", "dest": "show_history"}),
        (("-c","--chatbot",), {"action": "store_true", "dest": "chat_mode"})
    ]

    for args, kwargs in options: p.add_option(*args, **kwargs)
    return p.parse_args()[0]


def is_valid_mac(mac):
    return bool(re.fullmatch(r"([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}", mac))


def random_mac():
    return ":".join([random.choice(["02", "06", "0a", "0e"])] +
                    [f"{random.randrange(256):02x}" for _ in range(5)])


def interface_exists(iface):
    try:
        subprocess.check_output(["ip", "link", "show", iface], stderr=subprocess.STDOUT)
        return True
    except subprocess.CalledProcessError:
        return False


CHAT_SYSTEM_PROMPT = (
    "You are a terminal assistant embedded inside MAC Changer Pro. "
    "Explain command output, errors, networking, MAC and ARP concepts clearly "
    "and concisely in a terminal-friendly way."
)


def get_ai_client():
    key = os.environ.get("ANTHROPIC_API_KEY")

    if not key:
        log_error("ANTHROPIC_API_KEY environment variable is not set.")
        log_info("Set it with: export ANTHROPIC_API_KEY='your-key-here'")
        return None

    return anthropic.Anthropic(api_key=key)


def ask_assistant(client, message, history):
    history.append({"role": "user", "content": message})

    try:
        r = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=600,
            system=CHAT_SYSTEM_PROMPT,
            messages=history
        )

        reply = "".join(x.text for x in r.content if x.type == "text")
        history.append({"role": "assistant", "content": reply})
        return reply

    except Exception as e:
        log_error(f"AI request failed: {e}")
        history.pop()
        return None


def start_chat_session(context_note=None):
    try:
        answer = console.input(
            "\n[bold yellow]?[/] Start AI assistant chat? [dim](y/n)[/]: "
        ).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return

    if answer not in ("y", "yes"): return log_info("Skipped AI assistant.")

    client = get_ai_client()
    if not client: return

    console.print(Panel("Type [red]'exit or q'[/] to quit",
                        title="[bold magenta] AI ASSISTANT [/]",
                        border_style="magenta"))

    history = []

    if context_note:
        reply = ask_assistant(client, context_note, history)
        if reply: console.print(f"[bold magenta]assistant>[/] {reply}\n")

    while True:
        try: text = console.input("[bold green]you>[/] ").strip()
        except (EOFError, KeyboardInterrupt): break

        if text.lower() in ("exit", "quit", "q"): break
        if not text: continue

        reply = ask_assistant(client, text, history)
        if reply: console.print(f"[bold magenta]assistant>[/] {reply}\n")

    log_info("Chat session ended.")


def get_mac(iface):
    result = subprocess.check_output(["ip", "link", "show", iface]).decode()
    match = re.search(r"link/ether ([0-9a-fA-F:]{17})", result)

    if not match: raise ValueError(f"Could not read MAC address for {iface}")
    return match.group(1)


def get_original_mac(iface):
    try:
        result = subprocess.check_output(["ethtool", "-P", iface],
                                         stderr=subprocess.STDOUT).decode()
        match = re.search(r"Permanent address:\s*([0-9a-fA-F:]{17})", result)

        if match: return match.group(1)
        log_warn("ethtool did not return a permanent address.")

    except FileNotFoundError:
        log_error("ethtool is not installed. Install: sudo apt install ethtool")
    except subprocess.CalledProcessError:
        log_warn(f"Could not read permanent MAC for {iface}.")

    return None


def mac_changer(iface, mac):
    for args in (["down"], ["address", mac], ["up"]):
        subprocess.run(["ip", "link", "set", "dev", iface, *args], check=True)


def change_once(iface, new_mac):
    if not interface_exists(iface):
        log_error(f"Interface {iface} does not exist.")
        return False

    if not is_valid_mac(new_mac):
        log_error("Invalid MAC format. Expected: 00:11:22:33:44:55")
        return False

    old_mac = get_mac(iface)

    t = Table(title="[bold cyan]MAC CHANGE[/]", show_header=False,
              box=box.ROUNDED, border_style="cyan")
    t.add_row("[bold blue]Interface[/]", f"[cyan]{iface}[/]")
    t.add_row("[bold blue]Current MAC[/]", f"[yellow]{old_mac}[/]")
    t.add_row("[bold blue]Target MAC[/]", f"[green]{new_mac}[/]")
    console.print(t)

    try:
        mac_changer(iface, new_mac)
    except subprocess.CalledProcessError:
        log_error("Network command failed — check interface and root privileges.")
        return False

    if get_mac(iface).lower() != new_mac.lower():
        log_error("Failed to change MAC.")
        return False

    log_success(f"MAC successfully changed to {new_mac}")

    save_history({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "interface": iface,
        "old_mac": old_mac,
        "new_mac": new_mac
    })

    return True


_restore_state = {"interface": None, "original_mac": None}


def _restore_original_mac():
    iface, original = _restore_state.values()

    if not iface or not original: return

    log_info(f"Restoring original MAC on {iface} before exit...")

    try:
        mac_changer(iface, original)
        log_success(f"Original MAC restored: {original}")
    except subprocess.CalledProcessError:
        log_error("Could not restore original MAC automatically.")


def _signal_handler(signum, frame):
    sys.exit()


def auto_change_loop(iface, interval=10):
    original = get_original_mac(iface) or get_mac(iface)

    _restore_state.update(interface=iface, original_mac=original)
    atexit.register(_restore_original_mac)

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, _signal_handler)

    console.print(Panel(
        f"[white]Interface:[/] [cyan]{iface}[/]\n"
        f"[white]Interval:[/] [yellow]{interval}s[/]\n"
        f"[white]Original MAC:[/] [green]{original}[/]\n\n"
        "[bold yellow]Press CTRL+Z to stop[/]",
        title="[bold yellow] AUTO MODE [/]",
        border_style="yellow"
    ))

    while True:
        change_once(iface, random_mac())
        console.rule("[cyan]NEXT ROTATION[/]")
        time.sleep(interval)


def main():
    if not {"-h", "--help"} & set(sys.argv): banner()

    o = get_arguments()

    if o.show_history: return show_history()
    if os.geteuid() != 0: return log_error("This script must be run as root (sudo).")
    if not o.network_interface: return log_error("Specify an interface (-i). Use --help.")

    interfaces = [x.strip() for x in o.network_interface.split(",") if x.strip()]

    if o.show_original:
        results = []

        for iface in interfaces:
            original = get_original_mac(iface)

            if original:
                log_success(f"Permanent MAC for {iface}: {original}")
                results.append(f"{iface}: {original}")

        if o.chat_mode:
            start_chat_session("Permanent MAC address(es): " + "; ".join(results))
        return

    if o.auto_mode:
        if len(interfaces) > 1:
            log_warn(f"--auto supports one interface — using {interfaces[0]}.")

        if o.chat_mode:
            log_warn("--chatbot is not supported with --auto.")

        return auto_change_loop(interfaces[0], o.interval)

    if not o.new_mac:
        return log_error("Specify a MAC (-m) or use --auto / --original.")

    results = []

    for iface in interfaces:
        success = change_once(iface, o.new_mac)
        results.append(f"{iface}: {'success' if success else 'failed'} (target {o.new_mac})")

    if o.chat_mode:
        start_chat_session("MAC change result: " + "; ".join(results))


if __name__ == "__main__":
    main()