# claude-fresh-slate

Keep Claude Code chats cheap without losing the thread.

Every message re-sends the whole conversation. A 300k-token chat costs about 4x per message
what a fresh one does, and after an hour idle the prompt cache expires so you pay full price
for all of it again. This repo makes Claude reset big chats on its own:

1. **Hook** (`hooks/fresh-slate-hook.py`) runs on every prompt, reads the real token count
   from the transcript, and quietly tells Claude when the chat is too big (default 160k) or
   big and idle over an hour (default 110k). You never see a warning.
2. **Skill** (`skills/fresh-slate`) does the reset: save durable facts to memory, write a
   ~20-line handoff for this chat, restart with fresh context that reloads only the handoff.

In T3 Code the restart is automatic. In a plain terminal Claude saves the handoff and asks you
to type `/clear`, then `/fresh-slate restore <slug>`.

## Install

```bash
git clone https://github.com/jacobdcook/claude-fresh-slate ~/claude-fresh-slate
mkdir -p ~/.claude/hooks ~/.claude/skills
cp ~/claude-fresh-slate/hooks/fresh-slate-hook.py ~/.claude/hooks/
cp -r ~/claude-fresh-slate/skills/fresh-slate ~/.claude/skills/
python3 ~/.claude/hooks/fresh-slate-hook.py --selftest
```

Then add the hook to `~/.claude/settings.json` (merge into an existing `hooks` block if you
have one):

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 ~/.claude/hooks/fresh-slate-hook.py",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

## Tune

- `FRESH_AT_TOKENS` (default `160000`): reset at the next natural stop above this.
- `FRESH_IDLE_TOKENS` (default `110000`): reset before new work if idle 60+ min above this.

Check your own fresh-session baseline first: start a new chat, send one message, and read the
token count. Set the thresholds about 2x that.

## Use

Nothing, day to day. Type `/fresh-slate` to reset early (e.g. switching topics in one chat).
A log of chat sizes per prompt lands in `~/.claude/fresh-slate/chat-size-log.tsv`.
