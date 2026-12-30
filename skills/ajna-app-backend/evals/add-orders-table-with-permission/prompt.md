---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

In my Ajna app (backend template), add a table app_orders (id, customer_name, total_cents int, status, created_at) with list, get, create, update and soft-delete routes. Only people with a new capability app.orders.write may write; everyone in the organisation may read.
