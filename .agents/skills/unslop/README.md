# unslop (Agentix edition)

Turns vibecoded, AI-looking UI into a designed interface with its own character. This is the
upstream [unslop](https://github.com/heydamir/unslop) skill by Damir Sokolovsky
([@heydamir](https://x.com/heydamir)), vendored into Agentix and wired to its gates, tokens and
worktree ownership.

## What changed from upstream

- `SKILL.md` keeps the full method and adds an **Inside Agentix** section, an `agx vqa` capture
  step, and a Gate 2 direction step.
- `AGENTIX.md` adds the precedence ladder, the conflict table (house recipes vs. unslop craft),
  role ownership, gate flow, commands and the definition of done.
- The references, scripts and story-video pipeline are unchanged, so upstream fixes can be
  dropped in without a rewrite.
- `LICENSE` is the upstream CC BY 4.0 license. Keep the credit.

## Use it

Ask in plain words, or invoke the skill directly:

```
unslop this dashboard
unslop the hero of https://example.com
unslop resources/views/frontend/academic/classes.blade.php
```

Inside Agentix, the normal path is:

1. `design-engineer` writes the five-line direction into `DESIGN_DIRECTION.md` (Gate 2).
2. `frontend-engineer` runs the nine passes in `../<project>-frontend` on `agent/frontend`.
3. `visual-qa` re-captures with `agx vqa` and writes `DESIGN_REVIEW.md` plus
   `VISUAL_QA_REPORT.md` (Gate 6).

Read `AGENTIX.md` before the first edit. It is the contract that keeps unslop from fighting
`ui-refactor.md`, `UI-Mandatory.md`, `no-slop-ui` or the approved design tokens.

## Requirements

- Playwright and Chromium are already in Agentix's dev dependencies:
  `npx playwright install chromium`.
- The optional story video also needs `ffmpeg` on `PATH`.

## Snapshot and story scripts

```powershell
node .agents/skills/unslop/scripts/snapshot.mjs <url> tests/visual-qa/unslop/original.html --dark
node .agents/skills/unslop/scripts/story.mjs tests/visual-qa/unslop/story.html tests/visual-qa/unslop/story.mp4
```

## License

CC BY 4.0. Unslop was created by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)).
Use it, change it and share it, including commercially, as long as you credit the author and
link back to the original repository.
