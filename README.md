# Voice Bot - Python + OpenAI + Asterisk

A voice bot project that handles incoming calls, converts speech to text, processes with OpenAI, and responds with natural speech synthesis.

## Features

- 🤖 OpenAI-powered text responses
- 🔊 Speech-to-Text and Text-to-Speech components
- 🔐 Administrator-authenticated dashboard and call data
- 📝 Call log and transcript storage
- ☁️ Docker-based deployment for public cloud web services

The Asterisk audio/AGI call loop is not implemented end to end yet; see
[Call Flow](#call-flow) before using this for real phone traffic.

## Tech Stack

- **Backend**: Python 3.9+
- **VOIP**: Asterisk (free, self-hosted)
- **AI**: OpenAI API (GPT-3.5-turbo/GPT-4)
- **Speech**: OpenAI Whisper (STT), gTTS (TTS)
- **Web Framework**: Flask
- **Database**: SQLite / PostgreSQL
- **Frontend**: Flask + Bootstrap

## Project Structure

```
voice-bot/
├── app.py                    # Main Flask application
├── config.py                 # Configuration management
├── requirements.txt          # Python dependencies
├── .env.example              # Environment template
│
├── call_handler/             # Call handling
│   ├── __init__.py
│   ├── asterisk_handler.py   # Asterisk integration
│   ├── call_manager.py       # Call state management
│
├── ai_engine/                # AI & NLU
│   ├── __init__.py
│   ├── openai_client.py      # OpenAI integration
│
├── speech/                   # Speech processing
│   ├── __init__.py
│   ├── stt.py                # Speech-to-Text
│   └── tts.py                # Text-to-Speech
│
├── database/                 # Database
│   ├── __init__.py
│   ├── models.py             # SQLAlchemy models
│   └── db.py                 # DB initialization
│
├── templates/                 # Public landing page and private dashboard
├── static/                    # Dashboard assets
│
└── logs/                     # Application logs
```

## Quick Start

### Prerequisites
- Python 3.9+
- Asterisk 16+ (for VOIP)
- OpenAI API Key
- PostgreSQL or SQLite

### Installation

1. **Clone Repository**
```bash
git clone https://github.com/siddubhumireddy72-code/voice-bot.git
cd voice-bot
```

2. **Create Virtual Environment**
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. **Install Dependencies**
```bash
pip install -r requirements.txt
```

4. **Setup Environment**
```bash
cp .env.example .env
# Set ADMIN_USERNAME, ADMIN_PASSWORD, and a random FLASK_SECRET_KEY.
# Add API and telephony credentials only if you use those features.
```
Generate a session secret with
`python -c "import secrets; print(secrets.token_urlsafe(48))"`.

5. **Run Application**
```bash
python app.py
```

Open `http://localhost:5000` for the public status page, then sign in at
`/login` to access the protected dashboard and call data. Database tables are
initialized automatically.

## Configuration

Edit `.env` file. Do not commit real values:
```
OPENAI_API_KEY=your_key_here
DATABASE_URL=sqlite:///voice_bot.db
ADMIN_USERNAME=your_admin_name
ADMIN_PASSWORD=use-a-unique-password-at-least-12-characters
FLASK_SECRET_KEY=use-a-random-secret-at-least-32-characters
ASTERISK_WEBHOOK_TOKEN=optional-long-random-token
```

## Call Flow

The repository provides Flask endpoints and a call dashboard. It does not yet
implement the full Asterisk audio/AGI call loop; real phone service requires a
separately configured PBX, SIP provider, and completed call-control integration.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Public health check |
| POST | `/webhook/call` | Asterisk webhook; requires `Authorization: Bearer <ASTERISK_WEBHOOK_TOKEN>` |
| POST | `/api/process_speech` | Authenticated speech processing |
| GET | `/api/calls` | Authenticated call records |
| GET | `/api/calls/<id>` | Authenticated call details |
| GET | `/api/stats` | Authenticated statistics |
| GET | `/dashboard` | Authenticated dashboard |

## Asterisk Setup

```bash
# Install Asterisk
sudo apt-get install asterisk

# Start service
sudo systemctl start asterisk

# Check status
sudo asterisk -rvv
```

## OpenAI API

1. Get API key from https://platform.openai.com/api-keys
2. Add to `.env` file
3. Ensure you have credits

## Deployment

### Public internet deployment

Render is the recommended first deployment target because it can build the
included Dockerfile, provide HTTPS, and provision PostgreSQL from the included
`render.yaml`. In Render, create a Blueprint from this GitHub repository, review
the service/database plan and pricing, then enter the requested credentials.
After the first deploy, Render provides a public `onrender.com` URL; configure
a custom domain in Render if desired. The health-check path is `/api/health`.

The blueprint generates `FLASK_SECRET_KEY` and prompts for these secrets:

- `ADMIN_USERNAME` and `ADMIN_PASSWORD` (password at least 12 characters)
- `OPENAI_API_KEY` if AI responses are needed
- `ASTERISK_WEBHOOK_TOKEN` if the webhook is enabled

Only the landing page and health check are public. Dashboard pages, call
records, statistics, and speech processing require administrator sign-in.
Never publish the admin credentials or webhook token. This repository change
does not create a Render account or deploy the service; the Blueprint must be
created in an account before a public URL exists. Review current plan pricing
before confirming resource creation.

Render is for the public web dashboard and API only. The included Asterisk
container is optional and is not started by default; public telephony also
needs a secured, reachable PBX and SIP provider on a host that supports SIP/RTP
networking. The current Asterisk audio/AGI loop is not complete.

### Local Docker Compose

Copy `.env.example` to `.env` and set the required admin credentials, Flask
secret, and a URL-safe `POSTGRES_PASSWORD`, then run:

```bash
docker compose up --build -d
```

Open `http://localhost:5000/login`. To explicitly start the optional Asterisk
container, use `docker compose --profile telephony up --build -d`; configure
and secure its credentials, firewall, and network exposure before connecting
it to a public SIP network.

For local development, the included setup script creates a virtual environment.
Set the required auth values in `.env` before starting `python app.py`.
For internet-facing Docker Compose deployments, set `FLASK_ENV=production` and
put the service behind an HTTPS reverse proxy.

## Contributing

1. Fork repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Open Pull Request

## License

MIT License

## Support

For issues: Create GitHub issue or contact support
