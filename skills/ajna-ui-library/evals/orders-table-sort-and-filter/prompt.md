---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
need an Orders page in the UI. backend already has GET /v1/orders (sdk crud list, returns {success, data, total, ...}). table with order #, customer, status, total ($, from total_cents), created date. sortable by total and created, filter by status, search by customer name. my first attempt looked nothing like the items page so starting over

Input files: src/handlers/orders.py, src/schemas/orders.json
