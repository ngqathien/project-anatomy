# data.json

`build.py` checks all of this and lists every problem. Limits are ceilings, not targets.

| Most words | Fields |
|---|---|
| 3 to 6 | `label` 3, `suits` 5, `lost` 6 |
| 8 to 16 | `text` `cond` `for` `measure` `reading` 8, `want` 10, each pro or con 14, `do` `tip` 16 |
| 20 to 25 | `when` `skip` `here` `detail` 20, `does` `means` 22, `unless` `how` `why` 24, `what` `about` 25 |
| 30 to 45 | `subject_how` `because` `note` 30, `agent` `verdict` 32, `limits` 45 |

The page stays under 5,800 words, without `words`, `research` and the dive. The dive has its own fields and limits: [dive.md](dive.md). The build also rejects filler words and a sentence that appears twice.

## Parts and sources
- `parts`: what the user chose, from `understand`, `dive`, `compare`. Leave out every field of the others.
  - `understand`: `kind`, `functions`, `stages`, `links`, `before`, `situations`, `defaults`, `prompt`, `coverage`
  - `dive`: `dive`
  - `compare`: `tools`, `compare`, `results`, `skipped_tools`, `research`, `choose`. Without `understand`, a pick needs no `goal`.
  - Always: `title`, `subject`, `type`, `tags`, `verdict`, `meta`, `words`, `limits`
- `cites` may stand on any object: a stage, a link, a tool, a row of `prompt`. The verifier gets the lines of the nearest one, so put it where the statement is, and cite `path:12-20` rather than a whole file.

## Page
- `type`: a key of `types.json`. `kind`: `starts` (who starts it), `skips` (can the AI skip it), `stays` (what is left afterwards), 16 words each.
- `notes`: written by the `anatomy-grill` skill only. Keep them in a redo.
- `tags`: 1 to 4 main purposes, from `TAGS` in `build.py`. Add a word there only when none fits.
- `words`: every term a newcomer may not know, in one plain sentence. The page makes them clickable.
- `coverage`: `in` names a function or situation, `out` says why it is not on the page. `item` is a file, a pattern, or `cli:` / `code:` for things that are not files.
- `subject` is the project's full name as its README heading writes it, not a short form or its command: "Bakery Planning Kit", not "bakery". `title` is "Anatomy of <subject>". Sentences may use a short form after that.
- `cites`: `path:12` or `path:12-20` in the subject, `folder::path:12` in a rival, or a web link.

## Functions
- `role`: `main` (the normal path needs it), `optional` (installed, may be skipped; needs `skip`), `addon` (needs `install`). A built-in function that connects to nothing gets `"alone": true`.
- `name` at most 20 characters, `sub` 22. A family shows its shared part and size: "/bakery-fix-* (3)".
- `run`: what to type and `in` where. Not needed when `auto` says what starts it. List every command of a family; with more than one, `for` says what each does.
- `reads`, `leaves`: files. What arrives over an arrow belongs in `reads`.
- `tips`: `tip` is what to do, `why` is what it changes. Without `cites` the page calls it your own advice. Skip what is true of any tool ("review the result").
- `if_bad`: `do`, and `to` with the functions to go back to; each needs a link. Forgetting an earlier step is not a way back.
- `actors`: 2 to 5. `kind` is who is in control: `you`, `model` (asked to, might not), `code` (always happens), `file` (never acts).
- `steps`: the first comes from the person, or `auto` says what starts it. The same `from` and `to` means it works alone. `cond` marks "only if" and "up to 3 times". `detail` says why it matters or goes wrong, without repeating `text`.

## Map
- `stages`: one row each, in order of use, best with 1 or 2 functions. `what` says what the stage is for.
- `links`: `label` names what is passed on ("order.json"), at most 20 characters.

## Situations
- `status`: `yes`, `partial` (by hand or undocumented) or `none`. The last two need a `note` with what you searched. `avoid` needs no routes.
- A route has at most 9 steps. Shared preparation goes in `before` once. Give a step its own `in` and `run` when it differs from its function's.
- `defaults` needs one entry with id `permissions`, even to say that nothing runs without asking.

## Comparison
- `tools` starts with the subject and ends with the type's `none`. `cells` follow that order without the subject.
- `evidence`: `measured` or `reported` (need a link), `source` (needs a file), `reasoned` (your judgment), `none` (only with `unknown`).
- `results`: one entry per test: `name`, `url`, `about` (who, when, sample, margin) and `rows`. Each row has `measure` with its unit, `values` in the order of `tools` (`null` if not tested) and `reading`, what it tells a newcomer. Every `measured` cell cites one of these tests; its `how` says who came out ahead, without repeating the table.
- `different` needs `suits`: who prefers the other tool, to finish "Suits …". If you cannot say who, it is `similar`.
- `unless` appears under "When <tool> is not the better choice" or "When this is not a problem", and in `choose` under "Choose something else if". Write a situation that fits: "You already keep good notes."
- `choose`: at least two groups (`case`, optional `note`, `picks`), each with at least two picks from small to large. A pick needs `when`, `signs` (finishes "This is you if"), `use`, `because`, `unless`, `steps` (`do`, and `in` with `run`), `goal` (the situation that shows the same work with the subject), and `cites` for the steps unless it is the last tool.
- `based_on` names compared features. At least one must show an advantage, and none may contradict the pick.
- `research`: all searches from step 7, and every source opened. Each link cited in `compare` must be a source with `used: true`.
- `verified`: `by`, `claims` (all claims on the page, the last number `--claims` prints), `fixed`, and `open` for what nobody could confirm.
- `reader`: `by`, `fixed`, and `open` for what the project itself leaves unanswered.

## Example

```json
{
 "parts": ["understand", "compare"], "title": "Anatomy of Bakery", "subject": "Bakery", "tags": ["Plan work", "Automate work"],
 "verdict": "One sentence: what it is, and what it gives you that a prompt does not.",
 "type": "workflow", "kind": {"starts": "…", "skips": "…", "stays": "…"},
 "meta": {"repo": "acme/bakery", "url": "https://github.com/acme/bakery", "commit": "abc1234", "date": "1 May 2026"},
 "functions": {
  "mix": {"name": "mix", "sub": "/bakery-mix", "role": "main", "does": "…", "when": "…", "skip": "…",
   "run": [{"in": "agent chat", "run": "/bakery-mix rye bread, no yeast"}], "if_bad": {"do": "Fix the recipe, then mix again.", "to": ["plan"]},
   "tips": [{"tip": "Name what to leave out", "why": "Mix fills every gap with its own default.", "cites": ["commands/mix.md:20"]}],
   "reads": ["recipe.md"], "leaves": ["dough.json"], "cites": ["commands/mix.md:4"],
   "actors": [{"id": "you", "name": "You", "kind": "you"}, {"id": "ai", "name": "AI agent", "kind": "model"}, {"id": "recipe", "name": "recipe.md", "kind": "file"}],
   "steps": [{"from": "you", "to": "ai", "text": "names the bread", "detail": "…", "cites": []},
             {"from": "ai", "to": "recipe", "text": "reads the recipe", "cond": "if one exists", "detail": "…", "cites": ["commands/mix.md:12"]}]}
 },
 "stages": [{"id": "prepare", "name": "Prepare", "what": "…", "functions": ["mix"]}],
 "links": [{"from": "mix", "to": "bake", "label": "dough.json", "what": "…"}],
 "before": {"save": {"name": "save your work", "do": "Copy the recipe folder, so you can go back.", "in": "terminal", "run": "cp -r recipes recipes-old"}},
 "defaults": [{"id": "permissions", "name": "The AI may use the oven", "what": "It turns the oven on without asking.", "do": "Set ask_first in bakery.json.", "fns": ["mix"], "cites": ["src/oven.py:8"]}],
 "situations": [{"id": "change", "before": ["save"], "want": "Change a recipe I already baked", "status": "partial", "note": "…", "cites": [],
   "routes": [{"name": "Edit the old recipe", "when": "…", "steps": [{"do": "Edit recipe.md yourself"}, {"fn": "mix", "do": "Mix again", "in": "agent chat", "run": "/bakery-mix use the edited recipe"}]}]}],
 "words": [{"word": "proofing", "also": ["proof"], "means": "Letting dough rest so it rises."}],
 "prompt": [{"layer": "Memory", "here": "…", "lost": "Yes"}],
 "tools": [{"name": "Bakery", "pros": ["…"], "cons": ["…"], "agent": "…"}, {"name": "Rival", "…": "…"}, {"name": "No tool", "…": "…"}],
 "compare": [{"feature": "Remembers past bakes", "subject_how": "…",
   "cells": [{"v": "better", "how": "…", "why": "…", "unless": "…", "evidence": "source", "cites": ["rival-folder::src/a.ts:12"]}, {"v": "different", "suits": "people who bake daily", "…": "…"}]}],
 "skipped_tools": [{"name": "Other Rival", "because": "It only makes cakes."}],
 "research": {"date": "2 May 2026", "searches": ["Bakery alternatives", "Bakery vs Rival", "Bakery benchmark", "Bakery study", "Bakery problems"],
   "sources": [{"title": "Two bread tools timed", "url": "https://example.com/bread", "used": true, "note": "20 loaves, version 1.2, written by a user."},
               {"title": "Why Rival wins", "url": "https://example.com/rival", "used": false, "note": "Written by Rival's maker, with no data."}]},
 "choose": [{"case": "Start a new bakery", "note": "No test covers this, so it is our reasoning.", "picks": [
   {"when": "Large: many shops", "signs": "Several people bake the same recipes.", "use": "Rival", "because": "…", "unless": "…", "based_on": ["Remembers past bakes"], "goal": "start", "cites": ["rival-folder::README.md:10"],
    "steps": [{"do": "Install it", "in": "terminal", "run": "npx rival init"}, {"do": "Read the plan and correct it"}]}, {"when": "Small: one oven", "…": "…"}]}],
 "coverage": [{"item": "commands/mix.md", "in": "mix"}, {"item": "docs/how-to/change.md", "in": "change"}, {"item": "examples/*/commands/*.md", "out": "Samples, not features"}],
 "verified": {"by": "separate agent", "claims": 212, "fixed": ["…"], "open": ["…"]},
 "reader": {"by": "wording agent", "fixed": ["…"], "open": ["…"]},
 "limits": "What was not run or checked."
}
```
