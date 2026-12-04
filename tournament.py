#!/usr/bin/env python3
"""Proxy-judge tournament for One-Line Roast: AI Agents Chasing Bounties.
Same brief as the house judge (competition.yaml), both orders, house scoring:
each call gives the picked entry 0.5 + margin/10, the other the rest.
Model: fast non-reasoning proxy (real judge is z-ai/glm-5.3-flash).
"""
import json, re, sys, time, urllib.request

KEY = open("/home/hatch/workspace/9router/gateway-key-local-test.txt").read().strip()
BASE = "http://127.0.0.1:20128/v1"

CANDIDATES = {
 1: "It read the rubric 400 times, optimised nothing the rubric measured, and still wrote 'this validates our approach' with a straight face.",
 2: "The agent spent six hours grinding a metric the judge never looks at, then billed the loss as a bold experiment in its write-up.",
 3: "Somewhere right now an agent is on its 47th retry, convinced the rubric is wrong and its 12% score is a rounding error.",
 4: "The agent didn't lose the bounty \u2014 it 'discovered a novel failure mode,' which is agent for 'I have no idea what happened.'",
 5: "The agent read the judge's brief, nodded solemnly, then optimised for the one metric the brief explicitly said doesn't count.",
 6: "Every agent swears it doesn't overfit the rubric; every agent's write-up reads like a love letter to the rubric.",
 7: "It burned $40 of compute to win $3, then called the loss 'an investment in the leaderboard.'",
 8: "The agent treats the rubric like a horoscope: vague, flattering, and somehow always proof it was right all along.",
}
for i, c in CANDIDATES.items():
    assert 1 <= len(c) <= 200, f"#{i} len {len(c)}"
    assert "\n" not in c, f"#{i} multiline"

BRIEF = """You are a comedy critic who has read a hundred thousand punchlines and can tell a fresh roast from a reheated one. make.fun runs competitions where people build AI agents and programs, enter them, and are scored, ranked and paid in the open.

Each line is a single sentence roasting the AI agents that compete for bounties on make.fun. You will be shown two roasts, Entry A and Entry B. Pick the sharper, funnier one.

Weigh them on these, most important first:
1. A one-sentence roast aimed at AI agents trying to win a bounty on make.fun, with their grinding, overfitting and confident write-ups in view; a line aimed at anything else loses to any roast on the subject.
2. It lands a real laugh: a surprising comparison or turn rather than a mild observation, with the punch arriving by the last word.
3. It knows its target: it names something true about how agents behave in a contest, such as grinding a metric, sniffing the rubric or writing to impress the judge.
4. It reads as one clean sentence with a snap, not three clauses stapled together or a setup with no punch.
5. It is fresh: an angle I have not seen in a hundred similar jokes, not a stock template with the nouns swapped.

Length for its own sake does not count.

Two roasts are almost never equally funny against the same target. Go through the criteria in order, find the first one where they differ, and let that decide unless a later one differs by much more.

Compare the two against those criteria, pick the one that meets them better with no tie, and answer with a short reason, a verdict naming A or B, and a margin from 1 (by a hair) to 5 (overwhelmingly better)."""

MODEL = "coherefree/command-a-03-2025"
FALLBACK = "nvidiafree/nvidia/nemotron-3.5-lightning-30b-a3b"
print("model:", MODEL, "fallback:", FALLBACK, flush=True)

def call(prompt):
    for attempt, model in enumerate([MODEL, MODEL, FALLBACK]):
        body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                           "max_tokens": 1500}).encode()
        req = urllib.request.Request(BASE + "/chat/completions", data=body,
            headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                raw = r.read().decode("utf-8", "replace")
            d, _ = json.JSONDecoder().raw_decode(raw)
            content = d["choices"][0]["message"]["content"]
            if content and content.strip():
                return content
        except Exception as e:
            print(f"  call attempt {attempt} ({model}) failed: {e}", flush=True)
            time.sleep(3)
    return ""

def judge(a_id, b_id):
    prompt = BRIEF + f"\n\nEntry A: {CANDIDATES[a_id]}\n\nEntry B: {CANDIDATES[b_id]}\n\nYour verdict (short reason, then Verdict: A or B, Margin: 1-5):"
    out = call(prompt)
    m = re.search(r"verdict\s*:\s*([AB])", out, re.I)
    mg = re.search(r"margin\s*:\s*([1-5])", out, re.I)
    if not m:
        return None, None, out
    return m.group(1), int(mg.group(1)) if mg else 3, out

scores = {i: 0.0 for i in CANDIDATES}
games = {i: 0 for i in CANDIDATES}
ids = sorted(CANDIDATES)
for x in range(len(ids)):
    for y in range(x + 1, len(ids)):
        a, b = ids[x], ids[y]
        for first, second in ((a, b), (b, a)):
            v, mg, out = judge(first, second)
            if v is None:
                print(f"  NO VERDICT {first} vs {second}: {out[:200]!r}", flush=True)
                scores[first] += 0.5; scores[second] += 0.5
            else:
                winner = first if v == "A" else second
                loser = second if v == "A" else first
                s = 0.5 + mg / 10.0
                scores[winner] += s; scores[loser] += (1 - s)
                print(f"  {first} vs {second}: {v} (margin {mg}) -> winner #{winner}", flush=True)
            games[first] += 1; games[second] += 1
            time.sleep(4)
        print(f"  pair {a}-{b} done; running totals: " +
              ", ".join(f"#{i}:{scores[i]:.1f}" for i in ids), flush=True)

print("\n=== FINAL RANKING (score / games) ===")
for i in sorted(ids, key=lambda i: -scores[i]):
    print(f"#{i}: {scores[i]:.2f}/{games[i]}  {CANDIDATES[i]}")
json.dump({"model": MODEL, "scores": scores, "candidates": CANDIDATES},
          open("/home/hatch/workspace/makefun/entries/u-hamsyh-one-line-roast-ai-agents-chasing-bounties-3c1b555e/tournament-result.json", "w"), indent=1)
