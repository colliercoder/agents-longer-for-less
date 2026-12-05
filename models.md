# Which model does what

Prices are per million tokens, input / output, from Anthropic's model pages (December 2026).
Check them before you budget. They change.

| Role | Model | ID | Price | Job |
|---|---|---|---|---|
| Planner | Claude Fable 5.2 | `claude-fable-5-2` | $8 / $40 | Reads the ask, writes the plan and the done-check, signs off at the end |
| Builder | Claude Opus 5.5 | `claude-opus-5-5` | $4 / $20 | Writes the code |
| Scout, reviewer | Claude Sonnet 5.5 | `claude-sonnet-5-5` | $2 / $10 | Finds what already exists, reviews the builder's work |
| Helper, gatekeeper | Claude Haiku 5.5 | `claude-haiku-5-5` | $0.10 / $0.50 | Small searches, yes or no calls |
| Waiter | A script | none | $0 | Timers, polling, status, counting |

From top to bottom that's an 80x price drop. Push every task as far down the table as it can go.

Remember: most agent cost is the model re-reading its own context (cache reads). Short sessions and
no idle waiting matter as much as picking a cheaper model.
