---
description: "Stage, commit with a qualityful Conventional Commit message, and push changes via agx push"
---

# Agentix Git Stage, Commit & Push Workflow (`agx push`)

Use this workflow **ONLY when the user explicitly runs `agx push` or `/agx-push`**.

## Steps

1. **Inspect Working Tree Changes**:
   ```bash
   git status -s
   git diff --stat
   ```
   Review the modified and untracked files to craft an accurate, meaningful Conventional Commit message.

2. **Commit Message Standards**:
   - Format: `<type>(<scope>): <clear summary of changes>` (at most 1–2 commits per push).
   - **Prohibited**: Never use junk/placeholder words (`wip`, `test`, `fix`, `update`, `asdf`, `changes`, `habijabi`) or any project-configured `forbidden_commit_terms`.

3. **Stage, Commit & Push via Agentix CLI**:
   ```bash
   agx push -m "<type>(<scope>): <clear summary of changes>"
   ```
   (Or run `agx push` without `-m` to auto-generate a validated Conventional Commit message from the staged files and push to `origin dev`.)
