---
tags: [skill-creator, realistic]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
hey, on the plant edit screen i change qty from 8 to 1000, i get the green "Saved" toast but when i reload its 8 again. only happens for the client's staff user, works fine for me (im owner). files attached. can u fix it

Input files: src/handlers/plants.py, ui/src/features/plants/PlantEdit.tsx, src/capabilities.py
