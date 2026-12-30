---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
bug from the greenhouse: two pickers scanned the last 3 Monstera at basically the same time, both phones said "picked", and now the plant shows quantity -3. the picker app does GET plant, computes quantity - n, then PUT /v1/plants/{id}. need a proper POST /v1/plants/{plant_id}/pick {qty} that can never oversell. backend pls

Input files: src/handlers/plants.py, src/app.py
