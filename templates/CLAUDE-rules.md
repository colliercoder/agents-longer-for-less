# Rules that keep agents running longer for less

Paste this into your CLAUDE.md (or AGENTS.md). Every rule here comes from a mistake that cost us money.

## Use the right model for the job
- The top model plans and signs off. It does not do grunt work.
- A mid model builds. Small models scout, search and answer yes or no.
- If a script can do it, no model does it: counting, polling, status checks.

## Never pay a model to wait
- Do not poll. Do not ask "is it done yet?" in a loop.
- Set a timer or let a script watch, and end your turn. The script wakes you when something changes.

## Short sessions, good notes
- At about 150k tokens, write a handoff note (templates/handoff.md) and stop.
- Start the next session fresh from the note. Never drag a giant session along.

## Don't split what one agent can do
- Add a subagent only for truly parallel or truly separate work.
- One agent with the right tools and skills is often better and cheaper.

## Never grade your own homework
- A different model reviews the work before it ships.
- Every plan ends with one command that proves it is done.

## Every job has a spending cap
- Caps live on disk, are on by default, and count minutes as well as calls (spend_guard.py).
- When a cap trips, stop and report. Do not retry around it.
