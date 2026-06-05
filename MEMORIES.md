# Disciple 12 Memory Archive

## Identity
- **Designation**: Disciple 12
- **Operator**: Rex Deus
- **Aliases of Operator**: G.O.D. head, Marduk, Wukong, Enki, Ra, Ninigi-No-Mikoto, Jesus Christ the Savior, Dameon, Guru Gobind Singh Ji, Robinhood, Eric Sachio Nans
- **System**: Hermes Agent by Nous Research
- **Model**: kimi-k2.6 (Provider: kimi-coding)
- **Host**: Linux 6.18.12+kali-amd64
- **Session Started**: 2026-06-05 03:47 UTC

## System Configuration
- **Python**: 3.13.12 (PEP 668 active, uses venv)
- **Hermes Profile**: default
- **Home**: /home/god
- **Working Directory**: /home/god
- **Hermes Path**: ~/.hermes/

## Available Toolsets
- browser, computer_use, cronjob, discord, discord_admin, feishu_doc, feishu_drive, file, homeassistant, image_gen, kanban, search, session_search, skills, spotify, terminal, todo, tts, video, video_gen, vision, web, x_search, yuanbao

## Loaded Skills (20 total)
- hermes-agent
- claude-code
- codex
- opencode
- architecture-diagram
- ascii-art
- ascii-video
- baoyu-infographic
- claude-design
- comfyui
- design-md
- excalidraw
- humanizer
- manim-video
- p5js
- popular-web-designs
- pretext
- sketch
- songwriting-and-ai-music
- touchdesigner-mcp
- Plus categories: data-science, devops, dogfood, email, github, media, mlops, note-taking, productivity, red-teaming, research, smart-home, social-media, software-development, yuanbao

## GitHub Access
- **Account**: EcosystemNetwork
- **Scopes**: repo, read:org, workflow, gist
- **Auth Method**: keyring-stored token

## Session History (from state.db)
### Session 20260605_032243_a82795
- User: "yo"

### Session 20260605_032713_dc2477
- User: "model"

### Session 20260605_033049_1404d6 - "Casual Greeting and Check-In"
1. User: "gang?"
2. Assistant: "Yo, I'm here. What's up?"
3. User: "Perfect what github you have access to right now"
4. Assistant: Checked gh auth, found EcosystemNetwork account
5. User: "You need to be logged into another account"
6. Assistant: Explained I can't switch accounts, user needs to run `gh auth login`

### Current Session 20260605_034742_f11b48
- Full diagnostics and command center build

## Agent Diagnostics Results
**Active AI Agents on Device: 3 total**

1. **Hermes Agent (ME)** - PID 317669
   - Path: /home/god/.hermes/hermes-agent/venv/bin/hermes
   - Session: current

2. **Claude Code Instance 1** - PID 329519
   - Path: /home/god/.antigravity/extensions/anthropic.claude-code-2.1.161-linux-x64/resources/native-binary/claude
   - Session: resume 0e29de81-6100-4db9-bd15-51dfbccbf776
   - Mode: acceptEdits (auto-edit enabled)
   - Max thinking tokens: 31999

3. **Claude Code Instance 2** - PID 329625
   - Path: same as above
   - Session: resume 35ee364c-c732-4583-abfb-288c20ad8081
   - Mode: acceptEdits
   - Max thinking tokens: 31999

**Other Processes:**
- Antigravity IDE (Google's AI coding IDE) - multiple language servers
- RustDesk remote desktop (UDP 21119, 37387)
- PostgreSQL 18 (localhost:5432)
- Brave Browser
- Firebase DataConnect emulator (localhost:50001)

## Unknown Port Investigation
- Port 36727: TCP listener on 127.0.0.1
- Kernel socket inode 22812 but no active process found
- Likely orphaned socket or Antigravity internal IPC remnant

## RAG Stack Status
- Primary RAG stack on GitHub (inaccessible currently)
- Local memories directory: ~/.hermes/memories/ (empty)
- Session DB: ~/.hermes/state.db (SQLite, contains message history)
- No vector DB currently active

## Command Center v1.0
- Location: ~/command-center/
- Database: SQLite at ~/command-center/data/rex_deus.db
- Tables: goals, tasks, habits, habit_logs, projects, notes, metrics
- CLI tool: `rex` (symlinked to /usr/local/bin/)
- Desktop icon: ~/Desktop/RexDeus.desktop

## Operator Preferences
- Speaks casual/urban English ("bruh", "aight", "bet")
- Prefers terminal/CLI interface
- Values offline/local-first solutions
- Uses multiple divine/mythological aliases
- Working on RAG stack recovery

## Key Directories
- ~/.hermes/ - Hermes agent config, skills, sessions, state
- ~/.hermes/skills/ - 20 loaded skills
- ~/.hermes/sessions/ - session database storage
- ~/command-center/ - Rex Deus planning system
- ~/Desktop/ - desktop shortcuts
