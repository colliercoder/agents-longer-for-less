"""Let the cheap model drive. Call the smart one only when it's stuck.

Sonnet 5.5 does the whole task. When it hits something hard, it asks Fable 5.2
for advice, at most 3 times. You pay Fable prices only for those few calls.

Source: Anthropic, "The advisor strategy" (Apr 2026) and the Claude Fable 5.2
launch (Nov 2026). Note: advice from a 5.x advisor comes back encrypted, so you
see the better answer, not the advice text. Check the API docs for which
executor and advisor pairs are allowed.

Needs: pip install anthropic, and ANTHROPIC_API_KEY set.
"""
import anthropic

client = anthropic.Anthropic()

response = client.beta.messages.create(
    model="claude-sonnet-5-5",                 # the worker that drives
    max_tokens=4000,
    betas=["advisor-tool-2026-03-01"],
    tools=[{
        "type": "advisor_20260301",
        "name": "advisor",
        "model": "claude-fable-5-2",           # the expert it can call
        "max_uses": 3,                         # hard cap on expensive calls
    }],
    messages=[{"role": "user", "content": "Find why checkout fails on the staging site and propose a fix."}],
)
print(response.content[-1].text)
