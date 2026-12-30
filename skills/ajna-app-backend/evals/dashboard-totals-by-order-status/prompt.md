---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
dashboard needs a card per order status (open / packed / shipped / stale) showing how many orders + total value (total_cents summed). right now the dashboard calls GET /v1/orders?limit=100000 and loops in the browser, super slow with ~40k orders and sometimes it just times out. add GET /v1/orders/summary in the backend that returns that per status

Input files: src/handlers/orders.py, src/app.py
