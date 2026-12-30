---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
accountant noticed the total on one of our orders changed last week and nobody admits doing it 🙃 we need to see who changed an order and when (history per order). also managers will start "approving" orders soon: add POST /v1/orders/{order_id}/approve that sets status=approved, and the approval itself has to show up in the log with who did it. backend only for now, pls make the changes in the app

Input files: src/handlers/orders.py, src/app.py, src/capabilities.py
