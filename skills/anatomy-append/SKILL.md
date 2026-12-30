---
name: anatomy-append
description: Add a part that is still missing to a finished project-anatomy page - Understand (what it does and in what order), Dive deep (the secret behind each skill, with it and without it) or Compare and choose (similar tools, tests, which one fits). Asks which missing part the user wants, and researches only that. Use for "/anatomy-append owner/repo", "add dive deep to this page", "now compare it too", "I want the parts I skipped". Not for a first page or a correction - that is anatomy-init. Not for a single question - that is anatomy-grill.
argument-hint: <owner/repo> [understand | dive | compare]
---

# Anatomy append

The user chose some parts of a page at the start and now wants more. Add those and leave the rest as it is.

The page, its rules, its fields and its build belong to the `anatomy-init` skill, in the folder next to this one. "Step" below means a step of its SKILL.md.

## 1. See what is there

`<library>` is the folder that `python3 <anatomy-init folder>/build.py --folder` prints.

`python3 <anatomy-init folder>/build.py --parts "<library>/projects/<owner>-<repo>.json"` lists the parts on the page and those that can be added.

- No folder chosen yet, or no such file: say so and offer a normal analysis with `anatomy-init`.
- Nothing left to add: say so. For a question or a doubt there is `anatomy-grill`, for a new version or a correction `anatomy-redo`.

## 2. Ask which part

If the request does not name one, ask with a multiple-choice question that allows several answers. Offer **only the missing parts**, each with the question it answers (the table under "Ask first" in `anatomy-init`). Wait for the answer. If the request names a part that is already there, say so and ask whether they meant a redo.

## 3. Get the same version

Copy the JSON to a scratch folder twice: `before.json` stays untouched, `data.json` gets the new part. Fetch the project at the commit under `repos`, as in step 2 of `anatomy-redo`, so that old citations still fit. The old citations into rivals need those clones too. Do not move to a newer version here. If the project has changed since, say so at the end.

## 4. Research only that part

One `anatomy-researcher` per project, and for `compare` one `anatomy-web`, as under "Who does what" in `anatomy-init`, with the steps of that part: `understand` steps 2 to 6, `dive` its `reference/dive.md`, `compare` step 7. It reads `data.json` first and uses what is already proven there, such as the functions, their files and the words. It does not check or rewrite the other parts.

Join the new part to the page:

- add the part to `parts`;
- `dive` with `understand`: give each skill the `fn` of its function;
- `understand` added to `dive`: set `fn` on the skills that are there;
- `compare` with `understand`: give each pick its `goal`. `understand` added to `compare`: add `goal` to the picks that are there;
- if the new part contradicts an old one, open the source. Correct the old text only when the source proves it wrong, and tell the user.

## 5. Check only what is new

Follow `anatomy-init/reference/check.md`, and print every list with `--since before.json`. In `verified`, `claims` becomes the number for the whole page: the old ones were checked before, the new ones now. Add new findings to `fixed` and `open`, and keep the earlier ones.

Add to `history`: `date`, `asked` ("Add Dive deep."), `did` (what was added in one sentence).

## 6. Build and show

Build as in step 8, without `--draft`, with a `--repo` for every clone. Open the new screen on a wide and a narrow window. Then delete the clones with `build.py --drop <clone> …`, also when the work stops early. Reply in at most four sentences: what was added, the most surprising thing in it, what stays unknown, and the page.
