# Dive deep: the secret behind each skill

*Understand* says what the trick is. This part goes behind the curtain: why it is possible, and what you would get without it. Take each skill or function in turn. For a family of commands, one entry per command that works by a different secret, not one per name.

## Find the secret

1. **Say what the user sees.** The effect that makes people ask "how does it do that?"
2. **Take the magic away.** Open the file that is loaded when it runs and everything it calls. Strike out what any AI does unasked: read the request, write good text, be careful. What is left?
3. **Test the remainder.** For each rule or script, ask: if this one line were gone, would the effect go too? The two or three where the answer is yes are the secret. A long file has mostly packaging.
4. **Name the lever.** Not "it uses a structured approach" but the cause: "The AI may write to only one file, so it cannot start coding early." Usual levers: a forbidden shortcut, a forced order, a question asked before work, a file that outlives the chat, a fresh agent that has not seen the answer, a script that decides instead of the AI, ready-made examples or data, a small context.
5. **Be honest about the size.** `real` is `more` (code, files or data that a chat does not have), `prompt` (you could paste the same words) or `less` (the README promises more than the code does: say what is missing).

## Fields

`dive` has `secret` (40 words: the one idea behind the whole project), `skills`, `plain` and its own `cites` for that idea.

| Field | Holds | Most words |
|---|---|---|
| `id`, `name`, `fn` | `fn` is the function on the map, when *Understand* is on the page | |
| `by` | What does the work: `words`, `code`, `file`, `agent`, `data`; the most important first | |
| `real` | `more`, `prompt`, `less` | |
| `looks` | The effect, as the user sees it | 25 |
| `secret` | The cause, in one or two sentences | 40 |
| `steps` | 2 to 5: `act` (what really happens), `cites`, and `quote` | 20 |
| `quote` | The exact words or code that do it, copied from the cited lines. The build compares them. At least one per skill, and only the part that matters | 15 |
| `request`, `diff` | One real request, then 2 to 4 rows: `point` (5), `without`, `with` (18 each) | 20 |
| `evidence` | What `diff` rests on: `measured` or `reported` (needs a link in `cites`), `source` (what the files prescribe) or `reasoned`. A number from a test of the whole project belongs in `fails` or `self`, with its link in `cites`, not in `diff` | |
| `fails` | When it does not work, and what you see then | 24 |
| `self` | How to get the same effect without the project, or why you cannot | 30 |
| `cites` | The lines behind `secret`, `diff`, `fails` and `self` | |

`plain` lists each function that has no secret: `name`, `fn`, `because` ("Only copies the file"), `cites`. An honest short list is better than an invented secret. Every function on the map needs one or the other. All of `dive` stays under 3,500 words.

`without` describes the same AI, asked in plain words. It is not stupid: never let it fail at something it does well. Without a test, write what the files prescribe and what nothing then guarantees, not a result you imagine.

## Example

```json
"dive": {
 "secret": "It never lets the baker taste their own bread. A second baker who has not seen the recipe judges it.",
 "skills": [{"id": "taste", "fn": "taste", "name": "taste", "by": ["agent", "words"], "real": "more",
  "looks": "It finds faults in bread that the baker just called perfect.",
  "secret": "The taster starts in an empty chat. It gets the bread but not the recipe, so it cannot excuse a fault as intended.",
  "steps": [{"act": "The script opens a new agent with the bread alone.", "quote": "spawn('taster', { context: [] })", "cites": ["src/taste.js:14-20"]},
            {"act": "The taster must name three faults before it may praise.", "quote": "List three faults first.", "cites": ["agents/taster.md:9"]}],
  "request": "Is this rye loaf ready to sell?",
  "diff": [{"point": "Who judges", "without": "The AI that baked it, in the same chat.", "with": "A new agent that has not seen the recipe."},
           {"point": "First answer", "without": "Whatever the AI thinks first.", "with": "Three faults, because the file asks for them first."}],
  "evidence": "source", "fails": "With a loaf that has no faults it still names three.",
  "self": "Open a new chat, paste only the result, and ask for three faults.", "cites": ["agents/taster.md:1-12"]}],
 "plain": [{"name": "slice", "fn": "slice", "because": "Runs one cutting command."}]
}
```
