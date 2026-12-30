---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
need to make invoice PDFs for orders, going with reportlab. `pip install reportlab` worked locally, where do i declare it? pls add it. also vscode says `ajna_cloud` can't be resolved, should i pip install ajna-cloud too? and while im at it: the Dockerfile / base image is py312-8.12.1, can i bump it in the same PR? and capabilities.generated.json is out of date, i'll just fix it by hand
