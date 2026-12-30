---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
made GET /v1/reports/monthly, with `if ctx.role != "admin": return 403`. works for me (owner) but the client's admin gets 403 and someone said staff can see it on dev?? whats wrong

Input files: src/handlers/reports.py
