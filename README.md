# Agents longer for less

A free kit that makes your Claude Code agents cheaper tonight. Ten minutes to install.

It comes from my talk "Run your agents longer. Pay less." Every file here fixes a mistake that
cost me real money while running Big Dog, the AI system that runs my companies.

[![Run your agents longer. Pay less.](talk/og.jpg)](https://agents-longer-for-less.onrender.com)

**Watch the talk:** [agents-longer-for-less.onrender.com](https://agents-longer-for-less.onrender.com)
(tap or use the arrow keys) · [Download the slides as a PDF](https://agents-longer-for-less.onrender.com/Big-Dog-Agents-Longer-For-Less.pdf)

## Do this tonight

```bash
git clone https://github.com/colliercoder/agents-longer-for-less
cd agents-longer-for-less
```

### 1. Find your runaway job (2 minutes)

```bash
python3 where_did_my_money_go.py            # last 30 days
python3 where_did_my_money_go.py --days 7
```

It reads the history Claude Code already keeps on your computer (`~/.claude/projects`) and tells you:

- what your usage would cost at API prices, and which model ate it
- how much went to the AI re-reading old chat (for me: 30%)
- your 5 most expensive sessions (your runaway job is usually here)
- how many chats grew too big, and how often an agent sat and waited

Nothing leaves your computer. No API key. No installs.

### 2. Stop paying your agent to wait (2 minutes)

Agents love to `sleep 300 && check again`. Every check wakes the AI and makes it re-read
everything. This hook blocks that and tells the agent to use a watcher instead.

```bash
mkdir -p your-project/.claude/hooks
cp hooks/no_waiting.py your-project/.claude/hooks/
```

Then add the `hooks` block from [`settings.example.json`](settings.example.json) to
`your-project/.claude/settings.json`.

The watcher it points to is [`wait_until_changed.py`](wait_until_changed.py). A script checks for
free, and wakes the AI only when something changes:

```bash
python3 wait_until_changed.py --every 60 \
  --check "gh pr view 42 --json state,statusCheckRollup" \
  --then  "claude -p 'PR 42 changed. Read it and continue.'"
```

### 3. Hire a cheap scout and a real reviewer (1 minute)

```bash
cp -r .claude/agents your-project/.claude/
```

- **scout** runs on Haiku. Searching files and reading docs goes to the cheapest model.
- **reviewer** runs on Sonnet. A different AI checks the work and says PASS only when it saw it work.

### 4. Add /handoff (1 minute)

```bash
cp -r .claude/commands your-project/.claude/
```

When a chat gets long, type `/handoff`. The agent writes a short note and stops. Start a fresh,
cheap chat from the note.

### 5. Put a limit on every job, and three strikes on every retry (5 minutes)

For anything that runs without you watching (cron jobs, loops, background agents):

```python
from spend_guard import SpendGuard

guard = SpendGuard("state/spend.json", limits={"nightly-summary": {"calls": 50, "minutes": 30}})
with guard.run("nightly-summary"):     # stops with SpendCapReached when the limit is hit
    call_your_model()
```

The count lives in a file, so a restart can't reset it. Jobs nobody listed still get a default limit.

And give every retry loop three strikes. Same input fails three times? Stop and tell a human:

```python
from three_strikes import ThreeStrikes

strikes = ThreeStrikes("state/strikes.json")
if strikes.allow("shrink-index", index_text):   # False on the 4th try with the same input
    call_your_model()
```

## Everything in the kit

| File | What it does | The story behind it |
|---|---|---|
| [`where_did_my_money_go.py`](where_did_my_money_go.py) | Shows where your Claude Code money went | A job ate 75% of my AI time for 3 weeks and I didn't know |
| [`hooks/no_waiting.py`](hooks/no_waiting.py) | Blocks "sleep and check" loops | My agent spent 6 of 16 sessions a day asking "is the test done?" |
| [`wait_until_changed.py`](wait_until_changed.py) | A free watcher that wakes the AI on change | Same story. Big Dog runs about 280 of these |
| [`.claude/agents/scout.md`](.claude/agents/scout.md) | A Haiku helper for searching | My cheapest model did 0% of my work last month |
| [`.claude/agents/reviewer.md`](.claude/agents/reviewer.md) | A different model checks the work | Anthropic's $9 app that didn't work |
| [`.claude/commands/handoff.md`](.claude/commands/handoff.md) | `/handoff`: write a note, stop, start fresh | My most expensive chat ran 10,004 turns |
| [`spend_guard.py`](spend_guard.py) | A spending limit that can't forget | My old limit reset to zero every restart |
| [`three_strikes.py`](three_strikes.py) | Stops retrying the same input after 3 tries | My job tried an impossible task 3,365 times |
| [`models.md`](models.md) | Which model does which job, with prices | |
| [`templates/CLAUDE-rules.md`](templates/CLAUDE-rules.md) | Rules to paste into your CLAUDE.md | All of the above on one page |
| [`templates/handoff.md`](templates/handoff.md) | The handoff note template | |
| [`examples/`](examples/) | API examples: a Haiku yes/no gate, and Sonnet with a Fable advisor | |

Tests: `python3 -m pytest -q` (no API key needed).

## Sources

Anthropic research and launches (2026):

- [Introducing Claude Fable 5.2 and Claude Mythos 5.2](https://www.anthropic.com/claude-fable-and-mythos-5-2), Nov 9, 2026. One Fable 5.2 planner ran more than 1,000 subagents for eight days.
- [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory), Nov 6, 2026. Agents that could review 128 past sessions instead of 2 went from 13% to 48%.
- [Building agents: when to fold subagents into your main agent loop](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop), Oct 22, 2026. Fewer subagents can improve quality while reducing cost and latency.
- [Introducing Claude Haiku 5.5](https://www.anthropic.com/claude-haiku-5-5), Oct 2026. Pairs well with Opus 5.5 and Sonnet 5.5 as a subagent.
- [Introducing Claude Opus 5.5](https://www.anthropic.com/claude-opus-5-5), Sep 22, 2026. "Cache reads make up the majority of agentic and coding work costs."
- [Orchestrator pattern: big models for planning, small models for execution](https://platform.claude.com/cookbook/managed-agents-cma-plan-big-execute-small), Jul 2, 2026. 84 to 98% of a team's input billed at the worker price.
- [The advisor strategy](https://claude.com/resources/articles/the-advisor-strategy), Apr 9, 2026. Haiku with an advisor went from 19.7% to 41.2% and cost 85% less than Sonnet alone.
- [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps), Mar 24, 2026. One agent alone: $9, didn't work. Planner, builder and tester: $200, worked.

Numbers about my own system (75%, 3,365 calls, 6 of 16 sessions, 758 handoff notes, about 280
timers, and the money check results) come from Big Dog's logs and my own Claude Code history, not
from Anthropic.

## The talk

The slides live in [`talk/`](talk/) and deploy to Render as a static site on every merge to `main`.
Open `talk/index.html` in a browser to run them locally. Keys: arrows to move, `N` for speaker notes.

## License

MIT. See [LICENSE](LICENSE).
