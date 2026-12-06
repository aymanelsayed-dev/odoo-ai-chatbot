# Odoo AI Chatbot

A chatbot module for **Odoo 17** that answers questions with a **free, local AI model** (Ollama + Qwen 2.5).
Everything runs on one computer with **Docker**: no API key, no cost, and the data stays on the machine.

Supervised by **Dr. Islam Sameh**.

## Features

- Chat screen inside Odoo (menu: **AI Chatbot**)
- Free local AI with Ollama (`qwen2.5:1.5b` by default), works offline
- Arabic and English replies, with right-to-left text handled per line
- Conversations and messages saved in PostgreSQL
- Settings in Odoo **System Parameters** (model, URL, system prompt)
- Optional switch to the Claude API with one setting

## Architecture

```mermaid
flowchart LR
  U[Browser] -->|HTTP 8069| O[Odoo 17 + ai_chatbot module]
  O -->|SQL| P[(PostgreSQL 15)]
  O -->|POST /api/chat| L[Ollama + Qwen 2.5]
```

All three services run as containers in one Docker Compose project.

## Requirements

- Docker Desktop (Windows with WSL 2, or Linux/macOS)
- About 4 GB of free RAM for Docker and about 3 GB of disk space

## How to run

```bash
# 1. Start the services (Odoo, PostgreSQL, Ollama)
docker compose up -d

# 2. Download the AI model (about 1 GB)
docker compose exec ollama ollama pull qwen2.5:1.5b

# 3. Create the database and install the module
docker compose run --rm odoo odoo -d mydb -i base,ai_chatbot --without-demo=all --stop-after-init

# 4. Start Odoo again
docker compose up -d
```

Open http://localhost:8069, log in, and open the **AI Chatbot** menu, then **New**.
Change the default admin password after the first login.

After a restart or power cut: start Docker Desktop, wait for "Engine running", then run `docker compose up -d`.

## Configuration

Settings are stored in Odoo under **Settings -> Technical -> System Parameters** (Developer Mode):

| Key | Purpose | Default |
|---|---|---|
| `ai_chatbot.provider` | `ollama` or `claude` | `ollama` |
| `ai_chatbot.model` | Model name | `qwen2.5:1.5b` |
| `ai_chatbot.ollama_url` | Ollama address | `http://ollama:11434` |
| `ai_chatbot.system_prompt` | Rules for language and behavior | built-in prompt |
| `ai_chatbot.api_key` | Only for the Claude API | not set |

Never commit API keys to the repository.

## Project structure

```text
.
|-- docker-compose.yml          # Odoo, PostgreSQL and Ollama services
`-- addons/
    `-- ai_chatbot/
        |-- models/chatbot.py   # conversation and message models, AI calls
        |-- views/chatbot_views.xml
        `-- security/           # access rights
```

## Limitations

- The small model can be inaccurate and may make mistakes.
- Replies appear after the full answer is generated (no streaming yet).
- The bot answers from general knowledge and does not read company data.

## Team

| Name | ID |
|---|---|
| Ayman Fathy Mohamed Mohamed Elsayed | 20231141 |
| Amr Ahmed Hassan Mahmoud | 20230954 |
| Ahmed Mohamed Farghaly Mohamed | 20231367 |
| Mohamed Hesham Mohamed El-Gebaly | 20233734 |
| Ali Mohamed Ali Mohamed Abu El-Kheir | 20230021 |
| Ziad Arabi Hassan Ali | 20231372 |
| Fady Sameh Kamel Sekla | 20230488 |
| Mennatullah Saeed Mohamed | 20230117 |
| Nada Hassan Sayed Hassan | 20233684 |
| Shahd Gamil Salama | 20230048 |
