---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
running our app (hydriya) locally with ibex start, opening http://ajna.hydriya.localhost:5173. when i upload a meter photo the browser says CORS error on a PUT to some long amazonaws url. i added CORS headers to app.py and allow_origins=["*"] still same error. deployed dev works fine. what am i doing wrong
