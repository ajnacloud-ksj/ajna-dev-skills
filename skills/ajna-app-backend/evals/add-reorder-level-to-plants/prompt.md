---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
add reorder_level (int) to plants, should be 10 by default, and the plant list should show a "Low stock" badge when quantity < reorder_level. existing plants should just be treated as 10
