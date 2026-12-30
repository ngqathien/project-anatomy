---
name: anatomy-redo
description: Correct a finished project-anatomy page or bring it to a new version of the project, checking every point against the source first. Use for "/anatomy-redo owner/repo", "analyse again", "redo", "this is missing on the page", "this is wrong", "the project has a new version". Not for a first page - that is anatomy-init. Not for adding a whole part such as Dive deep or Compare - that is anatomy-append. Not for a question - that is anatomy-grill.
argument-hint: <owner/repo> [what to improve]
---

# Anatomy redo

The page, its rules, its fields and its build belong to the `anatomy-init` skill, in the folder next to this one. "Step" below means a step of its SKILL.md. `<library>` is the folder that `python3 <anatomy-init folder>/build.py --folder` prints.

The request may hold `Reason`, `Part` and `Change` lines from the page's "Ask or improve" form, or free words. `Part` is "Tab: name", with the names shown on the page. If it says nothing about what to improve, ask one question.

1. **Start from what exists.** Copy `<library>/projects/<owner-repo>.json` to a scratch folder as `data.json`. If no folder is chosen yet or the file is missing, do a normal anatomy with `anatomy-init` and the request as the focus.
2. **Get the same versions.** `repos` in that file gives each clone's folder name, `url` and `commit`. Get each with `build.py --fetch '<url>' <temp folder>/<folder name> --commit <commit>`, as in step 1 of `anatomy-init`, so citations still fit. Never use `git clone`. Move the subject to its newest commit only for a new version, or when the point needs it; then run the same `--fetch` into the same folder without `--commit`: it prints the files that changed. Recheck every function and situation whose cited files changed, add new items from `--list`, and update `meta`.
3. **Check the request against the source first.** The user can be wrong, and so can the page. If the source does not support a point, leave the page as it is there and say why, with the `path:line`.
4. **Find the cause.** Ask why the first pass missed it, and look for the same mistake elsewhere. Leave the rest as it was. Keep `notes`: they belong to the user. If the source now contradicts one, tell the user instead of deleting it.
5. **Keep the parts.** `parts` says what the user chose. Do not add one here: that is `anatomy-append`.
6. **Record it** in `history`: `{"date": "2 January 2027", "asked": "the request in one sentence", "did": "what changed, or why nothing did"}`.
7. **Test and build** as in steps 8 to 10 of `anatomy-init`. Print every list with `--since <the copy you started from>`, so that the agents get only what you changed or added. The build keeps the earlier data as `<owner-repo>.before.json`.
8. **Clean up.** Delete the clones with `build.py --drop <clone> …`, also when the work stops early.

Reply with what changed, what did not and why, and where else the mistake was found. If a weak instruction in this skill caused it, name it and offer to improve it; do not change the skill unasked.
