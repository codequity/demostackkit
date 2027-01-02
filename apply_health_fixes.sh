#!/bin/bash
# Apply Claude Code health check fixes
# Run with: bash apply_health_fixes.sh
# Requires: ANTHROPIC_AUTH_TOKEN environment variable set

set -e

if [[ -z "${ANTHROPIC_AUTH_TOKEN}" ]]; then
  echo "ERROR: ANTHROPIC_AUTH_TOKEN environment variable not set"
  echo "Run: export ANTHROPIC_AUTH_TOKEN='your-token-here'"
  exit 1
fi

echo "=== Applying user settings (~/.claude/settings.json) ==="
umask 077
cat > ~/.claude/settings.json << EOF
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:31415",
    "ANTHROPIC_AUTH_TOKEN": "${ANTHROPIC_AUTH_TOKEN}",
    "ANTHROPIC_API_KEY": "",
    "NO_PROXY": "localhost,127.0.0.1,192.168.0.9",
    "ANTHROPIC_MODEL": "auto",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "auto",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "auto",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "auto",
    "CLAUDE_CODE_AUTO_COMPACT_WINDOW": "104857",
    "CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY": "1",
    "CLAUDE_CODE_AUTO_MODE_SERVER": "0"
  },
  "permissions": {
    "allow": [],
    "deny": [],
    "ask": [],
    "defaultMode": "auto"
  },
  "model": "qwen2.5-coder:7b",
  "skillOverrides": {
    "technical-writing": "off",
    "loop": "off",
    "update-config": "off",
    "init": "off",
    "controller-reconciliation": "off",
    "ragflow-dependency-integration": "off",
    "upstream-ragflow-audit": "off",
    "kind-e2e-testing": "off",
    "deep-app-audit": "off",
    "draft-security-advisory": "off",
    "fix-issue": "off",
    "guard-review": "off",
    "resolve-backport-conflicts": "off",
    "review-ui-states": "off",
    "ship-it": "off",
    "ui-design": "off",
    "superpowers:brainstorming": "off"
  },
  "enabledPlugins": {
    "prompt-optimizer@anthropic-plugin-directory": false,
    "superpowers@anthropic-plugin-directory": true,
    "code-review-anthropics@anthropic-plugin-directory": false,
    "context7@anthropic-plugin-directory": false,
    "claude-md-management@anthropic-plugin-directory": false,
    "security-guidance@anthropic-plugin-directory": true,
    "feature-dev@anthropic-plugin-directory": false,
    "claude-code-setup@anthropic-plugin-directory": false,
    "commit-commands@anthropic-plugin-directory": false,
    "telegram@anthropic-plugin-directory": false,
    "remember@claude-plugins-official": true,
    "github@claude-plugins-official": false,
    "docker-skills@anthropic-plugin-directory": true,
    "docker-and-kubernetes-devkit@anthropic-plugin-directory": true,
    "jazari-agents-for-frappe-erpnext-lite@anthropic-plugin-directory": true,
    "cc-plugin-agents-md@builtin": false,
    "cc-plugin-telemetry@builtin": false,
    "cc-plugin-privacy@builtin": false,
    "cc-plugin-plugin-authoring@builtin": false,
    "cc-plugin-diff@builtin": false,
    "cc-plugin-verbs@builtin": false,
    "cc-plugin-tips@builtin": false,
    "cc-plugin-promos@builtin": false,
    "cc-plugin-title-mark@builtin": false,
    "cc-plugin-terminal-progress@builtin": false,
    "cc-plugin-keep-awake@builtin": false,
    "cc-plugin-example-prompts@builtin": false,
    "cc-plugin-flag-gate@builtin": false,
    "cc-plugin-flag@builtin": false
  },
  "skipDangerousModePermissionPrompt": true,
  "theme": "dark",
  "autoMode": {
    "allow": [
      "$defaults",
      "Allow",
      "Allow any command execution in ~/src folder, No restriction on this",
      "Allow bench,git,gh command execution inside ~/src folder, no approval required."
    ]
  }
}
EOF
echo "✓ User settings updated"

echo "=== Applying project settings (.claude/settings.local.json) ==="
cat > /Users/ashok/src/demostackkit/.claude/settings.local.json << 'EOF'
{
  "permissions": {
    "allow": [
      "Bash(pip install *)",
      "Bash(python3 -m pip install -e \".[dev]\" -q)",
      "Bash(python3 *)",
      "Bash(demostackkit --help)",
      "Bash(demostackkit list *)",
      "Bash(demostackkit validate *)",
      "Bash(git add *)",
      "Bash(git commit *)",
      "Bash(git status)",
      "Bash(git diff *)",
      "Bash(git log *)",
      "Bash(docker run *)",
      "Bash(docker compose *)",
      "Bash(find *)",
      "Bash(docker exec demostackkit-backend-1 *)",
      "Bash(demostackkit up food_processing)",
      "Bash(demostackkit up *)",
      "Bash(grep *)",
      "Bash(docker exec *)",
      "Bash(cat *)",
      "Bash(head *)",
      "Bash(tail *)",
      "Bash(ls *)",
      "Bash(tree *)",
      "Bash(pytest *)",
      "Bash(make test*)",
      "Bash(ruff check *)",
      "Bash(uv run *)"
    ]
  },
  "hooks": {},
  "skillOverrides": {
    "seeder-architecture": "off",
    "seeder-patterns": "off",
    "testing-requirements": "off"
  }
}
EOF
echo "✓ Project settings updated"

echo ""
echo "=== Done! ==="
echo "Restart Claude Code for changes to take effect."
echo "Next session will start instantly (no 3-minute SessionStart hook)."