#!/usr/bin/env python3
# Claude Code UserPromptSubmit hook: tells CLAUDE (not the user) when a chat should go to a fresh slate.
# Every turn re-sends the whole context, and after 1h idle the prompt cache expires and the whole
# context is re-bought. So when a chat gets big (or big + idle), Claude runs `/fresh-slate auto`:
# save durable facts to memory, write a short handoff, restart the chat with only that handoff.
# Reads real token counts from the transcript's last usage record. Never prints anything to the user.
# Tune with env vars FRESH_AT_TOKENS (default 160000) and FRESH_IDLE_TOKENS (default 110000).
# Self-test: python3 fresh-slate-hook.py --selftest
import sys, os, json, datetime

LOG = os.path.expanduser("~/.claude/fresh-slate/chat-size-log.tsv")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
BIG = int(os.environ.get("FRESH_AT_TOKENS", "160000"))      # a fresh session is usually ~50-80k
IDLE_BIG = int(os.environ.get("FRESH_IDLE_TOKENS", "110000"))
IDLE_MIN = 60

def last_usage(tp):
    """Return (context_tokens, last_assistant_time) from the tail of the transcript."""
    with open(tp, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 3_000_000))
        lines = f.read().decode("utf-8", "replace").splitlines()
    for line in reversed(lines):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        m = d.get("message")
        u = m.get("usage") if isinstance(m, dict) else None
        if u:
            ctx = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            ts = d.get("timestamp")
            t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None
            return ctx, t
    return 0, None

def advice(ctx, t, now):
    idle = (now - t).total_seconds() / 60 if t else 0
    if idle >= IDLE_MIN and ctx >= IDLE_BIG:
        return ("FRESH SLATE: chat idle %dm with %dk context, so the prompt cache expired and every turn "
                "re-buys it. If this prompt starts new work, run `/fresh-slate auto` FIRST (handoff + fresh "
                "context), then do the work there. One line to the user at most." % (idle, ctx // 1000))
    if ctx >= BIG:
        return ("FRESH SLATE: context %dk (a fresh session is much smaller). At the next natural stop (item done or "
                "waiting on the user), run `/fresh-slate auto` yourself. Don't ask the user; one line at most." % (ctx // 1000))
    return None

def main():
    try:
        data = json.load(sys.stdin)
        tp = data.get("transcript_path")
        mb = os.path.getsize(tp) / 1_000_000
    except Exception:
        return
    sid = os.path.basename(tp).rsplit(".", 1)[0][:8]
    try:
        ctx, t = last_usage(tp)
    except Exception:
        ctx, t = 0, None
    try:
        with open(LOG, "a") as f:
            f.write("%s\t%s\t%.1f\t%d\tprompt\n" % (datetime.datetime.now().isoformat(timespec="seconds"), sid, mb, ctx))
    except OSError:
        pass
    msg = advice(ctx, t, datetime.datetime.now(datetime.timezone.utc))
    if msg:
        sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": msg}}))

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        now = datetime.datetime.now(datetime.timezone.utc)
        assert advice(90_000, now, now) is None
        assert "natural stop" in advice(200_000, now, now)
        assert "idle" in advice(120_000, now - datetime.timedelta(minutes=90), now)
        assert advice(100_000, now - datetime.timedelta(minutes=90), now) is None
        print("selftest ok")
    else:
        main()
