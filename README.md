# ac-prd-ai

Product Public AI Bot for AgentCare landing page.

## Overview

AI chatbot for the main AgentCare product website that:
- Answers questions about AgentCare features
- Helps with pricing inquiries
- Guides visitors to sign up
- No authentication required

## Port

- **8001** (Development)

## Tech Stack

- Python + FastAPI
- Anthropic Claude API
- No database (stateless)

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m src.main
```

## Related Repos

| Repo | Description |
|------|-------------|
| ac-prd-web | Product Landing Page |
| ac-docs | Documentation |
