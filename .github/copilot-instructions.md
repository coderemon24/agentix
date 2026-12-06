# GitHub Copilot Instructions for Agentix Workspaces

This project follows the **Agentix** multi-agent engineering architecture.

## Guidelines for Copilot:
- Respect file ownership: backend PHP/APIs belong in `app/`, `database/`, `routes/`, `tests/`. Frontend templates and CSS belong in `resources/views/` and `public/assets/`. Independent SQA verification belongs to `sqa-engineer` (`.agents/skills/sqa-engineering/`).
- Adhere to the 7 Master UI Recipes (`ui-refactor.md`): asymmetric layouts, single headline accent span, 4-tier type scale, semantic colors, and signature kickers.
- Avoid AI tropes: never suggest gratuitous gradients, floating glassmorphism, or placeholder buttons with `href="#"`.
- Always generate fully accessible code (visible focus rings, minimum 44px mobile touch targets, semantic ARIA roles).

