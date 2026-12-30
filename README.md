# Project Anatomy

![Claude Code skill](https://img.shields.io/badge/Claude_Code-skill-b3202a?style=flat) ![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-1c4f9c?style=flat) ![No dependencies](https://img.shields.io/badge/dependencies-none-555?style=flat)

Project Anatomy takes a GitHub project apart and explains it as one interactive page, so that someone who has never seen the project knows what it does, how it works and whether to use it. It is made for AI projects: skills, workflow kits, background plugins and agent platforms. I built it for my own use.

```text
/anatomy-init https://github.com/owner/repo
```

![The page of a project: goals at the top, a map of its commands, and an explanation beside it](images/understand.png)

A README tells you what a project promises. Project Anatomy reads the code and puts the file and line beside what it says. Other agents then check those statements against the source.

It only reads projects. It downloads their text files, never installs or runs them, and deletes them afterwards.

## What you get

You choose the parts before the work starts, and can add the others later.

### Understand: what can I do with it, and in what order?

Pick a goal and follow it through the map, or click a command to see each step, the files it touches and what to do when it fails. The picture above shows this part.

### Dive deep: what is the secret behind each skill?

What makes each skill work, with the lines that do it. Each one gets a plain verdict: more than a prompt, a prompt can do this too, or less than it sounds.

![Dive deep: a list of skills with verdicts, and the secret behind one of them step by step](images/dive-deep.png)

### Compare and choose: which one fits me?

Two to four similar tools and the option of using no tool at all, judged on the same questions. Published tests are shown with their numbers and their limits. "Not known" stays "Not known".

![Compare: a table with a verdict for each tool and feature](images/compare.png)

Then a recommendation by task and size, with the first steps and the reason to choose something else.

![Choose: a recommendation for each kind of task](images/choose.png)

### One library for all your projects

Every finished page joins a home page with filters by kind and purpose.

![The library: all analysed projects with filters](images/library.png)

Pages work on computers and phones, in light and dark. Each one is a single HTML file that you can open from disk or put on any web host.

## Installation

You need [Claude Code](https://claude.com/claude-code), `git` and Python 3.9 or newer, on macOS or Linux.

Download or clone this repository, then run this inside its folder:

```bash
./install.sh
```

It links four skills into `~/.claude/skills` and four agents into `~/.claude/agents`. If something with the same name is already there, it changes nothing and tells you. Keep the folder where it is, because the links point to it.

To uninstall, delete those eight links. Your pages stay.

After an update, run `./install.sh` again. It adds only the links that are missing.

## Usage

| Command | What it does |
|---|---|
| `/anatomy-init <github-url>` | Builds the first page of a project |
| `/anatomy-append <owner/repo>` | Adds a part you skipped at the start |
| `/anatomy-grill <owner/repo>` | Answers your questions from the finished page, asks before it opens the source, and adds to the page only if you agree |
| `/anatomy-redo <owner/repo>` | Corrects a page, or updates it to a new version of the project |

Or ask in plain language:

```text
How does this repo work, and what makes it special? {project link}
```

The first time, it asks which folder your pages should go to and remembers the answer. To change it later, say so in plain language.

You do not have to remember the commands. The **Ask or improve** button on each page writes the right one for you to copy.

## How it works

```mermaid
flowchart TB
  A[GitHub project] --> B[Research agent]
  W[Web agent] -->|tests and similar tools| B
  B -->|statements with sources| C[Verifier]
  C -->|corrections| D[Wording agent]
  D -->|clearer sentences| E[build.py]
  E --> F[Page and library]
```

1. The **research agent** reads the source. For each statement it records what it is about, where it comes from and the wording.
2. The **web agent** finds tests and similar tools. A new one later checks the statements that rest on web pages.
3. The **verifier** gets the statements with their source lines and looks for mistakes.
4. The **wording agent** sees only the sentences and rewrites what a newcomer cannot picture. A script rejects its change if a number, command or source differs.
5. **`build.py`** joins the result with the page template. It stops if a command of the project is missing, a cited line does not exist, or nobody verified the page.

## Security

A repo or web page can hide text that tries to give an AI orders (prompt injection). Project Anatomy limits what such text can reach:

- No agent has both your files and the web, and none has a shell or your connected accounts.
- Only the text files of a project are downloaded, and none can be run by a double click or by name. Pictures, programs and archives stay on the server, except files without an ending: their content is checked first, and they are not unpacked if they are not text. Everything is deleted when the page is finished.
- Links inside a repo are left out, so they cannot lead to your files. Git settings that come with a local folder cannot start programs through `build.py`.
- User names and tokens are removed from web addresses before they are saved.

This lowers the risk and does not remove it. The main session still runs commands and reads what the agents report, so do not approve a command you do not understand.

## Limits

- **The verifier finds wrong statements, not missing ones.** If research overlooks something, the page may lack it.
- **It takes time and tokens.** A page with all parts of a larger project can use several million agent tokens, most of them cached. Fewer parts cost less.
- **Questions are cheap, but not proof.** `/anatomy-grill` searches the saved data on your computer and reads only the parts that match. If you doubt an answer, ask it to check the source.
- **Pages describe one version.** The commit is shown at the top. Use `/anatomy-redo` when the project moves on.
- **Pages are in English** and load their fonts from Google Fonts. Without internet they use the fonts of your computer.

The projects in the screenshots are invented. They only show what a page looks like.

## Project structure

```text
install.sh                  links the skills and agents
skills/
  anatomy-init/             the main skill
    SKILL.md, reference/    the steps the agents follow
    agents/                 the four agents and their tools
    types.json              kinds of project and what to ask about each
    build.py                checks the data and builds the pages
    template.html           the project page
    library.html            the home page
    DESIGN.md, PRODUCT.md   rules for the look
  anatomy-append/
  anatomy-grill/
  anatomy-redo/
```

After a change, run the test:

```bash
python3 skills/anatomy-init/build.py --selftest
```

## License

[MIT](LICENSE)
