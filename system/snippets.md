# Snippets

Short clips (60–120 seconds) that stop a scroll and make people want the full episode.

## What to look for
Strong opinion · useful insight · tension · a story · a surprise · practical advice · emotional honesty. Not just sentences that sound good.

## Rules
- The first line is the hook. Start the clip on it, not on the question or a warm-up.
- Self-contained. No "as I said earlier."
- End on a payoff: the lesson, the punchline, the number.
- 60–120 seconds. Under 60 → extend to the end of the thought. Over 120 → find a tighter start or end.
- Guest speaking for most of it.
- Times come from the transcript. Inside long answers they're estimates; `tools/clips.py` adds 1 second of padding each side.

## Output (`output/snippets.json`)
```json
{"snippets":[{"id":"s1-short-name","in":"37:22","out":"39:13","hook":"…","why":"…","caption":"…"}]}
```
Rank strongest first. 5–8 per episode. Flag any that touch sensitive details.
