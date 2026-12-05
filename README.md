# Agents longer for less

These are the tools and rules that keep my AI agents running for days without burning my budget.
They come from my talk "Run your agents longer. Pay less." and from running Big Dog, the AI
system I run my companies on.

Everything here is small, plain Python and Markdown. Copy what you need.

## The story in one paragraph

In September 2026, one background job in my system quietly used 75% of all my AI time for three
weeks: 3,365 calls and about 242 hours of model time. It emptied four accounts and took eight
content pipelines offline for two days. I had two guards for exactly this problem. One was a
dashboard card nobody read. The other was a cap kept in memory, which reset every time the job
started. Then in November I caught my agents spending 6 of their 16 daily sessions asking whether a
test had finished. This repo is what I built after those two mistakes.

## What's inside

| File | What it does | The lesson |
|---|---|---|
| [`spend_guard.py`](spend_guard.py) | A spending cap that lives on disk, is on by default, and counts minutes as well as calls | A cap that forgets is decoration |
| [`wait_until_changed.py`](wait_until_changed.py) | A script that watches something and wakes your agent only when it changes | Never pay a model to wait |
| [`models.md`](models.md) | Which Claude model does which job, with prices | Use the right model for the job |
| [`examples/advisor.py`](examples/advisor.py) | Sonnet does the work and calls Fable only when it's stuck | Ask the expert only when you're stuck |
| [`examples/yes_no_gate.py`](examples/yes_no_gate.py) | Haiku decides whether an event is worth waking the big agent | Most events don't need a big model |
| [`templates/handoff.md`](templates/handoff.md) | A 60-line note that lets a fresh session pick up the work | Long jobs are many short sessions |
| [`templates/CLAUDE-rules.md`](templates/CLAUDE-rules.md) | Rules to paste into your CLAUDE.md | All of the above, in one page |

## Try it

```bash
git clone https://github.com/colliercoder/agents-longer-for-less
cd agents-longer-for-less
python3 -m pytest -q            # the guard and the waiter are tested, no API key needed
```

Wake an agent when a pull request changes, from a timer, with no model involved until then:

```bash
*/5 * * * * python3 wait_until_changed.py --once --state state/pr42.sha \
  --check "gh pr view 42 --json state,headRefOid,statusCheckRollup" \
  --then  "claude -p 'PR 42 changed. Read it and continue the plan.'"
```

Put a cap around any model call:

```python
from spend_guard import SpendGuard
guard = SpendGuard("state/spend.json", limits={"nightly-summary": {"calls": 50, "minutes": 30}})
with guard.run("nightly-summary"):
    call_your_model()
```

## Sources

Anthropic research and launches (2026):

- [Introducing Claude Fable 5.2 and Claude Mythos 5.2](https://www.anthropic.com/claude-fable-and-mythos-5-2), Nov 9, 2026. Advisor and orchestrator modes; more than 1,000 subagents coordinated for eight days.
- [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory), Nov 6, 2026. Reviewing memory across 128 past sessions instead of 2 took results from 13% to 48% of graded criteria.
- [Building agents: when to fold subagents into your main agent loop](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop), Oct 22, 2026. Fewer subagents can improve quality while reducing cost and latency.
- [Introducing Claude Haiku 5.5](https://www.anthropic.com/claude-haiku-5-5), Oct 2026. Pairs well with Opus 5.5 and Sonnet 5.5 as a subagent.
- [Introducing Claude Opus 5.5](https://www.anthropic.com/claude-opus-5-5), Sep 22, 2026. Cache reads make up the majority of agentic and coding work costs.
- [Orchestrator pattern: big models for planning, small models for execution](https://platform.claude.com/cookbook/managed-agents-cma-plan-big-execute-small), Jul 2, 2026. 84 to 98% of a team's input tokens billed at the worker rate.
- [The advisor strategy](https://claude.com/resources/articles/the-advisor-strategy), Apr 9, 2026. Haiku with an advisor went from 19.7% to 41.2% and cost 85% less than Sonnet alone.
- [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps), Mar 24, 2026. One agent alone: $9, didn't work. Planner, builder and reviewer: $200, worked.

Numbers about my own system (75%, 3,365 calls, 6 of 16 sessions, 758 handoff notes, about 280
timers) come from Big Dog's own logs, not from Anthropic.

## License

MIT. See [LICENSE](LICENSE).
