---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
our accountant wants a CSV of last month's orders (id, customer, status, total) every month. i was going to write GET /v1/orders/report.csv that loops the orders and builds the csv with python's csv module. also the order_clerk people do the month end so they need to download it too, not just admins. can you set it up

Input files: src/handlers/orders.py, src/capabilities.py
