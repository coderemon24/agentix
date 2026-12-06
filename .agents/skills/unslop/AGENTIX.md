# Unslop inside Agentix

This is the Agentix adaptation of the upstream **unslop** skill by Damir Sokolovsky
([@heydamir](https://x.com/heydamir)), licensed CC BY 4.0. The craft method, references and
scripts are unchanged. This file adds the contract that lets unslop run inside Agentix's
gates, approved design system and worktree ownership without fighting the house rules.

Read this file after `SKILL.md`, before the first edit.

## 1. Precedence ladder

When two documents disagree, the higher row wins.

| Rank | Source of truth | What it decides | Unslop's role |
| :--- | :--- | :--- | :--- |
| 1 | `UI-Mandatory.md` | Real routes, zero dead controls, 375px reflow, no admin edits | Never removes a working action or breaks mobile |
| 2 | Approved OpenSpec artifacts (`PROJECT_BRIEF.md`, `DESIGN_DIRECTION.md`, `DESIGN_TOKENS.md`, `design-tokens.css`, `COMPONENT_GUIDELINES.md`, `WIREFRAMES.md`) | Sections, tokens, palette, type scale, component states | Applies them consistently; never silently replaces them |
| 3 | `ui-refactor.md` (7 Master UI Recipes) | Narrative structure, asymmetry, focal hierarchy, signature details | Refines the execution of each recipe; keeps the recipe |
| 4 | `no-slop-ui` and `anti-ai-slop-review` | Banned AI tropes | Overlaps with `references/signs.md`; unslop is the detailed pass |
| 5 | `references/tokens.md` | Starting values for spacing, color, type, radius, motion | Used only where no approved token exists |
| 6 | The product's real brand | Logo, typeface, brand color | Keep it; a real brand beats a starting value |

`references/tokens.md` is a starting point, not a house style. If the active change has
`design-tokens.css`, that file is the only token source.

## 2. Conflict table

The upstream skill and the Agentix house style overlap but do not always agree. Resolve every
collision with this table.

| Agentix pattern | Unslop rule | Resolution |
| :--- | :--- | :--- |
| `hover:scale-105` on cards and CTAs | No hover motion beyond a few pixels | Use `hover:-translate-y-0.5` (2px lift) plus `active:scale-[0.98]`; no `hover:scale` |
| `transition-all` | Name the properties | `transition-[transform,box-shadow,background-color,border-color,color]` |
| `rounded-full` buttons | Not everything is a pill; controls 8–10 | Keep a pill only for tags and status; buttons use the approved control radius, else 10px |
| `font-extrabold` section titles | Headings 400–600, hierarchy from size and color | Approved display token wins. With no token, use 600 for UI headings and 500 for body; keep one intentional brand display face if it is real |
| Uppercase `.section-kicker` | No uppercase tracked labels | Sentence case, letter-spacing 0; keep the kicker's position and rhythm |
| Pulsing `.section-kicker-dot` | No looping pulse on non-live things | Static dot by default; pulse only when it reports a real live state |
| Exactly one focal accent span | One accent, used rarely | Keep the span; take its color from the approved accent token, never a gradient |
| Mock stats and placeholder rows | Plausible data, never `[X]` or `123,456` | Keep the page's real content; if data is missing, use plausible product data and mark it in the report |
| Existing page patterns (`classes`, `about`, `routine`, `teachers`) | Derive a direction per product | Keep the established institutional patterns unless the task explicitly redesigns the page |
| Gradient/glow/sparkle anywhere | Remove it | Remove it even inside a logo unless the user confirms it is real brand |

If a conflict is not listed, ask: does the approved artifact make a deliberate decision? If
yes, keep it and fix the execution. If no, unslop wins.

## 3. Roles and file ownership

| Role | May do | Must not do |
| :--- | :--- | :--- |
| `design-engineer` (root, `main`) | Run the audit, write the five-line direction into `DESIGN_DIRECTION.md`, update tokens | Edit `resources/views/` or `public/assets/` |
| `frontend-engineer` (`../<project>-frontend`, `agent/frontend`) | Apply the nine passes, edit views and styles, commit | Touch backend models, migrations, routes, or the root worktree's app files |
| `visual-qa` (root, `main`) | Capture viewports, run the `references/signs.md` audit, write `DESIGN_REVIEW.md` and `VISUAL_QA_REPORT.md` | Change application code or routes |
| `team-lead` (root, `main`) | Review the diff, run test and visual gates, merge | Ship an unreviewed redesign |

The root workspace never becomes the place where a screen is edited. Unslop's direction and
audit are read-only artifacts there; the code change happens in the frontend worktree.

## 4. Gate flow

| Gate | Unslop step | Owner | Artifact |
| :--- | :--- | :--- | :--- |
| Gate 1 – Discovery | None (product facts only) | `design-engineer` | `PROJECT_BRIEF.md`, `UX_RESEARCH.md` |
| Gate 2 – Visual Direction | Direction (five lines) | `design-engineer` | `DESIGN_DIRECTION.md`, `VISUAL_MOODBOARD.md` |
| Gate 3 – Design System | Token alignment only | `design-engineer` | `DESIGN_TOKENS.md`, `design-tokens.css` |
| Gate 4 – Wireframes | Layout pass at structure level | `design-engineer` | `WIREFRAMES.md` |
| Gate 5 – Implementation | Audit + nine passes | `frontend-engineer` | Committed diff on `agent/frontend` |
| Gate 6 – Visual QA | Re-audit, redline check, report | `visual-qa` | `DESIGN_REVIEW.md`, `VISUAL_QA_REPORT.md` |

Gate 2 is the stop point. The direction is five lines, not a redesign. Do not edit code before
the direction is approved, unless the user explicitly said to just do it.

A **polish pass** on an already approved screen skips the full Gate 2 write-up: confirm the
short direction, apply only the audit findings, and keep the existing palette, type, layout and
visual. Bigger ideas go into the report as suggestions.

## 5. Commands

Run from the project root. On Windows use PowerShell or Git Bash; both work.

```powershell
# Gate 6: three viewports (375, 768, 1440)
agx vqa -u http://127.0.0.1:8000/classes

# Snapshot a live page into an editable copy, plus a .live.png reference
node .agents/skills/unslop/scripts/snapshot.mjs https://example.com tests/visual-qa/unslop/original.html --dark

# Optional story video (needs Playwright + ffmpeg)
node .agents/skills/unslop/scripts/story.mjs tests/visual-qa/unslop/story.html tests/visual-qa/unslop/story.mp4
```

Playwright is already in `devDependencies`. If Chromium is missing, run
`npx playwright install chromium`. The story video is optional and never a gate deliverable.

## 6. Outputs

| Path | Content | Committed? |
| :--- | :--- | :--- |
| `tests/visual-qa/screenshots/unslop/` | Gate captures | No, `screenshots/` is git-ignored |
| `tests/visual-qa/unslop/original.html` | Snapshot of the original screen | Only if the user wants the before/after pair |
| `tests/visual-qa/unslop/original.live.png` | Live reference | Only if the user wants it |
| `DESIGN_REVIEW.md` | Audit + direction + per-pass changes | Yes, when the gate requires it |
| `VISUAL_QA_REPORT.md` | Viewport findings and remaining defects | Yes, when the gate requires it |
| `openspec/changes/<change>/design/DESIGN_DIRECTION.md` | Five-line direction | Yes |

Do not commit `unslop-story/`, generated media, or temporary HTML unless the user asks for it.
Ship the clean project code, never the `.s` story classes or `data-gap` / `data-radius`
attributes.

## 7. Definition of done

A screen is done when all of these are true:

- The five-line direction exists and every pass follows it.
- Every value comes from an approved token, or from `references/tokens.md` when no token exists.
- The unslop checklist at the end of `SKILL.md` passes.
- The `references/signs.md` audit list is empty, or every remaining item is explained.
- `agx vqa` shows no horizontal scroll at 375px and no broken reflow at 768px.
- Every button and link is real (`UI-Mandatory.md`), and focus states are visible.
- The diff stays inside `resources/views/` and `public/assets/` in the frontend worktree.
- `agx t` passes and the team lead has reviewed the diff.

## 8. Credit and license

Unslop was created by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)) and is licensed
under [CC BY 4.0](LICENSE). This adaptation keeps the credit in `SKILL.md`, the references and
the story video overlay. If you redistribute Agentix, keep `LICENSE`, this file and the credit
lines intact.
