#!/usr/bin/env python3
"""Unit tests for .claude/hooks/ceo_approval_gate.py.  Run: python3 scripts/test_ceo_approval_gate.py"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / ".claude" / "hooks" / "ceo_approval_gate.py"
spec = importlib.util.spec_from_file_location("gate", HOOK)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

ON_MAIN = lambda: "main"        # noqa: E731
ON_FEATURE = lambda: "feat/x"   # noqa: E731

BLOCKED = [
    "npm publish", "uv publish", "python3 -m twine upload dist/*", "poetry publish --build",
    "docker push ghcr.io/acme/app:1.0", "docker buildx build -t x --push .",
    "terraform apply -auto-approve", "kubectl apply -f k8s/", "helm upgrade app ./chart",
    "fly deploy", "vercel --prod", "vercel", "netlify deploy --prod", "firebase deploy",
    "gcloud run deploy api --source .", "aws s3 sync build/ s3://bucket", "sls deploy",
    "wrangler deploy", "mkdocs gh-deploy", "gh release create v1.0.0", "gh pr merge 12 --squash",
    "git tag v1.0.0", "git tag -a v1.0.0 -m release", "git push origin --tags",
    "git push origin v1.0.0:refs/tags/v1.0.0", "git push origin main", "git push -u origin master",
    "git push origin HEAD:main", "cd app && npm run build && npm publish",
    "git update-ref refs/tags/v1.0.0 HEAD", "git -C . update-ref refs/heads/main HEAD",
]
ALLOWED = [
    "npm test", "pytest -q", "python3 -m tempconv 100 C F", "git status", "git tag", "git tag -l",
    "git tag --list 'v*'", "git push origin feat/TASK-1-cli", "git push -u origin claude/abc",
    "docker build -t app .", "docker compose up -d", "terraform plan", "kubectl get pods",
    "helm template ./chart", "gh pr create --fill", "git log --oneline main..HEAD",
    "echo 'see docs on how to deploy'", "uv sync", "pip install -e .",
]


class TestGate(unittest.TestCase):
    def test_blocked_commands(self):
        for cmd in BLOCKED:
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(gate.check_bash(cmd, ON_FEATURE), cmd)

    def test_allowed_commands(self):
        for cmd in ALLOWED:
            with self.subTest(cmd=cmd):
                self.assertIsNone(gate.check_bash(cmd, ON_FEATURE), cmd)

    def test_plain_push_depends_on_branch(self):
        self.assertIsNotNone(gate.check_bash("git push", ON_MAIN))
        self.assertIsNone(gate.check_bash("git push", ON_FEATURE))

    def test_mcp_tools(self):
        self.assertIsNotNone(gate.check_tool("mcp__Netlify__netlify-deploy-services-updater", {}, ON_FEATURE))
        self.assertIsNone(gate.check_tool("mcp__Netlify__netlify-deploy-services-reader", {}, ON_FEATURE))
        self.assertIsNotNone(gate.check_tool("mcp__shop__publish-digital-product", {}, ON_FEATURE))
        self.assertIsNone(gate.check_tool("Write", {"file_path": "deploy.md"}, ON_FEATURE))

    def test_hook_protocol_end_to_end(self):
        def run(payload):
            return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                                  capture_output=True, text=True, timeout=10)
        out = run({"tool_name": "Bash", "tool_input": {"command": "npm publish"}, "agent_type": "devops-engineer"})
        self.assertEqual(out.returncode, 0)
        decision = json.loads(out.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "ask")
        self.assertIn("devops-engineer", decision["permissionDecisionReason"])
        self.assertEqual(run({"tool_name": "Bash", "tool_input": {"command": "pytest"}}).stdout, "")
        bad = subprocess.run([sys.executable, str(HOOK)], input="not json", capture_output=True, text=True)
        self.assertEqual((bad.returncode, bad.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main(verbosity=1)
