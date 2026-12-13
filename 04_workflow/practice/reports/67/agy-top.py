#!/usr/bin/env python3
"""
agy-top: Antigravity CLI API Quota & Usage Monitor
Visualizes model group quotas, remaining/used capacities, and reset timers (like /usage).
Pure Python 3 standard library - no external dependencies required.
"""

import sys
import os
import glob
import json
import time
import shutil
import select
import subprocess
import urllib.request
import re
from datetime import datetime, timezone

# -----------------------------------------------------------------------------
# ANSI Styling & Colors
# -----------------------------------------------------------------------------
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

def strip_ansi(s):
    return ANSI_RE.sub("", s)

def pad(s, width, align="left"):
    vlen = len(strip_ansi(s))
    if vlen >= width:
        return s
    spaces = " " * (width - vlen)
    return (spaces + s) if align == "right" else (s + spaces)

C_RESET = "\033[0m"
C_BOLD = "\033[1m"
C_DIM = "\033[2m"

C_RED = "\033[31m"
C_GREEN = "\033[32m"
C_YELLOW = "\033[33m"
C_BLUE = "\033[34m"
C_MAGENTA = "\033[35m"
C_CYAN = "\033[36m"
C_WHITE = "\033[37m"

C_BG_HEADER = "\033[48;5;24m"
C_BG_CARD = "\033[48;5;236m"

# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def fmt_num(val, short=False):
    if val is None:
        return "0"
    if short:
        if val >= 1_000_000_000:
            return f"{val / 1_000_000_000:.2f}B"
        if val >= 1_000_000:
            return f"{val / 1_000_000:.2f}M"
        if val >= 1_000:
            return f"{val / 1_000:.1f}K"
        return str(val)
    return f"{val:,}"

def format_delta(sec):
    if sec <= 0:
        return "Expired"
    d = sec // 86400
    h = (sec % 86400) // 3600
    m = (sec % 3600) // 60
    if d > 0:
        return f"{d}d {h:02d}h"
    if h > 0:
        return f"{h}h {m:02d}m"
    return f"{m}m"

def render_bar(pct, width=12):
    pct = max(0.0, min(100.0, pct))
    filled = int(round(pct / 100.0 * width))
    filled = max(0, min(width, filled))
    empty = width - filled
    return "█" * filled + "░" * empty

# -----------------------------------------------------------------------------
# Quota Collector (/usage data)
# -----------------------------------------------------------------------------
class QuotaCollector:
    def __init__(self):
        self.cached_addr = None
        self.cached_token = None
        self.last_fetch_time = 0
        self.cached_data = None

    def get_credentials(self):
        # 1. Environment variables
        addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS")
        token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN")
        if addr and token:
            return addr, token

        # 2. Re-use cached
        if self.cached_addr and self.cached_token:
            return self.cached_addr, self.cached_token

        # 3. Discover from running processes (/proc/*/environ)
        try:
            pids = [p for p in os.listdir("/proc") if p.isdigit()]
            for p in pids:
                try:
                    env_file = f"/proc/{p}/environ"
                    if not os.path.exists(env_file):
                        continue
                    with open(env_file, "rb") as f:
                        raw = f.read().decode("utf-8", "ignore")
                    if "ANTIGRAVITY_LS_ADDRESS=" in raw and "ANTIGRAVITY_CSRF_TOKEN=" in raw:
                        kv = dict(item.split("=", 1) for item in raw.split("\0") if "=" in item)
                        a = kv.get("ANTIGRAVITY_LS_ADDRESS")
                        t = kv.get("ANTIGRAVITY_CSRF_TOKEN")
                        if a and t:
                            self.cached_addr = a
                            self.cached_token = t
                            return a, t
                except Exception:
                    continue
        except Exception:
            pass

        return None, None

    def fetch(self, force=False):
        now = time.time()
        if not force and self.cached_data and (now - self.last_fetch_time < 1.0):
            return self.cached_data

        data = self._fetch_via_rpc()
        if not data:
            data = self._fetch_via_cli()
        if not data:
            data = self._fetch_via_cli_text()

        if data:
            self.cached_data = self._normalize(data)
            self.last_fetch_time = now
            return self.cached_data

        return self.cached_data or {"groups": [], "description": "Unable to fetch quota data."}

    def _fetch_via_rpc(self):
        addr, token = self.get_credentials()
        if not addr or not token:
            return None
        try:
            url = f"http://{addr}/exa.language_server_pb.LanguageServerService/RetrieveUserQuotaSummary"
            req = urllib.request.Request(
                url,
                data=b"{}",
                headers={
                    "Content-Type": "application/json",
                    "x-codeium-csrf-token": token
                }
            )
            with urllib.request.urlopen(req, timeout=1.8) as resp:
                obj = json.loads(resp.read().decode())
                return obj.get("response")
        except Exception:
            return None

    def _fetch_via_cli(self):
        try:
            res = subprocess.run(
                ["agy", "-p", "/usage", "--output-format", "json"],
                capture_output=True, text=True, timeout=8
            )
            if res.returncode == 0:
                obj = json.loads(res.stdout)
                return obj.get("command", {}).get("data")
        except Exception:
            return None

    def _fetch_via_cli_text(self):
        try:
            res = subprocess.run(
                ["agy", "-p", "/usage"],
                capture_output=True, text=True, timeout=8
            )
            if res.returncode == 0:
                groups_map = {}
                for line in res.stdout.splitlines():
                    parts = line.strip().split("\t")
                    if len(parts) >= 4:
                        gname, bname, rem_str, rtime = parts[0], parts[1], parts[2], parts[3]
                        rem_pct = float(rem_str.replace("%", "").strip())
                        bucket = {
                            "id": bname.lower().replace(" ", "-"),
                            "name": bname,
                            "remaining_fraction": rem_pct / 100.0,
                            "reset_time": rtime,
                            "window": "weekly" if "week" in bname.lower() else "5h"
                        }
                        groups_map.setdefault(gname, []).append(bucket)
                if groups_map:
                    groups = [{"name": k, "buckets": v} for k, v in groups_map.items()]
                    return {"groups": groups, "description": ""}
        except Exception:
            return None

    def _normalize(self, raw):
        groups = []
        raw_groups = raw.get("groups", [])
        now_utc = datetime.now(timezone.utc)

        for g in raw_groups:
            gname = g.get("displayName") or g.get("name") or "Unknown Model Group"
            gdesc = g.get("description") or ""

            buckets = []
            for b in g.get("buckets", []):
                bname = b.get("displayName") or b.get("name") or ""
                bdesc = b.get("description") or ""
                window = b.get("window") or ("weekly" if "week" in bname.lower() else "5h")

                rem_frac = b.get("remainingFraction") if "remainingFraction" in b else b.get("remaining_fraction", 1.0)
                rem_pct = float(rem_frac) * 100.0
                used_pct = max(0.0, 100.0 - rem_pct)

                reset_iso = b.get("resetTime") or b.get("reset_time") or ""
                reset_sec = 0
                reset_in_str = "-"
                reset_local_str = "-"

                if reset_iso:
                    try:
                        rdt = datetime.fromisoformat(reset_iso.replace("Z", "+00:00"))
                        diff = int((rdt - now_utc).total_seconds())
                        reset_sec = diff
                        reset_in_str = format_delta(diff)
                        reset_local_str = rdt.astimezone().strftime("%m/%d %H:%M")
                    except Exception:
                        pass

                # Simplify limit label
                if "weekly" in bname.lower():
                    limit_type = "Weekly"
                elif "five" in bname.lower() or "5" in bname.lower():
                    limit_type = "5-Hour"
                else:
                    limit_type = bname

                buckets.append({
                    "id": b.get("bucketId") or b.get("id") or "",
                    "name": bname,
                    "limit_type": limit_type,
                    "remaining_pct": rem_pct,
                    "used_pct": used_pct,
                    "reset_iso": reset_iso,
                    "reset_sec": reset_sec,
                    "reset_in_str": reset_in_str,
                    "reset_local_str": reset_local_str,
                    "description": bdesc
                })

            groups.append({
                "name": gname,
                "description": gdesc,
                "buckets": buckets
            })

        return {
            "groups": groups,
            "description": raw.get("description", "")
        }

# -----------------------------------------------------------------------------
# Local Token Stats Aggregator
# -----------------------------------------------------------------------------
class LocalTokenStats:
    def __init__(self):
        self.brain_dir = os.path.expanduser("~/.gemini/antigravity-cli/brain")
        self.cache = {}  # path -> (mtime, today_sum, grand_sum)

    def collect(self):
        today_date_str = datetime.now().strftime("%Y-%m-%d")
        t_in = 0
        t_cache = 0
        t_out = 0
        g_in = 0
        g_cache = 0
        g_out = 0
        session_count = 0
        today_active_sessions = 0

        files = glob.glob(os.path.join(self.brain_dir, "*", ".system_generated", "logs", "transcript.jsonl"))
        session_count = len(files)

        for path in files:
            try:
                mtime = os.path.getmtime(path)
                cached = self.cache.get(path)
                if cached and cached["mtime"] == mtime:
                    d = cached["data"]
                else:
                    d = self._parse_file(path, today_date_str)
                    self.cache[path] = {"mtime": mtime, "data": d}

                g_in += d["g_in"]
                g_cache += d["g_cache"]
                g_out += d["g_out"]

                t_in += d["t_in"]
                t_cache += d["t_cache"]
                t_out += d["t_out"]

                if d["t_total"] > 0:
                    today_active_sessions += 1
            except Exception:
                pass

        return {
            "today_in": t_in,
            "today_cache": t_cache,
            "today_out": t_out,
            "today_total": t_in + t_cache + t_out,
            "grand_in": g_in,
            "grand_cache": g_cache,
            "grand_out": g_out,
            "grand_total": g_in + g_cache + g_out,
            "session_count": session_count,
            "today_sessions": today_active_sessions
        }

    def _parse_file(self, path, today_str):
        g_in = g_cache = g_out = 0
        t_in = t_cache = t_out = 0
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if "input_tokens" not in line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    inp = obj.get("input_tokens", 0)
                    cch = obj.get("cache_read_tokens", 0)
                    out = obj.get("output_tokens", 0)
                    g_in += inp
                    g_cache += cch
                    g_out += out
                    created = obj.get("created_at", "")
                    if created.startswith(today_str):
                        t_in += inp
                        t_cache += cch
                        t_out += out
        except Exception:
            pass

        return {
            "g_in": g_in, "g_cache": g_cache, "g_out": g_out,
            "t_in": t_in, "t_cache": t_cache, "t_out": t_out,
            "t_total": t_in + t_cache + t_out
        }

# -----------------------------------------------------------------------------
# Terminal UI Renderer
# -----------------------------------------------------------------------------
class MonitorApp:
    def __init__(self, interval=2.0, view_mode="table", show_tokens=True):
        self.interval = interval
        self.view_mode = view_mode  # 'table' or 'card'
        self.show_tokens = show_tokens
        self.quota_collector = QuotaCollector()
        self.token_stats = LocalTokenStats()
        self.running = True

    def toggle_view(self):
        self.view_mode = "card" if self.view_mode == "table" else "table"

    def toggle_tokens(self):
        self.show_tokens = not self.show_tokens

    def render(self):
        data = self.quota_collector.fetch()
        groups = data.get("groups", [])
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cols, _ = shutil.get_terminal_size((88, 24))
        cols = max(78, cols)

        buf = []

        # 1. Header Bar
        title = " agy-top: Antigravity API Quota Monitor (/usage) "
        header_info = f" {now_str} | View: {self.view_mode.upper()} "
        space_len = max(0, cols - len(title) - len(header_info) - 4)
        top_line = f"{C_BOLD}{C_WHITE}{C_BG_HEADER}┌─{title}{'─' * space_len}{header_info}─┐{C_RESET}"
        buf.append(top_line)

        # 2. Main Content: Table or Card View
        if not groups:
            buf.append(f"\n  {C_YELLOW}⚠ No quota groups retrieved. Waiting for language server or agy CLI...{C_RESET}\n")
        elif self.view_mode == "compact":
            self._render_compact(groups, cols, buf)
        elif self.view_mode == "table":
            self._render_table(groups, cols, buf)
        else:
            self._render_cards(groups, cols, buf)

        # 3. Local Token Usage Summary (if enabled)
        if self.show_tokens:
            tdata = self.token_stats.collect()
            buf.append(f"{C_DIM}{'─' * cols}{C_RESET}")
            t_tot = tdata["today_total"]
            t_in = tdata["today_in"]
            t_cch = tdata["today_cache"]
            t_out = tdata["today_out"]
            g_tot = tdata["grand_total"]
            crate = (t_cch / (t_in + t_cch) * 100) if (t_in + t_cch) > 0 else 0

            token_line1 = (
                f"  {C_BOLD}Today's Tokens:{C_RESET} {C_GREEN}{fmt_num(t_tot, True)}{C_RESET} ({t_tot:,})  "
                f"│ {C_CYAN}In:{C_RESET} {fmt_num(t_in, True)}  "
                f"│ {C_YELLOW}Cache:{C_RESET} {fmt_num(t_cch, True)} ({crate:.1f}%)  "
                f"│ {C_MAGENTA}Out:{C_RESET} {fmt_num(t_out, True)}  "
                f"│ {C_DIM}Cumulative: {fmt_num(g_tot, True)}{C_RESET}"
            )
            buf.append(token_line1)

        # 4. Footer & Hotkeys
        buf.append(f"{C_DIM}{'─' * cols}{C_RESET}")
        hotkeys = (
            f"  {C_BOLD}[q]{C_RESET} Quit  "
            f"{C_BOLD}[r]{C_RESET} Refresh  "
            f"{C_BOLD}[d]{C_RESET} Mode ({self.view_mode})  "
            f"{C_BOLD}[t]{C_RESET} Tokens ({'ON' if self.show_tokens else 'OFF'})  "
            f"{C_BOLD}[+/-]{C_RESET} Rate ({self.interval:.1f}s)"
        )
        buf.append(hotkeys)

        return "\n".join(buf)

    def _render_table(self, groups, cols, buf):
        # Column headers
        w_grp = 22
        w_type = 10
        w_rem = 22
        w_used = 9
        w_rin = 10
        w_rtime = 14

        c1 = pad(f"{C_BOLD}{C_WHITE}MODEL GROUP{C_RESET}", w_grp)
        c2 = pad(f"{C_BOLD}{C_WHITE}WINDOW{C_RESET}", w_type)
        c3 = pad(f"{C_BOLD}{C_WHITE}REMAINING (QUOTA){C_RESET}", w_rem)
        c4 = pad(f"{C_BOLD}{C_WHITE}USED{C_RESET}", w_used, "right")
        c5 = pad(f"{C_BOLD}{C_WHITE}RESET IN{C_RESET}", w_rin, "right")
        c6 = pad(f"{C_BOLD}{C_WHITE}RESET TIME{C_RESET}", w_rtime, "right")

        buf.append(f"  {c1} {c2} {c3} {c4} {c5} {c6}")
        buf.append(f"{C_DIM}{'─' * cols}{C_RESET}")

        for idx, g in enumerate(groups):
            gname = g["name"]
            buckets = g["buckets"]
            first = True

            for b in buckets:
                rem_pct = b["remaining_pct"]
                used_pct = b["used_pct"]

                # Color based on remaining fraction
                color = C_GREEN if rem_pct >= 50 else (C_YELLOW if rem_pct >= 20 else C_RED)
                bar = render_bar(rem_pct, width=10)

                disp_grp = gname if first else ""
                first = False

                r1 = pad(f"{C_CYAN}{disp_grp}{C_RESET}", w_grp)
                r2 = pad(f"{C_WHITE}{b['limit_type']}{C_RESET}", w_type)
                r3 = pad(f"{color}{bar} {rem_pct:>5.1f}%{C_RESET}", w_rem)
                r4 = pad(f"{C_DIM}{used_pct:>5.1f}%{C_RESET}", w_used, "right")
                r5 = pad(f"{C_YELLOW}{b['reset_in_str']}{C_RESET}", w_rin, "right")
                r6 = pad(f"{C_DIM}{b['reset_local_str']}{C_RESET}", w_rtime, "right")

                buf.append(f"  {r1} {r2} {r3} {r4} {r5} {r6}")

            if idx < len(groups) - 1:
                buf.append(f"{C_DIM}{'┄' * cols}{C_RESET}")

    def _render_compact(self, groups, cols, buf):
        """Render one short line per model group for small tmux panes."""
        for g in groups:
            parts = []
            for b in g["buckets"]:
                window = "5h" if b["limit_type"] == "5-Hour" else "1w"
                remaining = b["remaining_pct"]
                color = C_GREEN if remaining >= 50 else (C_YELLOW if remaining >= 20 else C_RED)
                parts.append(
                    f"{window} {color}{remaining:.0f}%{C_RESET} "
                    f"({b['reset_in_str']})"
                )
            buf.append(f"  {C_CYAN}{g['name']:<22}{C_RESET} " + "  ".join(parts))

    def _render_cards(self, groups, cols, buf):
        for idx, g in enumerate(groups):
            gname = g["name"]
            gdesc = g.get("description", "")
            # Shorten description if too long
            sub_models = ""
            if "Models within this group:" in gdesc:
                sub_models = gdesc.split("Models within this group:")[-1].strip()

            title_str = f" {C_BOLD}{C_CYAN}■ {gname}{C_RESET} "
            if sub_models:
                title_str += f"{C_DIM}({sub_models}){C_RESET} "
            buf.append(title_str)

            for b in g["buckets"]:
                rem_pct = b["remaining_pct"]
                used_pct = b["used_pct"]
                color = C_GREEN if rem_pct >= 50 else (C_YELLOW if rem_pct >= 20 else C_RED)
                bar = render_bar(rem_pct, width=18)

                limit_label = f"{b['limit_type']} Limit"
                status_line = (
                    f"    {C_WHITE}{limit_label:<14}{C_RESET} "
                    f"[{color}{bar}{C_RESET}] "
                    f"{C_BOLD}{color}{rem_pct:>5.1f}% remaining{C_RESET}  "
                    f"({C_DIM}{used_pct:>5.1f}% used{C_RESET})  "
                    f"│ Reset in: {C_YELLOW}{b['reset_in_str']:<8}{C_RESET} "
                    f"({C_DIM}{b['reset_local_str']}{C_RESET})"
                )
                buf.append(status_line)

            if idx < len(groups) - 1:
                buf.append("")

    def run_once(self):
        print(self.render())

    def run_interactive(self):
        import termios
        import tty

        is_tty = sys.stdin.isatty()
        old_settings = None

        if is_tty:
            old_settings = termios.tcgetattr(sys.stdin)
            tty.setcbreak(sys.stdin.fileno())

        # Hide cursor
        sys.stdout.write("\033[?25l")
        sys.stdout.flush()

        try:
            while self.running:
                rendered = self.render()
                sys.stdout.write("\033[H\033[2J" + rendered)
                sys.stdout.flush()

                if is_tty:
                    r, _, _ = select.select([sys.stdin], [], [], self.interval)
                    if r:
                        ch = sys.stdin.read(1)
                        if ch.lower() in ("q", "\x03"):  # q or Ctrl-C
                            break
                        elif ch.lower() == "r":
                            self.quota_collector.fetch(force=True)
                            continue
                        elif ch.lower() == "d":
                            self.toggle_view()
                        elif ch.lower() == "t":
                            self.toggle_tokens()
                        elif ch in ("+", "="):
                            self.interval = max(0.5, self.interval - 0.5)
                        elif ch in ("-", "_"):
                            self.interval = min(10.0, self.interval + 0.5)
                else:
                    time.sleep(self.interval)

        except KeyboardInterrupt:
            pass
        finally:
            sys.stdout.write("\033[?25h\033[0m\n")
            sys.stdout.flush()
            if is_tty and old_settings:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)


# -----------------------------------------------------------------------------
# Main Entry Point
# -----------------------------------------------------------------------------
def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="Antigravity API Quota & Usage Monitor (ctop/top style for /usage)"
    )
    parser.add_argument("-i", "--interval", type=float, default=2.0, help="Refresh interval in seconds (default: 2.0)")
    parser.add_argument("-m", "--mode", choices=["table", "card", "compact"], default="table", help="Display mode: table, card, or compact (one line per model group)")
    parser.add_argument("--no-tokens", action="store_true", help="Hide local session token summary at bottom")
    parser.add_argument("--once", action="store_true", help="Print quota summary once and exit (batch mode)")
    parser.add_argument("-j", "--json", action="store_true", help="Output raw quota JSON and exit")

    args = parser.parse_args()

    if args.json:
        qc = QuotaCollector()
        print(json.dumps(qc.fetch(force=True), indent=2))
        return

    app = MonitorApp(
        interval=args.interval,
        view_mode=args.mode,
        show_tokens=not args.no_tokens
    )

    if args.once or not sys.stdin.isatty():
        app.run_once()
    else:
        app.run_interactive()

if __name__ == "__main__":
    main()
