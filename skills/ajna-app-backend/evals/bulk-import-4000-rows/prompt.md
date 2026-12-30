---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
client sent an excel with ~4000 plants (sku, name, qty, location). need an import endpoint, they'll upload a csv from the UI. last time i looped db.insert per row and it timed out on dev
