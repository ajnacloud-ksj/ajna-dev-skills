---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
customers keep calling asking where their plants are. when an order goes to status "shipped" the customer should get an email "your order is on the way". we have a sendgrid account so i was gonna pip install sendgrid and call it from update_order. orders also need a customer_email field. can u build it

Input files: src/handlers/orders.py, src/schemas/orders.json
