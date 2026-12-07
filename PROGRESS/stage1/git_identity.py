"""Author identity resolution for the Git history analyses (bots + aliases).

JabRef has no .mailmap, and PyDriller does not apply one anyway, so the raw author e-mail splits one person
into several identities and counts dependency bots as authors. This module fixes both:

Bots
    Commits by automation accounts (Dependabot, Renovate, GitHub Actions, other "[bot]" apps) are excluded from
    churn, ownership and coupling: they bump dependency versions (e.g. the //DEPS headers of the JBang scripts in
    build-support/) and say nothing about how humans maintain the code.

Aliases
    E-mail addresses are merged into one person (union-find) when they share
      - the same GitHub login (NNN+login@users.noreply.github.com or login@users.noreply.github.com), or
      - the same full name (case- and whitespace-insensitive, at least two words; a single word such as
        "Christoph" is too ambiguous to merge on).
    The canonical key of a person is the e-mail with most commits. The display name is the name used on their
    GitHub noreply address (the GitHub profile name) if they have one, otherwise their most frequent name.
"""

from __future__ import annotations

import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

BOT_RE = re.compile(r"\[bot\]|dependabot|renovate|github-actions", re.IGNORECASE)
NOREPLY_RE = re.compile(r"^(?:\d+\+)?(?P<login>[^@]+)@users\.noreply\.github\.com$", re.IGNORECASE)


def is_bot(name: str | None, email: str | None) -> bool:
    return bool(BOT_RE.search(name or "") or BOT_RE.search(email or ""))


def _norm_email(email: str | None, name: str | None) -> str:
    return (email or name or "unknown").strip().lower()


def _norm_name(name: str | None) -> str:
    return " ".join((name or "").split()).casefold()


@dataclass
class IdentityResolver:
    canonical: dict[str, str] = field(default_factory=dict)  # e-mail -> canonical e-mail
    display_name: dict[str, str] = field(default_factory=dict)  # canonical e-mail -> name
    aliases: dict[str, list[str]] = field(default_factory=dict)  # canonical e-mail -> all e-mails
    bot_emails: set[str] = field(default_factory=set)

    def key(self, name: str | None, email: str | None) -> str:
        e = _norm_email(email, name)
        return self.canonical.get(e, e)

    def name(self, key: str, fallback: str = "") -> str:
        return self.display_name.get(key, fallback or key)

    def is_bot(self, name: str | None, email: str | None) -> bool:
        return is_bot(name, email) or _norm_email(email, name) in self.bot_emails


def build_resolver(repo_root: Path, rev: str) -> IdentityResolver:
    """Resolve identities over the whole non-merge history up to rev (covers the 24m window and all-time checks)."""
    res = subprocess.run(
        ["git", "log", "--no-merges", "--format=%an%x1f%ae", rev],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    commits_by_email: Counter[str] = Counter()
    names_by_email: dict[str, Counter[str]] = defaultdict(Counter)
    bots: set[str] = set()
    for line in res.stdout.splitlines():
        if "\x1f" not in line:
            continue
        name, email = line.split("\x1f", 1)
        e = _norm_email(email, name)
        commits_by_email[e] += 1
        names_by_email[e][name.strip()] += 1
        if is_bot(name, email):
            bots.add(e)

    parent = {e: e for e in commits_by_email}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_login: dict[str, str] = {}
    by_name: dict[str, str] = {}
    for e in commits_by_email:
        if e in bots:
            continue
        m = NOREPLY_RE.match(e)
        if m:
            login = m.group("login").lower()
            if login in by_login:
                union(by_login[login], e)
            else:
                by_login[login] = e
        for n in names_by_email[e]:
            nn = _norm_name(n)
            if len(nn.split()) < 2:
                continue
            if nn in by_name:
                union(by_name[nn], e)
            else:
                by_name[nn] = e

    groups: dict[str, list[str]] = defaultdict(list)
    for e in commits_by_email:
        groups[find(e)].append(e)

    resolver = IdentityResolver(bot_emails=bots)
    for members in groups.values():
        canonical = max(members, key=lambda m: (commits_by_email[m], m))
        all_names: Counter[str] = Counter()
        github_names: Counter[str] = Counter()
        for m in members:
            all_names.update(names_by_email[m])
            if NOREPLY_RE.match(m):
                github_names.update(names_by_email[m])
            resolver.canonical[m] = canonical
        resolver.display_name[canonical] = (github_names or all_names).most_common(1)[0][0]
        resolver.aliases[canonical] = sorted(members)
    return resolver
