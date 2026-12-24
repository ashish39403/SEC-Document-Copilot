# Frontend Agent Instructions

Read the root [AGENTS.md](../AGENTS.md) and target architecture first. Use the backend JWT authentication endpoints. AI SDK streaming remains in the existing UI until the API contract is adapted.

## Stack

- Use a React SPA with Vite, strict TypeScript, React Router, Tailwind CSS and shadcn/ui.
- Use npm. Avoid additional dependencies for small utilities.
- Use native fetch through the shared HTTP and API modules. Keep environment reads in `src/lib/env.ts`.
- Prefer React state and context. Keep components focused and use accessible UI primitives.

## Integration and verification

- Render source references and passages returned by the backend. Handle loading, empty and error states.
- Never expose database credentials or model keys in the browser.
- Run `npm run lint` and `npm run build` from `frontend/`. Verify key flows manually in the browser.
