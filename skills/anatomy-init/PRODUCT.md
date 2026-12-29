# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
People who meet an unfamiliar GitHub project, Claude skill or agent and must understand it well enough to use it or reject it. They read on a computer and on a phone equally. Pages may be deployed publicly, so a reader may arrive with no context. The skill itself will be shared on GitHub.

## Product Purpose
Take a repository apart and explain it as an interactive page: what you can do with it, how its functions connect, what happens inside each one, the secret that makes it work, what it adds over a normal prompt, and how it compares. Success: a reader who has never seen the project can say what to type, in what order, and whether to use it.

## Positioning
Every statement is traced to a line in the source, and the build refuses a page that leaves a command out or contradicts its own comparison.

## Operating Context
An agent writes `data.json`; `build.py` checks it and joins it with `template.html`. Each finished page also enters a library, `library.html`, that lists every project with tags and filters.

## Capabilities and Constraints
- One HTML file per page, no build step, works from disk or any static host.
- Four screens: Understand, Dive deep, Compare, Choose. The user picks the parts before the work starts; a missing part can be added later. One more view writes a request: a question, the reader's own numbers, or an improvement.
- Each project has a type, which sets the questions, the comparison and some wording. One template serves all types.
- The map reads top to bottom in rows by stage, with the explanation beside it.
- Step marks: filled is main, dashed border is optional, "+" is an add-on. Solid arrow is passed on, dashed arrow goes back to fix a problem.
- Light and dark themes with a switch.
- On a small screen the page never scrolls by itself.
- Page language is English.

## Product Principles
- Concise and complete: every sentence adds a fact, none repeats or pads.
- The map comes first; everything else explains it.
- Say what is missing or unproven.
- Never look machine-made.

## Accessibility & Inclusion
Text contrast of at least 4.5:1 in every button state, 44px touch targets, keyboard use, reduced motion.
