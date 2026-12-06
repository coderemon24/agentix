---
description: "Unslop Redline Pass: audit an AI-looking screen, set a five-line direction, apply the nine craft passes, and verify at Gate 6 without breaking Agentix ownership or approved tokens."
---

# Unslop Redline Workflow (Agentix)

Use this workflow when an existing screen looks AI-generated, or when the user asks to unslop,
deslop, polish or redesign a page. The full method lives in
[`../skills/unslop/SKILL.md`](../skills/unslop/SKILL.md); the Agentix contract lives in
[`../skills/unslop/AGENTIX.md`](../skills/unslop/AGENTIX.md).

---

## Step 1: Read the screen

- Locate the files that render the screen. For Blade, start in `resources/views/`.
- Capture the rendered page, not only the code:
  ```bash
  agx vqa -u http://127.0.0.1:8000/<route>
  ```
  Screenshots land in `tests/visual-qa/screenshots/` (git-ignored).
- Only a live URL and no code? Snapshot it:
  ```bash
  node .agents/skills/unslop/scripts/snapshot.mjs <url> tests/visual-qa/unslop/original.html
  ```

## Step 2: Audit (read-only)

- Walk `references/signs.md` group by group and list every sign with its location.
- Check the approved `DESIGN_TOKENS.md`, `design-tokens.css`, `COMPONENT_GUIDELINES.md` and
  `WIREFRAMES.md` for the active change.
- Classify the screen honestly: **heavy slop**, **light slop** or **no slop**. No-slop screens
  get two or three small suggestions, not a redesign.

## Step 3: Direction (Gate 2, design-engineer)

- Write the five lines: product, character, world, moments, signature.
- Write them into `openspec/changes/<change>/design/DESIGN_DIRECTION.md`.
- Show the audit and direction, then stop for approval. Skip the stop only when the user said
  to just do it.
- A polish pass on an approved screen only needs the short confirmation and keeps the existing
  palette, type, layout and visual.

## Step 4: Resolve house conflicts

Before editing, settle every collision with the table in `AGENTIX.md`:

- No `hover:scale`; use a 2px lift and `active:scale-[0.98]`.
- No `transition-all`; name the properties.
- Sentence-case kickers, zero tracking.
- Static signature dot unless it reports a real live state.
- Approved tokens and real brand assets win over starting values.
- Keep `UI-Mandatory.md`: real routes, no dead controls, 375px reflow, no admin edits.

## Step 5: Nine passes (Gate 5, frontend-engineer)

Work in `../<project>-frontend` on `agent/frontend`, never in the root worktree.

Apply the passes in order, finishing each across the whole screen before starting the next:

1. Spacing
2. Color
3. Icons
4. Copy
5. Type
6. Layout
7. Details
8. Visuals
9. Motion

Keep the sections, routes and content. Change craft, not the product. If nearly every line
changes, plan all nine passes and write the new screen once, as long as every pass is applied.

## Step 6: Commit the PR

```bash
git add .
git commit -m "feat(frontend): unslop <screen> with approved tokens and nine-pass craft"
```

The commit is the PR for the team lead.

## Step 7: Verify (Gate 6, visual-qa)

- Re-run `agx vqa -u <route>` and compare with the audit list.
- Re-walk `references/signs.md`; anything still on the list gets fixed.
- Run the checklist at the end of `SKILL.md`.
- Deliver `DESIGN_REVIEW.md` and `VISUAL_QA_REPORT.md` with line-referenced, CSS-actionable
  findings.

## Step 8: Fix loop

If a defect remains, dispatch it to the frontend worktree:

```bash
agx d -a frontend-engineer -p "Fix: <precise issue, element, and value>"
```

Re-capture, re-audit, re-commit until the audit list is empty.

## Step 9: Integrate

```bash
agx t -f <FeatureName>
agx merge -f <FeatureName>
agx p -m "feat(<module>): unslop <screen> with verified visual QA"
```

Do not commit snapshots, story videos, generated media or temporary HTML unless the user asks.
The story video is optional and never a gate deliverable.
