# UI tests

Part of the `ajna-app-testing` skill.

## Commands and what to test

The UI uses Vitest. Test files sit next to the code (`*.test.ts`, `*.test.tsx`).

| Command | Must pass before a pull request |
|---|---|
| `npm test` | Unit tests (`vitest run`) |
| `npm run typecheck` | `tsc -b` |
| `npm run lint` | ESLint |
| `npm run build` | Type check and production build |

What to test in the UI:

- Pure helpers (payload conversion, URL building, the API base): plain unit tests, as
  `src/lib/api-base.test.ts` does.
- Capability gates: a control shows only with the capability, and `RequireCapability` shows
  the "no access" text without it (see `src/features/auth/capability-gates.test.tsx`).
- Error mapping: each refusal code gives its sentence (see `src/lib/api.refusal.test.ts`).
- States: a failed query shows the error, not the empty state.

Session, CORS, sign-out and routing changes also need a check in a real browser against the
running app, with the console and the network panel open.
