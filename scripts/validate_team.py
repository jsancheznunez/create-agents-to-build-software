#!/usr/bin/env python3
"""Validate the AI workforce: agents in .claude/agents and skills in .claude/skills.

Checks
  - every agent/skill file has parseable YAML frontmatter starting on line 1
  - required fields present; only known frontmatter keys used (typos are silently ignored by Claude Code)
  - agent names are unique, valid, and match their file name
  - skill names match their folder name
  - every skill referenced in an agent's `skills:` exists and can be preloaded
  - every skill is used by at least one agent (warning otherwise)
  - coordinator Agent(...) allowlists reference existing agents
  - descriptions are within documented limits
  - every agent body has the standard employee sections (role, responsibilities, objectives,
    instructions, tasks and deliverables, communication, reporting to the PM, DoD, guardrails)

Usage:  python3 scripts/validate_team.py [--matrix]
  --matrix  also print the agent x skill matrix as Markdown
Exit code 1 if any error is found.  Requires Python 3.8+; uses PyYAML if installed,
otherwise a minimal built-in parser that supports the subset used in this repo.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / ".claude" / "agents"
SKILLS_DIR = ROOT / ".claude" / "skills"

AGENT_KEYS = {
    "name", "description", "tools", "disallowedTools", "model", "permissionMode", "maxTurns",
    "autoCompactWindow", "skills", "mcpServers", "hooks", "memory", "background", "omitClaudeMd",
    "effort", "isolation", "color", "initialPrompt", "experimental",
}
SKILL_KEYS = {
    "name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
    "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell", "metadata", "license", "compatibility",
}
COLORS = {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"}
PERMISSION_MODES = {"default", "acceptEdits", "auto", "dontAsk", "bypassPermissions", "plan", "manual"}
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
FOUNDATION_SKILLS = ["company-conventions", "handoff-and-reporting", "delivery-workflow", "management-and-approval"]
# Every employee must define these (see .claude/skills/agent-authoring/SKILL.md)
REQUIRED_SECTIONS = [
    "Role", "Responsibilities", "Objectives", "Instructions", "Tasks and deliverables",
    "Communication and collaboration", "Reporting to the Project Manager",
    "Definition of done", "Guardrails", "Final report",
]

errors, warnings = [], []


def minimal_yaml(text):
    """Tiny YAML subset parser: `key: value` scalars and `- item` block lists."""
    data, key = {}, None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith((" ", "\t")) and raw.strip().startswith("- ") and key:
            if not isinstance(data.get(key), list):
                data[key] = []
            data[key].append(raw.strip()[2:].strip())
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw)
        if not m:
            raise ValueError(f"cannot parse line: {raw!r}")
        key, val = m.group(1), m.group(2).split(" #")[0].strip()
        data[key] = val if val else None
    return data


def load_frontmatter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        errors.append(f"{path.relative_to(ROOT)}: frontmatter must start with '---' on line 1")
        return None, ""
    end = text.find("\n---", 4)
    if end == -1:
        errors.append(f"{path.relative_to(ROOT)}: frontmatter not closed with '---'")
        return None, ""
    fm_text, body = text[4:end], text[end + 4:]
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(fm_text) or {}
    except ImportError:
        data = minimal_yaml(fm_text)
    except Exception as exc:  # yaml error
        errors.append(f"{path.relative_to(ROOT)}: invalid YAML: {exc}")
        return None, ""
    if not isinstance(data, dict):
        errors.append(f"{path.relative_to(ROOT)}: frontmatter is not a mapping")
        return None, ""
    return data, body


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value]
    # comma separated string, but keep Agent(...) groups intact
    parts, depth, cur = [], 0, ""
    for ch in str(value):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def main():
    show_matrix = "--matrix" in sys.argv

    # ---- skills
    skills = {}
    for d in sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()):
        f = d / "SKILL.md"
        rel = f.relative_to(ROOT)
        if not f.exists():
            errors.append(f"{d.relative_to(ROOT)}: missing SKILL.md")
            continue
        fm, body = load_frontmatter(f)
        if fm is None:
            continue
        for k in fm:
            if k not in SKILL_KEYS:
                errors.append(f"{rel}: unknown frontmatter key '{k}'")
        name = fm.get("name") or d.name
        if name != d.name:
            errors.append(f"{rel}: name '{name}' does not match folder '{d.name}'")
        if not NAME_RE.match(name):
            errors.append(f"{rel}: name '{name}' should be lowercase-hyphenated")
        desc = str(fm.get("description") or "")
        if not desc:
            errors.append(f"{rel}: missing description")
        if len(desc) + len(str(fm.get("when_to_use") or "")) > 1536:
            errors.append(f"{rel}: description + when_to_use exceeds 1536 characters")
        if re.search(r"!`", body):
            warnings.append(f"{rel}: contains '!`' - this runs a shell command when the skill loads")
        if re.search(r"\$(ARGUMENTS|\d)", body):
            warnings.append(f"{rel}: contains a $ARGUMENTS/$N placeholder that will be substituted")
        lines = body.count("\n")
        if lines > 500:
            warnings.append(f"{rel}: {lines} lines; keep SKILL.md under 500 lines")
        skills[name] = fm

    # ---- agents
    agents, used_skills, matrix = {}, {}, {}
    for f in sorted(AGENTS_DIR.rglob("*.md")):
        rel = f.relative_to(ROOT)
        fm, body = load_frontmatter(f)
        if fm is None:
            continue
        for k in fm:
            if k not in AGENT_KEYS:
                errors.append(f"{rel}: unknown frontmatter key '{k}' (Claude Code ignores it silently)")
        name, desc = fm.get("name"), fm.get("description")
        if not name or not desc:
            errors.append(f"{rel}: 'name' and 'description' are required")
            continue
        if ":" in name or name.startswith("-") or len(name) > 256 or not NAME_RE.match(name):
            errors.append(f"{rel}: invalid name '{name}'")
        if f.stem != name:
            warnings.append(f"{rel}: file name does not match agent name '{name}'")
        if name in agents:
            errors.append(f"{rel}: duplicate agent name '{name}'")
        if "tools" not in fm:
            warnings.append(f"{rel}: no 'tools' allowlist - agent inherits every tool")
        if fm.get("color") and fm["color"] not in COLORS:
            errors.append(f"{rel}: invalid color '{fm['color']}'")
        if fm.get("permissionMode") and fm["permissionMode"] not in PERMISSION_MODES:
            errors.append(f"{rel}: invalid permissionMode '{fm['permissionMode']}'")
        if fm.get("permissionMode") == "bypassPermissions":
            warnings.append(f"{rel}: uses bypassPermissions")
        if len(body.strip()) < 200:
            warnings.append(f"{rel}: system prompt body is very short")
        headings = re.findall(r"^## (.+?)\s*$", body, re.M)
        missing = [h for h in REQUIRED_SECTIONS if h not in headings]
        if missing:
            errors.append(f"{rel}: missing required section(s): {', '.join(missing)}")
        elif [h for h in headings if h in REQUIRED_SECTIONS] != REQUIRED_SECTIONS:
            warnings.append(f"{rel}: required sections are not in the standard order")
        if "project-manager" not in body and name != "project-manager":
            errors.append(f"{rel}: must describe its reporting line to project-manager")
        if not re.search(r"^\| *Task *\| *When *\| *Deliverable *\|", body, re.M):
            errors.append(f"{rel}: 'Tasks and deliverables' must contain a Task | When | Deliverable table")
        agent_skills = as_list(fm.get("skills"))
        if len(agent_skills) > 32:
            errors.append(f"{rel}: more than 32 skills; only the first 32 are preloaded")
        for s in agent_skills:
            if s not in skills:
                errors.append(f"{rel}: references unknown skill '{s}'")
                continue
            if str(skills[s].get("disable-model-invocation", "")).lower() in {"true", "yes", "on", "1"}:
                errors.append(f"{rel}: skill '{s}' has disable-model-invocation and cannot be preloaded")
            used_skills.setdefault(s, []).append(name)
        for s_req in FOUNDATION_SKILLS:
            if s_req not in agent_skills:
                errors.append(f"{rel}: must preload foundation skill '{s_req}'")
        matrix[name] = set(agent_skills)
        agents[name] = fm

    # ---- coordinator allowlists
    for name, fm in agents.items():
        for tool in as_list(fm.get("tools")):
            m = re.match(r"^Agent\((.*)\)$", tool)
            if m:
                for target in [t.strip() for t in m.group(1).split(",") if t.strip()]:
                    if target not in agents and target not in {"Explore", "Plan", "general-purpose", "claude"}:
                        errors.append(f"agent '{name}': Agent(...) allowlist references unknown agent '{target}'")
                missing = set(agents) - {name, "orchestrator", "meta-agent"} - {
                    t.strip() for t in m.group(1).split(",")}
                if name == "orchestrator" and missing:
                    warnings.append(f"orchestrator: Agent(...) allowlist is missing {sorted(missing)}")

    # ---- CEO approval gate (management-and-approval): the hook must exist and be wired
    gate = ROOT / ".claude" / "hooks" / "ceo_approval_gate.py"
    settings_path = ROOT / ".claude" / "settings.json"
    if not gate.is_file():
        errors.append(".claude/hooks/ceo_approval_gate.py: missing (CEO approval gate)")
    try:
        import json
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
        wired = any(
            "Bash" in str(entry.get("matcher", ""))
            and any("ceo_approval_gate.py" in str(h.get("command", "")) for h in entry.get("hooks", []))
            for entry in settings.get("hooks", {}).get("PreToolUse", [])
        )
        if not wired:
            errors.append(".claude/settings.json: PreToolUse hook for Bash must run ceo_approval_gate.py")
    except (OSError, ValueError) as exc:
        errors.append(f".claude/settings.json: cannot read ({exc})")

    for s in skills:
        if s not in used_skills:
            warnings.append(f"skill '{s}' is not preloaded by any agent")

    total_desc = sum(len(str(a.get("description", ""))) for a in agents.values())
    print(f"Agents: {len(agents)}   Skills: {len(skills)}   "
          f"Shared skills (>=2 agents): {sum(1 for v in used_skills.values() if len(v) >= 2)}   "
          f"Agent description chars: {total_desc}")
    if not 10 <= len(agents) <= 50:
        warnings.append(f"team size {len(agents)} is outside the 10-50 target")

    if show_matrix:
        names = sorted(agents)
        print("\n| Skill | " + " | ".join(names) + " | # |")
        print("|---|" + ":-:|" * len(names) + ":-:|")
        for s in sorted(skills):
            row = ["●" if s in matrix[a] else "" for a in names]
            print(f"| {s} | " + " | ".join(row) + f" | {len(used_skills.get(s, []))} |")
        print("| **skills per agent** | " + " | ".join(f"**{len(matrix[a])}**" for a in names) + " | |")

    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR:   {e}")
    print("OK" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
