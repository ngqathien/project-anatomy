# Types of project

`types.json` holds what changes with the type: the name and plain meaning shown at the top of the page, the questions behind the six situations, what the map shows, what the project is compared with, what to measure and how to group `choose`. One template serves all types, so a fix reaches every page.

## Pick the type

Judge by what the installer puts in place and by who starts it, not by what the README calls it.

| Type | It is this when |
|---|---|
| `workflow` | A person runs commands in an order, and files pass from one to the next |
| `skill` | The product is instructions that the AI reads. It may bring scripts or hooks, but the instructions do the work |
| `plugin` | Code starts by itself, or answers tool calls, while the agent works |
| `platform` | Many agents, tools and services under one name; people use a part of it |

A project that fits two: take the one a new user meets first, and explain the other in `kind`. Ask the user only when the source leaves it open.

## When none fits

Do not bend a type to fit: empty boxes invite invented answers. Tell the user, and with their consent add a type:

1. Copy the closest entry in `types.json` and rewrite every field for a newcomer.
2. If `build.py` asks for something that makes no sense for the type, such as a command to type in a library, change that check and its selftest. Never fill it with something made up.
3. If the page says something untrue for the type, move that text from `template.html` into `types.json`.
4. Try it on one real project before calling it done, and rebuild one page of another type to see that it did not change.
