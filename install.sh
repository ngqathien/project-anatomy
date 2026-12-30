#!/bin/sh
# Links the four skills and four agents into ~/.claude, so that an update of this folder updates them too.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
claude="$HOME/.claude"

# Prints "source|target" for everything that gets a link.
links() {
  for s in anatomy-init anatomy-redo anatomy-append anatomy-grill; do echo "$here/skills/$s|$claude/skills/$s"; done
  for a in anatomy-researcher anatomy-web anatomy-verifier anatomy-wording; do echo "$here/skills/anatomy-init/agents/$a.md|$claude/agents/$a.md"; done
}

# Look at all targets first: either everything is linked or nothing changes.
taken=$(links | while IFS='|' read -r from to; do
  if [ -e "$to" ] || [ -L "$to" ]; then
    [ "$(readlink "$to" || true)" = "$from" ] || echo "  $to"
  fi
done)
if [ -n "$taken" ]; then
  printf 'Nothing changed. These already exist. Move them away, then run this again:\n%s\n' "$taken" >&2
  exit 1
fi

mkdir -p "$claude/skills" "$claude/agents"
links | while IFS='|' read -r from to; do
  [ -L "$to" ] || ln -s "$from" "$to"
  echo "linked $to"
done
echo "Open a new Claude Code session and type: /anatomy-init <github-url>"
