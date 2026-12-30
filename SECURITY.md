# Security

## Report a problem

Please do not open a public issue. Use [Report a vulnerability](../../security/advisories/new) on GitHub. Only the maintainer sees it, and an answer can take some days. Say which version you use, what happens and how to repeat it. Leave out your own data and the files in `~/ledger`.

Only the newest [release](../../releases) gets repairs.

## What it is built for

One person on their own computer. The hooks stop accidents of an AI assistant. They are no protection against a person or program that wants to get around them, because they read commands as text and let an action pass when they fail.

- The scripts open no network connection. The discovery agent may search the web, so words from your project can reach a search engine. Remove `WebSearch` and `WebFetch` from `claude/agents/lab-discovery.md` and install again to stop these searches. Agents can also download files with commands when you allow it. Claude Code sends what it reads to its provider, and that includes your data. Check if your data may leave your computer.
- `~/ledger/pi_prompts.csv` has every message that you wrote, in all sessions. The register has your decisions word for word. Look at both before you share the folder.
- The installer changes `~/.claude/settings.json` and `~/.claude/CLAUDE.md` after a backup in `~/ledger/backup`. It adds rules that allow the register commands and reading `~/shared_data` without a question.
