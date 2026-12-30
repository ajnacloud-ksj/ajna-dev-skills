---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
plants page is dying, client has ~6000 plants and the list loads ALL of them then filters in the browser. need: search by name (partial, any case, "monst" should find "Monstera Deliciosa"), filter by location (exact, eg "Greenhouse B"), 25 per page, and the total so the ui can say page 3 of 240. pls add GET /v1/plants/search?q=&location=&limit=&offset= and switch the plants list page to it

Input files: src/handlers/plants.py, ui/src/features/plants/api.ts, ui/src/pages/plants/index.tsx
