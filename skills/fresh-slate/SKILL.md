---
name: fresh-slate
description: Fresh slate for a chat without losing the thread. `/fresh-slate auto` (default) saves durable facts to memory, writes a short per-chat handoff, and restarts the chat with fresh context that reloads only that handoff. Run it yourself when the FRESH SLATE hook line says so. Triggers on "/fresh-slate", "fresh slate", "blank slate", "clear but keep chat", "chat too big".
---

# /fresh-slate — clear a chat but keep continuing it

Every turn re-sends the whole context. A 300k chat costs ~4x per turn what a fresh one does,
and after 1h idle the prompt cache expires and the whole thing is re-bought. `/compact` is a
weak fix: it re-reads everything to write a lossy summary and keeps a lot. A short handoff +
fresh context restarts near the baseline with only what matters.

Handoffs are PER CHAT: `~/.claude/fresh-slate/<topic-slug>.md`, one file per topic, so
parallel chats never overwrite each other's checkpoint.

## Modes

- `/fresh-slate`, `/fresh-slate auto`, or the FRESH SLATE hook line → **AUTO**
- `/fresh-slate save` → **SAVE** (manual: write handoff, user runs /clear)
- `/fresh-slate restore [slug]` → **RESTORE**

## AUTO

1. **Sweep:** from context only (no exploration), save durable facts from this chat that
   aren't in memory yet (decisions + why, user corrections, dead ends, the recipe that
   worked) to your memory files. Skip if none.
2. **Handoff:** do SAVE steps 1-3.
3. **Restart fresh:**
   - In **T3 Code**: call `t3_thread_configure` with no threadId to get this thread's id, then
     `t3_thread_send` to that id with `freshContext: true`, `mode: "queue"`, message
     `/fresh-slate restore <slug>`.
   - Anywhere else (plain Claude Code terminal): fall back to SAVE and tell the user to type
     `/clear` then `/fresh-slate restore <slug>`.
4. Reply one line: `Fresh slate queued: <slug>.` and end the turn.

## SAVE

1. **Slug:** short kebab-case topic of THIS chat. `ls -t ~/.claude/fresh-slate/`; if this
   topic's file exists, reuse and overwrite it. Never overwrite another topic's file.
2. **No exploration:** write from context. At most one `git status --short` if mid-edit in a repo.
3. **Write** `~/.claude/fresh-slate/<slug>.md`, hard cap ~20 lines. Durable facts go in memory;
   the handoff holds only open threads and what's waiting. Skip empty sections.

```markdown
# fresh-slate: <slug> — <YYYY-MM-DD HH:MM>
**cwd:** <pwd>
## What we were doing
## State right now
## Next steps
## Gotchas
## Waiting on user
<the one open question, or nothing>
```

## RESTORE

1. Slug given → read that file. No slug + one file → use it. No slug + several → list them
   and ask which; never guess by recency.
2. Read ONLY the handoff. Reply with a 1-2 line recap, then the one thing waiting on the
   user (or "nothing waiting"). Don't re-explain the handoff.

Handoffs stay after restore (cheap checkpoints). Over ~3 KB = it's duplicating memory; trim.
