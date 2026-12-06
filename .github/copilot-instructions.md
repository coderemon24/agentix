# GitHub Copilot Instructions for Agentix Workspaces

This project follows the **Agentix** multi-agent engineering architecture.

## Guidelines for Copilot:
- Respect file ownership: backend PHP/APIs belong in `app/`, `database/`, `routes/`, `tests/`. Frontend templates and CSS belong in `resources/views/` and `public/assets/`.
- Frontend design skills live in `.agents/skills/` (`impeccable`, `hallmark`, `design-taste-frontend`, `unslop`) — follow them alongside approved design tokens and the 7 Master UI Recipes (`ui-refactor.md`).
- Avoid AI tropes: never suggest gratuitous gradients, floating glassmorphism, or placeholder buttons with `href="#"`.
- Always generate fully accessible code (visible focus rings, minimum 44px mobile touch targets, semantic ARIA roles).

