#!/usr/bin/env python3
"""CEO approval gate - Claude Code PreToolUse hook.

Policy (management-and-approval skill, section 6): nothing is published, released or deployed
without the CEO's approval. This hook intercepts tool calls that would publish or deploy and
returns permissionDecision "ask", so a human must explicitly confirm them. In non-interactive runs
an "ask" cannot be answered, so the call is refused.

Intercepted:
  * Bash commands that publish packages, push container images, deploy to cloud platforms,
    apply infrastructure, create releases or tags, or push / merge to main/master.
  * MCP tools whose name indicates a deploy or publish action (read-only tools are let through).

The hook never blocks anything else, and it fails open on malformed input so that a bug here
cannot stop normal work.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys

REASON = (
    "CEO approval required: this action publishes, releases or deploys software. "
    "Per the management-and-approval policy it may only run when the CEO has APPROVED an "
    "M7 approval request (project/approvals/APR-###) for this exact release. "
    "Confirm only if you are the CEO and approve it now."
)

# Each entry: (label, regex applied to one shell command segment)
BASH_RULES: list[tuple[str, re.Pattern[str]]] = [(label, re.compile(rx, re.I)) for label, rx in [
    ("package publish", r"\b(npm|pnpm|yarn|bun)\s+publish\b"),
    ("package publish", r"\b(twine\s+upload|uv\s+publish|poetry\s+publish|flit\s+publish|hatch\s+publish|cargo\s+publish|gem\s+push|dotnet\s+nuget\s+push)\b"),
    ("package publish", r"\b(mvn|mvnw)\b.*\bdeploy\b|\bgradlew?\b.*\bpublish\w*\b"),
    ("container push", r"\b(docker|podman)\s+push\b|\bdocker\s+buildx\s+build\b.*--push\b"),
    ("infrastructure apply", r"\b(terraform|tofu)\s+(apply|destroy|import)\b|\bpulumi\s+(up|destroy|refresh)\b"),
    ("kubernetes change", r"\bkubectl\s+(apply|create|replace|rollout|set|delete|scale|patch|edit)\b|\bhelm\s+(install|upgrade|uninstall|rollback)\b"),
    ("cloud deploy", r"\b(fly|flyctl)\s+(deploy|launch)\b|\bnetlify\s+deploy\b|\bfirebase\s+deploy\b|\brailway\s+up\b"),
    ("cloud deploy", r"\bvercel(\s*$|\s+(deploy|--prod|promote)\b)"),
    ("cloud deploy", r"\bgcloud\b.*\bdeploy\b|\baz\b.*\b(webapp\s+up|deployment|deploy)\b|\baws\b.*\b(deploy|update-function-code|s3\s+(sync|cp)\b.*s3://)"),
    ("cloud deploy", r"\b(serverless|sls|cdk|sam|eb)\s+deploy\b|\bwrangler\s+(deploy|publish)\b|\bheroku\b.*\b(container:release|releases:rollback)\b"),
    ("site publish", r"\bmkdocs\s+gh-deploy\b|\bgh-pages\b|\bsurge\b"),
    ("release creation", r"\bgh\s+release\s+create\b|\bgh\s+pr\s+merge\b"),
    ("tag push", r"\bgit\s+push\b.*(--tags|--follow-tags|refs/tags/)"),
    ("push to main", r"\bgit\s+push\b.*(\s|:|/)(main|master)(\s|$)"),
    ("push to heroku", r"\bgit\s+push\s+heroku\b"),
    ("git tag", r"\bgit\b.*\bupdate-ref\s+refs/tags/"),
    ("push to main", r"\bgit\b.*\bupdate-ref\s+refs/(heads|remotes/[^/\s]+)/(main|master)\b"),
]]

GIT_TAG_CREATE = re.compile(r"\bgit\s+tag\b(?P<args>.*)", re.I)
GIT_TAG_LIST_ONLY = re.compile(r"^\s*((-l|--list|-n\d*|--contains|--points-at|--sort|--merged|--no-merged)\b.*)?$")
GIT_PLAIN_PUSH = re.compile(r"\bgit\s+push\s*(origin)?\s*$", re.I)

MCP_ACTION = re.compile(r"(deploy|publish|release)", re.I)
MCP_READ_ONLY = re.compile(r"(read|reader|get|list|status|search|describe|view|query)$", re.I)


def split_segments(command: str) -> list[str]:
    """Split a shell command line into simple segments (&&, ||, ;, |, newlines, subshells)."""
    return [s.strip() for s in re.split(r"&&|\|\||;|\||\n|\$\(|`", command) if s.strip()]


def current_branch() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True,
                             text=True, timeout=5)
        return out.stdout.strip()
    except Exception:
        return ""


def check_bash(command: str, branch_lookup=current_branch) -> str | None:
    """Return a label if the command publishes or deploys, else None."""
    for seg in split_segments(command):
        for label, rx in BASH_RULES:
            if rx.search(seg):
                return label
        m = GIT_TAG_CREATE.search(seg)
        if m and not GIT_TAG_LIST_ONLY.match(m.group("args")):
            return "git tag"
        if GIT_PLAIN_PUSH.search(seg) and branch_lookup() in {"main", "master"}:
            return "push to main"
    return None


def check_tool(tool_name: str, tool_input: dict, branch_lookup=current_branch) -> str | None:
    if tool_name == "Bash":
        return check_bash(str(tool_input.get("command", "")), branch_lookup)
    if tool_name.startswith("mcp__"):
        action = tool_name.split("__")[-1]
        if MCP_ACTION.search(action) and not MCP_READ_ONLY.search(action):
            return "MCP deploy/publish tool"
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0  # fail open on malformed input
    label = check_tool(str(data.get("tool_name", "")), data.get("tool_input") or {})
    if not label:
        return 0
    agent = data.get("agent_type") or "main session"
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"[{label}; requested by {agent}] {REASON}",
        }
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
