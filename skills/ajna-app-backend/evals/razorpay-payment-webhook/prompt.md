---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
we're moving to razorpay. they POST a webhook (payment.captured) with header X-Razorpay-Signature = hex hmac-sha256 of the raw body using our webhook secret, plus X-Razorpay-Event-Id. payload has notes.order_id = our order id. when its captured set the order status to "paid". my plan was POST /v1/payments/webhook that updates the order right away. can u add it

Input files: src/handlers/orders.py, src/app.py, ajna.manifest.json
