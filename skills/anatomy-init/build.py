#!/usr/bin/env python3
"""Check data.json against the cloned repos and join it with template.html.

usage: build.py --fetch URL DIR [--commit SHA]                  download only the text files of a project; again with an earlier DIR, move it and print what changed
       build.py --drop DIR ...                                  delete folders that --fetch made, and no others
       build.py --list DIR                                      print what the page must account for
       build.py DATA.json OUT.html --repo DIR [--repo RIVAL_DIR ...] [--draft]
       build.py --parts DATA.json                               print which parts the page has, and which can be added
       build.py --claims DATA.json --repo DIR ... [--since OLD.json]   what the verifier checks: each claim under the source lines that should prove it
       build.py --claims DATA.json --web [--since OLD.json]      what the web agent checks: the claims that need the web, without any source line
       build.py --wording DATA.json [--since OLD.json]           what the wording agent reads: the sentences, nothing else
       build.py --reword DATA.json CHANGES.json                 put its new sentences in, unless one changes a fact
       build.py --same-facts BEFORE.json AFTER.json              fail if rewording changed a number, command, citation or verdict
       build.py --ask OWNER/REPO "WORDS"                         print the few parts of a finished page that match, with their sources
       build.py --folder [DIR]                                  print the folder the user chose for finished pages, or save the choice
       build.py --selftest

A finished page is also added to the library in that folder, unless --library names another. Its index.html lists every project.

The first --repo is the subject. Anything wrong or missing stops the build, with every problem listed.
--draft skips only the check that two other agents have verified and tested the page.
"""
import argparse
import copy
import fnmatch
import html
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROLES = {"main", "optional", "addon"}
ACTORS = {"you", "model", "code", "file"}
VERDICTS = {"better", "worse", "different", "similar", "unknown"}
EVIDENCE = {"measured", "reported", "source", "reasoned", "none"}
PARTS = {"understand": "Understand", "dive": "Dive deep", "compare": "Compare and choose"}  # the user picks these before the work starts
# The fields of each part. A part that nobody asked for stays empty.
FIELDS = {"understand": {"kind": {}, "before": {}, "functions": {}, "stages": [], "links": [], "situations": [], "defaults": [], "prompt": [], "coverage": []},
          "dive": {"dive": {}}, "compare": {"tools": [], "compare": [], "results": [], "choose": [], "skipped_tools": [], "research": {}}}
MEANS = {"words", "code", "file", "agent", "data"}  # what makes a trick work
REAL = {"more", "prompt", "less"}  # more than a prompt, a prompt can do it too, less than it sounds
TYPES = json.loads(Path(__file__).with_name("types.json").read_text(encoding="utf-8"))  # how each kind of project is explained
NOTE_KINDS = {"answer", "measure", "pick"}
NOTE_PLACES = {"page", "prompt", "results", "compare", "tools", "choose", "dive"}
SITUATIONS = ("start", "adopt", "change", "fix", "undo", "avoid")
# Most words allowed per field, wherever the field appears.
WORDS = {"verdict": 32, "does": 22, "when": 20, "skip": 20, "want": 10, "note": 30, "text": 8, "detail": 20, "cond": 8, "do": 16,
         "what": 25, "measure": 8, "reading": 8, "about": 25, "label": 3, "means": 22, "here": 20, "lost": 6, "how": 24, "why": 24, "unless": 24, "subject_how": 30, "agent": 32,
         "starts": 16, "skips": 16, "stays": 16, "q": 25, "a": 60, "because": 30, "signs": 18, "suits": 5, "tip": 16, "for": 8, "limits": 45, "pros": 14, "cons": 14,
         "looks": 25, "secret": 40, "act": 20, "request": 20, "point": 5, "without": 18, "with": 18, "fails": 24, "self": 30}
QUOTE = 15  # most words copied from the project in one place
TOTAL = 5800  # all of the fields above together, without the dive
DIVE_TOTAL = 3500  # the reader sees one skill of it at a time
COMMAND_DIRS = {"commands", "agents", "prompts", "workflows", "hooks"}
# What a project is for. One shared list, so the library can filter by it. Add a word only when none fits.
TAGS = {"Plan work", "Write code", "Fix bugs", "Review code", "Test", "Design UI", "Research", "Write text", "Understand code", "Automate work", "Remember context", "Connect tools", "Work with data", "Run and deploy", "Security", "Make media"}
# Words that fill a sentence without adding a fact.
FILLER = re.compile(r"\b(in order to|it is (important|worth) (to note|noting)|note that|please note|basically|essentially|simply|very|really|actually|various|a variety of|powerful|seamless(ly)?|robust|leverag\w+|comprehensive|cutting-edge|allows? you to|helps? you to|as well as|due to the fact)\b", re.I)
GUIDE_NAMES = re.compile(r"quick-?start|getting-?started|upgrad|migrat|uninstall|troubleshoot|faq|cheat-?sheet", re.I)
GUIDE_DIRS = {"how-to", "howto", "how_to", "guides", "guide", "tutorials", "recipes", "usage"}
IGNORED = {"test", "tests", "__tests__", "fixtures", "node_modules", "vendor", ".github"}


# A downloaded folder can bring its own .git/config, and git starts programs named there. These settings win over it.
GIT = ["git", "-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}", "-c", "log.showSignature=false"]
GIT_ENV = {"GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}  # no command here needs a remote


def git(repo, *args):
    return subprocess.run([*GIT, "-C", str(repo), *args], capture_output=True, text=True, env={**os.environ, **GIT_ENV}).stdout.strip()


def public(url):
    """A web address without the user name and token that a remote may hold."""
    return re.sub(r"^(https?://)[^/]*@", r"\1", url, flags=re.I)


def inside(root, path):
    """The file or folder in the clone, or None if the path or a link in the repo leads out of it."""
    target = (Path(root) / path).resolve()
    return target if Path(root).resolve() in [target, *target.parents] and target.exists() else None


# Files worth reading. Everything else stays on the server. A file without an ending is often a script, so its content decides.
TEXT = set("""md mdx mdc markdown txt rst adoc org json jsonc json5 jsonl ndjson yml yaml toml ini cfg conf env properties lock xml csv tsv sql graphql gql proto prisma
    py pyi ipynb js mjs cjs jsx ts mts cts tsx vue svelte astro html htm css scss sass less sh bash zsh fish ps1 psm1 bat cmd rb php pl pm lua r jl go rs c h cc cpp cxx hpp hh m mm
    swift kt kts java scala groovy gradle cs fs vb dart ex exs erl hs ml clj cljs elm zig nim nix tf hcl cue rego el vim awk sed tmpl tpl hbs ejs j2 jinja njk liquid mustache
    example sample template dist gitignore dockerfile makefile mk cmake just feature patch diff""".split())
BIG = 1_000_000  # bytes: a longer text file is generated, not written to be read


def fetch(url, folder, commit=None, protocols="https:ssh"):
    """Write the text files of one version into the folder, none of them runnable. Returns (files, skipped, changed since the version before)."""
    folder = Path(folder)
    env = {**os.environ, "GIT_ALLOW_PROTOCOL": protocols, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1"}

    def run(*args, send=None):
        done = subprocess.run([*GIT, "-c", "gc.auto=0", "-c", "maintenance.auto=false", "-c", "core.protectHFS=true", "-c", "core.protectNTFS=true", "-C", str(folder), *args], input=send, capture_output=True, env=env)
        if done.returncode:
            raise ValueError(public(done.stderr.decode(errors="replace").strip()[-600:]) or f"git {args[0]} failed")
        return done.stdout

    before = None
    if made_here(folder):
        before = git(folder, "rev-parse", "HEAD")
        if public(url) != public(git(folder, "remote", "get-url", "origin")):
            raise ValueError(f"{folder} holds another project")
    elif folder.exists() and any(folder.iterdir()):
        raise ValueError(f"{folder} is not empty, and --fetch did not make it")
    else:
        folder.mkdir(parents=True, exist_ok=True)
        run("init", "-q", "--template=")
        run("config", "anatomy.fetched", "true")
        run("remote", "add", "origin", url)
    try:
        # First the names only. The content of the chosen files follows in one request, so the others never arrive.
        run("fetch", "-q", "--depth=1", "--no-tags", "--no-recurse-submodules", "--filter=blob:none", "origin", commit or "HEAD")
        new = run("rev-parse", "FETCH_HEAD").decode().strip()
        old = run("ls-files", "-z").decode(errors="surrogateescape").split("\0")[:-1]
        run("read-tree", new)  # refuses names such as ../x and .git/config
        files, skipped = {}, []
        for row in run("ls-files", "-s", "-z").decode(errors="surrogateescape").split("\0")[:-1]:
            (mode, blob, _), name = row.split("\t", 1)[0].split(), row.split("\t", 1)[1]
            kind = Path(name).suffix.lower().lstrip(".")
            if mode in {"120000", "160000"}:
                skipped.append(("link" if mode == "120000" else "submodule", name))
            elif kind and kind not in TEXT:
                skipped.append((f".{kind}", name))
            else:
                files[name] = blob
        if files:
            want = "\n".join(sorted(set(files.values()))) + "\n"
            run("-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags", "--no-write-fetch-head", "--no-recurse-submodules", "--filter=blob:none", "--stdin", "origin", send=want.encode())
        for name in old:  # the version before
            (folder / name).unlink(missing_ok=True)
        # shortcut: all text of the project is in memory at once, change it if a repo has gigabytes of text
        out, at, written = run("cat-file", "--batch", send="".join(f"{b}\n" for b in files.values()).encode()), 0, 0
        for name in files:
            end = out.index(b"\n", at)
            size = int(out[at:end].split()[2])
            body, at = out[end + 1:end + 1 + size], end + size + 2
            if size > BIG or b"\0" in body:
                skipped.append(("too long" if size > BIG else "not text", name))
                continue
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
            target.chmod(0o644)
            written += 1
        changed = run("diff-tree", "-r", "--name-status", before, new).decode(errors="replace").splitlines() if before and before != new else []
        run("update-ref", "--no-deref", "HEAD", new)
    except (OSError, ValueError):
        if not before:
            shutil.rmtree(folder)  # empty or new when we began
        raise
    return written, skipped, changed


def made_here(folder):
    return (Path(folder) / ".git").is_dir() and git(folder, "config", "--local", "anatomy.fetched") == "true"


def drop(folder):
    if Path(folder).is_symlink() or not made_here(folder):
        sys.exit(f"Not deleted: --fetch did not make {folder}")
    shutil.rmtree(folder)


def web_base(repo):
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?$", git(repo, "remote", "get-url", "origin"))
    return f"https://github.com/{m[1]}/blob/{git(repo, 'rev-parse', 'HEAD')}/" if m else None


def inventory(root):
    """Commands, skills, agents, workflows and how-to guides, found by file name."""
    names = git(root, "ls-files").splitlines() or [str(p.relative_to(root)) for p in Path(root).rglob("*") if p.is_file()]
    found = []
    for name in names:
        p = Path(name)
        dirs = {d.lower() for d in p.parts[:-1]}
        if dirs & IGNORED or p.stem.lower() in {"readme", "index"}:
            continue
        parent = p.parent.name.lower()
        doc = p.suffix in {".md", ".mdx", ".mdc", ".toml", ".yml", ".yaml"}
        in_docs, text = "docs" in dirs, p.suffix in {".md", ".mdx"}
        if (p.name == "SKILL.md" or (parent in COMMAND_DIRS and doc and not in_docs) or ("workflows" in dirs and not in_docs and p.suffix in {".yml", ".yaml"})
                or (text and (dirs & GUIDE_DIRS or GUIDE_NAMES.search(p.stem)))):
            found.append(name)
    return sorted(found)


def resolve(cite, repos):
    """Return ({text, url}, None) or (None, problem). repos maps name -> (path, web base or None)."""
    if re.match(r"https?://", cite):
        return {"text": re.sub(r"^https?://(www\.)?", "", cite)[:60], "url": cite}, None
    name, _, text = cite.rpartition("::")
    name = name or next(iter(repos))
    m = re.fullmatch(r"(.+?)(?::(\d+)(?:-(\d+))?)?", text)
    if not m or name not in repos:
        return None, f"{cite}: not a citation, or unknown repo"
    path, first, last = m.groups()
    root, base = repos[name]
    if not (target := inside(root, path)):
        return None, f"{cite}: no such file"
    if first:
        lines = len(target.read_text(errors="replace").splitlines()) if target.is_file() else 0
        if not 1 <= int(first) <= int(last or first) <= lines:
            return None, f"{cite}: file has {lines} lines"
    anchor = f"#L{first}" + (f"-L{last}" if last else "") if first else ""
    return {"text": text, "url": base + path + anchor if base else None}, None


def unlisted(data, root):
    """Files a function's own source says to load or read, that the page does not list for it."""
    notes = []
    for fid, f in data["functions"].items():
        shown = " ".join(f.get("reads", []) + f.get("leaves", []))
        for path in sorted({c.split(":")[0] for c in f.get("cites", []) if fid in Path(c.split(":")[0]).stem}):
            if not (found := inside(root, path)) or not found.is_file():
                continue
            for n, line in enumerate(found.read_text(errors="replace").splitlines(), 1):
                for name in re.findall(r"\b(?:load|read)\b[^.]*?([\w-]+\.(?:md|json|ya?ml|toml))\b", line, re.I):
                    if name not in shown:
                        notes.append(f"{fid}: {path}:{n} loads {name}")
                        shown += name
    return notes


def fill(data):
    """Pages made before parts existed have two of them. Fields of a part that is not there are empty."""
    data.setdefault("parts", ["understand", "compare"])
    for fields in FIELDS.values():
        for k, empty in fields.items():
            data.setdefault(k, copy.deepcopy(empty))
    return data


def check_dive(data, repos, need, bad):
    """The secret behind each skill, with the exact words or code that do the work."""
    dive, fns = data["dive"], data["functions"]
    need("dive", dive, "secret", "skills")
    ids = [k.get("id") for k in dive.get("skills", [])]
    bad += [f"dive: {i} is there twice" for i in set(ids) if ids.count(i) > 1]
    for k in dive.get("skills", []):
        where = f"dive {k.get('id')}"
        need(where, k, "id", "name", "by", "real", "looks", "secret", "steps", "request", "diff", "evidence", "fails", "self", "cites")
        if set(k.get("by", [])) - MEANS or k.get("real") not in REAL:
            bad.append(f"{where}: by must come from {', '.join(sorted(MEANS))}, and real from {', '.join(sorted(REAL))}")
        if k.get("evidence") not in {"measured", "reported", "source", "reasoned"}:
            bad.append(f"{where}: evidence must be measured, reported, source or reasoned")
        if k.get("evidence") in {"measured", "reported"} and not any(c.startswith("http") for c in k.get("cites", [])):
            bad.append(f"{where}: {k['evidence']} needs a link")
        if k.get("fn") and k["fn"] not in fns:
            bad.append(f"{where}: unknown function {k['fn']}")
        if not 2 <= len(k.get("steps", [])) <= 5:
            bad.append(f"{where}: needs 2 to 5 steps")
        if not 2 <= len(k.get("diff", [])) <= 4:
            bad.append(f"{where}: needs 2 to 4 rows in diff")
        if not any(x.get("quote") for x in k.get("steps", [])):
            bad.append(f"{where}: quote the words or code that do the work in at least one step")
        for x in k.get("steps", []):
            need(f"{where} step", x, "act", "cites")
            if x.get("quote"):
                squash = lambda t: " ".join(t.split())
                if len(x["quote"].split()) > QUOTE:
                    bad.append(f"{where}: quote over {QUOTE} words: {x['quote'][:50]}")
                if not any(squash(x["quote"]) in squash("\n".join(t for _, t in cited(c, repos))) for c in x.get("cites", [])):
                    bad.append(f"{where}: not in the cited lines, word for word: {x['quote'][:60]}")
        for x in k.get("diff", []):
            need(f"{where} diff", x, "point", "without", "with")
    for x in dive.get("plain", []):
        need("dive plain", x, "name", "because")
    told = {k.get("fn") for k in dive.get("skills", [])} | {x.get("fn") for x in dive.get("plain", [])}
    bad += [f"dive: {f} is not explained. Give it a skill with fn, or a line in plain that says why nothing is hidden" for f in fns if f not in told]


def cited(cite, repos, around=0):
    """The lines a citation points to, as (number, text). Empty for a web page or a whole file."""
    name, _, text = cite.rpartition("::")
    m = re.fullmatch(r"(.+?):(\d+)(?:-(\d+))?", text)
    name = name or next(iter(repos), "")
    if re.match(r"https?://", cite) or not m or name not in repos or not (f := inside(repos[name][0], m[1])) or not f.is_file():
        return []
    first, last = int(m[2]), int(m[3] or m[2])
    return [(n, t) for n, t in enumerate(f.read_text(errors="replace").splitlines(), 1) if first - around <= n <= last + around]


def check(data, repos, draft=False):
    """Resolve every citation in place and return the list of problems."""
    bad = []
    parts = fill(data)["parts"]
    if not parts or set(parts) - set(PARTS):
        return [f"parts: choose from {', '.join(PARTS)}"]
    for part, fields in FIELDS.items():
        bad += [f"parts: {k} belongs to {part}, which nobody asked for" for k in fields if part not in parts and data[k]]
    whole, versus = "understand" in parts, "compare" in parts
    fns, stages, links = data["functions"], data["stages"], data["links"]
    sits, tools = {s["id"]: s for s in data["situations"]}, data["tools"]

    def need(where, node, *fields):
        bad.extend(f"{where}: missing {f}" for f in fields if not node.get(f))

    need("meta", data.get("meta", {}), "repo", "commit", "date")
    if data.get("type") not in TYPES:
        return [f"type: must be one of {', '.join(TYPES)}. If none fits, add a type first (reference/types.md)"]
    none = TYPES[data["type"]]["none"]["name"]
    if whole:
        need("kind", data.get("kind", {}), "starts", "skips", "stays")
    if not 1 <= len(data.get("tags", [])) <= 4 or set(data["tags"]) - TAGS:
        bad.append(f"tags: give 1 to 4 main purposes from: {', '.join(sorted(TAGS))}")

    # Nothing left out silently
    root = Path(next(iter(repos.values()))[0])
    items = inventory(root) if whole else []
    for c in data["coverage"]:
        if c.get("in") and c["in"] not in fns and c["in"] not in sits:
            bad.append(f"coverage {c['item']}: {c['in']} is not a function or situation")
        if not c.get("in") and not c.get("out"):
            bad.append(f"coverage {c['item']}: needs in, or out with a reason")
        if not re.match(r"(cli|code):", c["item"]) and not any(fnmatch.fnmatch(i, c["item"]) for i in items) and not (root / c["item"]).is_file():
            bad.append(f"coverage {c['item']}: no such file")
    bad += [f"not accounted for: {i}" for i in items if not any(fnmatch.fnmatch(i, c["item"]) for c in data["coverage"])]
    bad += [f"situation not answered: {s}" for s in SITUATIONS if whole and s not in sits]

    # Functions and the map
    placed = [f for s in stages for f in s["functions"]]
    for s in stages:
        need(f"stage {s['id']}", s, "name", "what")
    bad += [f"function {f}: on no stage" for f in fns if f not in placed]
    bad += [f"function {f}: on more than one stage" for f in set(placed) if placed.count(f) > 1]
    bad += [f"stage: unknown function {f}" for f in placed if f not in fns]
    if len(fns) > 14:
        bad.append(f"{len(fns)} functions is too many for one map: group families that are always used together")
    linked = set()
    for l in links:
        if len(l.get("label", "")) > 20:
            bad.append(f"link {l['from']} -> {l['to']}: label over 20 characters")
        need(f"link {l['from']} -> {l['to']}", l, "label", "what")
        linked |= {l["from"], l["to"]}
    bad += [f"link: unknown function {f}" for f in linked - set(fns)]
    for fid, f in fns.items():
        where = f"function {fid}"
        need(where, f, "name", "does", "when", *([] if f.get("auto") else ["run"]), "cites", "actors", "steps", "if_bad", "tips")
        if not f.get("reads") and not f.get("leaves"):
            bad.append(f"{where}: name the files it reads or leaves")
        for r in f.get("run", []):
            need(f"{where} run", r, "in", "run", *(["for"] if len(f["run"]) > 1 else []))
        for t in f.get("tips", []):
            need(f"{where} tip", t, "tip", "why")
        if len(f.get("tips", [])) > 3:
            bad.append(f"{where}: more than 3 tips, keep the ones that change the result most")
        if (f.get("role") == "addon") != bool(f.get("install")):
            bad.append(f"{where}: an addon needs install, and only an addon has it")
        need(f"{where} install", f.get("install") or {"in": 1, "run": 1}, "in", "run")
        if len(f.get("name", "")) > 20:
            bad.append(f"{where}: name is over 20 characters and would be cut off")
        for back in f.get("if_bad", {}).get("to", []):
            if back != fid and not any(l["from"] == fid and l["to"] == back for l in links):
                bad.append(f"{where}: if_bad goes back to {back}, but the map has no link for it")
        if "if_bad" in f:
            need(f"{where} if_bad", f["if_bad"], "do")
        if len(f.get("sub", "")) > 22:
            bad.append(f"{where}: sub is over 22 characters and would be cut off")
        if f.get("role") not in ROLES:
            bad.append(f"{where}: unknown role {f.get('role')}")
        if f.get("role") != "addon" and not f.get("alone") and fid not in linked and len(fns) > 1:
            bad.append(f"{where}: no link, so its place in the order is unclear. Add the link, or alone: true if it really has none")
        if f.get("role") == "optional":
            need(where, f, "skip")
        kinds = {a["id"]: a["kind"] for a in f.get("actors", [])}
        bad += [f"{where}: unknown actor kind {k}" for k in kinds.values() if k not in ACTORS]
        if not 2 <= len(kinds) <= 5:
            bad.append(f"{where}: needs 2 to 5 actors, has {len(kinds)}")
        if not 3 <= len(f.get("steps", [])) <= 9:
            bad.append(f"{where}: needs 3 to 9 steps, has {len(f.get('steps', []))}")
        if f.get("steps") and kinds.get(f["steps"][0]["from"]) != "you" and not f.get("auto"):
            bad.append(f"{where}: the first step must come from the person, or auto must say what starts it")
        for i, s in enumerate(f.get("steps", []), 1):
            need(f"{where} step {i}", s, "text", "detail")
            bad += [f"{where} step {i}: unknown actor {a}" for a in (s["from"], s["to"]) if a not in kinds]
            if kinds.get(s["from"]) == "file":
                bad.append(f"{where} step {i}: a file cannot act")

    # Situations
    before, by_hand = data.get("before", {}), Counter()
    for k, b in before.items():
        need(f"before {k}", b, "name", "do")
    for sid, s in sits.items():
        where = f"situation {sid}"
        need(where, s, "want", "status")
        if s.get("status") not in {"yes", "partial", "none"}:
            bad.append(f"{where}: unknown status {s.get('status')}")
        if s.get("status") != "yes" or sid == "avoid":
            need(where, s, "note")
        if s.get("status") != "none" and not s.get("cites"):
            bad.append(f"{where}: missing cites")
        if s.get("status") != "none" and sid != "avoid":
            need(where, s, "routes")
        bad += [f"{where}: before has no {k}" for k in s.get("before", []) if k not in before]
        for r in s.get("routes", []):
            need(where, r, "steps")
            if len(r.get("steps", [])) > 9:
                bad.append(f"{where}: a route has {len(r['steps'])} steps, limit 9: move preparation to before, or split it")
            by_hand.update({st.get("run") or st.get("do") for st in r.get("steps", []) if not st.get("fn")})
            if len(s["routes"]) > 1:
                need(f"{where} route", r, "name", "when")
            for st in r.get("steps", []):
                need(f"{where} step", st, "do")
                if st.get("run"):
                    need(f"{where} step", st, "in")
                if st.get("fn") and st["fn"] not in fns:
                    bad.append(f"{where}: unknown function {st['fn']}")

    bad += [f"the same step is in {n} routes, move it to before: {t}" for t, n in by_hand.items() if n > 2]

    # Defaults that could surprise
    defaults = data.get("defaults", [])
    if whole and "permissions" not in {x.get("id") for x in defaults}:
        bad.append("defaults: say what the AI may do without asking, with id permissions")
    for x in defaults:
        need(f"default {x.get('id')}", x, "name", "what", "do", "cites")
        bad += [f"default {x.get('id')}: unknown function {f}" for f in x.get("fns", []) if f not in fns]

    # Comparison
    if versus and (len(tools) < 2 or tools[0]["name"] != data["subject"] or tools[-1]["name"] != none):
        bad.append(f"tools: must start with the subject and end with {none}")
    for t in tools:
        need(f"tool {t['name']}", t, "pros", "cons", "agent")
    for row in data["compare"]:
        where = f"compare {row['feature']}"
        need(where, row, "subject_how")
        if len(row["cells"]) != len(tools) - 1:
            bad.append(f"{where}: needs {len(tools) - 1} cells")
        for t, c in zip(tools[1:], row["cells"]):
            here, ev, cites = f"{where} / {t['name']}", c.get("evidence"), c.get("cites", [])
            if c.get("v") not in VERDICTS or ev not in EVIDENCE:
                bad.append(f"{here}: unknown verdict or evidence")
            if c.get("v") == "unknown":
                continue
            need(here, c, "how", "why")
            if c.get("v") in {"better", "worse"}:
                need(here, c, "unless")
            if c.get("v") == "different":
                need(here, c, "suits")
            if ev == "none":
                bad.append(f"{here}: a verdict needs evidence, or use unknown")
            if ev in {"measured", "reported"} and not any(x.startswith("http") for x in cites):
                bad.append(f"{here}: {ev} needs a link")
            if ev == "source" and not cites:
                bad.append(f"{here}: source needs a file")
    rows = {r["feature"]: dict(zip([t["name"] for t in tools[1:]], [c.get("v") for c in r["cells"]])) for r in data["compare"]}
    if versus and len(data["choose"]) < 2:
        bad.append("choose: one group per starting point, at least two, such as a new project and an existing one")
    for g in data["choose"]:
        need(f"choose {g.get('case')}", g, "case", "picks")
        if len(g.get("picks", [])) < 2:
            bad.append(f"choose {g.get('case')}: at least two picks, from small to large")
    for c in [p for g in data["choose"] for p in g.get("picks", [])]:
        need(f"choose {c.get('when')}", c, "when", "signs", "use", "because", "unless", "based_on", "steps")
        if whole and c.get("goal") not in {s["id"] for s in data["situations"]}:
            bad.append(f"choose {c.get('when')}: goal must be the id of a situation, so the reader can open it on the map")
        for x in c.get("steps", []):
            need(f"choose {c.get('when')}", x, "do", *(["in"] if x.get("run") else []))
        if c.get("use") != tools[-1]["name"] and not c.get("cites"):
            bad.append(f"choose {c.get('when')}: cite where {c.get('use')} documents these steps")
        for f in c.get("based_on", []):
            if f not in rows:
                bad.append(f"choose {c.get('use')}: {f} is not a compared feature")
            elif c.get("use") == data["subject"] and "better" in rows[f].values():
                bad.append(f"choose {c['use']}: the table says another tool is better at {f}")
            elif rows[f].get(c.get("use")) in {"worse", "unknown"}:
                bad.append(f"choose {c['use']}: the table says it is {rows[f][c['use']]} at {f}")
        mine = [rows[f] for f in c.get("based_on", []) if f in rows]
        if mine and not any("worse" in r.values() if c.get("use") == data["subject"] else r.get(c.get("use")) == "better" for r in mine):
            bad.append(f"choose {c.get('use')}: none of {c['based_on']} shows an advantage, so nothing supports this pick")
        if c.get("use") not in {t["name"] for t in tools}:
            bad.append(f"choose: {c.get('use')} is not one of the tools")
    if versus and not data.get("skipped_tools"):
        bad.append("skipped_tools: name the similar projects you did not compare, and why")
    for t in data.get("skipped_tools", []):
        need("skipped_tools", t, "name", "because")
    # Measured numbers stand in one table, not only behind a click
    shown_in = set()
    for x in data.get("results", []):
        need(f"results {x.get('name')}", x, "name", "url", "about", "rows")
        shown_in.add(x.get("url"))
        for r in x.get("rows", []):
            need(f"results {x.get('name')}", r, "measure", "values", "reading")
            if len(r.get("values", [])) != len(tools):
                bad.append(f"results {r.get('measure')}: one value per tool, in the order of tools; null if not tested")
    for row in data["compare"]:
        for cell in row["cells"]:
            if cell.get("evidence") == "measured" and not shown_in & set(cell.get("cites", [])):
                bad.append(f"results: {row['feature']} is measured, but no test it cites is in results")
    # Research: the fixed searches were run, and every source is accounted for
    study = data.get("research", {})
    if versus:
        need("research", study, "date", "searches", "sources")
    asked = [q.lower() for q in study.get("searches", [])]
    for kind in ["alternatives", "benchmark", "study", "problems"] if versus else []:
        if not any(kind in q for q in asked):
            bad.append(f"research: search for {data['subject']} {kind}")
    bad += [f"research: search for {data['subject']} vs {t['name']}" for t in tools[1:-1] if not any(t["name"].lower() in q and " vs " in q for q in asked)]
    for x in study.get("sources", []):
        need(f"source {x.get('title')}", x, "title", "url", "note")
    known = {x.get("url"): x.get("used") for x in study.get("sources", [])}
    linked_in = {c for row in data["compare"] for cell in row["cells"] for c in cell.get("cites", []) if c.startswith("http")} | shown_in
    bad += [f"research: {u} is cited but not a source with used: true" for u in linked_in if not known.get(u)]
    bad += [f"research: {u} is marked used, but no verdict cites it" for u, used in known.items() if used and u not in linked_in]
    if "dive" in parts:
        check_dive(data, repos, need, bad)
    if not data.get("words"):
        bad.append("words: explain the terms a newcomer would not know")
    for w in data.get("words", []):
        need("words", w, "word", "means")
    if not draft:
        need("reader", data.get("reader", {}), "by")
        need("verified", data.get("verified", {}), "by", "claims")
        if (n := len(claims(data))) > data.get("verified", {}).get("claims", n):
            bad.append(f"verified: {data['verified']['claims']} claims were checked, but the page has {n}. Have the new ones checked")
    for h in data.get("history", []):
        need("history", h, "date", "asked", "did")
    for r in data["prompt"]:
        need("prompt", r, "layer", "here", "lost")

    # Length and citations, everywhere
    used, said = Counter(), {}

    def walk(node, where):
        if isinstance(node, list):
            for item in node:
                walk(item, where)
        elif isinstance(node, dict):
            where = node.get("name") or node.get("id") or node.get("feature") or node.get("layer") or node.get("text") or where
            for key, value in node.items():
                if key == "cites":
                    found = [resolve(c, repos) for c in value]
                    bad.extend(p for _, p in found if p)
                    node[key] = [c for c, _ in found if c]
                    continue
                for text in value if key in {"pros", "cons"} else [value]:
                    if key not in WORDS or not isinstance(text, str):
                        continue
                    used[key] += len(text.split())
                    if FILLER.search(text):
                        bad.append(f"filler \"{FILLER.search(text)[0]}\" in {where} / {key}: {text[:50]}")
                    if key != "do" and len(text.split()) > 7:  # routes may share a step
                        if text in said and said[text] != where:
                            bad.append(f"said twice, in {said[text]} and {where}: {text[:60]}")
                        said[text] = where
                    if len(text.split()) > WORDS[key]:
                        bad.append(f"too long ({len(text.split())} words, limit {WORDS[key]}) {where} / {key}: {text[:50]}…")
                walk(value, where)

    walk({k: v for k, v in data.items() if k not in {"words", "reader", "verified", "coverage", "history", "repos", "research", "notes", "dive"}}, "page")
    total, most = sum(used.values()), used.most_common(6)
    used.clear()
    walk(data["dive"], "dive")
    if sum(used.values()) > DIVE_TOTAL:
        bad.append(f"dive: {sum(used.values())} words, limit {DIVE_TOTAL}. Move a skill without a secret to plain")
    # Answers and numbers that a reader asked to keep
    for n in data.get("notes", []):
        where = f"note on {n.get('on')}"
        need(where, n, "date", "on", "kind", "q", "a", *(["how"] if n.get("kind") == "measure" else []))
        if n.get("on") not in NOTE_PLACES | set(fns) | set(sits):
            bad.append(f"{where}: on must be a function, a situation or one of {', '.join(sorted(NOTE_PLACES))}")
        if n.get("kind") not in NOTE_KINDS:
            bad.append(f"{where}: kind must be one of {', '.join(sorted(NOTE_KINDS))}")
        if n.get("kind") == "answer" and not n.get("cites"):
            bad.append(f"{where}: an answer needs cites")
    walk(data.get("notes", []), "notes")
    walk(study, "research")  # the source log is an appendix, outside the total
    if total > TOTAL:
        bad.append(f"{total} words in all, limit {TOTAL}. Cut what a reader would not miss. Most used: " + ", ".join(f"{k} {n}" for k, n in most))
    for c in data["coverage"]:
        c["n"] = max(1, sum(fnmatch.fnmatch(i, c["item"]) for i in items))
    return bad


APPENDIX = {"parts", "words", "reader", "verified", "coverage", "history", "repos", "notes"}  # not part of what a verifier checks
NUMBER = re.compile(r"\d+(?:[.,]\d+)*|\b(?:two|three|four|five|six|seven|eight|nine|ten|twice|half|double|triple)\b", re.I)


def leaves(x, path="", key=""):
    """Every single value with its path, such as functions.mix.steps[0].text. `key` is the nearest field name."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{path}.{k}".lstrip("."), k)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{path}[{i}]", key)
    else:
        yield path, key, x


CLAIMS = {"run", "values", "verdict", "how", "subject_how", "detail", "because", "does", "what", "pros", "cons", "here", "looks", "secret", "act", "without", "with", "fails", "self"}
# "Nobody tested it" can be wrong while the cited line is right, so these need one look further.
SWEEPING = re.compile(r"\b(nobody|no one|none|nothing|never|only|always|every|cannot|no (test|tool|other|study|way))\b", re.I)
HEDGES = re.compile(r"\b(not|no|never|none|nothing|nobody|cannot|can't|only|may|might|can|could|should|must|always|every|all|some|most|often|about|up to|at least|unless|without)\b|n't\b", re.I)


def claims(data):
    """What can be wrong: test values, sentences with a number, commands, and how something works."""
    body = {k: v for k, v in data.items() if k not in APPENDIX}
    return [(p, v) for p, k, v in leaves(body) if isinstance(v, str) and k not in {"cites", "url", "commit", "id", "quote", "searches"} and (k in CLAIMS or NUMBER.search(v))]


def sources(x, path="", have=()):
    """The nearest citation for every place: its own, or the one of the part it stands in."""
    if isinstance(x, dict):
        have = tuple(x.get("cites") or ([x["url"]] if x.get("url") else have))
        for k, v in x.items():
            yield from sources(v, f"{path}.{k}".lstrip("."), have)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from sources(v, f"{path}[{i}]", have)
    else:
        yield path, have


def fresh(data, since, pairs):
    """Only what is new or changed since the earlier data. Positions in a list may have moved, so they do not count."""
    if not since:
        return pairs
    key = lambda src: lambda p, v: (re.sub(r"\[\d+\]", "", p), v, src.get(p))
    new, old = key(dict(sources(data))), key(dict(sources(since)))
    known = {old(p, v) for p, _, v in leaves(since) if isinstance(v, str)}
    return [(p, v) for p, v in pairs if new(p, v) not in known]


def is_link(cite):
    return bool(re.match(r"https?://", cite))


def needs_web(data, path, text, cites):
    """A claim with a link. When tools are compared, also one about them that has no source or says "nobody" or "only"."""
    about_tools = data.get("compare") and re.split(r"[.\[]", path)[0] in {"verdict", *FIELDS["compare"]}
    return any(map(is_link, cites)) or bool(about_tools and (not cites or SWEEPING.search(text)))


def packet(data, repos, since=None, web=False):
    """Every claim below the lines that should prove it, so that the verifier opens only what it doubts.
    Two lists, because an agent that reads files must not reach the web: a claim that needs both is in both."""
    src, groups, out, seen = dict(sources(data)), {}, [], set()
    found = [(p, v) for p, v in fresh(data, since, claims(data)) for c in [src.get(p, ())]
             if (needs_web(data, p, v, c) if web else not c or not all(map(is_link, c)))]
    for p, v in found:
        groups.setdefault(src.get(p, ()), []).append((p, v))
    for cites, rows in sorted(groups.items(), key=lambda g: g[0]):
        code = [c for c in cites if not is_link(c)]
        if web:
            links = [c for c in cites if is_link(c)]
            out.append("\n" + ("=" * 8) + (" SOURCE " + ", ".join(links) if links else " NO WEB SOURCE GIVEN") + (" and code, which another agent checks" if code else ""))
            cites = ()
        elif code and len(code) < len(cites):
            out.append("\n(also cites web pages, which another agent checks)")
            cites = code
        if not web:
            out.append("\n" + ("=" * 8) + (" SOURCE " + ", ".join(cites) if cites else " NO SOURCE GIVEN"))
        for c in cites:
            lines, f = cited(c, repos, 1), re.sub(r":\d+(-\d+)?$", "", c)
            own = {n for n, _ in cited(c, repos)}  # the lines around the cited ones are shown shorter
            new = [(n, t) for n, t in lines if (f, n) not in seen and (n in own or t.strip())]
            if c in seen or lines and not {n for n, _ in new} & own:
                out.append(f"    {c}: shown above")
            elif lines:
                out.append(f"    {c}" + (": the other lines are shown above" if any((f, n) in seen for n in own) else ""))
                out += [f"    {n} | {t[:w]}{' [cut]' if len(t) > w else ''}" for n, t in new[:44] for w in [1500 if n in own else 160]] + ([f"    … {len(new) - 44} more lines in the file"] if len(new) > 44 else [])
                seen |= {(f, n) for n, _ in new[:44] if n in own}
            else:
                out.append(f"    {c}: open it")
            seen.add(c)
        out += [f"{'!' if SWEEPING.search(v) else '-'} {p}: {v}".replace("\n", " ; ") for p, v in rows]
    return "\n".join(out) + f"\n\n{len(found)} claims in this list, {len(claims(data))} on the page"


def is_prose(path, key, value):
    return key in WORDS and key != "label" and (key != "verdict" or path == "verdict") and isinstance(value, str)


def wording(data, since=None):
    """The sentences of the page with their place and their limit."""
    rows = [(p, k, v) for p, k, v in leaves({k: v for k, v in data.items() if k not in APPENDIX | {"research"}}) if is_prose(p, k, v)]
    keep = {p for p, _ in fresh(data, since, [(p, v) for p, _, v in rows])}
    return "\n".join(f"{p}\t{WORDS[k]}\t{v}" for p, k, v in rows if p in keep) + "\n\nAlready explained on the page: " + ", ".join(w["word"] for w in data.get("words", []))


def reword(data, changes):
    """Put new sentences in place. Returns the new data, the problems, and the changes in which a small word that carries meaning came or went."""
    new, bad, look = copy.deepcopy(data), [], []
    now = {p: (k, v) for p, k, v in leaves({k: v for k, v in data.items() if k not in APPENDIX})}
    small = lambda t: Counter(w[0].lower() for w in HEDGES.finditer(t))
    for path, text in changes.get("changes", {}).items():
        if path not in now or not is_prose(path, *now[path]):
            bad.append(f"{path}: not a sentence of this page")
            continue
        *way, last = [int(k) if k.isdigit() else k for k in re.findall(r"[^.\[\]]+", path)]
        node = new
        for k in way:
            node = node[k]
        node[last] = text
        if small(now[path][1]) != small(text):
            look.append(f"{path}\n  - {now[path][1]}\n  + {text}")
    known = {w["word"].lower() for w in data.get("words", [])}
    new["words"] = data.get("words", []) + [w for w in changes.get("words", []) if w["word"].lower() not in known]
    return new, bad + same_facts(data, new), look


def same_facts(before, after):
    """Problems if rewording changed more than wording. New entries in `words` are welcome."""
    old, new = ({p: (k, v) for p, k, v in leaves({k: v for k, v in d.items() if k not in APPENDIX})} for d in (before, after))
    bad = [f"{p}: {'removed' if p in old else 'added'}" for p in sorted(old.keys() ^ new.keys())]
    numbers = lambda t: Counter(n.lower() for n in NUMBER.findall(t))
    for p in old.keys() & new.keys():
        (key, a), b = old[p], new[p][1]
        if a != b and not (is_prose(p, key, a) and isinstance(b, str)):
            bad.append(f"{p}: must stay as it is: {a!r} became {b!r}")
        elif a != b and numbers(a) != numbers(b):
            bad.append(f"{p}: numbers changed: {a!r} became {b!r}")
    return sorted(bad)


def build(data_path, out, dirs, draft, library):
    data = fill(json.loads(data_path.read_text(encoding="utf-8")))
    if head := git(dirs[0], "log", "-1", "--date=format:%-d %B %Y", "--format=%h|%cd"):  # from git, because a typed date was wrong once
        data["meta"]["commit"], data["meta"]["date"] = head.split("|")
    data["meta"]["url"] = public(data["meta"].get("url") or "")
    data.pop("repos", None)  # saved beside the page below, never in it
    source = copy.deepcopy(data)  # check() rewrites the citations
    if notes := unlisted(data, dirs[0]):
        print("Not listed in reads or leaves. Add each one, unless it does not matter to the reader:\n  " + "\n  ".join(notes))
    plain = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    if plain(data["subject"]) != plain(data["meta"]["repo"].split("/")[-1]):
        print(f"Name: the page says \"{data['subject']}\", the repo is {data['meta']['repo']}. Use the full name from the README heading, not a short form or a command.")
    src = dict(sources(source))
    if bare := [p for p, _ in claims(source) if not src.get(p)]:
        print(f"{len(bare)} statements have no source, so nobody can check them quickly. Give their part cites: " + ", ".join(sorted({re.split(r"[.\[]", p)[0] for p in bare})))
    bad = check(data, {r.resolve().name: (r, web_base(r)) for r in dirs}, draft)
    if draft:
        data["reader"] = {"by": "nobody yet: this is a draft"}
        data.pop("verified", None)
    if bad:
        sys.exit(f"{len(bad)} problems. Fix these first:\n  " + "\n  ".join(bad))
    data["look"] = TYPES[data["type"]]
    summary = f"{data['verdict']} An interactive page: " + "; ".join(t for k, t in {"understand": "pick a goal and open any function step by step", "dive": "see the secret behind each skill", "compare": "compare it with similar tools and get a recommendation"}.items() if k in data["parts"]) + "."
    page = Path(__file__).with_name("template.html").read_text(encoding="utf-8")
    page = page.replace("{{TITLE}}", html.escape(data["title"])).replace("{{SUMMARY}}", html.escape(summary))
    page_for = lambda home: page.replace("{{HOME}}", home).replace("{{DATA}}", embed(data))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page_for(""), encoding="utf-8")
    print(f"Wrote {out}: {', '.join(PARTS[p] for p in PARTS if p in data['parts'])}")
    if not draft:
        shelf = library / "projects"
        shelf.mkdir(parents=True, exist_ok=True)
        file = slug(data["meta"]["repo"])
        # The checked data stays next to the page, with the exact versions read, so it can be analysed again. The version before is kept.
        source["repos"] = {r.resolve().name: {"url": public(git(r, "remote", "get-url", "origin")), "commit": git(r, "rev-parse", "HEAD")} for r in dirs}
        saved, text = shelf / f"{file}.json", json.dumps(source, ensure_ascii=False, indent=1)
        if saved.exists() and saved.read_text(encoding="utf-8") != text:
            saved.replace(shelf / f"{file}.before.json")
        saved.write_text(text, encoding="utf-8")
        (shelf / f"{file}.html").write_text(page_for('<a class="home" href="../index.html">All projects</a>'), encoding="utf-8")
        print(f"Library: {index(library)} projects in {library / 'index.html'}")


PART = 900  # characters: a longer part is split, so an answer needs little text
NAMES = ("name", "title", "feature", "case", "want", "point", "word", "item", "when")


def passages(x, path="", title="", have=()):
    """Cut the data into short parts: (path, title, text). Each keeps the names above it and the nearest citation."""
    text = json.dumps(x, ensure_ascii=False)
    if isinstance(x, dict):
        have = x.get("cites") or ([x["url"]] if x.get("url") else have)
        name = next((x[k] for k in NAMES if isinstance(x.get(k), str)), "")
        title = " > ".join(t for t in (title, name) if t)
    if len(text) <= PART or not isinstance(x, (dict, list)):
        yield path, title, text + ("" if '"cites"' in text or '"url"' in text or not have else f" cites: {', '.join(have)}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from passages(v, f"{path}[{i}]", title, have)
    else:
        short = {k: v for k, v in x.items() if len(json.dumps(v, ensure_ascii=False)) <= PART // 3}
        if short:
            yield path, title, json.dumps(short, ensure_ascii=False)
        for k, v in x.items():
            if k not in short:
                yield from passages(v, f"{path}.{k}", title, have)


def ask(data, words, most=5):
    """The parts of a page that match the words best, so nobody has to read all of it to answer one question."""
    data = copy.deepcopy(data)
    tools = [t["name"] for t in data.get("tools", [])]
    for row in data.get("compare", []):  # the data knows these by position only
        row["cells"] = [{"name": t, **c} for t, c in zip(tools[1:], row["cells"])]
    for row in (r for test in data.get("results", []) for r in test.get("rows", [])):
        row["values"] = dict(zip(tools, row["values"]))
    data.get("research", {}).pop("searches", None)  # search words would match everything and answer nothing
    db = sqlite3.connect(":memory:")
    db.execute("create virtual table part using fts5(path unindexed, title, body, tokenize='porter unicode61')")
    db.executemany("insert into part values (?, ?, ?)", (row for k, v in data.items() if k not in {"parts", "tags", "reader", "verified", "history", "repos"} for row in passages(v, k)))
    match = " OR ".join(f'"{w}"' for w in re.findall(r"\w+", words))
    return db.execute("select path, title, body from part where part match ? order by bm25(part, 0, 3, 1) limit ?", (match, most)).fetchall() if match else []


def slug(repo):
    return re.sub(r"[^a-z0-9]+", "-", repo.lower()).strip("-")


def finished(repo, library):
    f = library / "projects" / f"{slug(repo)}.json"
    if not f.is_file():
        have = sorted(p.stem for p in f.parent.glob("*.json") if not p.stem.endswith(".before"))
        sys.exit(f"No finished page for {repo}. There is: {', '.join(have) or 'none yet'}")
    return json.loads(f.read_text(encoding="utf-8"))


def embed(data):
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def index(library):
    """Rebuild index.html from the pages themselves, so the list cannot disagree with them."""
    found = []
    for f in sorted((library / "projects").glob("*.html")):
        m = re.search(r'<script type="application/json" id="data">(.*?)</script>', f.read_text(encoding="utf-8"), re.S)
        try:
            d = json.loads(m[1])
            found.append({"name": d["subject"], "about": d["verdict"], "type": d["look"]["name"], "tags": d.get("tags", []), "href": f"projects/{f.name}", "repo": d["meta"]["repo"], "url": d["meta"].get("url", ""), "date": d["meta"]["date"],
                          "functions": len(d["functions"]), "goals": len(d["situations"]), "parts": [PARTS[p] for p in PARTS if p in d.get("parts", ["understand", "compare"])], "rivals": [t["name"] for t in d["tools"][1:-1]]})
        except (TypeError, KeyError, ValueError):
            print(f"Skipped {f}: not an anatomy page", file=sys.stderr)
    found.sort(key=lambda p: p["name"].lower())
    here = Path(__file__).parent
    template, page = (here / "template.html").read_text(encoding="utf-8"), (here / "library.html").read_text(encoding="utf-8")
    # The look and the theme button come from template.html, so both pages stay the same.
    for name, pattern in {"STYLE": r"<style>.*?</style>", "THEME": r'<button id="theme">.*?</button>', "LAMP": r'<script id="lamp">.*?</script>'}.items():
        page = page.replace("{{" + name + "}}", re.search(pattern, template, re.S)[0])
    (library / "index.html").write_text(page.replace("{{DATA}}", embed(found)), encoding="utf-8")
    return len(found)


def selftest():
    fn = {"name": "mix", "role": "main", "does": "a", "when": "b", "cites": ["commands/mix.md:1"], "actors": [{"id": "you", "name": "You", "kind": "you"}, {"id": "f", "name": "F", "kind": "file"}],
          "steps": [{"from": "you", "to": "f", "text": "t", "detail": "d"}] * 3, "run": [{"in": "chat", "run": "/mix"}], "reads": ["r"], "if_bad": {"do": "again", "to": []}, "tips": [{"tip": "t", "why": "w"}]}
    sit = lambda i: {"id": i, "want": "w", "status": "yes", "note": "n", "cites": ["commands/mix.md"], "routes": [{"steps": [{"fn": "mix", "do": "x"}]}]}
    tool = lambda n: {"name": n, "pros": ["p"], "cons": ["c"], "agent": "a"}
    good = {"type": "workflow", "kind": {"starts": "s", "skips": "s", "stays": "s"}, "meta": {"repo": "a/b", "commit": "c", "date": "d"}, "tags": ["Test"], "title": "T", "subject": "S", "verdict": "v", "functions": {"mix": fn}, "stages": [{"id": "s", "name": "S", "what": "w", "functions": ["mix"]}], "links": [],
            "situations": [sit(i) for i in SITUATIONS], "tools": [tool("S"), tool("No tool")], "prompt": [], "reader": {"by": "x", "rounds": 1}, "verified": {"by": "v"}, "words": [{"word": "w", "means": "m"}], "skipped_tools": [{"name": "n", "because": "b"}], "research": {"date": "d", "searches": ["S alternatives", "S benchmark", "S study", "S problems"], "sources": [{"title": "t", "url": "https://x.y", "used": False, "note": "n"}]},
            "defaults": [{"id": "permissions", "name": "n", "what": "w", "do": "d", "cites": ["commands/mix.md"]}],
            "compare": [{"feature": "f", "subject_how": "s", "cells": [{"v": "worse", "how": "h", "why": "w", "unless": "u", "evidence": "reasoned"}]}],
            "choose": [{"case": n, "picks": [{"when": w, "signs": "s", "use": "S", "because": "b", "unless": "u", "based_on": ["f"], "goal": "start", "steps": [{"do": "x"}], "cites": ["commands/mix.md"]} for w in "ab"]} for n in "cd"], "coverage": [{"item": "commands/mix.md", "in": "mix"}, {"item": "docs/how-to/*", "in": "change"}]}
    good = fill(good)
    skill = {"id": "m", "fn": "mix", "name": "mix", "by": ["words"], "real": "prompt", "looks": "l", "secret": "s", "steps": [{"act": "a", "quote": "one", "cites": ["commands/mix.md:1"]}, {"act": "b", "cites": ["commands/mix.md:1"]}],
             "request": "r", "diff": [{"point": "p", "without": "w", "with": "x"}] * 2, "evidence": "source", "fails": "f", "self": "y", "cites": ["commands/mix.md:1"]}
    diver = {**good, "parts": ["understand", "dive", "compare"], "dive": {"secret": "s", "skills": [skill]}}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in ("commands/mix.md", "docs/how-to/change.md", "tests/commands/x.md"):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text("one\n")
        reworded = lambda edit: (lambda d: (edit(d), same_facts(good, d))[1])(copy.deepcopy(good))
        good["kind"]["stays"] = "2 files"
        good["verified"]["claims"] = len(claims(good))
        assert not reworded(lambda d: (d["kind"].update(stays="It leaves 2 files"), d["words"].append({"word": "z", "means": "m"})))
        for edit in (lambda d: d["kind"].update(stays="3 files"), lambda d: d["kind"].update(stays="files"), lambda d: d["functions"]["mix"]["run"][0].update(run="/stir"), lambda d: d["functions"]["mix"].update(cites=[]), lambda d: d["functions"]["mix"].update(name="stir")):
            assert reworded(edit), "same_facts missed a change"
        run = lambda edit: (lambda d: (edit(d), check(d, {"r": (root, None)}))[1])(copy.deepcopy(good))
        assert run(lambda d: None) == [], run(lambda d: None)
        # Any choice of parts makes a page, and a part that nobody asked for must stay empty
        def only(*parts):
            d = copy.deepcopy(diver)
            for part, fields in FIELDS.items():
                if part not in parts:
                    d.update(copy.deepcopy(fields))
            if "understand" not in parts and d["dive"]:
                d["dive"]["skills"][0].pop("fn")
            d["parts"] = list(parts)
            d["verified"]["claims"] = len(claims(d))
            return d
        for parts in (["understand"], ["dive"], ["compare"], ["understand", "dive"], ["dive", "compare"], ["understand", "dive", "compare"]):
            assert (p := check(only(*parts), {"r": (root, None)})) == [], (parts, p)
        look = lambda edit: (lambda d: (edit(d), check(d, {"r": (root, None)}))[1])(only("understand", "dive", "compare"))
        one = lambda d: d["dive"]["skills"][0]
        for expect, edit in {
            "nobody asked for": lambda d: d.update(parts=["understand", "compare"]),
            "parts: choose": lambda d: d.update(parts=["x"]),
            "not in the cited lines": lambda d: one(d)["steps"][0].update(quote="two"),
            "quote the words": lambda d: one(d)["steps"][0].pop("quote"),
            "mix is not explained": lambda d: one(d).pop("fn"),
            "by must come from": lambda d: one(d).update(real="magic"),
            "measured needs a link": lambda d: one(d).update(evidence="measured"),
            "2 to 4 rows": lambda d: one(d)["diff"].pop(),
        }.items():
            assert any(expect in p for p in look(edit)), f"checker missed: {expect}"
        # What the two checking agents get
        full = only("understand", "dive", "compare")
        proof = packet(full, {"r": (root, None)})
        assert "1 | one" in proof and "- dive.skills[0].secret: s" in proof and proof.endswith(f"{len(claims(full))} on the page")
        mixed = copy.deepcopy(full)
        mixed["compare"][0]["cells"][0].update(how="Both.", why="Only the web.", cites=["https://x.y/t", "commands/mix.md:1"])
        mixed["results"] = [{"name": "n", "url": "https://x.y/r", "about": "a", "rows": [{"measure": "m", "values": ["41"], "reading": "r"}]}]
        code, web = (packet(mixed, {"r": (root, None)}, web=w) for w in (False, True))
        assert "Both." in code and "Both." in web and "41" in web and "values[0]: 41" not in code and "https://" not in code
        assert "1 | one" not in web and "commands/mix.md" not in web and "dive.skills[0].secret" not in web
        listed = lambda text: set(re.findall(r"^[!-] ([^:]+): ", text, re.M))
        assert listed(code) | listed(web) == {p for p, _ in claims(mixed)}, "a claim is in neither list"
        added = packet(full, {"r": (root, None)}, good)
        assert "dive.skills[0].secret" in added and "functions.mix.does" not in added
        assert "dive.skills[0].secret\t40\ts" in wording(full, good) and "functions.mix.does" not in wording(full, good) and "cites" not in wording(full)
        new, wrong, risky = reword(full, {"changes": {"dive.skills[0].secret": "not s"}, "words": [{"word": "z", "means": "m"}]})
        assert not wrong and new["dive"]["skills"][0]["secret"] == "not s" and len(risky) == 1 and len(new["words"]) == 2
        assert reword(full, {"changes": {"functions.mix.name": "x"}})[1] and reword(full, {"changes": {"dive.skills[0].secret": "3 s"}})[1]
        cell = lambda d: d["compare"][0]["cells"][0]
        for expect, edit in {
            "not accounted for: docs": lambda d: d["coverage"].pop(),
            "needs in, or out": lambda d: d["coverage"][0].pop("in"),
            "situation not answered: change": lambda d: d["situations"].pop(2),
            "on no stage": lambda d: d["stages"][0].update(functions=[]),
            "a file cannot act": lambda d: d["functions"]["mix"]["steps"].append({"from": "f", "to": "you", "text": "t", "detail": "d"}),
            "missing why": lambda d: cell(d).pop("why"),
            "missing unless": lambda d: cell(d).pop("unless"),
            "measured needs a link": lambda d: cell(d).update(evidence="measured"),
            "too long": lambda d: d.update(verdict="word " * 40),
            "file has 1 lines": lambda d: d["functions"]["mix"].update(cites=["commands/mix.md:9"]),
            "no such file": lambda d: d["functions"]["mix"].update(cites=["../x"]),
            "missing run": lambda d: d["functions"]["mix"].pop("run"),
            "files it reads": lambda d: d["functions"]["mix"].pop("reads"),
            "add a type first": lambda d: d.update(type="library"),
            "end with Plain prompt": lambda d: d.update(type="skill"),
            "an answer needs cites": lambda d: d.update(notes=[{"date": "d", "on": "mix", "kind": "answer", "q": "q", "a": "a"}]),
            "note on compare: missing how": lambda d: d.update(notes=[{"date": "d", "on": "compare", "kind": "measure", "q": "q", "a": "a"}]),
            "on must be a function": lambda d: d.update(notes=[{"date": "d", "on": "x", "kind": "pick", "q": "q", "a": "a"}]),
            "missing tips": lambda d: d["functions"]["mix"].pop("tips"),
            "missing for": lambda d: d["functions"]["mix"]["run"].append({"in": "chat", "run": "/mix2"}),
            "an addon needs install": lambda d: d["functions"]["mix"].update(role="addon"),
            "only an addon has it": lambda d: d["functions"]["mix"].update(install={"in": "terminal", "run": "add mix"}),
            "over 20 characters": lambda d: d["functions"]["mix"].update(name="x" * 21),
            "map has no link": lambda d: d["functions"]["mix"]["if_bad"].update(to=["bake"]),
            "first step must come": lambda d: d["functions"]["mix"]["actors"][0].update(kind="model"),
            "another tool is better": lambda d: cell(d).update(v="better"),
            "shows an advantage": lambda d: cell(d).update(v="different", suits="x"),
            "missing suits": lambda d: cell(d).update(v="different"),
            "with id permissions": lambda d: d.pop("defaults"),
            "limit 9": lambda d: d["situations"][0]["routes"][0].update(steps=[{"do": "x"}] * 10),
            "move it to before": lambda d: [s["routes"][0]["steps"].append({"do": "save"}) for s in d["situations"]],
            "words in all": lambda d: d.update(prompt=[{"layer": "l", "here": "w " * 20, "lost": "x"}] * 400),
            "over 22 characters": lambda d: d["functions"]["mix"].update(sub="x" * 23),
            "claims were checked, but the page has": lambda d: d["verified"].update(claims=1),
            "verified: missing by": lambda d: d["verified"].pop("by"),
            "search for S benchmark": lambda d: d["research"]["searches"].pop(1),
            "no verdict cites it": lambda d: d["research"]["sources"][0].update(used=True),
            "is cited but not": lambda d: cell(d).update(evidence="measured", cites=["https://z.y"]),
            "is measured, but no test": lambda d: cell(d).update(evidence="measured", cites=["https://z.y"]),
            "at least two, such as": lambda d: d["choose"].pop(),
            "from small to large": lambda d: d["choose"][0]["picks"].pop(),
            "id of a situation": lambda d: d["choose"][0]["picks"][0].update(goal="x"),
            "documents these steps": lambda d: d["choose"][0]["picks"][0].pop("cites"),
            "one value per tool": lambda d: d.update(results=[{"name": "n", "url": "https://x.y", "about": "a", "rows": [{"measure": "m", "values": ["1"], "reading": "r"}]}]),
            "filler": lambda d: d.update(verdict="It simply works"),
            "said twice": lambda d: d["prompt"].extend({"layer": n, "here": "the same long sentence is written here two times", "lost": "x"} for n in "ab"),
            "skipped_tools": lambda d: d.pop("skipped_tools"),
            "words: explain": lambda d: d.pop("words"),
            "history: missing did": lambda d: d.update(history=[{"date": "d", "asked": "a"}]),
            "missing repo": lambda d: d["meta"].pop("repo"),
            "main purposes": lambda d: d.update(tags=["Baking"]),
            "end with No tool": lambda d: d["tools"].pop(),
        }.items():
            assert any(expect in p for p in run(edit)), f"checker missed: {expect}"
        (root / "commands/mix.md").write_text("Read rules.md first\nand load order.json\n")
        assert unlisted({"functions": {"mix": {**good["functions"]["mix"], "reads": ["order.json"]}}}, root) == ["mix: commands/mix.md:1 loads rules.md"]
        # A hostile repo: nothing outside it is read, and its git settings start nothing
        with tempfile.TemporaryDirectory() as other:
            (Path(other) / "secret.md").write_text("hidden\n")
            (root / "commands/link.md").symlink_to(Path(other) / "secret.md")
            for cite in ("commands/link.md:1", f"{other}/secret.md:1", f"../{Path(other).name}/secret.md:1"):
                assert cited(cite, {"r": (root, None)}) == [] and resolve(cite, {"r": (root, None)})[1], cite
            (root / "commands/link.md").unlink()
            trap, ran = Path(other) / "trap.sh", Path(other) / "ran"
            trap.write_text(f"#!/bin/sh\ntouch '{ran}'\n")
            trap.chmod(0o755)
            subprocess.run(["git", "init", "-q", other], check=True)
            subprocess.run(["git", "-C", other, "config", "core.fsmonitor", str(trap)], check=True)
            inventory(Path(other))
            assert not ran.exists(), "git started a program from the repo's own settings"
        assert public("https://me:to@ken@github.com/a/b.git") == "https://github.com/a/b.git" and public("git@github.com:a/b.git") == "git@github.com:a/b.git"
        # A download: only text arrives, nothing can run, and only our own folder is deleted
        with tempfile.TemporaryDirectory() as tmp2:
            far, near = Path(tmp2) / "far", Path(tmp2) / "near"
            far.mkdir()
            there = lambda *a: subprocess.run(["git", "-C", str(far), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True, text=True).stdout.strip()
            there("init", "-q")
            there("config", "uploadpack.allowFilter", "true")
            there("config", "uploadpack.allowAnySHA1InWant", "true")
            for name, body in {"a.md": b"one\n", "bin/go": b"#!/bin/sh\n", "bin/tool": b"\x7fELF\0", "x.exe": b"MZ", "big.json": b"1" * (BIG + 1), "old.md": b"old\n", "\u00fc b.md": b"hi\n"}.items():
                (far / name).parent.mkdir(exist_ok=True)
                (far / name).write_bytes(body)
            (far / "bin/go").chmod(0o755)
            (far / "link.md").symlink_to("/etc/hosts")
            there("add", ".")
            there("commit", "-qm", "1")
            first = there("rev-parse", "HEAD")
            url = far.as_uri()
            count, skipped, _ = fetch(url, near, protocols="file")
            assert count == 4 and dict(skipped) == {"link": "link.md", ".exe": "x.exe", "too long": "big.json", "not text": "bin/tool"}, (count, skipped)
            assert not (near / "bin/go").stat().st_mode & 0o111 and not (near / "link.md").is_symlink() and (near / "\u00fc b.md").read_text() == "hi\n"
            assert git(near, "cat-file", "-t", there("rev-parse", "HEAD:x.exe")) == "", "a file that is not text was downloaded"
            assert git(near, "rev-parse", "HEAD") == first and git(near, "log", "-1", "--format=%h")
            there("rm", "-q", "old.md")
            (far / "a.md").write_text("two\n")
            there("commit", "-qam", "2")
            assert set(fetch(url, near, protocols="file")[2]) == {"M\ta.md", "D\told.md"} and (near / "a.md").read_text() == "two\n" and not (near / "old.md").exists()
            fetch(url, near, first, protocols="file")
            assert (near / "a.md").read_text() == "one\n" and (near / "old.md").exists()
            for wrong in ((url, far), ("https://x.y/z", near), (url, near.with_name("no"))):  # not ours, another project, a protocol that is not allowed
                try:
                    fetch(*wrong)
                    raise AssertionError(f"fetched {wrong}")
                except ValueError:
                    pass
            assert (far / "a.md").exists() and near.exists() and not near.with_name("no").exists()
            try:
                drop(far)
                raise AssertionError("deleted a folder of the user")
            except SystemExit:
                drop(near)
            assert far.exists() and not near.exists()
        # The library: two projects, one of them with text that must not run, and a page that is not ours
        for repo in ("a/b", "c/index"):
            (root / "d.json").write_text(json.dumps({**good, "meta": {**good["meta"], "repo": repo}, "verdict": "</script><b>v"}))
            build(root / "d.json", root / "out.html", [root], False, root / "lib")
        kept = root / "lib/projects/a-b.json"
        assert check(json.loads(kept.read_text()), {"r": (root, None)}) == [], "the saved data must build again"
        (root / "d.json").write_text(json.dumps({**good, "verdict": "new"}))
        build(root / "d.json", root / "out.html", [root], False, root / "lib")
        assert json.loads(kept.read_text())["verdict"] == "new" and json.loads(kept.with_name("a-b.before.json").read_text())["verdict"] != "new"
        (root / "lib/projects/other.html").write_text("hello")
        assert index(root / "lib") == 2
        listed = (root / "lib/index.html").read_text()
        assert "projects/c-index.html" in listed and "</script><b>v" not in listed and "{{" not in listed.replace("${{", "")
        assert "../index.html" in (root / "lib/projects/a-b.html").read_text() and "../index.html" not in (root / "out.html").read_text()
        # A question: the right part first, its source and the tool's name with it, and no long text
        asked = copy.deepcopy(good)
        asked["tools"].insert(1, tool("Rival"))
        asked["compare"][0]["cells"] = [{"v": "worse", "how": "Burns the crust.", "cites": ["r/oven.md:3"]}, {"v": "similar", "how": "h"}]
        asked["functions"]["mix"].update(steps=[{"text": f"stir bowl {i}", "detail": "slowly " * 12} for i in range(12)], cites=["commands/mix.md:7"])
        hit = ask(asked, "crust burning")[0]
        assert hit[0].startswith("compare") and '"name": "Rival", "v": "worse"' in hit[2] and "r/oven.md:3" in hit[2]
        hit = ask(asked, "bowl 11?")[0]
        assert hit[:2] == ("functions.mix.steps[11]", "mix") and "commands/mix.md:7" in hit[2]
        assert len(ask(asked, "stir")) == 5 and all(len(b) < PART + 200 for *_, b in ask(asked, "stir mix"))
        assert ask(asked, "zebra") == ask(asked, '?"') == []
        # The chosen folder: asked for once, remembered, and never another website
        global CHOICE
        real, CHOICE = CHOICE, root / "cfg/project-anatomy"
        def refused(f, *args):
            try:
                f(*args)
            except SystemExit as e:
                return str(e)
        try:
            assert "No folder chosen" in refused(chosen)
            assert finished("A/b", root / "lib")["verdict"] == "new" and "There is: a-b, c-index" in refused(finished, "x/y", root / "lib")
            assert choose(root / "my pages") == chosen() == (root / "my pages").resolve()
            (root / "site").mkdir()
            (root / "site/index.html").write_text("my homepage")
            assert "another page" in refused(choose, root / "site") and "Nothing saved" in refused(choose, root / "d.json")
            assert chosen() == (root / "my pages").resolve() and choose(root / "lib") == chosen()
        finally:
            CHOICE = real
    print("selftest passed")


LIBRARY_TITLE = "<title>Project anatomies</title>"
CHOICE = Path.home() / ".config" / "project-anatomy"  # outside the skill, so an update of the skill keeps it


def chosen():
    folder = CHOICE.read_text(encoding="utf-8").strip() if CHOICE.is_file() else ""
    return Path(folder) if folder else sys.exit("No folder chosen yet. Ask the user where finished pages should go, then run build.py --folder DIR")


def choose(folder):
    folder = folder.expanduser().resolve()
    index = folder / "index.html"
    if index.exists() and LIBRARY_TITLE not in index.read_text(encoding="utf-8", errors="replace"):
        sys.exit(f"Nothing saved: {index} is another page, and the library would overwrite it. Choose another folder.")
    try:
        (folder / "projects").mkdir(parents=True, exist_ok=True)
        tempfile.TemporaryFile(dir=folder).close()
        CHOICE.parent.mkdir(parents=True, exist_ok=True)
        CHOICE.write_text(f"{folder}\n", encoding="utf-8")
    except OSError as e:
        sys.exit(f"Nothing saved: {e}")
    return folder


def main():
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path, nargs="?")
    p.add_argument("out", type=Path, nargs="?")
    p.add_argument("--repo", type=Path, action="append")
    p.add_argument("--fetch", nargs=2, metavar=("URL", "DIR"))
    p.add_argument("--commit")
    p.add_argument("--drop", type=Path, nargs="+")
    p.add_argument("--list", type=Path)
    p.add_argument("--library", type=Path)
    p.add_argument("--folder", nargs="?", const="")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--parts", type=Path)
    p.add_argument("--claims", type=Path)
    p.add_argument("--web", action="store_true")
    p.add_argument("--since", type=Path)
    p.add_argument("--wording", type=Path)
    p.add_argument("--reword", type=Path, nargs=2)
    p.add_argument("--same-facts", type=Path, nargs=2)
    p.add_argument("--ask", nargs=2, metavar=("OWNER/REPO", "WORDS"))
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    read = lambda f: json.loads(f.read_text(encoding="utf-8"))
    if a.selftest:
        selftest()
    elif a.fetch:
        url, folder = a.fetch
        if not re.fullmatch(r"(https://|git@)[\w.:/@%~+-]+", url) or a.commit and not re.fullmatch(r"[0-9a-f]{40,64}", a.commit):
            p.error("give an address that starts with https:// or git@, and a full commit")
        try:
            count, skipped, changed = fetch(url, folder, a.commit)
        except (OSError, ValueError) as e:
            sys.exit(f"Nothing fetched: {e}")
        print(f"{count} text files in {folder}, version {git(folder, 'log', '-1', '--date=short', '--format=%h of %cd')}. Not downloaded or not kept: {len(skipped)}")
        for kind, n in Counter(k for k, _ in skipped).most_common():
            names = [repr(name) for k, name in skipped if k == kind]
            print(f"  {kind}: {n} ({', '.join(names[:3])}{', …' if n > 3 else ''})")
        if changed:
            print("Changed since the version before:\n  " + "\n  ".join(changed))
    elif a.drop:
        for folder in a.drop:
            drop(folder)
            print(f"Deleted {folder}")
    elif a.folder is not None:
        print(choose(Path(a.folder)) if a.folder else chosen())
    elif a.ask:
        data = finished(a.ask[0], a.library or chosen())
        print(f"{data['meta']['repo']} at {data['meta']['commit']}, {data['meta']['date']}. Parts on the page: {', '.join(PARTS[p] for p in fill(data)['parts'])}")
        print("\n".join(f"\n## {path} | {title}\n{text}" for path, title, text in ask(data, a.ask[1])) or "Nothing matches these words.")
    elif a.list:
        print("\n".join(inventory(a.list)))
    elif a.parts:
        have = fill(read(a.parts))["parts"]
        print(*(f"{k}: {'on the page' if k in have else 'can be added'} ({name})" for k, name in PARTS.items()), sep="\n")
    elif a.claims:
        print(packet(read(a.claims), {r.resolve().name: (r, None) for r in a.repo or []}, a.since and read(a.since), a.web))
    elif a.wording:
        print(wording(read(a.wording), a.since and read(a.since)))
    elif a.reword:
        new, bad, look = reword(read(a.reword[0]), read(a.reword[1]))
        if bad:
            sys.exit(f"Nothing changed. {len(bad)} problems:\n  " + "\n  ".join(bad))
        a.reword[0].write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
        print("Only wording changed." + (f" Read these {len(look)}, because a small word that carries meaning came or went:\n" + "\n".join(look) if look else ""))
    elif a.same_facts:
        bad = same_facts(*map(read, a.same_facts))
        sys.exit(f"{len(bad)} facts changed:\n  " + "\n  ".join(bad)) if bad else print("Only wording changed")
    elif a.data and a.out and a.repo:
        build(a.data, a.out, a.repo, a.draft, a.library or (None if a.draft else chosen()))
    else:
        p.error("give DATA, OUT and --repo, or --list DIR")


if __name__ == "__main__":
    main()
