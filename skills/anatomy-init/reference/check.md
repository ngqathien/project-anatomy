# The checking agents

All work from a list that `build.py` prints, never from the repo as a whole. Facts first, wording second. None gets your notes or your opinion of the page.

Their definitions stand in this skill's `agents` folder, with only the tools they need, so that a run does not pay for loading the rest. Claude Code finds them in `~/.claude/agents/`. If a type is unknown there, ask the user to run `install.sh` again and open a new session. Do not start a general agent instead without asking: it would have a shell, the web and the user's accounts while it reads text by strangers.

Keep the verifier on the model of the session. In a test with ten known mistakes it found nine there, and two on an older model.

## 1. Verifier: does the source say this?

```bash
python3 build.py --claims data.json --repo <subject> --repo <rival> … > claims.txt
```

The list groups the claims by source and prints the cited lines above them, read by the script from the clone. For a page that gets a new part or a correction, add `--since <earlier data.json>`: only new and changed claims are listed.

More than 300 claims: start two verifiers at the same time, one for the dive and one for the rest. Save a copy of `data.json` with an empty `dive`. `--claims <copy>` prints the rest, and `--claims data.json --since <copy>` prints the dive.

Start the agent `anatomy-verifier` with the paths of the claims list, `data.json`, the clones and `checks.json`. Its brief is [agents/anatomy-verifier.md](../agents/anatomy-verifier.md).

### Claims that rest on the web

```bash
python3 build.py --claims data.json --web > web.txt
```

It ends with "0 claims in this list": skip this. Otherwise start a **new** `anatomy-web` agent with the job "Check" and put the text of `web.txt` in the message, because it cannot open files. Never add source code or a path of the user's computer. `--since` works here too. A claim that rests on code and web is in both lists.

### Settle the findings

**Then you** look at each finding in the source, because both agents can be wrong too. A claim in both lists is wrong if either says so, and unproven only if neither could prove its side. Correct what is wrong and search `data.json` for the same mistake elsewhere. Give what is unproven a better source, or reword or remove it. If you changed anything, print the list again with `--since` and send it to the same agent. Ask whether you removed something true and important: a cut can turn a balanced table into a one-sided one.

Record `verified`: `by`, `claims` (the last number of either list: all claims on the page), `fixed` (each wrong claim in one sentence), `open` (what nobody could confirm).

**What this check cannot see:** a fact that the page should have and lacks. That stays the research agent's duty, through the fixed searches of step 7 and the coverage list.

## 2. Wording agent: can a newcomer picture it?

```bash
python3 build.py --wording data.json > wording.txt
```

One line per sentence: its place, the most words it may have, the text. Use `--since` here too. No sources, clone or web, so that it cannot change a fact.

Start the agent `anatomy-wording` with the paths of `wording.txt` and `changes.json`. Its brief is [agents/anatomy-wording.md](../agents/anatomy-wording.md).

**Then you** run `build.py --reword data.json changes.json`. It puts the sentences in, refuses changed facts, and prints each change in which a word such as "not", "only" or "may" came or went: read those. If a fact is missing, look it up, add it with its source, and send it to the verifier.

Record `reader`: `by`, `fixed`, `open`.
