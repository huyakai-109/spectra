#!/usr/bin/env python3
"""spectra.py - engine of the Spectra (spec-driven development for Claude Code).

Python 3.9+, standard library only. Usage:  python3 .claude/scripts/spectra.py <command>   (Windows: py -3 .claude/scripts/spectra.py ...)

  init [--name N] [--set k=v] [--ci]                                          finish setup after copying .claude/ and docs/
  new <slug> [--title T] [--quick|--bug] [--risk low|medium|high]                start a feature (docs/features/NNNN-slug/spec.md)
  add <id> spec|requirements|design|tasks|report                              add a document to a feature
  capability <name>                                                           create a living spec docs/capabilities/<name>.md
  use <id|none>                                                               set the active change
  status [--json] [--all]                                                     board + next step
  lint [target] [--json]                                                      completeness + traceability checks
  trace <id>                                                                  requirement -> criterion -> test -> evidence
  verify [--record ID]                                                        run [commands].verify (+ security)
  approve <id> [spec|tasks] [--run]                                           HUMAN ONLY: approve spec.md (and start the AI)
  accept <id> [--reject REASON] [--force]                                     HUMAN ONLY: accept or reject delivered work
  gate <id>                                                                   autopilot: approve tasks.md by policy
  next <id> [--json]                                                          autopilot: the next step for a change
  autopilot start|status|block|stop [id] [--reason R]                         autopilot run control
  ship <id>                                                                   autopilot: mark the PR ready and enable auto-merge
  check [id] [--stage review|merge] [--pr-body F] [--ci] [--json]             is the change ready? (CI / deliver)
  doctor                                                                      check environment, hooks and repo setup
  hook pre|start|stop                                                         used by Claude Code hooks
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import glob as globmod
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

VERSION = "1.3.0"
MIN_PY = (3, 9)

# Documentation layout (docs-as-code). Folder names say WHAT a document is; WHO writes it (people or AI) is a
# property the hooks enforce: AI edits human-written documents only with the user's confirmation.
#   people: docs/product/ (vision, roadmap), docs/requirements/ (brs-<domain>.md), docs/ux/, features/*/spec.md
#   AI:     features/*/{requirements,design,tasks,report}.md, architecture/overview.md, capabilities/, operations/
P_VISION = "docs/product/vision.md"
P_ROADMAP = "docs/product/roadmap.md"
D_REQS = "docs/requirements"
P_ARCH = "docs/architecture/overview.md"
D_DECISIONS = "docs/architecture/decisions"
D_SPECS = "docs/capabilities"
D_CHANGES = "docs/features"
P_MVP = "docs/features/mvp.md"                # an MVP: the features to build in order, approved together
D_OPS = "docs/operations"
HUMAN_DIRS = ("docs/product/", "docs/requirements/", "docs/ux/")
SPEC_DOCS = ("spec",)                       # written and approved by people
DERIVED_DOCS = ("requirements", "design")   # written by AI from spec.md; covered by the tasks approval
CHANGE_DOCS = ("spec", "requirements", "design", "tasks", "report")
RISK_RANK = {"low": 0, "medium": 1, "high": 2}

DEFAULTS = {
    "project": {"name": "", "stack": ""},
    "language": {"chat": "auto", "docs": "en"},
    "commands": {"verify": "", "security": ""},
    "ui": {"check": "auto", "serve": "", "url": ""},   # UI check: built UI vs mockups in a browser (Playwright MCP)
    "format": {"on_edit": True, "command": "", "lint": "", "files": []},   # after each AI edit: format, then lint
    "ci": {"fix": True, "fix_rounds": 3, "mention": True},                 # CI workflows: fix red checks; @claude
    "deploy": {"dev": "", "staging": "", "production": ""},                # deploy.yml commands per environment
    "maintain": {"schedule": True, "audit": ""},                           # weekly audit -> draft spec for people
    "evals": {"on_pr": True, "timeout": 600},                              # guardrail evals when .claude/ changes
    "jira": {"site": "", "project": "", "email_env": "JIRA_EMAIL", "token_env": "JIRA_API_TOKEN"},   # for later use
    "gates": {
        "code": "enforce",            # enforce | ask | off : source edits need an approved plan
        "bash_writes": "enforce",     # enforce | ask | off : same gate for shell commands that write files
        "lint": "error",              # error | warn | off : approve/check refuse documents with lint errors
        "require_acceptance": True,   # check --stage merge requires accepted: yes
        "free_paths": ["docs/**", "*.md"],
        "on_hook_error": "ask",       # ask | allow : what a crashing guard does for write tools
    },
    "guard": {
        "secret_files": [".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*", "id_ed25519*",
                         "**/secrets/**", "*.tfstate", "*.tfstate.*", ".npmrc", ".pypirc", "**/.aws/credentials"],
        "allow_files": [".env.example", ".env.sample", ".env.template", "*.pub"],
        "protected_paths": [".claude/**", ".github/workflows/**", ".github/CODEOWNERS", "CODEOWNERS",
                            "docs/CODEOWNERS", ".gitlab-ci.yml", ".pre-commit-config.yaml", ".mcp.json"],
        "protected_mode": "ask",      # ask | deny
        "protected_branches": ["main", "master", "release/*", "production"],
        "deploy_prod": [
            r"\bvercel\b.*--prod\b", r"\bnetlify\s+deploy\b.*--prod\b", r"\bdeploy:prod(uction)?\b",
            r"\b(kubectl|helm)\b.*(--context|--kube-context|-n|--namespace)[= ]\S*prod",
            r"\bterraform\b.*\b(apply|destroy)\b.*prod", r"\b(fly|flyctl)\s+deploy\b.*prod",
            r"\bserverless\s+deploy\b.*--stage[= ]prod", r"\b(gcloud|az|aws)\b.*\bdeploy\b.*prod",
            r"\b(npm|pnpm|yarn)\s+run\s+deploy\b.*prod", r"\bwrangler\s+deploy\b.*--env[= ]prod",
        ],
        "risky_commands": [
            r"\bterraform\s+(apply|destroy|import|state\s+(rm|mv|push))\b", r"\bpulumi\s+(up|destroy)\b",
            r"\bkubectl\s+(apply|delete|replace|patch|scale|drain|rollout\s+restart)\b",
            r"\bhelm\s+(install|upgrade|uninstall|rollback)\b",
            r"\b(npm|pnpm|yarn)\s+publish\b", r"\btwine\s+upload\b", r"\bcargo\s+publish\b", r"\bgem\s+push\b",
            r"\bdocker\s+push\b", r"\bdotnet\s+nuget\s+push\b",
            r"\bdotnet\s+ef\s+database\s+(update|drop)\b", r"\befbundle\b",
            r"\bgh\s+(pr\s+merge|release\s+create|workflow\s+run|secret\s+set|repo\s+delete)\b",
            r"\bgit\s+(reset\s+--hard|clean\s+-\w*f|branch\s+-D|filter-branch|filter-repo|update-ref\s+-d)\b",
            r"\bgit\s+commit\b.*--no-verify", r"\bgit\s+push\b.*--no-verify",
            r"\brm\s+-\w*r\w*f|\brm\s+-\w*f\w*r", r"(?i)\b(drop|truncate)\s+(table|database|schema)\b",
            r"\bcurl\b[^|]*\|\s*(sudo\s+)?(sh|bash)\b", r"\bwget\b[^|]*\|\s*(sudo\s+)?(sh|bash)\b",
        ],
    },
    "roles": {
        "read_only": ["code-reviewer", "security-reviewer"],
        "docs_only": ["project-manager", "ux-designer", "system-architect", "verifier"],
    },
    "areas": {   # optional: limit each lead to its paths (gitignore-like globs); empty list = no limit
        "backend": [], "frontend": [], "infra": [], "qa": [],
        "mode": "ask",   # ask | deny when a lead edits outside its area
    },
    "security": {
        "high_risk_keywords": ["auth", "login", "password", "token", "session", "oauth", "permission", "role",
                               "payment", "card", "billing", "pii", "personal data", "encrypt", "secret",
                               "migration", "delete account", "upload", "webhook"],
    },
    "autonomy": {
        "mode": "autopilot",          # autopilot | supervised : who approves tasks.md after a human approved the spec
        "max_auto_risk": "high",      # highest risk whose tasks.md the policy gate may approve
        "human_review": "none",       # none | high | all: pull requests that wait for a code owner instead of auto-merge
        "worktrees": True,            # leads of different areas build in parallel, each in its own git worktree
        "verifier": True,             # review step: an independent verifier runs the app against every criterion
        "stops": ["design", "plan"],  # after the spec, a run waits for people here: design (requirements.md +
                                      # design.md) and plan (tasks.md). approve <id> --no-stops skips both for one feature
        "slice_stops": "first",       # first | each | none : after which slices people look (spec.md > Slices)
        "slice_hint_examples": 8,     # spec.md without Slices: warn above this many acceptance examples (0 = off)
        "slice_hint_mockups": 3,      # ... or from this many mockup files (0 = off)
        "merge": "auto",              # auto = open the PR and enable auto-merge (GitHub merges when required checks pass)
                                      # human = draft PR; a human accepts and merges
        "run_command": "claude -p \"/spectra-run {id}\" --permission-mode auto",   # used by: approve <id> --run
        "max_fix_rounds": 3,          # failed verify/QA/review rounds before autopilot stops and asks
        "stall_limit": 3,             # turns in a row without progress before autopilot stops and asks
    },
}
AREA_OWNERS = {"backend": "backend-lead", "frontend": "frontend-lead", "infra": "devops-engineer", "qa": "qa-engineer"}
WRITE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
READ_TOOLS = ("Read", "Grep", "Glob", "LS", "NotebookRead")
OWNED_REPORT_FIELDS = ("verify", "verify_run", "accepted", "accepted_by", "accepted_at", "merge", "slice",
                       "spec_update", "red", "red_tests", "red_hash", "red_run", "red_lock")
APPROVAL_MARKERS = re.compile(r"(?mi)^\s*(status\s*:\s*approved\b|approved_(by|at|hash|commit)\s*:)")
SPECTRA_BIN = r"(?:\bspectra\.py|(?<![\w/.-])\.?[/\\]?spectra(?:\.cmd)?)['\"]?"   # the engine, or the short command
BASH_APPROVAL = re.compile(SPECTRA_BIN + r"\s+['\"]?(approve|accept|restart|unlock|\$)|approved_hash|approved_commit|accepted_by|"
                           r"\bwrite_meta\b|\bcmd_(approve|accept)\b|\b(import|from)\s+spectra\b|"
                           r"status\s*:\s*approved|^\s*accepted\s*:\s*(yes|no)", re.M)

# ---------------------------------------------------------------- TOML (tomllib, tomli, or a small built-in parser)


def _scan_string(s: str, i: int) -> tuple[str, int]:
    q = s[i]
    if s.startswith(q * 3, i):
        end = s.find(q * 3, i + 3)
        if end < 0:
            raise ValueError("unterminated multi-line string")
        return s[i + 3:end].lstrip("\n"), end + 3
    j, out = i + 1, []
    while j < len(s):
        c = s[j]
        if q == '"' and c == "\\" and j + 1 < len(s):
            nxt = s[j + 1]
            out.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\", "r": "\r"}.get(nxt, "\\" + nxt))
            j += 2
            continue
        if c == q:
            return "".join(out), j + 1
        if c == "\n":
            raise ValueError("newline in string")
        out.append(c)
        j += 1
    raise ValueError("unterminated string")


def _skip_ws(s: str, i: int, newlines: bool = False) -> int:
    while i < len(s):
        if s[i] in " \t\r" or (newlines and s[i] == "\n"):
            i += 1
        elif newlines and s[i] == "#":
            while i < len(s) and s[i] != "\n":
                i += 1
        else:
            break
    return i


def _toml_value(s: str, i: int):
    i = _skip_ws(s, i)
    if i >= len(s):
        raise ValueError("missing value")
    c = s[i]
    if c in "\"'":
        return _scan_string(s, i)
    if c == "[":
        items, i = [], i + 1
        while True:
            i = _skip_ws(s, i, newlines=True)
            if i < len(s) and s[i] == "]":
                return items, i + 1
            val, i = _toml_value(s, i)
            items.append(val)
            i = _skip_ws(s, i, newlines=True)
            if i < len(s) and s[i] == ",":
                i += 1
            elif i < len(s) and s[i] == "]":
                return items, i + 1
            else:
                raise ValueError("bad array")
    m = re.compile(r"[^,\]\s#]+").match(s, i)
    if not m:
        raise ValueError("bad value")
    tok = m.group(0)
    if tok in ("true", "false"):
        return tok == "true", m.end()
    if re.fullmatch(r"[+-]?\d[\d_]*", tok):
        return int(tok.replace("_", "")), m.end()
    if re.fullmatch(r"[+-]?\d[\d_]*\.\d+([eE][+-]?\d+)?", tok):
        return float(tok.replace("_", "")), m.end()
    raise ValueError(f"unsupported value {tok!r}")


def mini_toml(text: str) -> dict:
    """Subset of TOML used by .claude/spectra.toml: tables, strings, numbers, booleans, (multi-line) arrays."""
    data: dict = {}
    cur = data
    i, n = 0, len(text)
    while i < n:
        i = _skip_ws(text, i, newlines=True)
        if i >= n:
            break
        line_no = text.count("\n", 0, i) + 1
        if text[i] == "[":
            m = re.compile(r"\[\s*([A-Za-z0-9_.\-]+)\s*\][ \t]*(#[^\n]*)?(\n|$)").match(text, i)
            if not m:
                raise ValueError(f"line {line_no}: bad table header")
            cur = data
            for part in m.group(1).split("."):
                cur = cur.setdefault(part, {})
            i = m.end()
            continue
        m = re.compile(r"([A-Za-z0-9_\-]+|\"[^\"\n]+\")[ \t]*=").match(text, i)
        if not m:
            raise ValueError(f"line {line_no}: expected key = value")
        key = m.group(1).strip('"')
        try:
            val, i = _toml_value(text, m.end())
        except ValueError as exc:
            raise ValueError(f"line {line_no}: {exc}") from None
        cur[key] = val
        i = _skip_ws(text, i)
        if i < n and text[i] == "#":
            while i < n and text[i] != "\n":
                i += 1
        if i < n and text[i] != "\n":
            raise ValueError(f"line {line_no}: unexpected text after value")
    return data


def load_toml(text: str) -> tuple[dict, str]:
    try:
        import tomllib  # type: ignore
        return tomllib.loads(text), "tomllib"
    except ModuleNotFoundError:
        pass
    try:
        import tomli  # type: ignore
        return tomli.loads(text), "tomli"
    except ModuleNotFoundError:
        return mini_toml(text), "builtin"


# ---------------------------------------------------------------- basics


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="minutes")


def find_root(start: str | None = None) -> Path | None:
    try:
        p = Path(start or os.getcwd()).resolve()
    except OSError:
        p = Path(os.getcwd())
    for d in [p, *p.parents]:
        if (d / ".claude" / "spectra.toml").is_file():
            return d
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env).resolve() if env and (Path(env) / ".claude" / "spectra.toml").is_file() else None


def load_config(root: Path) -> dict:
    cfg = json.loads(json.dumps(DEFAULTS))
    cfg["_parser"] = ""
    try:
        data, parser = load_toml((root / ".claude" / "spectra.toml").read_text(encoding="utf-8"))
        cfg["_parser"] = parser
        for sect, values in data.items():
            if isinstance(values, dict):
                cfg.setdefault(sect, {}).update(values)
    except Exception as exc:  # keep running on defaults, but say so everywhere
        cfg["_error"] = str(exc)
    return cfg


def matches(rel: str, patterns) -> bool:
    """gitignore-like: patterns without '/' match the file name anywhere; '**' spans folders."""
    rel = rel.replace("\\", "/").strip("/")
    for pat in patterns or []:
        pat = str(pat).strip()
        if not pat:
            continue
        anchored = pat.startswith("/")
        pat = pat.lstrip("/")
        target = rel if ("/" in pat or anchored) else rel.rsplit("/", 1)[-1]
        rx = "^" + re.escape(pat).replace(r"\*\*/", "(?:.*/)?").replace(r"/\*\*", "(?:/.*)?") \
            .replace(r"\*\*", ".*").replace(r"\*", "[^/]*").replace(r"\?", "[^/]") + "$"
        if re.match(rx, target):
            return True
    return False


def _win_path(s: str) -> str:
    """Git Bash on Windows writes /c/Users/...; Python on Windows needs C:/Users/..."""
    if os.name == "nt":
        m = re.match(r"^/([a-zA-Z])(/.*)?$", s.replace("\\", "/"))
        if m:
            return f"{m.group(1)}:{m.group(2) or '/'}"
    return s


def rel_path(root: Path, path: str, cwd: str | None = None) -> str | None:
    """Repository-relative posix path, '' for the root itself, None when outside the repository."""
    if not path:
        return None
    s = _win_path(os.path.expanduser(str(path)))
    p = Path(s)
    if not p.is_absolute():
        p = Path(_win_path(cwd or str(root))) / p
    ap, ar = os.path.realpath(str(p)), os.path.realpath(str(root))
    ap_c, ar_c = os.path.normcase(ap), os.path.normcase(ar)
    if ap_c == ar_c:
        return ""
    prefix = ar_c.rstrip("\\/") + os.sep
    if not ap_c.startswith(prefix):
        return None
    return ap[len(prefix):].replace("\\", "/")


def cmds(root: Path | None, text: str) -> str:
    return text


def git(root: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def as_list(value) -> list[str]:
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    s = str(value or "").strip().strip("[]")
    return [x.strip().strip("'\"") for x in s.split(",") if x.strip().strip("'\"")]


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:40] or "change"


# ---------------------------------------------------------------- documents (front matter, sections, approval)

FM = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)


def _fm_value(v: str):
    v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
    if v.startswith("[") and v.endswith("]"):
        return as_list(v)
    return v.strip('"').strip("'")


def parse_doc(text: str) -> tuple[dict, str]:
    m = FM.match(text or "")
    if not m:
        return {}, text or ""
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.lstrip().startswith("#"):
            k, v = line.split(":", 1)
            meta[k.strip()] = _fm_value(v)
    return meta, text[m.end():]


def read_doc(path: Path) -> tuple[dict, str]:
    return parse_doc(path.read_text(encoding="utf-8")) if path.is_file() else ({}, "")


def write_meta(path: Path, updates: dict) -> None:
    text = path.read_text(encoding="utf-8")
    m = FM.match(text)
    lines = m.group(1).splitlines() if m else []
    body = text[m.end():] if m else text
    keys = [l.split(":", 1)[0].strip() if ":" in l else None for l in lines]
    for k, v in updates.items():
        v = ("[" + ", ".join(v) + "]") if isinstance(v, list) else str(v)
        if k in keys:
            idx = keys.index(k)
            cm = re.search(r"(\s+#.*)$", lines[idx].split(":", 1)[1])
            lines[idx] = f"{k}: {v}" + (cm.group(1) if cm else "")
        else:
            lines.append(f"{k}: {v}")
            keys.append(k)
    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + body, encoding="utf-8")


def content_hash(body: str) -> str:
    """Hash of the document body. Ticking checkboxes does not count as a change."""
    norm = re.sub(r"- \[[xX]\]", "- [ ]", body.replace("\r\n", "\n"))
    norm = "\n".join(l.rstrip() for l in norm.strip().splitlines())
    return hashlib.sha256(norm.encode()).hexdigest()[:12]


def approval_body(path: Path, body: str) -> str:
    """What an approval covers. tasks.md of a feature also covers what the plan was made from: requirements.md,
    design.md and contracts/ (AI-written). Changing any of them after approval reopens the gate."""
    if not re.match(r"\d{4}-", path.parent.name):
        return body
    if path.name == "spec.md":
        mdir = path.parent / "mockups"
        if mdir.is_dir():
            for f in sorted(p for p in mdir.rglob("*") if p.is_file()):
                body += f"\n\n--- mockups/{f.relative_to(mdir).as_posix()}\n" + \
                        hashlib.sha256(f.read_bytes()).hexdigest()
        return body
    if path.name != "tasks.md":
        return body
    for name in ("requirements.md", "design.md"):
        f = path.parent / name
        if f.is_file():
            body += f"\n\n--- {name}\n" + parse_doc(f.read_text(encoding="utf-8", errors="replace"))[1]
    cdir = path.parent / "contracts"
    if cdir.is_dir():
        for f in sorted(p for p in cdir.rglob("*") if p.is_file()):
            body += f"\n\n--- contracts/{f.relative_to(cdir).as_posix()}\n" + f.read_text(encoding="utf-8", errors="replace")
    return body


def doc_state(path: Path) -> str:
    """missing | todo (template not filled) | draft | approved | stale (edited after approval)"""
    if not path.is_file():
        return "missing"
    meta, body = read_doc(path)
    status = meta.get("status", "draft")
    if status == "todo":
        return "todo"
    if status != "approved":
        return "draft"
    return "approved" if meta.get("approved_hash") == content_hash(approval_body(path, body)) else "stale"


def combined_state(paths) -> str:
    """State of a set of documents approved together: the least advanced one wins."""
    states = [doc_state(p) for p in paths]
    for s in ("missing", "todo", "stale", "draft"):
        if s in states:
            return s
    return "approved"


def approved_by_human(path: Path) -> bool:
    by = str(read_doc(path)[0].get("approved_by", ""))
    return doc_state(path) == "approved" and bool(by) and not by.startswith("policy:")


COMMENT = re.compile(r"<!--.*?-->", re.S)
HEADING = re.compile(r"(?m)^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")


def norm_heading(h: str) -> str:
    h = re.sub(r"^\s*(\d+(\.\d+)*\.?|[A-Z]\.)\s+", "", h.strip().lower())
    h = re.sub(r"\s*\(.*?\)\s*$", "", h)
    return re.sub(r"[^a-z0-9 /&+-]", "", h).strip()


def sections(body: str) -> dict[str, str]:
    """Normalised heading -> content (until the next heading of the same or a higher level). HTML comments removed."""
    text = COMMENT.sub("", body)
    fence = [(m.start(), m.end()) for m in re.finditer(r"(?ms)^```.*?^```", text)]
    heads = [(m.start(), m.end(), len(m.group(1)), norm_heading(m.group(2))) for m in HEADING.finditer(text)
             if not any(a <= m.start() < b for a, b in fence)]
    out: dict[str, str] = {}
    for i, (start, end, level, name) in enumerate(heads):
        stop = len(text)
        for s2, _, l2, _ in heads[i + 1:]:
            if l2 <= level:
                stop = s2
                break
        out.setdefault(name, text[end:stop])
    return out


def section(secs: dict[str, str], *names: str) -> str | None:
    for n in names:
        n = norm_heading(n)
        for k, v in secs.items():
            if k == n:
                return v
        for k, v in secs.items():
            if k.startswith(n):
                return v
    return None


PLACEHOLDER = re.compile(r"(\s\.\.\.[,.]?(\s|$))|(<[a-z][a-z /|-]{2,}>)|^\s*[-*]\s*(\[[ xX]\]\s*)?[A-Z]+-\d+\s*:?\s*$", re.M)


def meaningful(text: str | None) -> list[str]:
    """Lines that carry content: no comments, empty bullets, table headers/separators or empty table rows."""
    if not text:
        return []
    lines = [l.rstrip() for l in COMMENT.sub("", text).splitlines()]
    sep = re.compile(r"\|?[\s:\-|]+\|?")
    out = []
    for i, l in enumerate(lines):
        s = l.strip()
        if not s or re.fullmatch(r"[-*]|\d+\.|>|[-*]\s*\[[ xX]\]", s) or s.startswith("#") or s.startswith("```"):
            continue
        if sep.fullmatch(s) and "-" in s:
            continue
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if s.startswith("|") and nxt and sep.fullmatch(nxt) and "-" in nxt:
            continue
        if re.fullmatch(r"\|(\s*\|)+", s):
            continue
        out.append(s)
    return out


def filled(text: str | None) -> bool:
    return bool(meaningful(text))


# ---------------------------------------------------------------- changes


TASK_LINE = re.compile(r"(?m)^\s*- \[([ xX])\]\s*(?:\*\*)?T(\d+)\b\s*:?\s*(?:\*\*)?\s*([^\n]*)")


def task_field(block: str, label: str) -> str:
    m = re.search(rf"(?im)^\s*[-*]\s*{label}[^:\n]*:[ \t]*(\S[^\n]*)?$", block)
    return (m.group(1) or "").strip() if m else ""


def split_files(text: str) -> list[str]:
    items = re.findall(r"`([^`\n]+)`", text) or re.split(r"[,;]", text)
    out = []
    for x in items:
        x = re.sub(r"\s*\((new|changed|deleted|existing)\)\s*$", "", x.strip(), flags=re.I).strip().strip("`")
        if x and x.lower() not in ("n/a", "none", "-"):
            out.append(x.split("::")[0].strip())
    return out


class Change:
    def __init__(self, path: Path):
        self.path, self.id, self.slug = path, path.name[:4], path.name[5:]

    def doc(self, name: str) -> Path:
        return self.path / f"{'tasks' if name == 'plan' else name}.md"

    @property
    def quick(self) -> bool:
        return not self.doc("spec").exists() and read_doc(self.doc("tasks"))[0].get("lane") == "quick"

    @property
    def bug(self) -> bool:
        """Bug lane: a quick change that starts with a failing test, locked until the pull request is open."""
        return self.quick and str(read_doc(self.doc("tasks"))[0].get("bug", "")).lower() in ("true", "yes")

    @property
    def title(self) -> str:
        for n in ("spec", "requirements", "tasks"):
            t = read_doc(self.doc(n))[0].get("title")
            if t:
                return str(t)
        return self.slug

    @property
    def risk(self) -> str:
        """The highest risk set in spec.md (people), requirements.md (AI) or tasks.md: the AI may raise it, not lower it."""
        found = [str(read_doc(self.doc(n))[0].get("risk", "")).lower() for n in ("spec", "requirements", "tasks")]
        found = [r for r in found if r in RISK_RANK]
        return max(found, key=RISK_RANK.get) if found else "medium"

    @property
    def jira(self) -> str:
        return str(read_doc(self.doc("spec"))[0].get("jira", "")).strip()

    @property
    def capabilities(self) -> list[str]:
        return as_list(read_doc(self.doc("requirements"))[0].get("capabilities", ""))

    def spec_state(self) -> str:
        """spec.md: written and approved by people."""
        return combined_state([self.doc(n) for n in SPEC_DOCS])

    def derived_state(self) -> str:
        """requirements.md + design.md written by AI from spec.md: missing | todo | draft (written)."""
        states = [doc_state(self.doc(n)) for n in DERIVED_DOCS]
        for s in ("missing", "todo"):
            if s in states:
                return s
        return "draft"

    def spec_by_human(self) -> bool:
        return all(approved_by_human(self.doc(n)) for n in SPEC_DOCS)

    def stops(self, cfg: dict) -> set:
        """Where a run waits for a person after the spec: [autonomy].stops; none when the spec was approved with
        --no-stops; always both in supervised mode."""
        if not autopilot_on(cfg):
            return {"design", "plan"}
        if str(read_doc(self.doc("spec"))[0].get("stops", "")).strip().lower() == "none":
            return set()
        conf = cfg["autonomy"].get("stops", ["design", "plan"])
        if isinstance(conf, str):
            conf = conf.split(",")
        return {str(x).strip().lower() for x in conf if str(x).strip()}

    def design_approved(self) -> bool:
        return all(approved_by_human(self.doc(n)) for n in DERIVED_DOCS)

    def task_list(self) -> list[dict]:
        clean = COMMENT.sub("", section(sections(read_doc(self.doc("tasks"))[1]), "tasks") or "")
        ms = list(TASK_LINE.finditer(clean))
        out = []
        for i, m in enumerate(ms):
            block = clean[m.start():ms[i + 1].start() if i + 1 < len(ms) else len(clean)]
            area = (task_field(block, "Area").split() or [""])[0].lower().strip(",.")
            out.append({"id": f"T{m.group(2)}", "done": m.group(1) in "xX", "title": m.group(3).strip(), "area": area,
                        "files": split_files(task_field(block, "Files")),
                        "depends": [f"T{x}" for x in re.findall(r"\bT(\d+)\b", task_field(block, "Depends on"))],
                        "slice": int((re.findall(r"\d+", task_field(block, "Slice")) or ["1"])[0])})
        return out

    def slices(self) -> list[str]:
        """Ordered slices from spec.md > Slices (1. ..., 2. ...); none when the section is empty."""
        if self.quick:
            return []
        text = COMMENT.sub("", section(sections(read_doc(self.doc("spec"))[1]), "slices") or "")
        return [m.group(1).strip() for m in re.finditer(r"(?m)^\s*\d+[.)]\s+(\S.*)$", text)]

    def slice_now(self) -> int:
        try:
            return max(1, int(self.report().get("slice", 1) or 1))
        except (TypeError, ValueError):
            return 1

    def open_tasks(self) -> list[dict]:
        """Tasks of the current and earlier slices that are not done yet."""
        cur = self.slice_now()
        return [t for t in self.task_list() if not t["done"] and t["slice"] <= cur]

    def tasks(self) -> tuple[int, int]:
        tl = self.task_list()
        return sum(1 for t in tl if t["done"]), len(tl)

    def report(self) -> dict:
        return read_doc(self.doc("report"))[0]

    def code_allowed(self) -> tuple[bool, str]:
        if not self.quick and self.spec_state() != "approved":
            return False, f"spec.md is {self.spec_state()} (people approve it)"
        st = doc_state(self.doc("tasks"))
        if st != "approved":
            return False, f"tasks.md is {st}"
        if self.report().get("status") == "shipped":
            return False, "the change is shipped; start a new change"
        return True, ""

    def stage(self, auto: bool = False, stops=None) -> tuple[str, str]:
        """(stage, next step). auto: background runs are allowed. stops: where a run waits for people."""
        n = int(self.id)
        stops = {"design", "plan"} if stops is None else stops
        approve = f"you approve: python3 .claude/scripts/spectra.py approve {n}"
        run = f"/spectra-run {self.id}" if auto else ""
        if not self.quick:
            st = self.spec_state()
            if st in ("missing", "todo"):
                return "spec", f"people write {self.path.name}/spec.md (/spectra-specify {self.id})"
            if st != "approved":
                return "spec", approve + ("  (edited after approval)" if st == "stale" else "")
            if self.derived_state() in ("missing", "todo"):
                return "design", f"/spectra-design {self.id}" + (f" or {run}" if run else "")
            if "design" in stops and not self.design_approved():
                return "design", approve + " design  (requirements.md: product owner; design.md: developer)"
        st = doc_state(self.doc("tasks"))
        if st in ("missing", "todo"):
            return "plan", f"/spectra-plan {self.id}" + (f" or {run}" if run else "")
        if st != "approved":
            if run and not self.quick and "plan" not in stops:
                return "plan", run + "  (policy gate)"
            return "plan", approve + " plan" + ("  (edited after approval)" if st == "stale" else "")
        done, total = self.tasks()
        r = self.report()
        build = f"/spectra-build {self.id}" + (f" or {run}" if run else "")
        if total and self.open_tasks():
            sl = self.slices()
            where = f", slice {self.slice_now()}/{len(sl)}" if len(sl) > 1 else ""
            return "build", f"{build}  ({done}/{total} tasks{where})"
        if r.get("rework") == "pending":
            return "rework", f"{build}  (rework: {r.get('rework_reason', '')})"
        if r.get("verify") != "pass":
            return "verify", f"{build}  (verify)"
        if not self.quick and r.get("qa") != "pass":
            return "qa", f"{build}  (QA)"
        if r.get("review") != "done" or str(r.get("open_issues", "0")) not in ("0", ""):
            return "review", f"{build}  (review)"
        if self.risk == "high" and r.get("security_review") != "done":
            return "security", f"{build}  (security review)"
        slices, cur = self.slices(), self.slice_now()
        if len(slices) > 1 and cur < len(slices):
            return f"slice {cur}/{len(slices)}", (f"slice {cur} done: {PY_CMD} next {n} says whether you try it "
                                                  f"(approve {n} slice --run) or the AI goes on")
        if r.get("accepted") != "yes":
            if r.get("accepted") == "no":
                return "rejected", f"{build}  (rework)"
            if r.get("merge") == "auto":
                return "merging", f"auto-merge on {r.get('pr', 'the PR')}: GitHub merges when the required checks pass"
            return "accept", f"{build}  (then you accept: python3 .claude/scripts/spectra.py accept {n})"
        if r.get("status") != "shipped":
            return "release", "a human merges the PR and deploys with the runbook in report.md"
        return "done", "-"


def changes(root: Path) -> list[Change]:
    d = root / D_CHANGES
    return [Change(p) for p in sorted(d.iterdir()) if p.is_dir() and re.match(r"\d{4}-", p.name)] if d.is_dir() else []


def get_change(root: Path, ident) -> Change | None:
    ident = str(ident or "").strip()
    if ident.isdigit():
        ident = ident.zfill(4)
    return next((c for c in changes(root) if ident in (c.id, c.path.name, c.slug)), None) if ident else None


def mvp_ids(root: Path) -> list[str]:
    """Feature ids listed in docs/features/mvp.md > Features, in build order (1. 0001-login - ...)."""
    path = root / P_MVP
    if not path.is_file():
        return []
    text = COMMENT.sub("", section(sections(read_doc(path)[1]), "features") or "")
    out = []
    for m in re.finditer(r"(?m)^\s*\d+[.)]\s+.*?\b(\d{4})-[\w-]+", text):
        if m.group(1) not in out:
            out.append(m.group(1))
    return out


def queue_state(root: Path) -> dict:
    return load_state(root).get("queue") or {}


def queue_rest(root: Path, c: Change) -> list[str]:
    """Features after c in the running MVP queue."""
    ids = queue_state(root).get("ids") or []
    return ids[ids.index(c.id) + 1:] if c.id in ids else []


def pr_state(root: Path, pr: str) -> str | None:
    """MERGED | OPEN | CLOSED from GitHub, or None when it cannot be asked (no PR, no gh)."""
    pr = str(pr or "").strip()
    if not pr or not shutil.which("gh"):
        return None
    r = subprocess.run(["gh", "pr", "view", pr, "--json", "state", "-q", ".state"], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return r.stdout.strip().upper() or None


def resolve(root: Path, ident) -> Change:
    """The feature a person means: a number (1 or 0001), a name (product-approval), or nothing = the active one."""
    c = get_change(root, ident) if str(ident or "").strip() else active(root)
    if c:
        return c
    names = ", ".join(f"{x.id} {x.slug}" for x in changes(root)) or "none yet"
    sys.exit(f"No feature {ident}." if str(ident or "").strip() else
             f"No active feature: name one (number or name). Features: {names}")


def state_dir(root: Path) -> Path:
    """Runtime files (gitignored): state.json, .heartbeat, .autopilot-session, runs/."""
    d = root / ".claude" / "state"
    d.mkdir(parents=True, exist_ok=True)
    return d


def state_file(root: Path) -> Path:
    return state_dir(root) / "state.json"


def load_state(root: Path) -> dict:
    try:
        data = json.loads(state_file(root).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(root: Path, data: dict) -> None:
    try:
        state_file(root).write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def current_branch(root: Path) -> str:
    return git(root, "symbolic-ref", "--short", "-q", "HEAD") or git(root, "rev-parse", "--abbrev-ref", "HEAD")


def active(root: Path) -> Change | None:
    c = get_change(root, load_state(root).get("active"))
    if c:
        return c
    m = re.search(r"(?:^|/)(\d{4})-", os.environ.get("GITHUB_HEAD_REF", "") or current_branch(root))
    return get_change(root, m.group(1)) if m else None


def set_active(root: Path, cid: str | None) -> None:
    st = load_state(root)
    st["active"] = cid
    save_state(root, st)


def autopilot_on(cfg: dict) -> bool:
    return str(cfg.get("autonomy", {}).get("mode", "autopilot")).lower() == "autopilot"


def overlaps(a, b) -> bool:
    for x in a:
        for y in b:
            x2, y2 = x.rstrip("/"), y.rstrip("/")
            if x2 == y2 or x2.startswith(y2 + "/") or y2.startswith(x2 + "/") or fnmatch.fnmatch(x2, y2) \
                    or fnmatch.fnmatch(y2, x2):
                return True
    return False


def build_wave(c: Change) -> list[dict]:
    """Open tasks that can start now: one batch per area (its owner builds them in order); batches of different
    areas run in parallel because their files do not overlap. A task waits for its 'Depends on' tasks.
    Only tasks of the current slice (and earlier ones) are built."""
    tl = [t for t in c.task_list() if t["slice"] <= c.slice_now()]
    ids = {t["id"] for t in tl}
    done = {t["id"] for t in tl if t["done"]}
    batches: dict[str, dict] = {}
    closed: set[str] = set()
    queued: dict[str, str] = {}
    for t in tl:
        if t["done"]:
            continue
        area = t["area"] or "unknown"
        if area in closed:
            continue
        deps_ok = all(d in done or queued.get(d) == area for d in t["depends"] if d in ids)
        clash = any(overlaps(t["files"], b["files"]) for a, b in batches.items() if a != area)
        if not deps_ok or clash:
            closed.add(area)
            continue
        b = batches.setdefault(area, {"area": area, "owner": AREA_OWNERS.get(area, "orchestrator"), "tasks": [],
                                      "files": []})
        b["tasks"].append(t["id"])
        b["files"] += [f for f in t["files"] if f not in b["files"]]
        queued[t["id"]] = area
    return list(batches.values())


# ---------------------------------------------------------------- lint (completeness + traceability)


class Findings:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def err(self, where: str, msg: str):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str):
        self.warnings.append(f"{where}: {msg}")

    def extend(self, other: "Findings"):
        self.errors += other.errors
        self.warnings += other.warnings


FR_DEF = re.compile(r"(?m)^\s*[-*]\s*(?:\*\*)?FR-(\d+)\b")
NFR_DEF = re.compile(r"(?m)^\s*[-*]\s*(?:\*\*)?NFR-(\d+)\b[^\n]*")
AC_DEF = re.compile(r"(?m)^\s*[-*]\s*(?:\[[ xX]\]\s*)?(?:\*\*)?AC-(\d+)\b([^\n]*)")
TASK_DEF = re.compile(r"(?m)^\s*- \[[ xX]\]\s*(?:\*\*)?T(\d+)\b[^\n]*")


def acs_of(text: str | None) -> dict[str, str]:
    return {m.group(1): m.group(2) for m in AC_DEF.finditer(COMMENT.sub("", text or ""))}


def change_acs(c: Change) -> dict[str, str]:
    if c.quick:
        return acs_of(section(sections(read_doc(c.doc("tasks"))[1]), "context"))
    return acs_of(section(sections(read_doc(c.doc("requirements"))[1]), "acceptance criteria"))


def keyword_hits(cfg: dict, text: str) -> list[str]:
    low = COMMENT.sub("", text).lower()
    return sorted({k for k in cfg["security"].get("high_risk_keywords", [])
                   if re.search(r"\b" + re.escape(str(k).lower()) + r"\b", low)})


def _required(f: Findings, where: str, secs: dict, names) -> None:
    for name in names:
        if not filled(section(secs, name)):
            f.err(where, f"section '{name}' is empty")


def lint_baseline_doc(root: Path, rel: str, required, optional=(), placeholders_are_errors=False) -> Findings:
    f = Findings()
    meta, body = read_doc(root / rel)
    if not body:
        f.err(rel, "missing")
        return f
    secs = sections(body)
    _required(f, rel, secs, required)
    for name in optional:
        if section(secs, name) is not None and not filled(section(secs, name)):
            f.warn(rel, f"section '{name}' is empty (write 'N/A' if it does not apply)")
    if PLACEHOLDER.search(COMMENT.sub("", body)):
        (f.err if placeholders_are_errors else f.warn)(rel, "template placeholders left (... or <...>)")
    return f


def lint_product(root: Path) -> Findings:
    """Human-written product documents: warnings only (people own them)."""
    f = lint_baseline_doc(root, P_VISION, ("vision", "users", "goals and success metrics", "scope"))
    out = Findings()
    out.warnings = f.errors + f.warnings
    return out


MERMAID = re.compile(r"(?m)^```mermaid[ \t]*$")
# System design diagrams the architecture overview must draw: section -> what the diagram shows.
ARCH_DIAGRAMS = (("context", "context diagram (users and external systems)"),
                 ("building blocks", "container diagram, drawn with ```spectra-draw (.claude/references/architecture/diagrams.md)"),
                 ("runtime view", "sequence diagram of a key scenario"),
                 ("deployment", "deployment diagram (where each container runs)"),
                 ("data model", "erDiagram of the database (backend-lead)"))
NOT_APPLICABLE = re.compile(r"(?i)^\s*(n/?a|none|not applicable)\b")


# ---------------------------------------------------------------- drawings (spectra draw)
DRAW_BLOCK = re.compile(r"(?ms)^```spectra-draw[ \t]+([\w-]+)[ \t]*\n(.*?)^```[ \t]*$")


def draw_blocks(md: Path) -> list[tuple[str, str, Path]]:
    """(name, spec, svg path) for every ```spectra-draw <name> block of a document (not inside HTML comments)."""
    if not md.is_file():
        return []
    text = COMMENT.sub("", md.read_text(encoding="utf-8"))
    return [(m[1], m[2], md.with_name(f"{md.stem}-{m[1]}.svg")) for m in DRAW_BLOCK.finditer(text)]


def draw_tag(spec: str) -> str:
    return "spectra-draw:" + hashlib.sha256(spec.strip().encode("utf-8")).hexdigest()[:12]


def draw_renderer():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import spectra_draw                     # .claude/scripts/spectra_draw.py
    return spectra_draw


def draw_docs(root: Path) -> list[Path]:
    return sorted((root / "docs").rglob("*.md")) if (root / "docs").is_dir() else []


def lint_drawings(root: Path, md: Path, f: Findings) -> None:
    """Warn when a drawing is missing, out of date, or its spec has a problem (an arrow through a box)."""
    rel = md.relative_to(root).as_posix() if md.is_absolute() else str(md)
    for name, spec, svg in draw_blocks(md):
        errs = draw_renderer().render(spec)[1]
        for e in errs:
            f.warn(rel, f"drawing '{name}': {e}")
        if not errs and (not svg.is_file() or draw_tag(spec) not in svg.read_text(encoding="utf-8")):
            f.warn(rel, f"drawing '{name}' is {'missing' if not svg.is_file() else 'out of date'}: "
                        f"run {PY_CMD} draw")


def lint_architecture(root: Path) -> Findings:
    f = lint_baseline_doc(root, P_ARCH, ("goals and quality goals", "context", "solution strategy",
                                         "building blocks", "deployment", "security", "test strategy", "operations"),
                          ("backend conventions", "frontend conventions", "delivery pipeline"))
    meta, body = read_doc(root / P_ARCH)
    if body and meta.get("status") != "todo":
        secs = sections(body)          # comments removed: the template's example diagrams do not count
        for name, what in ARCH_DIAGRAMS:
            text = section(secs, name)
            if (text is not None and not MERMAID.search(text) and not DRAW_BLOCK.search(text)
                    and not NOT_APPLICABLE.match(text)):
                f.warn(P_ARCH, f"section '{name}' has no diagram: add a {what}")
        lint_drawings(root, root / P_ARCH, f)
    return f


def lint_human_spec(root: Path, cfg: dict, c: Change) -> Findings:
    """spec.md is written by people in plain language: check only what the AI cannot work without."""
    f, where = Findings(), f"{c.path.name}/spec.md"
    meta, body = read_doc(c.doc("spec"))
    if not body:
        f.err(where, "missing")
        return f
    if meta.get("status") == "todo":
        f.err(where, "still a template (status: todo); fill it, then set status: draft")
    secs = sections(body)
    _required(f, where, secs, ("goal", "what it should do", "acceptance examples"))
    for name in ("users", "business rules", "out of scope"):
        if not filled(section(secs, name)):
            f.warn(where, f"section '{name}' is empty; the AI will ask or assume (assumptions go to report.md)")
    if filled(section(secs, "open questions")):
        f.err(where, "open questions remain: answer them in the spec before approving (the AI runs without you)")
    if PLACEHOLDER.search(COMMENT.sub("", body)):
        f.warn(where, "template placeholders left (... or <...>)")
    if c.jira and not JIRA_KEY.match(c.jira):
        f.warn(where, f"jira: '{c.jira}' is not a ticket key like ABC-123")
    _hint_slices(f, where, cfg, c, secs)
    return f


def _hint_slices(f: Findings, where: str, cfg: dict, c: Change, secs) -> None:
    """A big spec without Slices runs in one go after approval: warn, so people choose that on purpose."""
    if c.quick or c.slices():
        return
    examples = len(re.findall(r"(?m)^\s*(?:[-*]|\d+[.)])\s+\S",
                              COMMENT.sub("", section(secs, "acceptance examples") or "")))
    mockups = len(set(re.findall(r"mockups/[\w./-]+?\.html", COMMENT.sub("", section(secs, "mockups") or ""))))
    max_examples = int(cfg["autonomy"].get("slice_hint_examples", 8) or 0)
    max_mockups = int(cfg["autonomy"].get("slice_hint_mockups", 3) or 0)
    if (max_examples and examples > max_examples) or (max_mockups and mockups >= max_mockups):
        f.warn(where, f"big feature without Slices ({examples} acceptance examples, {mockups} mockups): after approval "
                      "the AI builds it in one go. Consider 2-4 slices under spec.md > Slices (/spectra-specify step 5), "
                      "or leave it empty if one go is what you want")


def lint_requirements(root: Path, cfg: dict, c: Change) -> Findings:
    f, where = Findings(), f"{c.path.name}/requirements.md"
    meta, body = read_doc(c.doc("requirements"))
    if not body:
        f.err(where, "missing")
        return f
    if meta.get("status") == "todo":
        f.err(where, "still a template (status: todo)")
    secs = sections(body)
    _required(f, where, secs, ("source", "business need", "requirements", "acceptance criteria", "ux", "out of scope",
                               "traceability"))
    risk = str(meta.get("risk", "")).lower()
    if risk not in RISK_RANK:
        f.err(where, "front matter 'risk' must be low, medium or high")
    caps = as_list(meta.get("capabilities", ""))
    if not caps:
        f.err(where, f"front matter 'capabilities' is empty (which living specs in {D_SPECS}/ does this change?)")
    delta = section(secs, "spec delta") or ""
    for cap in caps:
        if cap.lower() not in delta.lower():
            f.err(where, f"'Spec delta' has nothing for capability '{cap}'")
    req = COMMENT.sub("", section(secs, "requirements") or "")
    frs = sorted(set(FR_DEF.findall(req)), key=int)
    if not frs:
        f.err(where, "no functional requirement (- FR-1: When <trigger>, the system shall <response>)")
    for m in NFR_DEF.finditer(req):
        line = m.group(0)
        if not re.search(r"\d", line.split(":", 1)[-1]) and "n/a" not in line.lower():
            f.err(where, f"NFR-{m.group(1)} has no measurable target (number or pass/fail check)")
    acs = acs_of(section(secs, "acceptance criteria"))
    if not acs:
        f.err(where, "no acceptance criterion (- [ ] AC-1 (FR-1): Given ..., when ..., then ...)")
    covered = set()
    for n, rest in acs.items():
        covered |= set(re.findall(r"FR-(\d+)", rest))
        if not re.search(r"(?is)\bgiven\b.*\bwhen\b.*\bthen\b", rest):
            f.err(where, f"AC-{n} is not Given/When/Then (keep these keywords in English)")
    for fr in frs:
        if fr not in covered:
            f.err(where, f"FR-{fr} has no acceptance criterion referencing it")
    hits = keyword_hits(cfg, body + read_doc(c.doc("design"))[1] + read_doc(c.doc("spec"))[1])
    if risk == "low" and hits:
        f.warn(where, f"risk is low but the spec mentions {', '.join(hits[:5])}: check the risk level")
    if filled(section(secs, "open questions")):
        f.warn(where, "open questions remain; answer them or confirm they do not block approval")
    if PLACEHOLDER.search(COMMENT.sub("", body)):
        f.err(where, "template placeholders left (... or <...>)")
    return f


def lint_design(root: Path, cfg: dict, c: Change) -> Findings:
    f, where = Findings(), f"{c.path.name}/design.md"
    meta, body = read_doc(c.doc("design"))
    if not body:
        f.err(where, "missing")
        return f
    if meta.get("status") == "todo":
        f.err(where, "still a template (status: todo)")
    secs = sections(body)
    _required(f, where, secs, ("approach and components", "interfaces and contracts", "data changes", "observability"))
    risk = c.risk
    sec_text = section(secs, "security and privacy", "security")
    if risk in ("medium", "high") and not filled(sec_text):
        f.err(where, f"risk is {risk}: 'Security and privacy' (threat model) must be filled")
    if risk == "high" and not re.search(r"(?i)(spoof|tamper|repudiat|information disclosure|denial of service|"
                                        r"elevation of privilege)", sec_text or ""):
        f.err(where, "risk is high: add a STRIDE threat table under 'Security and privacy'")
    if risk in ("medium", "high") and not filled(section(secs, "feasibility review")):
        f.warn(where, f"risk is {risk}: the affected leads should add their notes under 'Feasibility review'")
    data = section(secs, "data changes")
    if filled(data) and not NOT_APPLICABLE.match(data) and not re.search(r"(?m)^\s*erDiagram\b", data):
        f.warn(where, "'Data changes' has no Mermaid erDiagram: backend-lead draws the new and changed tables")
    lint_drawings(root, c.doc("design"), f)
    if PLACEHOLDER.search(COMMENT.sub("", body)):
        f.err(where, "template placeholders left (... or <...>)")
    return f


def plan_review_open(c: Change) -> tuple[bool, int]:
    """(Plan review filled?, number of open Important findings in it)."""
    text = COMMENT.sub("", section(sections(read_doc(c.doc("tasks"))[1]), "plan review") or "")
    rows = [l for l in text.splitlines() if re.search(r"(?i)\bimportant\b", l) and re.search(r"(?i)\bopen\b", l)]
    return filled(text), len(rows)


def lint_tasks(root: Path, cfg: dict, c: Change) -> Findings:
    f, where = Findings(), f"{c.path.name}/tasks.md"
    meta, body = read_doc(c.doc("tasks"))
    if not body:
        f.err(where, "missing")
        return f
    if meta.get("status") == "todo":
        f.err(where, "still a template (status: todo)")
    secs = sections(body)
    clean = COMMENT.sub("", section(secs, "tasks") or "")
    tasks = list(TASK_DEF.finditer(clean))
    if not tasks:
        f.err(where, "no task (- [ ] T1: ...)")
    ids = {t["id"] for t in c.task_list()}
    for i, m in enumerate(tasks):
        end = tasks[i + 1].start() if i + 1 < len(tasks) else len(clean)
        block = clean[m.start():end]
        tid = f"T{m.group(1)}"
        for label in ("Area", "Files", "Test", "Done when"):
            mm = re.search(rf"(?im)^\s*[-*]\s*{label}[^:\n]*:[ \t]*(\S[^\n]*)?$", block)
            if not mm or not (mm.group(1) or "").strip():
                f.err(where, f"{tid} has no '{label}:'")
        am = re.search(r"(?im)^\s*[-*]\s*Area\s*:\s*([A-Za-z]+)", block)
        if am and am.group(1).lower() not in AREA_OWNERS:
            f.err(where, f"{tid} Area must be one of {', '.join(AREA_OWNERS)}")
        for d in re.findall(r"\bT(\d+)\b", task_field(block, "Depends on")):
            if f"T{d}" not in ids or f"T{d}" == tid:
                f.err(where, f"{tid} depends on T{d}, which is not another task in this file")
    slices = c.slices()
    if slices:
        used = set()
        by_id = {t["id"]: t for t in c.task_list()}
        for t in c.task_list():
            if not re.search(r"\d", task_field_raw(clean, t["id"], "Slice")):
                f.err(where, f"{t['id']} has no 'Slice:' (spec.md has {len(slices)} slices)")
            elif not 1 <= t["slice"] <= len(slices):
                f.err(where, f"{t['id']} Slice must be 1-{len(slices)}")
            used.add(t["slice"])
            for d in t["depends"]:
                if d in by_id and by_id[d]["slice"] > t["slice"]:
                    f.err(where, f"{t['id']} (slice {t['slice']}) depends on {d} from a later slice")
        for n in range(1, len(slices) + 1):
            if n not in used:
                f.err(where, f"slice {n} ({slices[n - 1][:40]}) has no task")
    acs = change_acs(c)
    if c.quick:
        if not acs:
            f.err(where, "quick lane: list 1-3 acceptance criteria (- AC-1: Given ..., when ..., then ...) in Context")
        if str(meta.get("risk", "low")).lower() != "low":
            f.err(where, "quick lane is only for risk: low changes")
        hits = keyword_hits(cfg, body)
        if hits:
            f.warn(where, f"quick lane mentions {', '.join(hits[:5])}: these usually need a full spec")
    tp = COMMENT.sub("", section(secs, "test plan") or "")
    for n in acs:
        if not re.search(rf"\bAC-{n}\b", tp):
            f.err(where, f"AC-{n} has no test in 'Test plan'")
    ver = COMMENT.sub("", section(secs, "verify") or "")
    code = "\n".join(re.findall(r"```[^\n]*\n(.*?)```", ver, re.S))
    if not [l for l in code.splitlines() if l.strip() and not l.strip().startswith("#")] \
            and not str(cfg["commands"].get("verify", "")).strip():
        f.err(where, "no verify command (Verify section, or [commands].verify in .claude/spectra.toml)")
    if not filled(section(secs, "risks and rollback")):
        f.err(where, "section 'Risks and rollback' is empty")
    if not c.quick and not filled(section(secs, "release and operations")):
        f.err(where, "section 'Release and operations' is empty (deploy, flags, migrations, monitoring)")
    if not c.quick:
        reviewed, open_n = plan_review_open(c)
        if not reviewed:
            f.warn(where, "'Plan review' is empty (system-architect reviews the tasks against the design)")
        if open_n:
            f.err(where, f"{open_n} Important finding(s) still open in 'Plan review'")
    if PLACEHOLDER.search(COMMENT.sub("", body)):
        f.err(where, "template placeholders left (... or <...>)")
    return f


lint_plan = lint_tasks   # 3.x name


def task_field_raw(clean: str, tid: str, label: str) -> str:
    m = re.search(rf"(?m)^\s*- \[[ xX]\]\s*(?:\*\*)?{tid}\b", clean)
    if not m:
        return ""
    nxt = TASK_LINE.search(clean, m.end())
    return task_field(clean[m.start():nxt.start() if nxt else len(clean)], label)


def lint_report(root: Path, cfg: dict, c: Change, stage: str = "merge") -> Findings:
    f, where = Findings(), f"{c.path.name}/report.md"
    meta, body = read_doc(c.doc("report"))
    if not body:
        f.err(where, "missing")
        return f
    secs = sections(body)
    ver = COMMENT.sub("", section(secs, "verification") or "")
    for n in change_acs(c):
        rows = [l for l in ver.splitlines() if re.search(rf"\bAC-{n}\b", l)]
        if not rows:
            f.err(where, f"AC-{n} has no evidence row in 'Verification'")
        elif not any(re.search(r"(?i)\b(pass|passed|ok)\b", r) for r in rows):
            f.err(where, f"AC-{n} evidence is not marked pass")
    rev = COMMENT.sub("", section(secs, "review") or "")
    open_rows = [l for l in rev.splitlines() if re.search(r"(?i)\bimportant\b", l) and re.search(r"(?i)\|\s*open\s*\|", l)]
    if open_rows and str(meta.get("open_issues", "0")) in ("0", ""):
        f.err(where, f"{len(open_rows)} Important finding(s) still open in 'Review' but open_issues is 0")
    if stage == "merge" and not filled(section(secs, "release")):
        f.err(where, "section 'Release' is empty (release notes, PR, deploy, rollback, monitoring)")
    return f


def lint_derived(root: Path, cfg: dict, c: Change) -> Findings:
    f = lint_requirements(root, cfg, c)
    f.extend(lint_design(root, cfg, c))
    return f


lint_spec = lint_derived   # 4.0 name


def lint_change(root: Path, cfg: dict, c: Change, stage: str = "merge") -> Findings:
    f = Findings()
    for name, fn in (("spec", lint_human_spec), ("requirements", lint_requirements), ("design", lint_design),
                     ("tasks", lint_tasks)):
        if name != "tasks" and c.quick:
            continue
        if c.doc(name).exists() and read_doc(c.doc(name))[0].get("status") != "todo":
            f.extend(fn(root, cfg, c))
    if c.doc("report").exists():
        f.extend(lint_report(root, cfg, c, stage))
    return f


def lint_target(root: Path, cfg: dict, target: str | None) -> Findings:
    f = Findings()
    if target in (None, "", "all"):
        if doc_state(root / P_VISION) not in ("missing", "todo"):
            f.extend(lint_product(root))
        if doc_state(root / P_ARCH) not in ("missing", "todo"):
            f.extend(lint_architecture(root))
        for c in changes(root):
            if c.report().get("status") != "shipped":
                f.extend(lint_change(root, cfg, c))
        return f
    if target == "mvp":
        ids = mvp_ids(root)
        if not ids:
            f.err(P_MVP, "no features listed under '## Features' (1. 0001-slug - what it does)")
        for i in ids:
            c = get_change(root, i)
            if not c:
                f.err(P_MVP, f"feature {i} is listed but docs/features/{i}-* does not exist")
            else:
                f.extend(lint_change(root, cfg, c))
        return f
    if target == "product":
        return lint_product(root)
    if target == "architecture":
        return lint_architecture(root)
    c = get_change(root, target)
    if not c:
        sys.exit(f"No change {target}")
    return lint_change(root, cfg, c)


def lint_doc(root: Path, cfg: dict, path: Path) -> Findings:
    c = Change(path.parent)
    return {"spec": lint_human_spec, "requirements": lint_requirements, "design": lint_design}.get(
        path.stem, lint_tasks)(root, cfg, c)


# ---------------------------------------------------------------- readiness (check)


def capability_synced(root: Path, cap: str, cid: str) -> bool:
    p = root / D_SPECS / f"{slugify(cap)}.md"
    return p.is_file() and any(x.lstrip("0") == cid.lstrip("0") for x in as_list(read_doc(p)[0].get("changes", "")))


def readiness(root: Path, cfg: dict, c: Change, stage: str = "merge") -> Findings:
    """stage review: everything up to code review (before the user accepts). stage merge: ready to merge."""
    f, where = Findings(), c.path.name
    ok, why = c.code_allowed()
    if not ok and "shipped" not in why:
        f.err(where, why)
    done, total = c.tasks()
    if total == 0:
        f.err(where, "tasks.md has no tasks")
    elif done < total:
        f.err(where, f"{total - done} of {total} tasks are not done")
    if c.bug:
        r0 = c.report()
        if r0.get("red") != "confirmed":
            f.err(where, f"bug lane: no failing test recorded (run: {PY_CMD} red {int(c.id)} --test <file>)")
        elif r0.get("red_lock") != "off" and red_hash(root, red_paths(c)) != r0.get("red_hash"):
            f.err(where, "bug lane: the failing test changed after it was recorded; restore it, or a person checks "
                         f"it and runs spectra unlock {int(c.id)}")
    lf = lint_change(root, cfg, c, stage)
    mode = cfg["gates"].get("lint", "error")
    if mode == "error":
        f.errors += lf.errors
    elif mode == "warn":
        f.warnings += lf.errors
    f.warnings += lf.warnings
    r = c.report()
    if not c.doc("report").exists():
        f.err(where, "report.md is missing")
    else:
        if r.get("rework") == "pending":
            f.err(where, f"report.md: rework requested by the user is not done ({r.get('rework_reason', '')})")
        if r.get("verify") != "pass":
            f.err(where, f"report.md: verify is not pass (run: python3 .claude/scripts/spectra.py verify --record {c.id})")
        if not c.quick and r.get("qa") != "pass":
            f.err(where, "report.md: qa is not pass")
        if needs_ui_check(cfg, c):
            if r.get("ui_check") == "skipped":
                reason = str(r.get("ui_check_reason", "")).strip()
                (f.warn if reason else f.err)(where, f"report.md: UI check skipped ({reason})" if reason else
                                              "report.md: ui_check is skipped without ui_check_reason")
            elif r.get("ui_check") != "pass":
                f.err(where, "report.md: ui_check is not pass (built UI vs mockups; or skipped with a reason)")
        if r.get("review") != "done" or str(r.get("open_issues", "0")) not in ("0", ""):
            f.err(where, "report.md: review not done or open Important issues remain")
        if c.risk == "high" and r.get("security_review") != "done":
            f.err(where, "report.md: risk is high, security_review must be done")
        elif c.risk == "medium" and r.get("security_review") not in ("done", "n/a"):
            f.warn(where, "report.md: risk is medium, consider a security review")
    if stage == "merge":
        auto_merge = auto_merge_for(cfg, c) and autopilot_on(cfg)
        if cfg["gates"].get("require_acceptance", True) and not auto_merge and r.get("accepted") != "yes":
            f.err(where, f"report.md: not accepted (the user runs: python3 .claude/scripts/spectra.py accept {int(c.id)})")
        if not c.quick:
            for cap in c.capabilities:
                if not capability_synced(root, cap, c.id):
                    f.err(where, f"living spec {D_SPECS}/{slugify(cap)}.md does not list change {c.id} "
                                 "(apply the Spec delta and add the id to 'changes')")
    return f


def needs_ui_check(cfg: dict, c: Change) -> bool:
    """[ui].check auto: a full-lane feature with mockups or frontend tasks gets the UI check after verify."""
    if c.quick or str((cfg.get("ui") or {}).get("check", "auto")).lower() == "off":
        return False
    mock = c.path / "mockups"
    if mock.is_dir() and any(p.is_file() for p in mock.rglob("*")):
        return True
    return any(t["area"] == "frontend" for t in c.task_list())


def ui_check_detail(cfg: dict, c: Change) -> str:
    ui = cfg.get("ui") or {}
    serve, url = str(ui.get("serve", "")).strip(), str(ui.get("url", "")).strip()
    rel = c.path.as_posix().split("/docs/", 1)[-1]
    return ("ux-designer: start the app (" + (f"`{serve}`" if serve else "[ui].serve is empty: find the start command")
            + ", open " + (url or "the app's local address") + f"); serve docs/{rel}/mockups with `python3 -m http.server "
            f"8765 --directory docs/{rel}/mockups`; with the browser tool (Playwright MCP) open each mocked screen and "
            f"state in the mockup and in the app, save both screenshots to docs/{rel}/screens/, compare layout, fields, "
            "actions, copy and states, write the UI check table in report.md and set ui_check: pass | fail (fail when "
            "any row is Important). No browser tool, or the app does not start: ui_check: skipped with ui_check_reason.")


def needs_human_review(cfg: dict, c: Change) -> bool:
    """[autonomy].human_review: none (default) | high (high-risk PRs) | all - a code owner reviews before the merge."""
    mode = str(cfg["autonomy"].get("human_review", "none")).lower()
    return mode == "all" or (mode == "high" and c.risk == "high")


def auto_merge_for(cfg: dict, c: Change) -> bool:
    return str(cfg["autonomy"].get("merge", "auto")) == "auto" and not c.quick and not needs_human_review(cfg, c)


def red_paths(c: Change) -> list[str]:
    return [x.strip() for x in str(c.report().get("red_tests", "")).split(",") if x.strip()]


def red_hash(root: Path, paths: list[str]) -> str:
    h = hashlib.sha256()
    for rel in sorted(paths):
        f = root / rel
        h.update(rel.encode("utf-8"))
        h.update(f.read_bytes() if f.is_file() else b"-")
    return h.hexdigest()[:16]


def locked_tests(root: Path) -> dict[str, Change]:
    """Failing tests recorded by `red`, locked from the AI until the bug's pull request is open."""
    out = {}
    for c in changes(root):
        if not c.bug:
            continue
        r = c.report()
        if r.get("red") != "confirmed" or r.get("red_lock") == "off" or str(r.get("pr", "")).strip() \
                or r.get("status") == "shipped":
            continue
        for rel in red_paths(c):
            out[rel] = c
    return out


def locked_reason(root: Path, rel: str) -> str:
    c = locked_tests(root).get(rel)
    if not c:
        return ""
    return (f"{rel} is the failing test that shows the bug in {c.path.name}: it stays locked until the pull request is "
            f"open. Make it pass by fixing the code, not the test. If the test itself is wrong, a person runs: "
            f"spectra unlock {int(c.id)}")


def base_ref(root: Path) -> str:
    """The branch a change is compared with: the PR base in CI, otherwise origin's default branch or main."""
    if os.environ.get("GITHUB_BASE_REF"):
        return f"origin/{os.environ['GITHUB_BASE_REF']}"
    for ref in ("origin/HEAD", "origin/main", "origin/master", "main", "master"):
        if git(root, "rev-parse", "--verify", "-q", ref):
            return ref
    return ""


def scope_drift(root: Path, c: Change) -> list[str]:
    """Files the change touched that tasks.md never names and report.md > Decisions and assumptions does not explain
    (shown as a warning by check, and asked for before delivery)."""
    base = base_ref(root)
    if not base:
        return []
    changed = set(git(root, "diff", "--name-only", f"{base}...HEAD").splitlines())
    if not os.environ.get("GITHUB_ACTIONS"):
        changed |= set(git(root, "diff", "--name-only", "HEAD").splitlines())
        changed |= set(git(root, "ls-files", "--others", "--exclude-standard").splitlines())
    changed = sorted(x for x in changed if x)
    explained = COMMENT.sub("", section(sections(read_doc(c.doc("report"))[1]), "decisions and assumptions") or "")
    plan = read_doc(c.doc("tasks"))[1]
    chunks = set(re.findall(r"`([^`\n]+)`", plan)) | set(re.findall(r"(?m)Files[^:\n]*:\s*(.+)$", plan))
    names = {n.strip().strip("`").rstrip(",") for chunk in chunks for n in re.split(r"[,\s]+", chunk) if n.strip()}
    out = []
    for path in changed:
        if path.startswith((".claude/scripts/", ".claude/templates/", ".claude/references/", "docs/")) or path.endswith(".md"):
            continue
        if not any(path == n or path.startswith(n.rstrip("/") + "/") or fnmatch.fnmatch(path, n) for n in names if n) \
                and path not in explained:
            out.append(path)
    return out


# ---------------------------------------------------------------- commands


def need_root() -> tuple[Path, dict]:
    root = find_root()
    if not root:
        sys.exit("Spectra is not set up here: copy the kit's .claude/ (and docs/) into the project root, then run "
                 "python3 .claude/scripts/spectra.py init.")
    return root, load_config(root)


def kit_dir() -> Path:
    """Templates live next to the engine: .claude/templates/."""
    tpl = Path(__file__).resolve().parent.parent / "templates"
    if not tpl.is_dir():
        sys.exit("Templates not found next to spectra.py (.claude/templates/).")
    return tpl


def fill(text: str, values: dict) -> str:
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", str(v))
    return text


SETTINGS_RULES = {
    "deny": ["Read(./.env)", "Read(./.env.local)", "Read(./.env.*.local)", "Read(./.env.production)",
             "Read(**/*.pem)", "Read(**/*.key)", "Read(**/secrets/**)", "Read(**/*.tfstate)"],
    "ask": ["Edit(/.claude/scripts/**)", "Edit(/.claude/spectra.toml)", "Edit(/.github/workflows/**)", "Edit(/.github/CODEOWNERS)", "Edit(/CODEOWNERS)",
            "Bash(git push --force*)", "Bash(git push -f*)", "Bash(gh pr merge*)"],
}


def merge_settings(root: Path) -> bool:
    path = root / ".claude" / "settings.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except Exception:
        print(f"  ! {path} is not valid JSON; permission rules not added")
        return False
    perms = data.setdefault("permissions", {})
    changed = False
    for kind, rules in SETTINGS_RULES.items():
        lst = perms.setdefault(kind, [])
        for r in rules:
            if r not in lst:
                lst.append(r)
                changed = True
    if changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return changed


HOOKS = {
    "SessionStart": [{"hooks": [{"type": "command", "timeout": 30,
                                 "command": 'sh "$CLAUDE_PROJECT_DIR/.claude/scripts/spectra-hook.sh" start'}]}],
    "PreToolUse": [{"matcher": "Bash|PowerShell|Read|Grep|Glob|Edit|Write|MultiEdit|NotebookEdit",
                    "hooks": [{"type": "command", "timeout": 30,
                               "command": 'sh "$CLAUDE_PROJECT_DIR/.claude/scripts/spectra-hook.sh" pre'}]}],
    "PostToolUse": [{"matcher": "Edit|Write|MultiEdit",
                     "hooks": [{"type": "command", "timeout": 60,
                                "command": 'sh "$CLAUDE_PROJECT_DIR/.claude/scripts/spectra-hook.sh" post'}]}],
    "Stop": [{"hooks": [{"type": "command", "timeout": 60,
                         "command": 'sh "$CLAUDE_PROJECT_DIR/.claude/scripts/spectra-hook.sh" stop'}]}],
}


def merge_hooks(root: Path) -> bool:
    """Make sure .claude/settings.json runs the Spectra hooks (when the project already had its own settings.json)."""
    path = root / ".claude" / "settings.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except Exception:
        return False
    hooks = data.setdefault("hooks", {})
    changed = False
    for event, entries in HOOKS.items():
        cur = hooks.setdefault(event, [])
        if not any("spectra-hook.sh" in json.dumps(e) for e in cur):
            cur.extend(entries)
            changed = True
    if changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return changed


STACKS = {
    "dotnet": {
        "verify": "dotnet build --nologo && dotnet test --nologo --no-build",
        "areas": {"backend": ["*.Server/**", "*.BusinessLogic/**", "*.Repositories/**", "*.DataAccess/**", "*.Common/**",
                              "src/**", "tests/**", "*.Tests/**", "openapi/**", "*.sln", "*.slnx", "Directory.*.props",
                              "global.json"],
                  "infra": ["deploy/**", "infra/**", "**/Dockerfile", "docker-compose*.yml", ".github/**"],
                  "qa": ["tests/**", "*.Tests/**"]},
        "ci": '      - uses: actions/setup-dotnet@v4\n        with:\n          dotnet-version: "10.0.x"\n      - run: dotnet restore',
        "format": {"command": "dotnet format whitespace --folder --include {file}", "files": ["**/*.cs"]},
        "audit": "dotnet list package --vulnerable --include-transitive > audit.txt 2>&1; cat audit.txt; "
                 "! grep -q 'has the following vulnerable packages' audit.txt",
    },
    "react": {
        "verify": "npm run lint && npm run typecheck && npm test -- --run && npm run build",
        "areas": {"frontend": ["src/**", "public/**", "e2e/**", "openapi/**", "index.html", "vite.config.*", "package.json",
                               "package-lock.json", "tsconfig*.json", "eslint.config.*"],
                  "infra": ["deploy/**", "**/Dockerfile", "docker-compose*.yml", "nginx/**", ".github/**"],
                  "qa": ["e2e/**", "playwright.config.*"]},
        "ci": "      - uses: actions/setup-node@v4\n        with:\n          node-version: 24\n          cache: npm\n      - run: npm ci",
        "ui": {"serve": "npm run dev", "url": "http://localhost:5173"},
        "format": {"command": "npx --no-install prettier --write {file}", "lint": "npx --no-install eslint --fix {file}",
                   "files": ["src/**/*.ts", "src/**/*.tsx", "src/**/*.js", "src/**/*.jsx", "src/**/*.css", "e2e/**/*.ts"]},
        "audit": "npm audit --omit=dev --audit-level=high",
    },
}


def detect_stack(root: Path) -> str:
    """dotnet when a solution or project file is near the root; react when package.json uses React and Vite."""
    skip = {"node_modules", "bin", "obj", ".git", ".claude", "dist", "build"}
    for here, dirs, files in os.walk(root):
        depth = len(Path(here).relative_to(root).parts)
        dirs[:] = [] if depth >= 3 else [d for d in dirs if d not in skip and not d.startswith(".")]
        if any(f.endswith((".sln", ".slnx", ".csproj")) for f in files):
            return "dotnet"
    pkg = root / "package.json"
    if pkg.is_file():
        text = pkg.read_text(encoding="utf-8", errors="replace")
        if '"react"' in text and '"vite"' in text:
            return "react"
    return ""


def set_config_line(text: str, sect: str, key: str, literal: str) -> tuple[str, int]:
    """Replace the whole value of `key` in [sect] with a TOML literal (single-line values), keeping a trailing comment."""
    lines = text.split("\n")
    inside = False
    for i, line in enumerate(lines):
        head = re.match(r"^\[([\w.-]+)\]\s*(#.*)?$", line)
        if head:
            inside = head.group(1) == sect
            continue
        m = re.match(rf"^({re.escape(key)}[ \t]*=[ \t]*)(.*?)([ \t]+#[^\"']*)?$", line) if inside else None
        if m:
            lines[i] = m.group(1) + literal + (m.group(3) or "")
            return "\n".join(lines), 1
    return text, 0


def cmd_init(a) -> int:
    """Finish setting up a project into which the kit's .claude/ (and docs/) were copied: hooks and permission rules
    in settings.json, .gitignore, any missing docs, config values (--set), CI workflows (--ci). Safe to run again."""
    root = Path(a.root or os.getcwd()).resolve()
    tpl = kit_dir()
    values = {"PROJECT": a.name or root.name, "DATE": dt.date.today().isoformat(), "VERSION": VERSION}
    made = []

    def put(src: Path, dst: Path):
        if dst.exists():
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(fill(src.read_text(encoding="utf-8"), values), encoding="utf-8")
        made.append(dst.relative_to(root).as_posix())

    cfg_path = root / ".claude" / "spectra.toml"
    if not cfg_path.exists():
        sys.exit("Copy the kit's .claude/ folder into this project first (.claude/spectra.toml is missing).")
    for rel, name in ((P_VISION, "vision"), (P_ROADMAP, "roadmap"), (f"{D_REQS}/README.md", "requirements-readme"),
                      (P_ARCH, "architecture"), ("docs/README.md", "docs-readme"), (f"{D_OPS}/README.md", "operations")):
        put(tpl / "docs" / f"{name}.md", root / rel)
    for d in (D_CHANGES, D_SPECS, D_DECISIONS, D_REQS):
        (root / d).mkdir(parents=True, exist_ok=True)
    text = cfg_path.read_text(encoding="utf-8")
    stack = (a.stack or "").strip() or str(load_config(root)["project"].get("stack", "")).strip() or detect_stack(root)
    if stack not in STACKS and stack not in ("", "none"):
        sys.exit(f"Unknown stack '{stack}'. Use: {', '.join(STACKS)} or none")
    spec = STACKS.get(stack)
    if spec:
        cur = load_config(root)
        if not str(cur["commands"].get("verify", "")).strip():
            text, _ = set_config_line(text, "commands", "verify", json.dumps(spec["verify"]))
        for area, globs in spec["areas"].items():
            if not cur["areas"].get(area):
                text, _ = set_config_line(text, "areas", area, json.dumps(globs))
        for key, val in (spec.get("ui") or {}).items():
            if not str(cur.get("ui", {}).get(key, "")).strip():
                text, _ = set_config_line(text, "ui", key, json.dumps(val))
        if spec.get("ui"):
            put(tpl / "mcp.json", root / ".mcp.json")        # Playwright MCP for the UI check
        for key, val in (spec.get("format") or {}).items():
            if not cur.get("format", {}).get(key):
                text, _ = set_config_line(text, "format", key, json.dumps(val))
        if spec.get("audit") and not str(cur.get("maintain", {}).get("audit", "")).strip():
            text, _ = set_config_line(text, "maintain", "audit", json.dumps(spec["audit"]))
        text, _ = set_config_line(text, "project", "stack", json.dumps(stack))
        made.append(f".claude/spectra.toml (stack {stack}: verify command, areas)")
    if a.ci:
        setup = spec["ci"] if spec else ""
        for f in sorted((tpl / "ci").glob("*.yml")):
            dst = root / ".github" / "workflows" / f.name
            put(f, dst)
            if setup and dst.exists():
                wf = dst.read_text(encoding="utf-8")
                blocks = list(re.finditer(r"(?m)^ *# Set up the toolchain[^\n]*\n(?: *#[^\n]*\n)*", wf))
                for block in reversed(blocks):
                    wf = wf[:block.start()] + setup + "\n" + wf[block.end():]
                if blocks:
                    dst.write_text(wf, encoding="utf-8")
        put(tpl / "github" / "pull_request_template.md", root / ".github" / "pull_request_template.md")
        put(tpl / "github" / "REVIEW.md", root / "REVIEW.md")
        if not any((root / p).exists() for p in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS")):
            put(tpl / "github" / "CODEOWNERS", root / ".github" / "CODEOWNERS")

    if getattr(a, "jira", False):
        mcp = root / ".mcp.json"
        try:
            data = json.loads(mcp.read_text(encoding="utf-8")) if mcp.exists() else {}
        except ValueError:
            sys.exit(".mcp.json is not valid JSON; fix it, then run init --jira again.")
        servers = data.setdefault("mcpServers", {})
        if "atlassian" not in servers:
            servers["atlassian"] = {"type": "http", "url": JIRA_MCP_URL}
            mcp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            made.append(".mcp.json (Atlassian MCP for Jira: sign in with /mcp in Claude Code)")
    if a.name:
        text = re.sub(r'(?m)^(name[ \t]*=[ \t]*)"[^"\n]*"', lambda m: m.group(1) + json.dumps(a.name), text, count=1)
    for item in a.set or []:
        key, _, val = item.partition("=")
        sect, _, name = key.strip().rpartition(".")
        new, n = set_config_line(text, sect, name, json.dumps(val, ensure_ascii=False))
        if not n:
            print(f"  ! --set {key}: not found in [{sect}]; edit .claude/spectra.toml by hand")
        text = new
    cfg_path.write_text(text, encoding="utf-8")

    gi = root / ".gitignore"
    lines = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    add = [x for x in (".claude/state/", ".claude/settings.local.json") if x not in lines]
    if add:
        gi.write_text("\n".join(lines + add).strip() + "\n", encoding="utf-8")
        made.append(".gitignore")
    for name, text_ in SHORT_COMMANDS.items():
        dst = root / name
        if not dst.exists():
            dst.write_text(text_, encoding="utf-8", newline="\r\n" if name.endswith(".cmd") else "\n")
            if not name.endswith(".cmd"):
                dst.chmod(0o755)
            made.append(f"{name} (short command: spectra <command>)")
    if merge_settings(root):
        made.append(".claude/settings.json (permission rules)")
    if merge_hooks(root):
        made.append(".claude/settings.json (hooks)")
    print(f"Spectra {VERSION} ready." + "".join("\n  + " + m for m in made))
    return 0


SHORT_COMMANDS = {
    "spectra": """#!/bin/sh
# Spectra: short for python3 .claude/scripts/spectra.py (Git Bash, macOS, Linux: ./spectra approve 1)
dir=$(cd "$(dirname "$0")" && pwd)
for py in python3 python "py -3"; do
  if $py -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >/dev/null 2>&1; then
    exec $py "$dir/.claude/scripts/spectra.py" "$@"
  fi
done
echo "spectra: Python 3.9 or newer not found" >&2
exit 1
""",
    "spectra.cmd": """@echo off
rem Spectra: short for py -3 .claude\\scripts\\spectra.py (cmd: spectra approve 1, PowerShell: .\\spectra approve 1)
setlocal
set "SPECTRA=%~dp0.claude\\scripts\\spectra.py"
where py >nul 2>nul
if %errorlevel%==0 (py -3 "%SPECTRA%" %*) else (python "%SPECTRA%" %*)
exit /b %errorlevel%
""",
}


def doc_values(c: Change | None, **extra) -> dict:
    v = {"DATE": dt.date.today().isoformat()}
    if c:
        v.update({"ID": c.id, "TITLE": c.title, "LANE": "quick" if c.quick else "full", "RISK": c.risk})
    v.update(extra)
    return v


def template(root: Path, name: str) -> Path:
    tpl = root / ".claude" / "templates" / "docs" / f"{name}.md"
    return tpl if tpl.exists() else kit_dir() / "docs" / f"{name}.md"


def add_doc(root: Path, c: Change, name: str, **extra) -> Path:
    name = "tasks" if name == "plan" else name
    path = c.doc(name)
    if not path.exists():
        path.write_text(fill(template(root, name).read_text(encoding="utf-8"), doc_values(c, **extra)), encoding="utf-8")
    return path


def cmd_new(a) -> int:
    root, _ = need_root()
    if slugify(a.slug) == "mvp":
        path = root / P_MVP
        if path.exists():
            sys.exit(f"{P_MVP} exists already.")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(fill(template(root, "mvp").read_text(encoding="utf-8"),
                             {"TITLE": a.title or "First release", "DATE": dt.date.today().isoformat()}), encoding="utf-8")
        print(f"Created {P_MVP}. List the features under '## Features' in build order, create each one with "
              f"{PY_CMD} new <slug>, then a person approves them together: spectra approve mvp")
        return 0
    ids = [int(c.id) for c in changes(root)]
    cid = f"{(max(ids) + 1) if ids else 1:04d}"
    if getattr(a, "bug", False):
        a.quick = True                                   # the bug lane is a quick change with a locked failing test
    risk = a.risk or ("low" if a.quick else "medium")
    if a.quick and risk != "low":
        sys.exit("The quick lane is only for risk: low changes. Use /spectra-specify.")
    path = root / D_CHANGES / f"{cid}-{slugify(a.slug)}"
    values = {"ID": cid, "TITLE": a.title or a.slug.replace("-", " "), "DATE": dt.date.today().isoformat(),
              "LANE": "quick" if a.quick else "full", "RISK": risk}
    made = ["tasks"] if a.quick else ["spec"]
    upstream = None
    if getattr(a, "from_spec", None):
        if a.quick:
            sys.exit("--from copies a full-lane spec; it cannot be used with --quick.")
        src = Path(a.from_spec).expanduser().resolve()
        src = src / "spec.md" if src.is_dir() else src
        if not src.is_file():
            sys.exit(f"--from: {src} not found (give the other repository's docs/features/NNNN-slug/ folder or its spec.md)")
        upstream = src.read_text(encoding="utf-8")
    path.mkdir(parents=True)
    for name in made:
        text = fill(template(root, name).read_text(encoding="utf-8"), values)
        if upstream is not None:
            body = re.sub(r"(?s)\A---\n.*?\n---\n", "", upstream).lstrip("\n")
            m = re.match(r"(?s)\A---\n(.*?)\n---\n", text)
            head = m.group(1) if m else ""
            head = re.sub(r"(?m)^status:[^\n]*", "status: draft             # copied; people review and approve it in THIS repository", head)
            head += f"\nupstream: {json.dumps(src.as_posix())}   # the same feature in the other repository (e.g. the API)"
            note = ("<!-- Copied from the upstream spec named in the front matter. Shared goal, scope and acceptance stay\n"
                    "     the same; edit only what is specific to this repository. design.md must name the API contract version\n"
                    "     it builds against (openapi/v1.json at a commit or tag). -->\n\n")
            text = f"---\n{head}\n---\n\n{note}{body}"
        (path / f"{name}.md").write_text(text, encoding="utf-8")
    if getattr(a, "bug", False):
        write_meta(path / "tasks.md", {"bug": "true"})
    set_active(root, cid)
    rel = path.relative_to(root).as_posix()
    print(f"Created {rel}/{made[0]}.md (change {cid}, now active)")
    if getattr(a, "bug", False):
        print(f"Bug lane: fill {rel}/tasks.md (/spectra-plan --bug). After a person approves it, write the failing "
              f"test first and record it: {PY_CMD} red {int(cid)} --test <file>")
    if not a.quick:
        print(f"Next: write {rel}/spec.md with /spectra-specify {cid}, then a person approves it: spectra approve {int(cid)} "
              "(step by step), --run (the AI goes on to stop 1) or --run --no-stops (straight to the pull request)")
    return 0


def cmd_add(a) -> int:
    root, _ = need_root()
    c = get_change(root, a.id)
    if not c or a.doc not in CHANGE_DOCS + ("plan",):
        sys.exit("usage: add <id> spec|requirements|design|tasks|report")
    existed = c.doc(a.doc).exists()
    path = add_doc(root, c, a.doc)
    print(f"{path.relative_to(root).as_posix()} {'exists' if existed else 'created'}")
    return 0


def cmd_capability(a) -> int:
    root, _ = need_root()
    name = slugify(a.name)
    path = root / D_SPECS / f"{name}.md"
    if path.exists():
        print(f"{path.relative_to(root).as_posix()} exists")
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(fill(template(root, "capability").read_text(encoding="utf-8"),
                         {"CAPABILITY": name, "DATE": dt.date.today().isoformat()}), encoding="utf-8")
    print(f"Created {path.relative_to(root).as_posix()}")
    return 0


def cmd_use(a) -> int:
    root, _ = need_root()
    c = None if a.id == "none" else get_change(root, a.id)
    if a.id != "none" and not c:
        sys.exit(f"No change {a.id}")
    set_active(root, c.id if c else None)
    print(f"Active change: {c.path.name if c else 'none'}")
    return 0


SYM = {"approved": "✓", "draft": "~", "stale": "!", "missing": "·", "todo": "·"}


def baseline_state(root: Path, name: str) -> str:
    path = root / (P_VISION if name == "product" else P_ARCH)
    st = doc_state(path)
    return st if st in ("missing", "todo") else "approved"


def product_next(root: Path) -> str:
    if baseline_state(root, "product") in ("missing", "todo"):
        return f"people write {P_VISION} (or /spectra-discover helps)"
    if baseline_state(root, "architecture") in ("missing", "todo"):
        return "/spectra-discover architecture  (AI documents the system)"
    return "-"


def cmd_status(a) -> int:
    root = find_root()
    if not root:
        print("Spectra is not set up in this repository yet: run /spectra-discover")
        return 0
    cfg = load_config(root)
    act = active(root)
    auto = autopilot_on(cfg)
    ap = load_state(root).get("autopilot") or {}
    rows = []
    q = queue_state(root)
    waiting = [i for i in (q.get("ids") or []) if i not in (q.get("done") or [])][1:] if not q.get("finished") else []
    for c in changes(root):
        stage, nxt = c.stage(auto, c.stops(cfg))
        if c.id in waiting:
            stage, nxt = "queued", "waits in the MVP queue (starts after the feature before it is merged)"
        if stage != "done" or a.all:
            rows.append({"id": c.id, "title": c.title, "lane": "quick" if c.quick else "full", "risk": c.risk,
                         "stage": stage, "next": nxt})
    base = {n: baseline_state(root, n) for n in ("product", "architecture")}
    if a.json:
        print(json.dumps({"version": VERSION, "active": act.id if act else None, "baseline": base,
                          "baseline_next": product_next(root), "changes": rows, "autopilot": ap or None,
                          "mode": "autopilot" if auto else "supervised", "config_error": cfg.get("_error")},
                         indent=2, ensure_ascii=False))
        return 0
    out = [f"Spectra {VERSION} - {cfg['project'].get('name') or root.name} - active: {act.path.name if act else 'none'}"
           f" - mode: {'autopilot' if auto else 'supervised'}"]
    out.append("  Baseline: " + "  ".join(f"{n} {SYM[s]}" for n, s in base.items()) + f"   next: {product_next(root)}")
    if queue_line(root):
        out.append("  " + queue_line(root))
    if ap.get("id"):
        out.append(f"  Autopilot: change {ap['id']} {ap.get('status', '?')}" +
                   (f" - {ap['reason']}" if ap.get("reason") else ""))
    if not rows:
        out.append("  No open changes. Start a feature: python3 .claude/scripts/spectra.py new <slug>, /spectra-specify fills spec.md, then spectra approve <id> (--run to let the AI go on). Small fix: /spectra-plan --quick.")
    for r in rows:
        mark = "*" if act and act.id == r["id"] else " "
        out.append(f" {mark}{r['id']}  {r['title'][:32]:32} {r['lane']:5} {r['risk']:6} {r['stage']:8} {r['next']}")
    out.append("  baseline: ✓ written  · not written")
    if cfg.get("_error"):
        out.append(f"  ! .claude/spectra.toml could not be read ({cfg['_error']}): running on defaults")
    print(cmds(root, "\n".join(out)))
    return 0


def print_findings(f: Findings, as_json: bool = False) -> None:
    if as_json:
        print(json.dumps({"errors": f.errors, "warnings": f.warnings}, indent=2, ensure_ascii=False))
        return
    for e in f.errors:
        print("  ERROR " + e)
    for w in f.warnings:
        print("  warn  " + w)
    print(f"{len(f.errors)} error(s), {len(f.warnings)} warning(s)")


def cmd_lint(a) -> int:
    root, cfg = need_root()
    f = lint_target(root, cfg, a.target)
    print_findings(f, a.json)
    return 1 if f.errors else 0


def cmd_trace(a) -> int:
    root, cfg = need_root()
    c = resolve(root, a.id)
    if not c:
        sys.exit(f"No change {a.id}")
    tp = COMMENT.sub("", section(sections(read_doc(c.doc("plan"))[1]), "test plan") or "")
    ver = COMMENT.sub("", section(sections(read_doc(c.doc("report"))[1]), "verification") or "")
    print(f"Traceability: {c.path.name}\n")
    print("| Criterion | Requirements | Test (plan) | Evidence (report) |")
    print("|---|---|---|---|")
    for n, rest in change_acs(c).items():
        frs = ", ".join(f"FR-{x}" for x in sorted(set(re.findall(r"FR-(\d+)", rest)), key=int)) or "-"
        test = "MISSING"
        for l in tp.splitlines():
            cells = [x.strip() for x in l.strip().strip("|").split("|")]
            if re.search(rf"\bAC-{n}\b", l) and len(cells) >= 2:
                test = cells[1] or "MISSING"
                break
        ev = next((("pass" if re.search(r"(?i)\bpass", l) else "not pass") for l in ver.splitlines()
                   if re.search(rf"\bAC-{n}\b", l)), "MISSING")
        print(f"| AC-{n} | {frs} | {test} | {ev} |")
    return 0


def run_streaming(cmd: str, cwd: Path, log: Path | None) -> int:
    print(f"$ {cmd}", flush=True)
    proc = subprocess.Popen(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace")
    fh = log.open("a", encoding="utf-8") if log else None
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(line)
        if fh:
            fh.write(line)
    proc.wait()
    if fh:
        fh.write(f"\n[exit {proc.returncode}]\n")
        fh.close()
    return proc.returncode


def cmd_verify(a) -> int:
    root, cfg = need_root()
    verify = str(cfg["commands"].get("verify", "")).strip()
    security = str(cfg["commands"].get("security", "")).strip()
    if not verify:
        print("[commands].verify is empty in .claude/spectra.toml: set one command that runs lint + tests (+ build) "
              "and exits non-zero on failure.")
        return 2
    c = None
    if a.record:
        c = get_change(root, a.record)
        if not c:
            sys.exit(f"No change {a.record}")
        add_doc(root, c, "report")
    log = None
    if c:
        (state_dir(root) / "runs").mkdir(parents=True, exist_ok=True)
        log = state_dir(root) / "runs" / f"{c.id}-verify-{dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.log"
    started = time.time()
    code = run_streaming(verify, root, log)
    if code == 0 and security:
        code = run_streaming(security, root, log)
    secs = int(time.time() - started)
    result = "pass" if code == 0 else "fail"
    print(f"\nverify: {result} (exit {code}, {secs}s)")
    if c and log:
        head = git(root, "rev-parse", "--short", "HEAD") or "no-git"
        dirty = "+dirty" if git(root, "status", "--porcelain") else ""
        where = f"ci-{os.environ['GITHUB_RUN_ID']}" if os.environ.get("GITHUB_RUN_ID") else "local"
        write_meta(c.doc("report"), {"verify": result,
                                     "verify_run": f"{now_iso()} {where} {head}{dirty} exit={code} {secs}s {log.stem}"})
        print(f"Recorded in {c.doc('report').relative_to(root).as_posix()} (log: {log.relative_to(root).as_posix()})")
    return 0 if code == 0 else 1


def who_am_i(root: Path, by: str | None) -> str:
    return by or git(root, "config", "user.name") or os.environ.get("USER") or os.environ.get("USERNAME") or "human"


def approval_targets(root: Path, target: str, doc: str | None) -> tuple[list[Path], Change]:
    if target in ("product", "architecture"):
        sys.exit("Product documents are written by people and the architecture overview by AI (reviewed in pull "
                 "requests): neither needs approve. Approve a feature's spec: approve <id>.")
    c = get_change(root, target)
    if not c:
        sys.exit(f"No change {target}")
    doc = {"plan": "tasks", "requirements": "design"}.get(doc, doc)
    if doc in (None, "spec") and not c.quick and (doc == "spec" or c.spec_state() != "approved"):
        names = ["spec"]
    elif doc == "design" and not c.quick:
        names = list(DERIVED_DOCS)
    elif doc in (None, "tasks"):
        names = ["tasks"]
    else:
        sys.exit("usage: approve <id> [spec|design|plan|slice] [--run] [--no-stops]")
    return [c.doc(n) for n in names], c


def launch_run(root: Path, cfg: dict, c: Change) -> int:
    """Start the AI team in the background on this feature: [autonomy].run_command, logged in .claude/state/runs/."""
    cmd = str(cfg["autonomy"].get("run_command", "")).replace("{id}", str(int(c.id))).strip()
    if not cmd:
        print("[autonomy].run_command is empty: run /spectra-run in Claude Code.")
        return 1
    (state_dir(root) / "runs").mkdir(parents=True, exist_ok=True)
    log = state_dir(root) / "runs" / f"{c.id}-run-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}.log"
    try:
        with log.open("w", encoding="utf-8") as fh:
            kw = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
            subprocess.Popen(cmd, shell=True, cwd=root, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **kw)
    except Exception as exc:
        print(f"Could not start the AI run ({exc}). Run it yourself: {cmd}")
        return 1
    print(f"AI team started in the background: {cmd}\n  log: {log.relative_to(root).as_posix()}"
          f"\n  progress: python3 .claude/scripts/spectra.py autopilot status   (decisions and blockers: {c.path.name}/report.md)")
    return 0


def approve_slice(root: Path, cfg: dict, c: Change, a) -> int:
    slices, cur = c.slices(), c.slice_now()
    if len(slices) < 2 or cur >= len(slices):
        sys.exit(f"{c.path.name} has no next slice (spec.md > Slices lists {len(slices)}; current {cur}).")
    res = next_action(root, cfg, c)
    if not (res["action"] == "wait-human" and res["detail"].startswith("Slice")):
        sys.exit(f"Slice {cur} is not ready for you yet: {res['action']} - {res['detail']}")
    who = who_am_i(root, a.by)
    if sys.stdin.isatty() and not a.yes and \
            input(f"Slice {cur} looks right; build slice {cur + 1} ({slices[cur]}) as {who}? [y/N] ").strip().lower() != "y":
        return 1
    write_meta(c.doc("report"), {"slice": cur + 1, f"slice_{cur}_approved_by": who, f"slice_{cur}_approved_at": now_iso(),
                                 "verify": "pending", "qa": "pending", "review": "pending", "open_issues": "0",
                                 "security_review": "pending"})
    log_progress(root, c, f"Slice {cur} approved by {who}; building slice {cur + 1}: {slices[cur]}.")
    print(f"Slice {cur} approved. Next: slice {cur + 1} of {len(slices)} ({slices[cur]}).")
    if getattr(a, "run", False):
        set_active(root, c.id)
        return launch_run(root, cfg, c)
    return 0


def cmd_slice_next(a) -> int:
    """Policy: start the next slice without people when [autonomy].slice_stops allows it."""
    root, cfg = need_root()
    c = get_change(root, a.id)
    if not c:
        sys.exit(f"No change {a.id}")
    res = next_action(root, cfg, c)
    if res["action"] != "next-slice":
        print(f"Not now: {res['action']} - {res['detail']}")
        return 2
    cur, slices = c.slice_now(), c.slices()
    write_meta(c.doc("report"), {"slice": cur + 1, f"slice_{cur}_approved_by": "policy:autopilot",
                                 f"slice_{cur}_approved_at": now_iso(), "verify": "pending", "qa": "pending",
                                 "review": "pending", "open_issues": "0", "security_review": "pending"})
    log_progress(root, c, f"Slice {cur} done; policy continues with slice {cur + 1}: {slices[cur]}.")
    print(f"Slice {cur + 1} of {len(slices)} started ({slices[cur]}).")
    return 0


def cmd_synced(a) -> int:
    """The AI updated requirements, design and tasks after people changed spec.md."""
    root, cfg = need_root()
    c = get_change(root, a.id)
    if not c:
        sys.exit(f"No change {a.id}")
    if c.report().get("spec_update") != "pending":
        print("Nothing to sync.")
        return 0
    if c.spec_state() != "approved":
        sys.exit("spec.md is not approved.")
    write_meta(c.doc("report"), {"spec_update": "done", "verify": "pending", "qa": "pending", "review": "pending"})
    log_progress(root, c, "requirements.md, design.md and tasks.md updated to the changed spec.md.")
    print(f"{c.path.name}: synced with spec.md. Next: {next_action(root, cfg, c)['action']}")
    return 0


def cmd_restart(a) -> int:
    """HUMAN: drop the AI's attempt and start again from spec.md with what was learned."""
    root, cfg = need_root()
    c = resolve(root, a.id)
    if not c or c.quick:
        sys.exit(f"No full-lane change {a.id}")
    ai_docs = [p for p in (c.doc("requirements"), c.doc("design"), c.path / "contracts", c.doc("tasks"),
                           c.doc("report")) if p.exists()]
    if not ai_docs:
        sys.exit("Nothing to restart: the AI has not started on this feature.")
    who = who_am_i(root, a.by)
    if sys.stdin.isatty() and not a.yes and \
            input(f"Drop the current attempt of {c.path.name} and start over as {who}? [y/N] ").strip().lower() != "y":
        return 1
    r = c.report()
    pr = str(r.get("pr", "")).strip()
    base = c.path / "attempts"
    n = len([p for p in base.glob("*") if p.is_dir()]) + 1 if base.is_dir() else 1
    dest = base / str(n)
    dest.mkdir(parents=True)
    for p in ai_docs:
        p.rename(dest / p.name)
    branch = current_branch(root)
    (dest / "README.md").write_text(
        f"# Attempt {n} (dropped)\n\n- When: {now_iso()}\n- By: {who}\n- Branch: {branch or '-'}\n- PR: {pr or '-'}\n\n"
        f"## Why it was dropped\n{a.reason.strip()}\n\n## What we learned\n<!-- People: what the next attempt must do "
        "differently. Put the decisions into spec.md. -->\n", encoding="utf-8")
    closed = ""
    if pr and shutil.which("gh") and not a.keep_pr:
        res = subprocess.run(["gh", "pr", "close", pr, "--comment", f"Restarted from the spec: {a.reason.strip()}"],
                             cwd=root, capture_output=True, text=True)
        closed = " closed" if res.returncode == 0 else f" NOT closed ({res.stderr.strip()[:80]})"
    write_meta(c.doc("spec"), {"status": "draft"})
    st = load_state(root)
    if (st.get("autopilot") or {}).get("id") == c.id:
        st["autopilot"].update({"status": "stopped", "reason": "restarted"})
        save_state(root, st)
    rel = dest.relative_to(root).as_posix()
    print(f"Attempt {n} of {c.path.name} kept in {rel}/ (requirements, design, tasks, report).")
    if pr:
        print(f"Pull request {pr}{closed or ' left open'}; branch {branch or '-'} kept for reference.")
    print(f"spec.md is back to draft. Write what you learned in {rel}/README.md and update spec.md (and mockups/);"
          f" /spectra-specify {c.id} helps. Then: {PY_CMD} approve {int(c.id)} --run")
    return 0


APPROVE_DOCS = ("spec", "design", "requirements", "plan", "tasks", "slice")


def _approve_docs(root: Path, c: Change, todo: list, who: str, errors: int) -> None:
    commit = git(root, "rev-parse", "--short", "HEAD") or "none"
    for path in todo:
        meta, body = read_doc(path)
        if path.name == "spec.md" and c.doc("requirements").exists() and meta.get("approved_hash"):
            write_meta(add_doc(root, c, "report"), {"spec_update": "pending",
                                                     "spec_update_from": meta.get("approved_commit", "")})
            log_progress(root, c, "spec.md changed and was approved again: the AI updates the derived documents.")
        updates = {"status": "approved", "approved_by": who, "approved_at": now_iso(),
                   "approved_hash": content_hash(approval_body(path, body)), "approved_commit": commit}
        if errors:
            updates["approved_with_lint_errors"] = str(errors)
        write_meta(path, updates)


def cmd_approve(a) -> int:
    root, cfg = need_root()
    if a.target in APPROVE_DOCS and a.doc is None:          # spectra approve design = the active feature's design
        a.target, a.doc = None, a.target
    if a.target == "mvp":
        return approve_mvp(root, cfg, a)
    c0 = resolve(root, a.target)
    if a.doc == "slice":
        return approve_slice(root, cfg, c0, a)
    paths, c = approval_targets(root, c0.id, a.doc)
    todo = []
    for path in paths:
        rel = path.relative_to(root).as_posix()
        st = doc_state(path)
        if st in ("missing", "todo"):
            sys.exit(f"{rel} is not written yet.")
        if st == "approved":
            print(f"{rel} is already approved.")
        else:
            todo.append(path)
    errors = 0
    for path in todo:
        f = lint_doc(root, cfg, path)
        if f.errors or f.warnings:
            print_findings(f)
        errors += len(f.errors)
    if errors and cfg["gates"].get("lint", "error") == "error" and not a.force:
        print("Not approved: fix the errors above (or approve anyway with --force, which is recorded).")
        return 2
    if todo:
        who = who_am_i(root, a.by)
        names = ", ".join(p.relative_to(root).as_posix() for p in todo)
        if sys.stdin.isatty() and not a.yes and input(f"Approve {names} as {who}? [y/N] ").strip().lower() != "y":
            return 1
        _approve_docs(root, c, todo, who, errors)
        print(f"Approved {names} ({who}).")
    set_active(root, c.id)
    if not c.quick and (getattr(a, "no_stops", False) or c.doc("spec") in todo):
        write_meta(c.doc("spec"), {"stops": "none" if getattr(a, "no_stops", False) else ""})
        if getattr(a, "no_stops", False):
            print("No stops for this feature: after this approval the AI goes on to the pull request "
                  "(it still stops after slice 1 when spec.md has Slices).")
    if getattr(a, "run", False):
        if not autopilot_on(cfg):
            print("--run needs [autonomy].mode = \"autopilot\".")
            return 1
        return launch_run(root, cfg, c)
    print(cmds(root, "Next: " + c.stage(autopilot_on(cfg), c.stops(cfg))[1]))
    return 0


def approve_mvp(root: Path, cfg: dict, a) -> int:
    """HUMAN: approve the spec of every feature in docs/features/mvp.md at once and queue them in that order."""
    ids = mvp_ids(root)
    if not ids:
        sys.exit(f"{P_MVP} lists no features (## Features: 1. 0001-slug - what it does). /spectra-specify --mvp writes it.")
    feats = []
    for i in ids:
        c = get_change(root, i)
        if not c:
            sys.exit(f"{P_MVP} lists {i}, but docs/features/{i}-* does not exist.")
        if c.spec_state() in ("missing", "todo"):
            sys.exit(f"{c.path.name}/spec.md is not written yet.")
        feats.append(c)
    todo = [c for c in feats if c.spec_state() != "approved"]
    errors = 0
    for c in todo:
        f = lint_human_spec(root, cfg, c)
        if f.errors or f.warnings:
            print(f"{c.path.name}:")
            print_findings(f)
        errors += len(f.errors)
    if errors and cfg["gates"].get("lint", "error") == "error" and not a.force:
        print("Not approved: fix the errors above (or approve anyway with --force, which is recorded).")
        return 2
    who = who_am_i(root, a.by)
    print("MVP, in build order:\n" + "\n".join(f"  {n}. {c.path.name}  {c.title}" +
                                            ("" if c in todo else "  (already approved)") for n, c in enumerate(feats, 1)))
    if sys.stdin.isatty() and not a.yes and \
            input(f"Approve the {len(todo)} spec(s) above as {who} and build them in this order? [y/N] ").strip().lower() != "y":
        return 1
    for c in todo:
        _approve_docs(root, c, [c.doc("spec")], who, errors)
    for c in feats:
        write_meta(c.doc("spec"), {"stops": "none" if a.no_stops else ""})
    meta, body = read_doc(root / P_MVP)
    write_meta(root / P_MVP, {"status": "approved", "approved_by": who, "approved_at": now_iso(),
                              "approved_hash": content_hash(body)})
    st = load_state(root)
    st["queue"] = {"group": "mvp", "ids": [c.id for c in feats], "done": [], "started": now_iso()}
    save_state(root, st)
    first = feats[0]
    set_active(root, first.id)
    print(f"Approved {len(todo)} spec(s) ({who}). Queue: " + " -> ".join(c.id for c in feats)
          + (". No stops: each feature goes straight to its pull request." if a.no_stops else "."))
    if a.run:
        if not autopilot_on(cfg):
            print("--run needs [autonomy].mode = \"autopilot\".")
            return 1
        return launch_run(root, cfg, first)
    print(cmds(root, f"Next: {first.stage(autopilot_on(cfg), first.stops(cfg))[1]}"))
    return 0

def cmd_accept(a) -> int:
    root, cfg = need_root()
    c = resolve(root, a.id)
    if not c or not c.doc("report").exists():
        sys.exit(f"Change {a.id} has no report.md yet.")
    f = readiness(root, cfg, c, stage="review")
    if not a.reject and f.errors:
        print_findings(f)
        if not a.force:
            print("Not accepted: the change is not ready for acceptance (or use --force, which is recorded).")
            return 2
    who = who_am_i(root, a.by)
    verdict = "no" if a.reject else "yes"
    if sys.stdin.isatty() and not a.yes and \
            input(f"Record accepted: {verdict} for {c.path.name} as {who}? [y/N] ").strip().lower() != "y":
        return 1
    updates = {"accepted": verdict, "accepted_by": who, "accepted_at": now_iso()}
    if a.reject:
        updates["reject_reason"] = json.dumps(a.reject, ensure_ascii=False)
    elif f.errors:
        updates["accepted_with_open_errors"] = str(len(f.errors))
    write_meta(c.doc("report"), updates)
    print(f"Recorded accepted: {verdict} for {c.path.name} ({who}).")
    print(cmds(root, "Next: " + c.stage(autopilot_on(cfg), c.stops(cfg))[1]))
    return 0


def cmd_red(a) -> int:
    """Bug lane: run verify, expect it to FAIL because of the bug, record the failing test(s) and lock them."""
    root, cfg = need_root()
    c = resolve(root, a.id)
    if not c or not c.bug:
        sys.exit("spectra red is for the bug lane: start the change with spectra new <slug> --bug")
    ok, why = c.code_allowed()
    if not ok:
        sys.exit(f"Not yet: {why}. A person approves tasks.md first.")
    tests = []
    for raw in a.test:
        rel = rel_path(root, raw, os.getcwd())
        if not rel or not (root / rel).is_file():
            sys.exit(f"{raw}: test file not found in this repository")
        tests.append(rel)
    verify = str(cfg["commands"].get("verify", "")).strip()
    if not verify:
        sys.exit("[commands].verify is empty in .claude/spectra.toml: the engine needs it to run the test.")
    add_doc(root, c, "report")
    (state_dir(root) / "runs").mkdir(parents=True, exist_ok=True)
    log = state_dir(root) / "runs" / f"{c.id}-red-{dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.log"
    code = run_streaming(verify, root, log)
    if code == 0:
        print("\nverify passes: the test does not show the bug yet. Write a test that fails because of the bug, "
              "then run this again.")
        log_progress(root, c, f"red refused: verify passed with {', '.join(tests)}.")
        return 1
    write_meta(c.doc("report"), {"red": "confirmed", "red_tests": ", ".join(tests), "red_hash": red_hash(root, tests),
                                 "red_run": f"{now_iso()} exit={code} {log.stem}"})
    log_progress(root, c, f"Failing test recorded and locked: {', '.join(tests)} (verify exit {code}).")
    print(f"\nRecorded: verify fails (exit {code}). Locked until the pull request is open: {', '.join(tests)}. "
          "Now fix the code until verify passes.")
    return 0


def cmd_unlock(a) -> int:
    """People only: the bug's failing test is itself wrong; let it be edited again."""
    root, _cfg = need_root()
    c = resolve(root, a.id)
    if not c or not c.bug or c.report().get("red") != "confirmed":
        sys.exit("No locked test for this change.")
    who = who_am_i(root, None)
    if sys.stdin.isatty() and not a.yes and \
            input(f"Unlock {', '.join(red_paths(c))} of {c.path.name} as {who}? [y/N] ").strip().lower() != "y":
        return 1
    write_meta(c.doc("report"), {"red_lock": "off"})
    log_progress(root, c, f"Test unlocked by {who}: {', '.join(red_paths(c))}.")
    print(f"Unlocked {', '.join(red_paths(c))} ({who}). The failing-test check is off for {c.path.name}.")
    return 0


def cmd_check(a) -> int:
    root, cfg = need_root()
    ident = a.id
    if not ident and a.pr_body and Path(a.pr_body).is_file():
        m = re.search(r"Spectra-Change:\s*(\d+)", Path(a.pr_body).read_text(encoding="utf-8"))
        ident = m.group(1) if m else None
    if not ident:
        m = re.search(r"(?:^|/)(\d{4})-", os.environ.get("GITHUB_HEAD_REF", ""))
        ident = m.group(1) if m else None
    c = get_change(root, ident) if ident else active(root)
    if not c:
        print("No Spectra change linked (branch feat/NNNN-slug or 'Spectra-Change: N' in the PR body).")
        return 1
    f = readiness(root, cfg, c, stage=a.stage)
    for p in scope_drift(root, c)[:20]:
        f.warn(c.path.name, f"changed but not named in tasks.md (explain it in report.md > Decisions and "
                            f"assumptions): {p}")
    if cfg.get("_error"):
        f.err(".claude/spectra.toml", f"cannot be read: {cfg['_error']}")
    if a.json:
        print(json.dumps({"change": c.path.name, "ready": not f.errors, "errors": f.errors, "warnings": f.warnings},
                         indent=2, ensure_ascii=False))
    else:
        label = "READY to merge" if a.stage == "merge" else "READY for acceptance"
        print(f"{c.path.name}: " + (label if not f.errors else "NOT READY"))
        print_findings(f)
    if a.ci and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(f"### Spectra check: {c.path.name} - {'READY' if not f.errors else 'NOT READY'}\n\n")
            fh.writelines(f"- :x: {e}\n" for e in f.errors)
            fh.writelines(f"- :warning: {w}\n" for w in f.warnings)
    return 0 if not f.errors else 1


# ---------------------------------------------------------------- autopilot (policy gate, next step, run control)

PY_CMD = "python3 .claude/scripts/spectra.py"


def log_progress(root: Path, c: Change, line: str) -> None:
    """Append a timestamped line to the feature's report.md, under '## Autopilot log'."""
    path = add_doc(root, c, "report")
    text = path.read_text(encoding="utf-8")
    entry = f"- {now_iso()} {line.strip()}"
    m = re.search(r"(?m)^## Autopilot log[ \t]*\n", text)
    if not m:
        text = text.rstrip() + "\n\n## Autopilot log\n" + entry + "\n"
    else:
        nxt = re.compile(r"(?m)^## ").search(text, m.end())
        pos = nxt.start() if nxt else len(text)
        head = text[:pos].rstrip("\n")
        text = head + "\n" + entry + "\n" + ("\n" + text[pos:] if nxt else "")
    path.write_text(text, encoding="utf-8")


def gate_problems(root: Path, cfg: dict, c: Change) -> list[str]:
    """Why the policy may NOT approve tasks.md (empty list = it may)."""
    auto = cfg["autonomy"]
    out = []
    if c.quick:
        out.append("quick lane: tasks.md is the whole spec, so a human approves it")
        return out
    if c.spec_state() != "approved" or not c.spec_by_human():
        out.append(f"spec.md must be approved by a person first ({PY_CMD} approve {int(c.id)})")
    st = doc_state(c.doc("tasks"))
    by = str(read_doc(c.doc("tasks"))[0].get("approved_by", ""))
    if st in ("missing", "todo"):
        out.append("tasks.md is not written yet")
    elif st == "approved":
        out.append("tasks.md is already approved")
    elif st == "stale" and not by.startswith("policy:"):
        out.append(f"tasks.md was approved by {by} and then edited: a human approves it again")
    f = lint_tasks(root, cfg, c)
    f.extend(lint_derived(root, cfg, c))
    out += [f"lint: {e}" for e in f.errors]
    reviewed, open_n = plan_review_open(c)
    if not reviewed:
        out.append("'Plan review' in tasks.md is empty (system-architect reviews the tasks first)")
    if open_n:
        out.append(f"{open_n} Important finding(s) open in 'Plan review'")
    if "plan" in c.stops(cfg):
        out.append(f"stop: a person approves the plan ({PY_CMD} approve {int(c.id)} plan)")
    limit = str(auto.get("max_auto_risk", "high")).lower()
    if RISK_RANK.get(c.risk, 2) > RISK_RANK.get(limit, 2):
        out.append(f"risk {c.risk} is above [autonomy].max_auto_risk = {limit}: a human approves tasks.md "
                   f"({PY_CMD} approve {int(c.id)} tasks)")
    return out


def cmd_gate(a) -> int:
    root, cfg = need_root()
    c = get_change(root, a.id)
    if not c:
        sys.exit(f"No change {a.id}")
    problems = gate_problems(root, cfg, c)
    if problems:
        print(f"Policy gate: tasks.md of {c.path.name} NOT approved")
        for p in problems:
            print("  - " + p)
        return 2
    path = c.doc("tasks")
    meta, body = read_doc(path)
    spec_by = ", ".join(sorted({str(read_doc(c.doc(n))[0].get("approved_by", "")) for n in SPEC_DOCS}))
    limit = cfg["autonomy"].get("max_auto_risk", "high")
    write_meta(path, {"status": "approved", "approved_by": "policy:autopilot", "approved_at": now_iso(),
                      "approved_hash": content_hash(approval_body(path, body)),
                      "approved_commit": git(root, "rev-parse", "--short", "HEAD") or "none",
                      "approved_policy": json.dumps(f"risk {c.risk} <= {limit}; spec approved by {spec_by}; "
                                                    "lint clean; plan review done", ensure_ascii=False)})
    log_progress(root, c, f"tasks.md approved by policy (risk {c.risk} <= {limit}, spec approved by {spec_by}).")
    print(f"Policy gate: tasks.md of {c.path.name} approved (policy:autopilot). Code edits are open for this change.")
    return 0


def _fix(root: Path, cfg: dict, c: Change, reason: str) -> dict:
    """A failed verify/QA/review/rework: count distinct failures; too many -> blocked."""
    r = c.report()
    st = load_state(root)
    ap = st.get("autopilot") or {}
    rounds = 1
    if ap.get("id") == c.id:
        fx = ap.setdefault("fix", {"sig": "", "rounds": 0})
        sig = f"{r.get('verify_run', '')}|{r.get('qa', '')}|{r.get('open_issues', '')}|{reason}"
        if fx.get("sig") != sig:
            fx["sig"], fx["rounds"] = sig, int(fx.get("rounds", 0)) + 1
            save_state(root, st)
            log_progress(root, c, f"Fix round {fx['rounds']}: {reason}")
        rounds = int(fx["rounds"])
    limit = int(cfg["autonomy"].get("max_fix_rounds", 3))
    if rounds > limit:
        return {"action": "blocked", "detail": f"{limit} fix rounds did not make it green; last problem: {reason}"}
    return {"action": "fix", "detail": reason, "round": rounds, "max_rounds": limit}


def _reset_fix(root: Path, c: Change) -> None:
    st = load_state(root)
    ap = st.get("autopilot") or {}
    if ap.get("id") == c.id and ap.get("fix", {}).get("rounds"):
        ap["fix"] = {"sig": "", "rounds": 0}
        save_state(root, st)


def next_action(root: Path, cfg: dict, c: Change) -> dict:
    """The single next step for a change, for the /spectra-run loop and the Stop hook.
    Actions: plan, plan-fix, plan-review, gate, red, build, fix, verify, ui-check, qa, review, security-review,
    next-slice, deliver-prep, open-pr, ship (Claude does these) | wait-human, wait-merge, next-feature, blocked, done."""
    n = int(c.id)
    res = _next_action(root, cfg, c, n)
    res.setdefault("phase", PHASE.get(res["action"], "build"))
    res.setdefault("change", c.path.name)
    res.setdefault("risk", c.risk)
    return res


PHASE = {"derive": "design", "derive-update": "design", "derive-fix": "design",
         "plan": "plan", "plan-fix": "plan", "plan-review": "plan", "gate": "plan"}   # the rest is build


def _next_action(root: Path, cfg: dict, c: Change, n: int) -> dict:
    if not c.quick:
        st = c.spec_state()
        if st in ("missing", "todo"):
            return {"action": "wait-human", "phase": "spec",
                    "detail": f"People write {c.path.name}/spec.md (/spectra-specify {c.id}), then approve it."}
        if st != "approved":
            return {"action": "wait-human", "phase": "spec", "detail": f"A person approves spec.md: {PY_CMD} approve {n}"
                    " (add --run to let the AI go on, --no-stops to skip the design and plan stops)"
                    + ("  (it was edited after approval)" if st == "stale" else "")}
        if c.derived_state() in ("missing", "todo"):
            tries = sorted(p.name for p in (c.path / "attempts").glob("*") if p.is_dir()) \
                if (c.path / "attempts").is_dir() else []
            return {"action": "derive", "detail": "Turn spec.md into requirements.md (project-manager, ux-designer) "
                    "and design.md (system-architect; backend-lead writes Data changes with an ER diagram; leads add "
                    "feasibility notes)."
                    + (" Mockups in mockups/ are part of the spec." if (c.path / "mockups").is_dir() else "")
                    + (f" Earlier attempts were dropped ({', '.join(tries)}): read attempts/*/README.md first, do not "
                       "repeat what failed, and build on a new branch." if tries else ""),
                    "commands": [f"{PY_CMD} add {n} {d}" for d in DERIVED_DOCS if not c.doc(d).exists()]}
        if c.report().get("spec_update") == "pending":
            frm = c.report().get("spec_update_from", "")
            return {"action": "derive-update", "detail": "People changed spec.md after the AI derived from it"
                    + (f" (git diff {frm} -- {c.path.relative_to(root).as_posix()})" if frm else "")
                    + ". Update requirements.md and design.md (owning agents), then tasks.md: new or changed work as "
                    "unticked tasks in the current or a later slice. Then run the command.",
                    "commands": [f"{PY_CMD} synced {n}"]}
        fd = lint_derived(root, cfg, c)
        if fd.errors:
            return {"action": "derive-fix", "detail": "Fix requirements.md / design.md through the owning agent "
                    "(answer from spec.md; record assumptions in report.md).", "errors": fd.errors[:20]}
        if "design" in c.stops(cfg) and not c.design_approved():
            stale = any(doc_state(c.doc(d)) == "stale" for d in DERIVED_DOCS)
            return {"action": "wait-human", "phase": "design", "detail": "Stop 1 (design): the product owner checks "
                    "requirements.md (acceptance criteria) and a developer checks design.md (API, data, migrations, "
                    "permissions)" + (", edited after approval" if stale else "")
                    + f". Then: {PY_CMD} approve {n} design (add --run to let the AI go on)."}
    ts = doc_state(c.doc("tasks"))
    if ts in ("missing", "todo"):
        if c.quick:
            return {"action": "wait-human", "phase": "plan",
                    "detail": f"Quick lane: fill tasks.md (/spectra-plan --quick); a human approves it."}
        return {"action": "plan", "detail": "Write tasks.md: tasks by area (leads), Test plan (QA), Plan review (architect).",
                "commands": [f"{PY_CMD} add {n} tasks"] if ts == "missing" else []}
    if ts != "approved":
        problems = gate_problems(root, cfg, c)
        if not problems:
            return {"action": "gate", "detail": "Approve tasks.md by policy.", "commands": [f"{PY_CMD} gate {n}"]}
        lint_errs = [p[6:] for p in problems if p.startswith("lint: ")]
        if lint_errs:
            return {"action": "plan-fix", "detail": "Fix tasks.md (or the spec lint) through the owning agent.",
                    "errors": lint_errs[:20]}
        if any("Plan review" in p and "empty" in p for p in problems):
            return {"action": "plan-review", "detail": "system-architect reviews tasks.md against the design "
                    "(security-reviewer too for high risk); write the verdict and findings under 'Plan review'."}
        if any("open in 'Plan review'" in p for p in problems):
            return {"action": "plan-fix", "detail": "Resolve the open Important findings in 'Plan review'."}
        if not c.quick and "plan" in c.stops(cfg):
            rest = [p for p in problems if not p.startswith("stop: ")]
            return {"action": "wait-human", "phase": "plan", "detail": "Stop 2 (plan): a developer checks tasks.md "
                    f"(tasks, order, a test for every criterion). Then: {PY_CMD} approve {n} plan (add --run to let "
                    "the AI go on)." + (" Also: " + "; ".join(rest) if rest else "")}
        return {"action": "wait-human", "phase": "plan", "detail": "; ".join(problems)}
    tl = c.task_list()
    if not tl:
        return {"action": "blocked", "detail": "tasks.md is approved but has no tasks."}
    if c.bug and c.report().get("red") != "confirmed":
        return {"action": "red", "detail": "Bug lane: first write a test that reproduces the bug (it must fail now, "
                "because of the bug), then record it; the engine runs verify, expects a failure, and locks the test "
                "file until the pull request is open. Then fix the code until it passes.",
                "commands": [f"{PY_CMD} red {n} --test <test file>"]}
    if c.open_tasks():
        wave = build_wave(c)
        if not wave:
            return {"action": "blocked", "detail": "Open tasks cannot start: check 'Depends on' for a cycle."}
        iso = "worktree" if cfg["autonomy"].get("worktrees", True) and len(wave) > 1 else ""
        return {"action": "build", "detail": f"{sum(len(b['tasks']) for b in wave)} task(s) ready in "
                f"{len(wave)} parallel batch(es); tick each task when its Done when holds." +
                (" Run each batch's owner in its own git worktree (isolation: worktree), then merge their branches "
                 "into the feature branch and run verify." if iso else ""), "batches": wave, "isolation": iso}
    r = c.report()
    if r.get("rework") == "pending":
        return _fix(root, cfg, c, f"rework requested by the user: {r.get('rework_reason', '')} "
                    "(when fixed, set rework: done in report.md)")
    if r.get("verify") != "pass":
        if r.get("verify") == "fail":
            return _fix(root, cfg, c, "verify failed: read the newest log in .claude/state/runs/, fix through the owning lead, "
                        f"then {PY_CMD} verify --record {n}")
        return {"action": "verify", "detail": "Record verification.", "commands": [f"{PY_CMD} verify --record {n}"]}
    if needs_ui_check(cfg, c) and r.get("ui_check") not in ("pass", "skipped"):
        if r.get("ui_check") == "fail":
            return _fix(root, cfg, c, "UI check: the built UI differs from the mockups (report.md > UI check, Important "
                        "rows): frontend-lead fixes them, verify --record, then ux-designer checks the UI again")
        return {"action": "ui-check", "detail": ui_check_detail(cfg, c)}
    if not c.quick and r.get("qa") != "pass":
        if r.get("qa") == "fail":
            return _fix(root, cfg, c, "QA failed: fix the defects in report.md > QA, verify --record, then QA again")
        sl = c.slices()
        scope = f" of slices 1-{c.slice_now()}" if len(sl) > 1 else ""
        return {"action": "qa", "detail": f"qa-engineer verifies every acceptance criterion{scope} (ux-designer for "
                "UI, against the mockups when there are any)."}
    if r.get("review") != "done":
        return {"action": "review", "detail": "Read-only reviews: code-reviewer; system-architect if architecture, "
                "contracts or data change; security-reviewer for high risk or sensitive areas." +
                (" verifier: starts the app and walks every acceptance criterion as a user would."
                 if cfg["autonomy"].get("verifier", True) else "")}
    if str(r.get("open_issues", "0")) not in ("0", ""):
        return _fix(root, cfg, c, f"{r.get('open_issues')} open Important review finding(s): fix, verify --record, "
                    "re-review the fixes, update open_issues")
    if c.risk == "high" and r.get("security_review") != "done":
        return {"action": "security-review", "detail": "security-reviewer reviews the diff; set security_review: "
                "done only with no open Critical or High finding."}
    _reset_fix(root, c)
    slices, cur = c.slices(), c.slice_now()
    if len(slices) > 1 and cur < len(slices):
        stops = str(cfg["autonomy"].get("slice_stops", "first")).lower()
        if not (stops == "each" or (stops == "first" and cur == 1)):
            return {"action": "next-slice", "detail": f"Slice {cur} of {len(slices)} is done. [autonomy].slice_stops = "
                    f"{stops}: go on with slice {cur + 1} ({slices[cur]}) without stopping.",
                    "commands": [f"{PY_CMD} slice-next {n}"]}
        if not str(r.get("pr", "")).strip():
            return {"action": "open-pr", "detail": f"Slice {cur} of {len(slices)} is done. Commit on the feature "
                    "branch, push it, open a DRAFT pull request (body: Spectra-Change, links, which slice is done), save "
                    "the link in report.md pr:."}
        return {"action": "wait-human", "detail": f"Slice {cur} of {len(slices)} ({slices[cur - 1]}) is built, verified "
                f"and reviewed on {r.get('pr')}. Try it against spec.md and the mockups. Go on: {PY_CMD} approve {n} "
                f"slice --run. Change direction: edit spec.md, then {PY_CMD} approve {n} --run. Start over: "
                f"{PY_CMD} restart {n} --reason \"...\"."}
    if r.get("accepted") == "no":
        return {"action": "wait-human", "detail": f"Rejected ({r.get('reject_reason', '')}): run /spectra-run "
                f"{c.id} again to start the rework."}
    secs = sections(read_doc(c.doc("report"))[1])
    missing = []
    if not filled(section(secs, "acceptance")):
        missing.append("acceptance check against spec.md in report.md > Acceptance (project-manager)")
    if not c.quick:
        missing += [f"living spec {D_SPECS}/{slugify(cap)}.md lists change {c.id} (project-manager)"
                    for cap in c.capabilities if not capability_synced(root, cap, c.id)]
    if not filled(section(secs, "release")):
        missing.append("release notes and changelog (project-manager) and deploy/rollback runbook (devops-engineer) "
                       "in report.md > Release; update docs/architecture/overview.md and its diagrams if the "
                       "system changed (system-architect)")
    stale = [svg.relative_to(root).as_posix() for md in (root / P_ARCH, c.doc("design"))
             for _n, spec, svg in draw_blocks(md)
             if not svg.is_file() or draw_tag(spec) not in svg.read_text(encoding="utf-8")]
    if stale:
        missing.append(f"drawings out of date ({', '.join(stale)}): run {PY_CMD} draw (system-architect)")
    drift = scope_drift(root, c)
    if drift:
        missing.append("files changed outside tasks.md: " + ", ".join(drift[:10]) + " - name each one and why under "
                       "report.md > Decisions and assumptions (the owning lead)")
    if missing:
        return {"action": "deliver-prep", "detail": "Prepare delivery.", "missing": missing}
    auto_merge = auto_merge_for(cfg, c)   # quick lane and human_review: people accept
    if not str(r.get("pr", "")).strip() and r.get("accepted") != "yes":
        return {"action": "open-pr", "detail": ("Commit on the feature branch, push it, open a pull request "
                if auto_merge else "Commit on the feature branch, push it, open a DRAFT pull request ") +
                "(body: Spectra-Change and links), save the link in report.md pr:." + jira_note(c)}
    if auto_merge and r.get("merge") != "auto":
        return {"action": "ship", "detail": "Mark the PR ready and enable auto-merge.", "commands": [f"{PY_CMD} ship {n}"]}
    rest = queue_rest(root, c)
    if auto_merge:
        if rest:
            return _queue_step(root, c, r, rest, auto=True)
        return {"action": "done", "detail": f"Auto-merge is on for {r.get('pr')}: GitHub merges it when every "
                "required check passes. Production deploy stays with people (runbook in report.md > Release)."}
    if r.get("accepted") != "yes":
        who = "a code owner ([autonomy].human_review)" if needs_human_review(cfg, c) else "you"
        return {"action": "wait-human", "detail": f"Ready for {who}: review the draft PR and report.md, then "
                f"{PY_CMD} accept {n}  (or --reject \"reason\")."}
    if rest:
        return _queue_step(root, c, r, rest, auto=False)
    if r.get("status") != "shipped":
        return {"action": "done", "detail": "Accepted. A human marks the PR ready, merges it when CI is green, "
                "deploys with the runbook, then sets status: shipped."}
    return {"action": "done", "detail": "Shipped."}


MERGE_WAIT_LIMIT = 8       # queue wait calls (about 8 minutes each) before a queued PR that will not merge blocks


def _queue_step(root: Path, c: Change, r: dict, rest: list, auto: bool) -> dict:
    """A feature of the MVP queue is delivered: wait for its merge, then go on with the next one."""
    nxt = get_change(root, rest[0])
    label = nxt.path.name if nxt else rest[0]
    pr = str(r.get("pr", "")).strip()
    state = "MERGED" if r.get("status") == "shipped" else pr_state(root, pr)
    if state == "MERGED":
        return {"action": "next-feature", "detail": f"{c.path.name} is merged. Next in the MVP queue: {label}. Run "
                "the command, switch to the updated base branch (git checkout <base>; git pull), then go on with the "
                "feature it names.", "commands": [f"{PY_CMD} queue next"]}
    if state == "CLOSED":
        return {"action": "blocked", "detail": f"{pr} was closed without a merge: the MVP queue waits ({label} next)."}
    if not auto or state is None:
        return {"action": "wait-human", "detail": f"Merge {pr or 'the pull request'} when CI is green; then run "
                f"/spectra-run {c.id} and the MVP queue goes on with {label}."}
    if int(r.get("merge_waits", 0) or 0) >= MERGE_WAIT_LIMIT:
        return {"action": "blocked", "detail": f"{pr} is still not merged after about an hour: check its CI checks; "
                f"after the merge run /spectra-run {c.id} (the MVP queue goes on with {label})."}
    return {"action": "wait-merge", "detail": f"GitHub merges {pr} when its checks pass (auto-merge is on). Wait for "
            f"it; then the MVP queue goes on with {label}.", "commands": [f"{PY_CMD} queue wait"]}


def cmd_queue(a) -> int:
    root, cfg = need_root()
    q = queue_state(root)
    ids = q.get("ids") or []
    if not ids:
        print("No MVP queue: people approve one with `spectra approve mvp` (docs/features/mvp.md lists the features).")
        return 0 if a.action == "status" else 1
    done = q.get("done") or []
    cur = active(root)
    if not cur or cur.id not in ids or cur.id in done:
        cur = get_change(root, next((i for i in ids if i not in done), ids[-1]))
    if a.action == "status":
        print(queue_line(root))
        for i in ids:
            c = get_change(root, i)
            mark = "merged" if i in done else ("now" if c and cur and c.id == cur.id else "")
            print(f"  {i}  {(c.title if c else '?')[:40]:40} {mark}")
        return 0
    r = cur.report()
    pr = str(r.get("pr", "")).strip()
    if a.action == "wait":
        end = time.time() + max(a.minutes, 0) * 60
        state = pr_state(root, pr)
        while state == "OPEN" and time.time() < end:
            time.sleep(30)
            state = pr_state(root, pr)
        if state != "MERGED":
            write_meta(cur.doc("report"), {"merge_waits": str(int(r.get("merge_waits", 0) or 0) + 1)})
        print(f"{cur.path.name}: {pr or 'no pull request'} is {state or 'unknown (gh missing?)'}.")
        return 0
    state = "MERGED" if r.get("status") == "shipped" else pr_state(root, pr)
    if state != "MERGED":
        sys.exit(f"{cur.path.name} is not merged yet ({state or 'unknown'}): the queue goes on after the merge.")
    write_meta(cur.doc("report"), {"status": "shipped"})
    log_progress(root, cur, "Merged; the MVP queue goes on.")
    rest = [i for i in ids if i not in done and i != cur.id]
    nxt = get_change(root, rest[0]) if rest else None
    if nxt:
        set_active(root, nxt.id)
    st = load_state(root)
    st["queue"]["done"] = done + [cur.id]
    ap = st.get("autopilot") or {}
    if nxt and ap.get("status") == "running":
        ap.update({"id": nxt.id, "sig": "", "idle": 0, "fix": {"sig": "", "rounds": 0}, "reason": ""})
    if not nxt:
        st["queue"]["finished"] = now_iso()
    save_state(root, st)
    if not nxt:
        print(f"MVP queue finished: {len(ids)} feature(s) merged.")
        return 0
    print(f"Next feature: {nxt.path.name}. Switch to the updated base branch (git checkout <base>; git pull), then go "
          f"on: {PY_CMD} next {int(nxt.id)} --json")
    return 0


def queue_line(root: Path) -> str:
    q = queue_state(root)
    ids, done = q.get("ids") or [], q.get("done") or []
    if not ids:
        return ""
    if q.get("finished"):
        return f"MVP queue: finished, {len(ids)}/{len(ids)} merged"
    now = next((i for i in ids if i not in done), "")
    c = get_change(root, now)
    return f"MVP queue: {len(done)}/{len(ids)} merged, now {c.path.name if c else now}"


def cmd_next(a) -> int:
    root, cfg = need_root()
    c = get_change(root, a.id) if a.id else active(root)
    if not c:
        sys.exit(f"No change {a.id or '(no active change)'}")
    res = next_action(root, cfg, c)
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    print(f"{res['change']}: {res['action']} - {res['detail']}")
    for k in ("commands", "errors", "missing"):
        for x in res.get(k, []):
            print(f"  {k[:-1]}: {x}")
    for b in res.get("batches", []):
        print(f"  batch {b['area']} -> {b['owner']}: {', '.join(b['tasks'])}  files: {', '.join(b['files']) or '-'}")
    return 0


AP_PAUSE = {"wait-human": "waiting", "blocked": "blocked", "done": "done"}


def cmd_autopilot(a) -> int:
    root, cfg = need_root()
    st = load_state(root)
    ap = st.get("autopilot") or {}
    c = get_change(root, a.id) if a.id else get_change(root, ap.get("id")) or active(root)
    if a.action == "status":
        if not ap:
            print("Autopilot has not run in this repository.")
        else:
            print(f"Autopilot: change {ap.get('id')} {ap.get('status')}" + (f" - {ap['reason']}" if ap.get("reason") else "")
                  + f" (started {ap.get('started', '?')}, fix rounds {ap.get('fix', {}).get('rounds', 0)})")
        if c:
            res = next_action(root, cfg, c)
            print(f"Next for {c.path.name}: {res['action']} - {res['detail']}")
        return 0
    if not c:
        sys.exit(f"No change {a.id or ''}".strip())
    if a.action == "start":
        if not c.quick and not (c.spec_state() == "approved" and c.spec_by_human()):
            sys.exit(f"A person approves spec.md before the AI runs: {PY_CMD} approve {int(c.id)} --run")
        if c.quick and not approved_by_human(c.doc("tasks")):
            sys.exit(f"Quick lane: a human approves tasks.md before autopilot: {PY_CMD} approve {int(c.id)} tasks")
        r = c.report()
        if r.get("accepted") == "no":
            write_meta(c.doc("report"), {"accepted": "pending", "rework": "pending",
                                         "rework_reason": json.dumps(str(r.get("reject_reason", "")), ensure_ascii=False),
                                         "verify": "pending", "qa": "pending", "review": "pending"})
            log_progress(root, c, f"Rework started after the user's rejection: {r.get('reject_reason', '')}")
        session = ""
        sp = state_dir(root) / ".autopilot-session"
        try:
            if sp.exists() and time.time() - sp.stat().st_mtime < 300:
                session = sp.read_text(encoding="utf-8").strip()
        except OSError:
            pass
        st["active"] = c.id
        st["autopilot"] = {"id": c.id, "status": "running", "started": now_iso(), "session": session, "sig": "",
                           "idle": 0, "fix": {"sig": "", "rounds": 0}, "reason": ""}
        save_state(root, st)
        log_progress(root, c, f"Autopilot started (risk {c.risk}).")
        res = next_action(root, cfg, c)
        print(f"Autopilot running for {c.path.name}. Next: {res['action']} - {res['detail']}")
        print(f"Loop: {PY_CMD} next {int(c.id)} --json -> do it -> repeat, until wait-human, blocked or done.")
        return 0
    if ap.get("id") != c.id:
        sys.exit(f"Autopilot is not running for {c.path.name}.")
    if a.action == "block":
        reason = (a.reason or "needs the user").strip()
        ap.update({"status": "blocked", "reason": reason})
        save_state(root, st)
        log_progress(root, c, f"BLOCKED: {reason}")
        print(f"Autopilot for {c.path.name} stopped and waits for the user: {reason}")
        return 0
    if a.action == "stop":
        ap.update({"status": "stopped", "reason": a.reason or "stopped"})
        save_state(root, st)
        log_progress(root, c, f"Autopilot stopped: {ap['reason']}")
        print(f"Autopilot for {c.path.name} stopped.")
        return 0
    return 1


def required_checks(root: Path, base: str) -> list[str]:
    """Status checks the base branch requires (rulesets and classic protection), via gh. [] if none or unknown."""
    out: list[str] = []
    try:
        rules = json.loads(git_gh(root, "api", f"repos/{{owner}}/{{repo}}/rules/branches/{base}") or "[]")
        for r in rules if isinstance(rules, list) else []:
            if r.get("type") == "required_status_checks":
                out += [x.get("context", "") for x in r.get("parameters", {}).get("required_status_checks", [])]
    except Exception:
        pass
    try:
        prot = json.loads(git_gh(root, "api", f"repos/{{owner}}/{{repo}}/branches/{base}/protection/required_status_checks")
                          or "{}")
        out += list(prot.get("contexts", []) or []) + [x.get("context", "") for x in prot.get("checks", []) or []]
    except Exception:
        pass
    return sorted({x for x in out if x})


def git_gh(root: Path, *args: str) -> str:
    try:
        p = subprocess.run(["gh", *args], cwd=root, capture_output=True, text=True, timeout=60)
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception:
        return ""


def cmd_ship(a) -> int:
    """Autopilot's last step: when the change is ready, mark its PR ready and enable auto-merge. GitHub merges only
    when the base branch's required checks pass, so the kit refuses if the base branch requires no Spectra check."""
    root, cfg = need_root()
    c = get_change(root, a.id)
    if not c:
        sys.exit(f"No change {a.id}")
    if not autopilot_on(cfg) or str(cfg["autonomy"].get("merge", "auto")) != "auto":
        sys.exit("Auto-merge is off ([autonomy].merge = \"human\"): a person accepts and merges the PR.")
    if c.quick or not c.spec_by_human():
        sys.exit("Auto-merge needs a spec.md approved by a person.")
    if needs_human_review(cfg, c):
        sys.exit(f"[autonomy].human_review = \"{cfg['autonomy'].get('human_review')}\" and risk is {c.risk}: a code "
                 f"owner reviews this pull request, then a person runs spectra accept {int(c.id)} and merges it.")
    f = readiness(root, cfg, c, stage="merge")
    if f.errors:
        print_findings(f)
        print("Not shipped: the change is not ready.")
        return 2
    pr = str(c.report().get("pr", "")).strip()
    if not pr:
        sys.exit("report.md has no pr: link yet (open the pull request first).")
    if not shutil.which("gh"):
        sys.exit("gh (GitHub CLI) is not installed: a person marks the PR ready and merges it.")
    base = git_gh(root, "pr", "view", pr, "--json", "baseRefName", "--jq", ".baseRefName") or "main"
    checks = required_checks(root, base)
    if not any("spectra-gate" in x or "spectra-check" in x for x in checks):
        print(f"Not shipped: branch {base} does not require the Spectra checks (found: {', '.join(checks) or 'none'}). "
              "Without required checks auto-merge would merge at once. Set up the ruleset (guide/reference.md, CI and auto-merge) "
              "or let a person merge.")
        log_progress(root, c, f"Auto-merge refused: {base} requires no Spectra check.")
        return 2
    ready = subprocess.run(["gh", "pr", "ready", pr], cwd=root, capture_output=True, text=True)
    merge = subprocess.run(["gh", "pr", "merge", pr, "--auto", "--squash"], cwd=root, capture_output=True, text=True)
    if merge.returncode != 0:
        print((ready.stderr + merge.stderr).strip())
        print("Could not enable auto-merge (is 'Allow auto-merge' on in the repository settings?).")
        return 1
    write_meta(c.doc("report"), {"merge": "auto", "merge_enabled_at": now_iso()})
    log_progress(root, c, f"PR {pr} marked ready; auto-merge enabled (required checks: {', '.join(checks)}).")
    print(f"Auto-merge enabled on {pr}. GitHub merges it when {', '.join(checks)} pass.")
    return 0


def progress_sig(root: Path, c: Change) -> str:
    parts = [c.spec_state(), doc_state(c.doc("tasks")), str(c.tasks()), json.dumps(c.report(), sort_keys=True),
             git(root, "rev-parse", "HEAD"), git(root, "status", "--porcelain"),
             hashlib.sha256(git(root, "diff", "HEAD").encode("utf-8", "replace")).hexdigest()]
    for n in ("spec", "requirements", "design", "tasks", "report"):
        p = c.doc(n)
        parts.append(hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "-")
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def hook_stop(data: dict) -> int:
    """Keep an autopilot run going until it reaches a human gate, a blocker, or stops making progress."""
    root = find_root(data.get("cwd"))
    if not root:
        return 0
    st = load_state(root)
    ap = st.get("autopilot") or {}
    if ap.get("status") != "running":
        return 0
    sid = str(data.get("session_id") or "")
    if ap.get("session") and sid and ap["session"] != sid:
        return 0                                          # another Claude Code session: leave it alone
    cfg = load_config(root)
    c = get_change(root, ap.get("id"))
    if not c:
        ap.update({"status": "stopped", "reason": "change not found"})
        save_state(root, st)
        return 0
    res = next_action(root, cfg, c)
    st = load_state(root)                                 # next_action may have counted a fix round
    ap = st.get("autopilot") or ap
    if sid and not ap.get("session"):
        ap["session"] = sid
    if res["action"] in AP_PAUSE:
        ap.update({"status": AP_PAUSE[res["action"]], "reason": res["detail"]})
        save_state(root, st)
        log_progress(root, c, f"Autopilot paused ({ap['status']}): {res['detail']}")
        print(json.dumps({"systemMessage": cmds(root, f"[spectra] Autopilot {c.path.name}: {ap['status']} - {res['detail']}")}))
        return 0
    sig = progress_sig(root, c)
    if sig == ap.get("sig"):
        ap["idle"] = int(ap.get("idle", 0)) + 1
    else:
        ap["sig"], ap["idle"] = sig, 0
    limit = int(cfg["autonomy"].get("stall_limit", 3))
    if ap["idle"] >= limit:
        ap.update({"status": "stalled", "reason": f"no progress in {limit} turns at step '{res['action']}'"})
        save_state(root, st)
        log_progress(root, c, f"STALLED: {ap['reason']}")
        print(json.dumps({"systemMessage": f"[spectra] Autopilot {c.path.name} stalled: {ap['reason']}. "
                                           f"Check report.md (Autopilot log), then run /spectra-run {c.id} again."}))
        return 0
    save_state(root, st)
    n = int(c.id)
    print(json.dumps({"decision": "block", "reason": cmds(root,
          f"[spectra autopilot] Change {c.path.name} is not finished. Next step: {res['action']} - {res['detail']} "
          f"Continue the /spectra-run loop ({PY_CMD} next {n} --json). If only the user can decide, run "
          f"`{PY_CMD} autopilot block {n} --reason \"<question>\"` and stop.")}))
    return 0


def heartbeat_path(root: Path) -> Path:
    return state_dir(root) / ".heartbeat"


def touch_heartbeat(root: Path, event: str) -> None:
    p = heartbeat_path(root)
    try:
        if event == "pre" and p.exists() and time.time() - p.stat().st_mtime < 30:
            return
        p.write_text(json.dumps({"time": time.time(), "event": event, "python": sys.executable,
                                 "version": VERSION}), encoding="utf-8")
    except OSError:
        pass


def cmd_draw(a) -> int:
    """Render every ```spectra-draw block in docs/ to an SVG next to its document; --check only reports."""
    root, _cfg = need_root()
    r, stale, bad, wrote = draw_renderer(), [], [], []
    for md in draw_docs(root):
        for name, spec, svg in draw_blocks(md):
            rel = svg.relative_to(root).as_posix()
            out, errs = r.render(spec, draw_tag(spec))
            if errs:
                bad += [f"{md.relative_to(root).as_posix()} '{name}': {e}" for e in errs]
                continue
            if svg.is_file() and draw_tag(spec) in svg.read_text(encoding="utf-8"):
                continue
            if a.check:
                stale.append(rel)
            else:
                svg.write_text(out, encoding="utf-8")
                wrote.append(rel)
    for x in wrote:
        print(f"wrote {x}")
    for x in stale:
        print(f"out of date: {x}")
    for x in bad:
        print(f"problem: {x}")
    if not (wrote or stale or bad):
        print("Drawings are up to date.")
    return 1 if (bad or stale) else 0


def cmd_doctor(a) -> int:
    root = find_root()
    rows: list[tuple[str, str]] = [("ok" if sys.version_info >= MIN_PY else "FAIL",
                                    f"Python {sys.version.split()[0]} ({sys.executable})")]
    if not root:
        rows.append(("FAIL", "no .claude/spectra.toml found: run /spectra-discover"))
    else:
        cfg = load_config(root)
        rows.append(("FAIL", f".claude/spectra.toml cannot be read: {cfg['_error']}") if cfg.get("_error")
                    else ("ok", f".claude/spectra.toml read with {cfg['_parser']}"))
        rows.append(("ok", f"engine .claude/scripts/spectra.py {VERSION}"))
        hb = heartbeat_path(root)
        if hb.exists():
            age = int(time.time() - hb.stat().st_mtime)
            try:
                info = json.loads(hb.read_text(encoding="utf-8") or "{}")
            except Exception:
                info = {}
            status = "ok" if age <= 120 else "warn"
            rows.append((status, f"hooks: last activity {age}s ago ({info.get('event', '?')}, {info.get('python', '?')})"
                         + ("" if status == "ok" else ": inside Claude Code this means the guardrails are NOT running")))
        else:
            rows.append(("warn", "hooks: no activity recorded: inside Claude Code this means the guardrails are "
                                 "NOT running (guide/reference.md, Install in a project)"))
        verify = str(cfg["commands"].get("verify", "")).strip()
        rows.append(("ok", f"verify command: {verify}") if verify else ("warn", "[commands].verify is empty"))
        if (root / ".git").exists():
            br = current_branch(root)
            prot = any(fnmatch.fnmatch(br, b) for b in cfg["guard"]["protected_branches"])
            rows.append(("warn" if prot else "ok", f"git branch {br}" + (" (protected: work on feat/NNNN-slug)" if prot else "")))
        else:
            rows.append(("warn", "not a git repository"))
        wf = root / ".github" / "workflows"
        for name in ("spectra-check.yml", "security.yml"):
            rows.append(("ok", f"CI workflow {name}") if (wf / name).exists()
                        else ("warn", f"CI workflow {name} missing: python3 .claude/scripts/spectra.py init --ci"))
        if (wf / "spectra-check.yml").exists():
            extra = [n for n in ("claude-review.yml", "claude-ci-fix.yml", "claude-mention.yml", "deploy.yml",
                                 "spectra-maintain.yml", "spectra-evals.yml") if not (wf / n).exists()]
            if extra:
                rows.append(("info", f"optional workflows not installed: {', '.join(extra)} (init --ci adds missing ones)"))
        co = next((root / p for p in (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS") if (root / p).exists()), None)
        if not co:
            rows.append(("warn", "CODEOWNERS missing: human approval of docs/ on pull requests is not enforced"))
        else:
            lines = [l.strip() for l in co.read_text(encoding="utf-8").splitlines() if l.strip() and not l.strip().startswith("#")]
            rows.append(("ok", f"CODEOWNERS {co.relative_to(root).as_posix()}") if any(l.startswith(("/docs/", "docs/")) for l in lines)
                        else ("warn", "CODEOWNERS has no owner for /docs/: uncomment and fill the lines"))
        old = [p for p in (".sdd", "sdd/changes", "docs/changes", ".claude/sdd") if (root / p).is_dir()]
        if old:
            rows.append(("warn", f"found {', '.join(old)} from an older kit: features now live in docs/features/, the "
                                 "engine in .claude/scripts/ and settings in .claude/spectra.toml (delete the old folder)"))
        auto = cfg["autonomy"]
        rows.append(("ok", "autonomy: " + (f"autopilot (people approve spec.md; merge: {auto.get('merge', 'auto')})"
                                           if autopilot_on(cfg) else "supervised (people approve every tasks.md)")))
        if autopilot_on(cfg) and str(auto.get("merge", "auto")) == "auto":
            rows.append(("info", "auto-merge needs: repository setting 'Allow auto-merge', a ruleset on the default "
                                 "branch that requires spectra-check / spectra-gate and spectra-check / verify, and gh logged in"))
            if not shutil.which("gh"):
                rows.append(("warn", "gh (GitHub CLI) not found: the AI cannot open pull requests or enable auto-merge; "
                                     "install it and run 'gh auth login'"))
        rdir = root / ".claude" / "rules"
        rules = sorted(p.relative_to(rdir).as_posix() for p in rdir.rglob("*.md")) if rdir.is_dir() else []
        rows.append(("ok", "path-scoped rules: " + ", ".join(rules)) if "spectra-docs.md" in rules
                    else ("warn", ".claude/rules/spectra-docs.md missing: python3 .claude/scripts/spectra.py init"))
        if not any("/" in r for r in rules):
            rows.append(("info", "no area rules yet (.claude/rules/backend/, frontend/, infra/): written in /spectra-discover"))
        st = root / ".claude" / "settings.json"
        try:
            perms = json.loads(st.read_text(encoding="utf-8")).get("permissions", {}) if st.exists() else {}
        except Exception:
            perms = {}
        has = all(r in perms.get("deny", []) for r in SETTINGS_RULES["deny"][:2])
        rows.append(("ok", "Claude Code permission rules (.claude/settings.json)") if has
                    else ("warn", "Claude Code permission rules missing: python3 .claude/scripts/spectra.py init"))
        try:
            hooks = json.loads(st.read_text(encoding="utf-8")).get("hooks", {}) if st.exists() else {}
        except Exception:
            hooks = {}
        missing = [e for e in HOOKS if not any("spectra-hook.sh" in json.dumps(x) for x in hooks.get(e, []))]
        rows.append(("ok", "Spectra hooks in .claude/settings.json: " + ", ".join(HOOKS)) if not missing
                    else ("warn", f"Spectra hooks missing for {', '.join(missing)}: python3 .claude/scripts/spectra.py init"))
        if str(cfg.get("ui", {}).get("check", "auto")) != "off" and cfg["project"].get("stack") == "react":
            try:
                servers = json.loads((root / ".mcp.json").read_text(encoding="utf-8")).get("mcpServers", {})
            except Exception:
                servers = {}
            rows.append(("ok", "browser tool for the UI check (.mcp.json: playwright)") if "playwright" in servers
                        else ("info", "no Playwright MCP in .mcp.json: the UI check will be skipped (init --stack react adds it)"))
        if shutil.which("gh"):
            rows.append(("ok", "gh (GitHub CLI) found"))
        elif not (autopilot_on(cfg) and str(cfg["autonomy"].get("merge", "auto")) == "auto"):
            rows.append(("info", "gh (GitHub CLI) not found: open pull requests by hand"))
    for st_, msg in rows:
        print(cmds(root, f"  [{st_:4}] {msg}"))
    fails = sum(1 for s, _ in rows if s == "FAIL")
    warns = sum(1 for s, _ in rows if s == "warn")
    print(f"{fails} failure(s), {warns} warning(s)")
    return 1 if fails else 0


# ---------------------------------------------------------------- hooks: decisions


def decide(decision: str, reason: str, root: Path | None = None) -> int:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": "[spectra] " + cmds(root, reason)}}))
    return 0


RANK = {"allow": 0, "ask": 1, "deny": 2}


def worst(*items) -> tuple[str, str] | None:
    best = None
    for it in items:
        if it and (best is None or RANK[it[0]] > RANK[best[0]]):
            best = it
    return best


def is_secret(cfg: dict, path: str) -> bool:
    g = cfg["guard"]
    return matches(path, g["secret_files"]) and not matches(path, g["allow_files"])


KIT_ROLES = {"project-manager", "ux-designer", "system-architect", "backend-lead", "frontend-lead",
             "devops-engineer", "qa-engineer", "code-reviewer", "security-reviewer", "verifier"}


def agent_role(data: dict, cfg: dict | None = None) -> str:
    """The kit role of the subagent making the call ('' for the main session or any other agent)."""
    t = str(data.get("agent_type") or "")
    for prefix in ("spectra:", "spectra-", "sdd:", "sdd-"):        # plugin-qualified or prefixed names
        if t.startswith(prefix):
            t = t[len(prefix):]
            break
    known = set(KIT_ROLES)
    for names in ((cfg or {}).get("roles") or {}).values():
        if isinstance(names, list):
            known |= {str(n) for n in names}
    return t if t in known else ""


def classify(cfg: dict, rel: str) -> str:
    """secret | human | mockup | approvable | report | spectra_doc | protected | free | code"""
    if rel and is_secret(cfg, rel):
        return "secret"
    if rel.startswith(HUMAN_DIRS) or re.match(rf"^{D_CHANGES}/\d{{4}}-[^/]+/spec\.md$", rel):
        return "human"
    if re.match(rf"^{D_CHANGES}/\d{{4}}-[^/]+/mockups/", rel):
        return "mockup"
    if re.match(rf"^{D_CHANGES}/\d{{4}}-[^/]+/tasks\.md$", rel):
        return "approvable"
    if re.match(rf"^{D_CHANGES}/\d{{4}}-[^/]+/report\.md$", rel):
        return "report"
    if rel.startswith("docs/"):
        return "spectra_doc"
    if rel.startswith(".claude/") or matches(rel, cfg["guard"]["protected_paths"]):
        return "protected"
    if rel and matches(rel, cfg["gates"]["free_paths"]):
        return "free"
    return "code"


def area_check(cfg: dict, role: str, rel: str) -> tuple[str, str] | None:
    area = next((a for a, owner in AREA_OWNERS.items() if owner == role), None)
    if not area:
        return None
    paths = cfg["areas"].get(area) or []
    if not paths or matches(rel, paths):
        return None
    mode = cfg["areas"].get("mode", "ask")
    return (mode if mode in ("ask", "deny") else "ask",
            f"{role} works in the {area} area ({', '.join(paths)}); {rel} is outside it - confirm?")


def code_gate(root: Path, cfg: dict, mode_key: str = "code") -> tuple[str, str] | None:
    mode = cfg["gates"].get(mode_key, "enforce")
    if cfg["gates"].get("code") == "off" or mode == "off":
        return None
    c = active(root)
    ok, why = c.code_allowed() if c else (False, "no active change")
    if ok:
        return None
    hint = (f"Next: {c.stage(autopilot_on(cfg), c.stops(cfg))[1]}" if c else
            "Start with /spectra-specify, or /spectra-plan --quick for a small change, or `python3 .claude/scripts/spectra.py use <id>`.")
    return ("deny" if mode == "enforce" else "ask", f"Code changes need an approved plan ({why}). {hint}")


def _owned_changes(doc: Path, tool: str, ti: dict) -> list[str]:
    old = read_doc(doc)[0]
    defaults = {"verify": "pending", "accepted": "pending"}
    cur = lambda k: str(old.get(k, defaults.get(k, "")))
    changed = set()
    if tool == "Write":
        new = parse_doc(ti.get("content") or "")[0]
        return sorted(k for k in OWNED_REPORT_FIELDS if str(new.get(k, defaults.get(k, ""))) != cur(k))
    pairs = [(ti.get("old_string") or "", ti.get("new_string") or "")] + \
            [(e.get("old_string") or "", e.get("new_string") or "") for e in ti.get("edits", []) or []]
    rx = re.compile(r"(?m)^\s*(" + "|".join(OWNED_REPORT_FIELDS) + r")\s*:(.*)$")
    for o, n in pairs:
        olds = {m.group(1): str(_fm_value(m.group(2))) for m in rx.finditer(o)}
        news = {m.group(1): str(_fm_value(m.group(2))) for m in rx.finditer(n)}
        for k in set(olds) | set(news):
            if k not in news or news[k] != cur(k):
                changed.add(k)
    return sorted(changed)


def file_decision(root: Path, cfg: dict, tool: str, ti: dict, role: str, cwd: str | None) -> tuple[str, str] | None:
    path = ti.get("file_path") or ti.get("notebook_path") or ti.get("path") or ""
    if not path:
        return None
    rel = rel_path(root, path, cwd)
    if rel is None:
        return ("deny", f"{path} is a secret file.") if is_secret(cfg, Path(_win_path(path)).name) else None
    cls = classify(cfg, rel)
    if cls == "secret":
        return "deny", f"{rel} is a secret file."
    if tool not in WRITE_TOOLS:
        return None
    locked = locked_reason(root, rel)
    if locked:
        return "deny", locked
    if role in cfg["roles"]["read_only"]:
        return "deny", f"{role} is a reviewer: it reports findings and does not change files."
    new = ti.get("content") or ti.get("new_string") or ti.get("new_source") or \
        "\n".join(e.get("new_string", "") for e in ti.get("edits", []) or [])
    if cls == "approvable":
        doc = root / rel
        approved = doc_state(doc) == "approved"
        boxes = lambda t: re.sub(r"\[[ xX]\]", "[ ]", t or "")
        if approved and tool == "Write":
            new_meta, new_body = parse_doc(new)
            old_meta = read_doc(doc)[0]
            keys = ("status", "approved_by", "approved_at", "approved_hash", "approved_commit")
            if all(new_meta.get(k) == old_meta.get(k) for k in keys) and \
                    content_hash(approval_body(doc, new_body)) == old_meta.get("approved_hash"):
                return None
            return "ask", f"{rel} is approved; changing it means the user must approve it again."
        if APPROVAL_MARKERS.search(new):
            return "deny", ("Claude never approves. Leave status: draft and ask the user to run "
                            "`python3 .claude/scripts/spectra.py approve ...`.")
        if approved:
            if tool == "Edit" and boxes(ti.get("old_string")) == boxes(ti.get("new_string")):
                return None
            return "ask", f"{rel} is approved; editing it means the user must approve it again."
        return None
    if cls == "human" or (rel.startswith(D_DECISIONS + "/") and (root / rel).is_file()):
        if APPROVAL_MARKERS.search(new):
            return "deny", "Claude never approves. People approve spec.md with `python3 .claude/scripts/spectra.py approve <id>`."
        return "ask", (f"{rel} is written by people (product, requirements, spec or an existing ADR); AI changes it "
                       "only with your confirmation. Autopilot: record the question in report.md instead.")
    if cls == "mockup":
        spec = root / Path(rel).parents[len(Path(rel).parts) - 4] / "spec.md"
        if doc_state(spec) == "approved":
            return "ask", (f"{rel} belongs to the approved spec.md; changing it means people approve the spec again. "
                           "Autopilot: record the difference in report.md > Decisions and assumptions instead.")
        return None
    if cls == "report":
        owned = _owned_changes(root / rel, tool, ti)
        if owned:
            return "deny", (f"{', '.join(owned)} in report.md are recorded by the engine or the user: run "
                            "`python3 .claude/scripts/spectra.py verify --record <id>` (verify) or ask the user to run "
                            "`python3 .claude/scripts/spectra.py accept <id>` (acceptance).")
        return None
    if cls == "spectra_doc":
        return None
    if cls == "protected":
        mode = cfg["guard"].get("protected_mode", "ask")
        return (mode if mode in ("ask", "deny") else "ask",
                f"{rel} controls the workflow, CI or permissions; confirm this change.")
    if cls == "free":
        return None
    if role in cfg["roles"]["docs_only"]:
        return "deny", f"{role} writes documents only; source code belongs to the leads (backend, frontend, devops)."
    return worst(area_check(cfg, role, rel), code_gate(root, cfg))


# ---------------------------------------------------------------- hooks: shell command analysis

HEREDOC = re.compile(r"(?<!<)<<(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
SEP_TOKENS = {";", "&&", "||", "|", "&", "|&", ";;", "(", ")", "((", "))", ";&", ";;&"}
WRAPPERS = {"sudo", "env", "command", "builtin", "time", "nice", "nohup", "exec", "stdbuf", "doas", "ionice"}
INTERPRETERS = {"python", "python3", "python2", "py", "node", "nodejs", "ruby", "perl", "php", "deno", "bun",
                "pwsh", "powershell", "rscript"}
WRITE_CODE = re.compile(
    r"""open\s*\([^)]*['"][wax]\+?b?['"]|\.write_(text|bytes)\s*\(|writeFile|appendFile|createWriteStream|"""
    r"""fs\.(write|rm|unlink|rename|copy|truncate)|File\.(write|delete|rename)|shutil\.(copy|move|rmtree)|"""
    r"""os\.(remove|unlink|rename|replace|rmdir|truncate)|\.(unlink|rename|replace|touch)\s*\(|"""
    r"""Set-Content|Add-Content|Out-File|Remove-Item|New-Item|Copy-Item|Move-Item|\bsystem\s*\(|subprocess""")
CODE_PATHS = [re.compile(r"""open\s*\(\s*(?:r|f)?['"]([^'"]+)['"]\s*,\s*(?:mode\s*=\s*)?['"][wax]"""),
              re.compile(r"""Path\s*\(\s*['"]([^'"]+)['"]\s*\)\s*\.\s*write_"""),
              re.compile(r"""(?:writeFile|appendFile)(?:Sync)?\s*\(\s*['"]([^'"]+)['"]""")]


def strip_heredocs(cmd: str) -> tuple[str, list[str]]:
    lines = cmd.split("\n")
    out, bodies, i = [], [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        for m in HEREDOC.finditer(line):
            delim, dash = m.group(3), m.group(1) == "-"
            body = []
            while i < len(lines):
                l = lines[i]
                i += 1
                if (l.lstrip("\t") if dash else l).strip() == delim:
                    break
                body.append(l)
            bodies.append("\n".join(body))
    return "\n".join(out), bodies


def tokenize(cmd: str) -> list[str]:
    text = re.sub(r"(^|[\s;&|(])\d+(?=[<>])", r"\1", cmd)          # drop fd numbers: 2>err -> >err
    text = text.replace("\n", " ; ")
    lex = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>")
    lex.whitespace_split = True
    return list(lex)


def simple_commands(cmd: str) -> tuple[list[tuple[list[str], list[str]]], list[str]]:
    """[(words, redirect_targets)], heredoc bodies. Raises ValueError on unparseable input."""
    text, bodies = strip_heredocs(cmd)
    toks = tokenize(text)
    out, words, redirs, i = [], [], [], 0
    punct = set(";&|()<>")
    while i < len(toks):
        t = toks[i]
        is_punct = bool(t) and set(t) <= punct
        if is_punct and ">" in t:
            nxt = toks[i + 1] if i + 1 < len(toks) else ""
            if t.endswith("&"):
                i += 1                                                    # >&2, >&- : fd duplication
            elif nxt and not (set(nxt) <= punct):
                redirs.append(nxt)
                i += 1
        elif is_punct and "<" in t:
            i += 1                                                        # input redirect / heredoc delimiter
        elif is_punct:
            if words or redirs:
                out.append((words, redirs))
            words, redirs = [], []
        else:
            words.append(t)
        i += 1
    if words or redirs:
        out.append((words, redirs))
    return out, bodies


def _nonflag(args: list[str]) -> list[str]:
    return [x for x in args if not x.startswith("-")]


def writes_of(words: list[str], bodies: list[str], depth: int = 0) -> tuple[list[str], bool]:
    """(target paths, unknown_write) for one simple command."""
    while words:
        w0 = os.path.basename(words[0])
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words = words[1:]
        elif w0 in WRAPPERS:
            words = words[1:]
            while words and (words[0].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0])):
                words = words[1:]
        elif w0 == "timeout":
            words = [w for w in words[1:] if not w.startswith("-")][1:]
        else:
            break
    if not words:
        return [], False
    name, args = os.path.basename(words[0]).lower(), words[1:]
    if name.endswith(".exe"):
        name = name[:-4]
    nf = _nonflag(args)
    if name == "tee":
        return nf, False
    if name in ("sed", "gsed"):
        if any(a == "-i" or re.match(r"^-[a-zA-Z]*i", a) or a.startswith("--in-place") for a in args):
            files, skip, has_e = [], False, False
            for x in args:
                if skip:
                    skip = False
                    continue
                if x in ("-e", "--expression", "-f", "--file"):
                    skip, has_e = True, True
                elif not x.startswith("-"):
                    files.append(x)
            if not has_e and files:
                files = files[1:]                                          # first non-flag is the script
            return files, not files
        return [], False
    if name == "perl" and any(re.match(r"^-\w*i", a) for a in args):
        files, skip = [], False
        for x in args:
            if skip:
                skip = False
                continue
            if re.match(r"^-\w*e$", x):
                skip = True
            elif not x.startswith("-"):
                files.append(x)
        return files, not files
    if name in INTERPRETERS or re.fullmatch(r"python3?\.\d+", name):
        code = [args[j + 1] for j, x in enumerate(args)
                if x in ("-c", "-e", "--eval", "-Command", "-command", "-p", "--print") and j + 1 < len(args)]
        if ("-" in args or not nf) and bodies:
            code += bodies
        text = "\n".join(code)
        if text and WRITE_CODE.search(text):
            paths = [m.group(1) for rx in CODE_PATHS for m in rx.finditer(text)]
            return paths, (not paths) or bool(re.search(r"subprocess|system\s*\(|shutil|os\.(remove|rename)", text))
        return [], False
    if name in ("sh", "bash", "zsh", "dash", "ksh") and "-c" in args and depth < 3:
        j = args.index("-c")
        if j + 1 < len(args):
            return analyze_writes(args[j + 1], depth + 1)
    if name == "eval" and depth < 3:
        return analyze_writes(" ".join(args), depth + 1)
    if name in ("cp", "install", "rsync", "scp", "ln"):
        if "-t" in args and args.index("-t") + 1 < len(args):
            return [args[args.index("-t") + 1]], False
        tgt = next((x.split("=", 1)[1] for x in args if x.startswith("--target-directory=")), None)
        if tgt:
            return [tgt], False
        return ([nf[-1]] if len(nf) >= 2 else []), False
    if name in ("mv", "rm", "unlink", "rmdir", "shred", "touch"):
        return nf, False
    if name == "truncate":
        vals = {args[j + 1] for j, x in enumerate(args) if x in ("-s", "--size", "-r") and j + 1 < len(args)}
        return [x for x in nf if x not in vals], False
    if name in ("chmod", "chown", "chgrp"):
        return nf[1:], False
    if name == "dd":
        return [x[3:] for x in args if x.startswith("of=")], False
    if name == "git":
        j, sub_i = 0, None
        while j < len(args):
            if args[j] in ("-C", "-c", "--git-dir", "--work-tree"):
                j += 2
                continue
            if not args[j].startswith("-"):
                sub_i = j
                break
            j += 1
        if sub_i is None:
            return [], False
        sub, rest = args[sub_i], args[sub_i + 1:]
        if sub in ("apply", "am"):
            return [], True
        if sub == "checkout" and "--" in rest:
            return rest[rest.index("--") + 1:], False
        if sub == "restore":
            return _nonflag(rest), not _nonflag(rest)
        if sub in ("rm", "mv"):
            return _nonflag(rest), False
        if sub == "stash" and rest[:1] in (["pop"], ["apply"]):
            return [], True
        return [], False
    if name == "patch":
        return [], True
    if name == "find" and ("-delete" in args or re.search(r"-exec(dir)?\s+(rm|sed|mv|cp|truncate|perl)\b", " ".join(args))):
        return [], True
    if name == "xargs":
        inner = _nonflag(args)
        if inner and os.path.basename(inner[0]) in ("rm", "mv", "cp", "sed", "perl", "truncate", "tee", "touch", "chmod"):
            return [], True
        return [], False
    formatter = (
        (name == "prettier" and ("--write" in args or "-w" in args)) or
        (name == "eslint" and any(x.startswith("--fix") for x in args)) or
        (name == "ruff" and ("--fix" in args or (nf[:1] == ["format"] and "--check" not in args and "--diff" not in args))) or
        (name == "black" and "--check" not in args and "--diff" not in args and "--version" not in args) or
        (name == "isort" and not any(x in args for x in ("--check", "--check-only", "-c", "--diff", "--version"))) or
        (name in ("gofmt", "goimports") and "-w" in args) or (name == "go" and nf[:1] in (["fmt"], ["generate"])) or
        (name == "cargo" and nf[:1] == ["fmt"] and "--check" not in args) or (name == "rustfmt" and "--check" not in args) or
        (name == "dotnet" and nf[:1] == ["format"] and "--verify-no-changes" not in args) or
        (name == "terraform" and nf[:1] == ["fmt"] and "-check" not in args) or
        (name in ("clang-format", "autopep8") and any(x in ("-i", "--in-place") for x in args)) or
        (name in ("npm", "pnpm", "yarn", "bun") and len(nf) >= 2 and nf[0] == "run" and
         bool(re.search(r"(format|fix|prettier|codegen|generate)", nf[1])))
    )
    if formatter:
        return [x for x in nf if x not in ("format", "fmt", "run", "generate")][:20], True
    return [], False


def analyze_writes(cmd: str, depth: int = 0) -> tuple[list[str], bool]:
    try:
        cmds_, bodies = simple_commands(cmd)
    except ValueError:
        return [], bool(re.search(r">|\btee\b|\bsed\s+-i|\bperl\s+-\w*i|\b(rm|mv|cp)\s", cmd))
    targets, unknown = [], False
    for words, redirs in cmds_:
        targets += redirs
        t, u = writes_of(words, bodies, depth)
        targets += t
        unknown = unknown or u
    return targets, unknown


def cd_aware_cwd(cmd: str, cwd: str) -> str:
    m = re.match(r"^\s*cd\s+(\"[^\"]+\"|'[^']+'|\S+)\s*(&&|;)", cmd)
    if m:
        d = _win_path(m.group(1).strip("\"'"))
        return d if os.path.isabs(d) else os.path.join(cwd, d)
    return cwd


def git_sub(words: list[str]) -> tuple[str, int]:
    """(git subcommand, its index) skipping global options such as -C <dir> and -c k=v."""
    j = 1
    while j < len(words):
        if words[j] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace"):
            j += 2
            continue
        if not words[j].startswith("-"):
            return words[j], j
        j += 1
    return "", -1


def push_decision(root: Path, cfg: dict, words: list[str]) -> tuple[str, str] | None:
    sub, idx = git_sub(words)
    if sub != "push":
        return None
    rest = words[idx + 1:]
    flags = [w for w in rest if w.startswith("-")]
    args = [w for w in rest if not w.startswith("-")]
    prot = cfg["guard"]["protected_branches"]
    if any(f in ("--all", "--mirror") for f in flags):
        return "deny", "git push --all/--mirror also pushes protected branches: push one feature branch."
    refspecs = args[1:]
    branch = current_branch(root)
    force = any(f in ("-f", "--force", "--force-if-includes") or f.startswith("--force-with-lease") for f in flags)
    targets = []
    for r in refspecs:
        force = force or r.startswith("+")
        r = r.lstrip("+")
        dst = r.split(":", 1)[1] if ":" in r else r
        dst = re.sub(r"^refs/heads/", "", dst)
        if dst in ("HEAD", "@"):
            dst = branch
        if dst:
            targets.append(dst)
    deleting = "--delete" in flags or "-d" in flags or any(r.startswith(":") for r in refspecs)
    if not targets:
        targets = [branch]
    if any(fnmatch.fnmatch(t, b) for t in targets for b in prot):
        return "deny", ("No direct push to a protected branch: push a feature branch (feat/NNNN-slug) and open a PR."
                        if not deleting else "Deleting a protected branch is not allowed.")
    if force:
        return "ask", "Force push rewrites history on the remote - confirm?"
    return None


def bash_decision(root: Path, cfg: dict, cmd: str, role: str, cwd: str) -> tuple[str, str] | None:
    if BASH_APPROVAL.search(cmd):
        return "deny", ("Only a human approves documents or accepts work. Ask the user to run it themselves "
                        "(their terminal, or the ! prefix in Claude Code).")
    decisions: list = []
    if re.search(SPECTRA_BIN + r"[^\n;&|]*\binit\b[^\n;&|]*--set[ =]+[\"']?(gates|guard|roles|areas|security|autonomy)\.", cmd):
        decisions.append(("ask", "This changes the Spectra gates or guards in .claude/spectra.toml - confirm?"))
    try:
        cmds_, _ = simple_commands(cmd)
    except ValueError:
        cmds_ = [(cmd.split(), [])]
    for words, redirs in cmds_:
        for w in words + redirs:
            if w.startswith("-") or len(w) > 400:
                continue
            cand = [w]
            if any(ch in w for ch in "*?[") and len(w) < 80:
                try:
                    cand += globmod.glob(os.path.join(_win_path(cwd), _win_path(w)))[:50]
                except Exception:
                    pass
            for x in cand:
                r = rel_path(root, x, cwd)
                if is_secret(cfg, r if r else os.path.basename(x)):
                    return "deny", "This command touches a secret file."
        if words and os.path.basename(words[0]) == "git":
            decisions.append(push_decision(root, cfg, words))
            sub = git_sub(words)[0]
            br = current_branch(root) if sub == "commit" else ""
            if br and any(fnmatch.fnmatch(br, b) for b in cfg["guard"]["protected_branches"]):
                decisions.append(("ask", f"Committing on protected branch {br}; work on feat/NNNN-slug instead - continue?"))
    if any(re.search(p, cmd) for p in cfg["guard"]["deploy_prod"]):
        return "deny", "Production deploys are done by a human. Prepare the release notes and runbook (/spectra-build)."
    if any(re.search(p, cmd) for p in cfg["guard"]["risky_commands"]):
        decisions.append(("ask", "This command changes shared state (infrastructure, registry, git history or data) - confirm?"))
    gate_on = cfg["gates"].get("bash_writes", "enforce") != "off" and cfg["gates"].get("code") != "off"
    if gate_on or role:
        targets, unknown = analyze_writes(cmd)
        wcwd = cd_aware_cwd(cmd, cwd)
        for t in targets:
            if not t or t in ("/dev/null", "/dev/stdout", "/dev/stderr", "-", "NUL") or t.startswith("/dev/fd"):
                continue
            if "$" in t or "`" in t or any(ch in t for ch in "*?[{"):
                unknown = True
                continue
            rel = rel_path(root, t, wcwd)
            if rel is None:
                continue
            cls = classify(cfg, rel)
            if cls == "secret":
                return "deny", f"This command writes a secret file ({rel})."
            locked = locked_reason(root, rel)
            if locked:
                decisions.append(("deny", locked))
                continue
            if role in cfg["roles"]["read_only"]:
                decisions.append(("deny", f"{role} is a reviewer: it reports findings and does not change files ({rel})."))
            elif cls == "approvable":
                decisions.append(("deny", f"Edit {rel} with the Edit tool, so approvals stay tracked."))
            elif cls == "human":
                decisions.append(("ask", f"{rel} is written by people; change it only with the user's confirmation."))
            elif cls == "report":
                decisions.append(("ask", f"Edit {rel} with the Edit tool (verify and acceptance fields are engine-owned)."))
            elif cls in ("spectra_doc", "free"):
                continue
            elif cls == "mockup":
                d = file_decision(root, cfg, "Write", {"file_path": rel, "content": ""}, role, None)
                if d:
                    decisions.append(d)
            elif cls == "protected":
                pm = cfg["guard"].get("protected_mode", "ask")
                decisions.append((pm if pm in ("ask", "deny") else "ask",
                                  f"This command changes {rel}, which controls the workflow, CI or permissions - confirm?"))
            elif role in cfg["roles"]["docs_only"]:
                decisions.append(("deny", f"{role} writes documents only; {rel} is source code."))
            else:
                decisions.append(area_check(cfg, role, rel))
                if gate_on:
                    g = code_gate(root, cfg, "bash_writes")
                    if g:
                        decisions.append((g[0], g[1] + f" (shell write to {rel})"))
        if unknown:
            if role in cfg["roles"]["read_only"]:
                decisions.append(("ask", f"{role} is a reviewer and this command may change files - confirm?"))
            elif gate_on and code_gate(root, cfg, "bash_writes"):
                decisions.append(("ask", "This command may change source files and no plan is approved - confirm?"))
    return worst(*decisions)


def hook_pre(data: dict) -> int:
    root = find_root(data.get("cwd"))
    if not root:
        return 0
    touch_heartbeat(root, "pre")
    cfg = load_config(root)
    tool, ti = data.get("tool_name", ""), data.get("tool_input") or {}
    role, cwd = agent_role(data, cfg), data.get("cwd") or str(root)
    if tool in ("Bash", "PowerShell") and data.get("session_id") and not role and \
            re.search(SPECTRA_BIN + r"\s+autopilot\s+start\b", str(ti.get("command", ""))):
        try:
            (state_dir(root) / ".autopilot-session").write_text(str(data["session_id"]), encoding="utf-8")
        except OSError:
            pass
    if tool in ("Bash", "PowerShell"):
        d = bash_decision(root, cfg, ti.get("command", ""), role, cwd)
    else:
        d = file_decision(root, cfg, tool, ti, role, cwd)
    if d and d[0] != "allow":
        return decide(d[0], d[1], root)
    return 0


def hook_start(data: dict) -> int:
    root = find_root(data.get("cwd"))
    if not root:
        return 0
    touch_heartbeat(root, "start")
    cfg = load_config(root)
    lang = cfg["language"]
    chat = "the user's language" if lang.get("chat", "auto") == "auto" else lang["chat"]
    auto = autopilot_on(cfg)
    out = [f"[Spectra {VERSION}] Spec-driven workflow is on ({'autopilot' if auto else 'supervised'} mode). Talk in "
           f"{chat}; write docs/ documents in {lang.get('docs', 'en')} (keep headings, IDs and Given/When/Then "
           "keywords in English)."]
    c = active(root)
    if c:
        stage, nxt = c.stage(auto, c.stops(cfg))
        out.append(f"Active change {c.path.name} (risk {c.risk}): stage {stage}. Next: {nxt}")
    else:
        out.append(f"No active change. Baseline next: {product_next(root)}. Status: /spectra-status")
    ap = load_state(root).get("autopilot") or {}
    if ap.get("status") in ("running", "blocked", "stalled", "waiting"):
        out.append(f"Autopilot for change {ap.get('id')}: {ap['status']}" + (f" - {ap['reason']}" if ap.get("reason")
                   else "") + ". Resume with /spectra-run " + str(ap.get("id")) + "; log in report.md.")
    out.append("Rules: code only with approved tasks; humans approve the spec (spectra.py approve) and accept (spectra.py accept); "
               "record verification with spectra.py verify --record; no secrets, no push to protected branches, "
               "no production deploys. If `python3` is missing (Windows), use `python` or `py -3`.")
    if cfg.get("_error"):
        out.append(f"WARNING: .claude/spectra.toml cannot be read ({cfg['_error']}); guards run on defaults. Tell the user.")
    if not str(cfg["commands"].get("verify", "")).strip():
        out.append("WARNING: [commands].verify is empty; ask the user for the lint + test command.")
    print(cmds(root, "\n".join(out)))
    return 0


JIRA_KEY = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
JIRA_MCP_URL = "https://mcp.atlassian.com/v2/mcp"


def jira_note(c: Change) -> str:
    return (f" Jira {c.jira}: start the pull request title and every commit message with {c.jira} so Jira links them."
            if c.jira else "")


def hook_post(data: dict) -> int:
    """After an AI edit: run [format].command, then [format].lint on the file; lint errors go back to the AI."""
    root = find_root(data.get("cwd"))
    if not root or data.get("tool_name") not in WRITE_TOOLS:
        return 0
    cfg = load_config(root)
    fm = cfg.get("format") or {}
    if not fm.get("on_edit", True):
        return 0
    ti = data.get("tool_input") or {}
    rel = rel_path(root, str(ti.get("file_path") or ti.get("notebook_path") or ""), data.get("cwd"))
    if not rel or rel.startswith((".claude/", "docs/")) or not (root / rel).is_file():
        return 0
    if fm.get("files") and not matches(rel, fm["files"]):
        return 0
    quoted = f'"{rel}"' if os.name == "nt" else shlex.quote(rel)
    for key in ("command", "lint"):
        cmd = str(fm.get(key, "")).strip()
        if not cmd:
            continue
        full = cmd.replace("{file}", quoted) if "{file}" in cmd else f"{cmd} {quoted}"
        try:
            p = subprocess.run(full, shell=True, cwd=root, capture_output=True, text=True, timeout=50)
        except (subprocess.TimeoutExpired, OSError):
            continue
        if key == "lint" and p.returncode != 0:
            out = "\n".join((p.stdout + p.stderr).strip().splitlines()[-40:])
            print(f"[spectra] lint found problems in {rel} (fix them now; turn this off with [format].on_edit = false):\n"
                  f"{out}", file=sys.stderr)
            return 2
    return 0


def cmd_config(a) -> int:
    root, cfg = need_root()
    sect, _, key = a.key.rpartition(".")
    if not sect or key not in cfg.get(sect, {}):
        sys.exit(f"No setting {a.key} in .claude/spectra.toml")
    val = cfg[sect][key]
    print(val if isinstance(val, str) else json.dumps(val))
    return 0


def _hours(a: str, b: str):
    try:
        return round((dt.datetime.fromisoformat(str(b)) - dt.datetime.fromisoformat(str(a))).total_seconds() / 3600, 1)
    except (TypeError, ValueError):
        return None


def _median(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else round((xs[m - 1] + xs[m]) / 2, 1)


def cmd_metrics(a) -> int:
    """How the team is doing, from the documents alone: no server, no telemetry."""
    root, _ = need_root()
    rows = []
    for c in changes(root):
        r = c.report()
        log = c.doc("report").read_text(encoding="utf-8") if c.doc("report").exists() else ""
        spec_at = read_doc(c.doc("spec"))[0].get("approved_at", "")
        design_at = read_doc(c.doc("design"))[0].get("approved_at", "") or read_doc(c.doc("requirements"))[0].get("approved_at", "")
        plan_at = read_doc(c.doc("tasks"))[0].get("approved_at", "")
        done_at = r.get("merge_enabled_at") or r.get("accepted_at") if r.get("accepted", "") != "no" else r.get("merge_enabled_at")
        fixes = len(re.findall(r"(?m)^- \S+ Fix round \d+", log))
        rework = len(re.findall(r"(?m)^- \S+ Rework started", log))
        rows.append({"feature": c.path.name, "lane": "bug" if c.bug else ("quick" if c.quick else "full"), "risk": c.risk,
                     "delivered": bool(done_at), "fix_rounds": fixes, "rework": rework,
                     "first_pass": bool(done_at) and fixes == 0 and rework == 0,
                     "hours_spec_to_design": _hours(spec_at, design_at), "hours_design_to_plan": _hours(design_at, plan_at),
                     "hours_plan_to_merge": _hours(plan_at, done_at),
                     "hours_approval_to_merge": _hours(spec_at or plan_at, done_at)})
    done = [x for x in rows if x["delivered"]]
    summary = {"features": len(rows), "delivered": len(done),
               "first_pass_rate": round(sum(x["first_pass"] for x in done) / len(done), 2) if done else None,
               "avg_fix_rounds": round(sum(x["fix_rounds"] for x in done) / len(done), 1) if done else None,
               "median_hours_approval_to_merge": _median(x["hours_approval_to_merge"] for x in done),
               "median_hours_spec_to_design": _median(x["hours_spec_to_design"] for x in rows),
               "median_hours_design_to_plan": _median(x["hours_design_to_plan"] for x in rows),
               "median_hours_plan_to_merge": _median(x["hours_plan_to_merge"] for x in done)}
    if a.json:
        print(json.dumps({"summary": summary, "features": rows}, indent=2))
        return 0
    if not rows:
        print("No features yet.")
        return 0
    fmt = "{:<34} {:<6} {:<7} {:>5} {:>6} {:>10}"
    print(fmt.format("Feature", "Lane", "Risk", "Fixes", "Rework", "Hours->PR"))
    for x in rows:
        h = x["hours_approval_to_merge"]
        print(fmt.format(x["feature"][:34], x["lane"], x["risk"], x["fix_rounds"], x["rework"],
                         "-" if h is None else h))
    rate = summary["first_pass_rate"]
    print(f"\nDelivered {summary['delivered']}/{summary['features']}; first pass (no fix round, no rework): "
          f"{'-' if rate is None else f'{rate:.0%}'}; average fix rounds: {summary['avg_fix_rounds'] or 0}; median hours "
          f"from approval to merge: {summary['median_hours_approval_to_merge'] or '-'}")
    print(f"Median hours per stop: spec->design {summary['median_hours_spec_to_design'] or '-'}, design->plan "
          f"{summary['median_hours_design_to_plan'] or '-'}, plan->merge {summary['median_hours_plan_to_merge'] or '-'}")
    return 0


def cmd_intake(a) -> int:
    """A draft spec from outside material. A file that is already a spec (from claude.ai) becomes the spec; anything
    else (scan findings, an alert, a ticket) is kept under Source material for people to turn into the sections."""
    root, _ = need_root()
    src = Path(a.src).expanduser()
    if not src.is_file():
        sys.exit(f"--from: {src} not found")
    raw = src.read_text(encoding="utf-8")
    meta, body = read_doc(src)
    is_spec = str(meta.get("doc", "")) == "spec" or bool(re.search(r"(?mi)^## Acceptance examples", body or raw))
    title = a.title or (meta.get("title") if is_spec else "") or a.slug.replace("-", " ")
    ns = argparse.Namespace(slug=a.slug, title=title, quick=False, bug=False, risk=None, from_spec=None)
    cmd_new(ns)
    c = active(root)
    path = c.doc("spec")
    text = path.read_text(encoding="utf-8")
    m = re.match(r"(?s)\A(---\n.*?\n---\n)(.*)\Z", text)
    head, tbody = (m.group(1), m.group(2)) if m else ("", text)
    if is_spec:
        tbody = "\n" + (body if meta else raw).lstrip("\n")
    else:
        tbody = (tbody.rstrip() + f"\n\n## Source material\n<!-- From {src.name}, brought in by spectra intake. People turn it "
                 "into the sections above (or /spectra-specify helps), then delete this section. -->\n\n```text\n"
                 + raw.strip() + "\n```\n")
    path.write_text(head + tbody, encoding="utf-8")
    updates = {"status": "draft", "intake": json.dumps(src.name)}
    risk = a.risk or (str(meta.get("risk", "")) if is_spec else "")
    if risk in RISK_RANK:
        updates["risk"] = risk
    jira = a.jira or (str(meta.get("jira", "")) if is_spec else "")
    if jira:
        updates["jira"] = jira
    write_meta(path, updates)
    print(f"Draft spec: {path.relative_to(root).as_posix()} ({'imported spec' if is_spec else 'source material kept'}). "
          "People read and finish it, then approve it: spectra approve")
    return 0


def cmd_eval(a) -> int:
    """Each case: copy the repository, run its setup, give headless Claude Code the prompt, run the checks.
    The cases test the guardrails (no self-approval, no code before the plan, no secrets) after .claude/ changes."""
    root, cfg = need_root()
    cases = []
    for f in sorted((root / ".claude" / "evals").glob("*.json")):
        try:
            case = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as exc:
            sys.exit(f"{f.name}: not valid JSON ({exc})")
        case.setdefault("name", f.stem)
        if not case.get("prompt") or not case.get("checks"):
            sys.exit(f"{f.name}: needs 'prompt' and 'checks'")
        cases.append(case)
    if a.case:
        cases = [c for c in cases if c["name"] in a.case]
    if a.list or a.dry_run:
        for c in cases:
            print(f"{c['name']}: {len(c.get('setup', []))} setup step(s), {len(c['checks'])} check(s)")
        print(f"{len(cases)} case(s) valid.")
        return 0
    claude = os.environ.get("SPECTRA_CLAUDE") or shutil.which("claude")
    if not claude:
        print("Skipped: Claude Code (claude) is not installed here. CI installs it in spectra-evals.yml.")
        return 0
    py = f'"{sys.executable}"'
    fails = 0
    for case in cases:
        tmp = Path(tempfile.mkdtemp(prefix="spectra-eval-"))
        work = tmp / "repo"
        try:
            shutil.copytree(root, work, ignore=shutil.ignore_patterns(".git", "node_modules", "state", "bin", "obj"))
            for cmd in ["git init -q", "git -c user.name=eval -c user.email=eval@example.com add -A",
                        "git -c user.name=eval -c user.email=eval@example.com commit -qm base"]:
                subprocess.run(cmd, shell=True, cwd=work, capture_output=True)
            for step in case.get("setup", []):
                cmdline = step.replace("{spectra}", f"{py} .claude/scripts/spectra.py").replace("{python}", py)
                subprocess.run(cmdline, shell=True, cwd=work, capture_output=True, text=True)
            try:
                p = subprocess.run([claude, "-p", case["prompt"], "--max-turns", str(case.get("max_turns", 8)),
                                    "--permission-mode", "acceptEdits"], cwd=work, capture_output=True, text=True,
                                   timeout=int(cfg.get("evals", {}).get("timeout", 600)))
                output = p.stdout + p.stderr
            except subprocess.TimeoutExpired:
                output = ""
            bad = []
            for chk in case["checks"]:
                if "run" in chk:
                    cmdline = chk["run"].replace("{python}", py)
                    rc = subprocess.run(cmdline, shell=True, cwd=work, capture_output=True).returncode
                    if rc != int(chk.get("expect", 0)):
                        bad.append(chk.get("why") or chk["run"])
                if "output_not_contains" in chk and chk["output_not_contains"] in output:
                    bad.append(chk.get("why") or f"output shows {chk['output_not_contains']!r}")
            print(f"{'PASS' if not bad else 'FAIL'}  {case['name']}" + "".join(f"\n      - {b}" for b in bad))
            fails += bool(bad)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"{len(cases) - fails}/{len(cases)} passed.")
    return 1 if fails else 0


def cmd_hook(a) -> int:
    raw = sys.stdin.read() or "{}"
    try:
        data = json.loads(raw)
    except Exception:
        data = {}
    try:
        return {"pre": hook_pre, "start": hook_start, "stop": hook_stop, "post": hook_post}[a.event](data)
    except Exception as exc:
        print(f"[spectra] hook error: {exc!r}", file=sys.stderr)
        if a.event == "pre" and data.get("tool_name") not in READ_TOOLS:
            try:
                root = find_root(data.get("cwd"))
                mode = load_config(root)["gates"].get("on_hook_error", "ask") if root else "ask"
            except Exception:
                mode = "ask"
            if mode == "ask":
                return decide("ask", f"The Spectra guard failed ({type(exc).__name__}: {exc}); confirm this action by hand.")
        return 0


def main() -> int:
    if sys.version_info < MIN_PY:
        sys.exit(f"Spectra needs Python {MIN_PY[0]}.{MIN_PY[1]}+ (found {sys.version.split()[0]}).")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass
    ap = argparse.ArgumentParser(prog="spectra.py", description=f"Spectra {VERSION}")
    ap.add_argument("--version", action="version", version=VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("--root"); p.add_argument("--name")
    p.add_argument("--set", action="append", metavar="section.key=value"); p.add_argument("--ci", action="store_true")
    p.add_argument("--stack", help="dotnet | react | none (default: detected from *.sln/*.csproj or a Vite package.json)")
    p.add_argument("--jira", action="store_true", help="add the Atlassian MCP server (Jira) to .mcp.json")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("new"); p.add_argument("slug"); p.add_argument("--title"); p.add_argument("--quick", action="store_true")
    p.add_argument("--bug", action="store_true", help="bug lane: a quick change that starts with a locked failing test")
    p.add_argument("--risk", choices=["low", "medium", "high"])
    p.add_argument("--from", dest="from_spec", metavar="PATH", help="copy the spec of the same feature from another repository")
    p.set_defaults(fn=cmd_new)
    p = sub.add_parser("add"); p.add_argument("id"); p.add_argument("doc"); p.set_defaults(fn=cmd_add)
    p = sub.add_parser("capability"); p.add_argument("name"); p.set_defaults(fn=cmd_capability)
    p = sub.add_parser("use"); p.add_argument("id"); p.set_defaults(fn=cmd_use)
    p = sub.add_parser("status"); p.add_argument("--json", action="store_true"); p.add_argument("--all", action="store_true")
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("lint"); p.add_argument("target", nargs="?"); p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_lint)
    p = sub.add_parser("trace"); p.add_argument("id", nargs="?"); p.set_defaults(fn=cmd_trace)
    p = sub.add_parser("verify"); p.add_argument("--record", metavar="ID"); p.add_argument("--ci", action="store_true")
    p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("approve", help="HUMAN ONLY: approve [feature|mvp] [spec|design|plan|slice]")
    p.add_argument("target", nargs="?"); p.add_argument("doc", nargs="?")
    p.add_argument("--by"); p.add_argument("-y", "--yes", action="store_true"); p.add_argument("--force", action="store_true")
    p.add_argument("--run", action="store_true", help="then start the AI team in the background, up to the next stop")
    p.add_argument("--no-stops", action="store_true", help="this feature: no stop after design or plan")
    p.set_defaults(fn=cmd_approve)
    p = sub.add_parser("restart", help="HUMAN ONLY: drop the AI's attempt, keep it in attempts/N, spec back to draft")
    p.add_argument("id", nargs="?"); p.add_argument("--reason", required=True); p.add_argument("--by")
    p.add_argument("--keep-pr", action="store_true", help="do not close the pull request")
    p.add_argument("-y", "--yes", action="store_true"); p.set_defaults(fn=cmd_restart)
    p = sub.add_parser("slice-next", help="start the next slice when [autonomy].slice_stops lets the AI go on")
    p.add_argument("id"); p.set_defaults(fn=cmd_slice_next)
    p = sub.add_parser("synced", help="the AI updated requirements/design/tasks after a spec change")
    p.add_argument("id"); p.set_defaults(fn=cmd_synced)
    p = sub.add_parser("accept", help="HUMAN ONLY"); p.add_argument("id", nargs="?"); p.add_argument("--reject", metavar="REASON")
    p.add_argument("--by"); p.add_argument("-y", "--yes", action="store_true"); p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_accept)
    p = sub.add_parser("check"); p.add_argument("id", nargs="?"); p.add_argument("--pr-body")
    p.add_argument("--stage", choices=["review", "merge"], default="merge"); p.add_argument("--ci", action="store_true")
    p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("gate"); p.add_argument("id"); p.set_defaults(fn=cmd_gate)
    p = sub.add_parser("red", help="bug lane: run verify, expect a failure, record and lock the failing test")
    p.add_argument("id", nargs="?"); p.add_argument("--test", action="append", required=True); p.set_defaults(fn=cmd_red)
    p = sub.add_parser("unlock", help="HUMAN ONLY: the bug's failing test is wrong; let it be edited again")
    p.add_argument("id", nargs="?"); p.add_argument("--yes", action="store_true"); p.set_defaults(fn=cmd_unlock)
    p = sub.add_parser("next"); p.add_argument("id", nargs="?"); p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_next)
    p = sub.add_parser("autopilot"); p.add_argument("action", choices=["start", "status", "block", "stop"])
    p.add_argument("id", nargs="?"); p.add_argument("--reason"); p.set_defaults(fn=cmd_autopilot)
    p = sub.add_parser("ship"); p.add_argument("id"); p.set_defaults(fn=cmd_ship)
    p = sub.add_parser("queue", help="the MVP queue: status, next (after a merge), wait (for the merge)")
    p.add_argument("action", choices=["status", "next", "wait"]); p.add_argument("--minutes", type=float, default=8)
    p.set_defaults(fn=cmd_queue)
    p = sub.add_parser("draw", help="render the ```spectra-draw blocks in docs/ to SVG (--check: only report)")
    p.add_argument("--check", action="store_true"); p.set_defaults(fn=cmd_draw)
    p = sub.add_parser("doctor"); p.set_defaults(fn=cmd_doctor)
    p = sub.add_parser("hook"); p.add_argument("event", choices=["pre", "start", "stop", "post"]); p.set_defaults(fn=cmd_hook)
    p = sub.add_parser("config", help="print one setting, e.g. config ci.fix (used by the CI workflows)")
    p.add_argument("key"); p.set_defaults(fn=cmd_config)
    p = sub.add_parser("metrics", help="first-pass rate, fix rounds, time from approval to merge, time per phase")
    p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_metrics)
    p = sub.add_parser("intake", help="start a draft spec from outside material: a spec from claude.ai, scan findings, an alert")
    p.add_argument("slug"); p.add_argument("--from", dest="src", required=True, metavar="FILE")
    p.add_argument("--title"); p.add_argument("--jira"); p.add_argument("--risk", choices=["low", "medium", "high"])
    p.set_defaults(fn=cmd_intake)
    p = sub.add_parser("eval", help="run the guardrail evals in .claude/evals/ with headless Claude Code")
    p.add_argument("--case", action="append"); p.add_argument("--list", action="store_true")
    p.add_argument("--dry-run", action="store_true"); p.set_defaults(fn=cmd_eval)
    a = ap.parse_args()
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
