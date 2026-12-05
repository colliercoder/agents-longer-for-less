"""A cheap gatekeeper in front of your expensive agent.

Most events don't need a big model. Ask the smallest model a yes or no question
first. Only wake the expensive agent on a yes.

Haiku 5.5 costs $0.10 per million input tokens. Opus 5.5 costs $4. A gate that
skips even half the wake-ups pays for itself many times over.

Needs: pip install anthropic, and ANTHROPIC_API_KEY set.
"""
import anthropic

client = anthropic.Anthropic()


def needs_attention(event: str) -> bool:
    r = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=3,
        system="You triage events for a software team. Answer only YES or NO.",
        messages=[{"role": "user", "content": f"Does this need an engineer to act now?\n\n{event}"}],
    )
    return r.content[0].text.strip().upper().startswith("YES")


if __name__ == "__main__":
    event = "Nightly build passed. 0 tests failed. Deploy finished in 4 minutes."
    if needs_attention(event):
        print("Wake the big agent.")
    else:
        print("Nothing to do. Stay asleep.")
