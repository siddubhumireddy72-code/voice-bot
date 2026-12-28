# Voice Bot - Complete Setup Guide

## 📚 Table of Contents
1. [Overview](#overview)
2. [System Requirements](#system-requirements)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Asterisk Setup](#asterisk-setup)
6. [Running the Bot](#running-the-bot)
7. [API Reference](#api-reference)
8. [Troubleshooting](#troubleshooting)

---

## Overview

Voice Bot is a Python-based intelligent voice assistant that:
- Receives incoming phone calls via Asterisk VOIP
- Converts speech to text using OpenAI Whisper API
- Processes user intent with GPT-3.5-turbo/GPT-4
- Converts responses to speech using gTTS
- Logs all calls and transcripts
- Provides a web dashboard for monitoring

---

## System Requirements

### Minimum Requirements
- **OS**: Linux (Ubuntu 18.04+) or macOS
- **Python**: 3.9 or higher
- **RAM**: 2GB minimum (4GB recommended)
- **Storage**: 5GB for logs and recordings
- **Network**: Internet connection (for OpenAI API)

### Required Services
- **Asterisk**: 16 or higher (for VOIP)
- **PostgreSQL**: 12 or higher (optional, SQLite works for testing)
- **OpenAI API Key**: Get from https://platform.openai.com/api-keys

---

## Installation

### Step 1: Clone Repository
```bash
git clone https://github.com/siddubhumireddy72-code/voice-bot.git
cd voice-bot
```

### Step 2: Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Setup Environment Variables
```bash
cp .env.example .env
# Set ADMIN_USERNAME, ADMIN_PASSWORD, and a random FLASK_SECRET_KEY.
# Add API and telephony credentials only for features you use.
```
Generate a secret with `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`.

Database tables are initialized automatically when the application starts.

---

## Configuration

### .env File Configuration

```bash
# OpenAI Configuration
OPENAI_API_KEY=
OPENAI_MODEL=gpt-3.5-turbo  # or gpt-4

# Dashboard login
ADMIN_USERNAME=your-admin-username
ADMIN_PASSWORD=use-a-unique-password-at-least-12-characters

# Asterisk Configuration
ASTERISK_HOST=localhost
ASTERISK_PORT=5060
ASTERISK_USER=
ASTERISK_PASSWORD=
ASTERISK_CONTEXT=from-internal
ASTERISK_WEBHOOK_TOKEN=use-a-long-random-token

# Database Configuration
DATABASE_URL=sqlite:///voice_bot.db
# For PostgreSQL: postgresql://user:password@localhost/voice_bot

# Flask Configuration
FLASK_ENV=development  # or production
FLASK_SECRET_KEY=use-a-random-secret-at-least-32-characters
DEBUG=False

# Server Configuration
SERVER_HOST=0.0.0.0
SERVER_PORT=5000

# Speech Configuration
SPEECH_LANGUAGE=en-US
SPEECH_RATE=1.0
SPEECH_VOLUME=1.0

# Call Configuration
DEFAULT_GREETING=Hello! You have reached the voice bot. How can I help you?
DEFAULT_MAX_CALL_DURATION=300
DEFAULT_SILENCE_TIMEOUT=10
```

---

## Asterisk Setup

### Install Asterisk on Ubuntu

```bash
# Update system
sudo apt-get update
sudo apt-get upgrade -y

# Install dependencies
sudo apt-get install -y \
    build-essential \
    curl \
    wget \
    git \
    libssl-dev \
    libncurses5-dev \
    uuid-dev \
    sqlite3 \
    libsqlite3-dev

# Download Asterisk (latest LTS)
cd /tmp
wget http://downloads.asterisk.org/pub/telephony/asterisk/asterisk-20-current.tar.gz
tar -xzf asterisk-20-current.tar.gz
cd asterisk-20.*/

# Build and Install
./configure
make menuselect
make
sudo make install
sudo make config

# Start Asterisk
sudo systemctl start asterisk
sudo systemctl enable asterisk

# Verify installation
asterisk -rvv
```

### Configure Asterisk

1. Copy configuration files:
```bash
sudo cp asterisk_config/extensions.conf /etc/asterisk/
sudo cp asterisk_config/pjsip.conf /etc/asterisk/
```

2. Restart Asterisk:
```bash
sudo asterisk -rvv
cli> reload
```

---

## Running the Bot

### Option 1: Direct Python Execution

```bash
# Activate virtual environment
source venv/bin/activate

# Run application
python3 app.py

# Public status page: http://localhost:5000
# Dashboard sign-in: http://localhost:5000/login
```

### Option 2: Using Gunicorn

```bash
gunicorn -w 2 -b 0.0.0.0:${PORT:-5000} --timeout 120 app:app
```

### Option 3: Using Docker

```bash
# Configure required secrets in .env, then build and run
docker compose up --build -d

# View logs
docker compose logs -f app

# Stop services
docker compose down
```

---

## API Reference

### Health Check
```
GET /api/health

Response:
{
  "status": "healthy",
  "message": "Voice Bot is running"
}
```

### Get All Calls (requires administrator sign-in)
```
GET /api/calls

Response:
{
  "status": "success",
  "calls": [
    {
      "id": 1,
      "caller_number": "+1234567890",
      "duration": 120,
      "status": "answered",
      "transcript": "...",
      "created_at": "2024-01-01T12:00:00"
    }
  ]
}
```

### Get Call Details (requires administrator sign-in)
```
GET /api/calls/<id>

Response:
{
  "status": "success",
  "call": { ... }
}
```

### Process Speech (requires administrator sign-in and a CSRF token)
```
POST /api/process_speech

Request Body:
{
  "text": "User input text",
  "call_id": 1
}

Response:
{
  "status": "success",
  "response": "Bot response text",
  "call_id": 1
}
```

### Get Statistics
```
GET /api/stats

Response:
{
  "status": "success",
  "stats": {
    "total_calls": 150,
    "answered_calls": 145,
    "missed_calls": 5
  }
}
```

### Webhook: Incoming Call (requires a bearer token)
```
POST /webhook/call
Authorization: Bearer <ASTERISK_WEBHOOK_TOKEN>

Request Body:
{
  "from": "+1234567890",
  "to": "+0987654321",
  "channel": "SIP/2000-00000001"
}

Response:
{
  "status": "success",
  "message": "Call received and processing",
  "result": { ... }
}
```

---

## Call Flow Diagram

```
Dashboard visitors
     |
     +--> Public landing page and health check
     |
     +--> Administrator sign-in
              |
              +--> Private dashboard, call logs, statistics, speech API

Asterisk can call the authenticated webhook, but the audio/AGI call loop is
not implemented end to end yet.
```

---

## Troubleshooting

### Issue: Asterisk Not Connecting

**Solution:**
```bash
# Check if Asterisk is running
sudo systemctl status asterisk

# Check if port 5060 is open
sudo netstat -tuln | grep 5060

# Verify configuration
sudo asterisk -rvv
cli> sip show peers

# Check logs
sudo tail -f /var/log/asterisk/messages
```

### Issue: OpenAI API Errors

**Solution:**
- Verify API key is correct
- Check account balance at https://platform.openai.com/account/usage/overview
- Ensure API key has necessary permissions
- Check rate limits

### Issue: Audio Not Working

**Solution:**
```bash
# Check audio devices
arecord -l
aplay -l

# Install missing packages
sudo apt-get install alsa-utils pulseaudio

# Test audio
aplay /usr/share/sounds/alsa/Noise.wav
```

### Issue: Database Connection Error

**Solution:**
```bash
# Reset database
python3 -c "from database.db import reset_db; reset_db()"

# Check database file
ls -la voice_bot.db

# For PostgreSQL, verify connection
psql -h localhost -U voicebot -d voicebot
```

### Issue: High CPU Usage

**Solution:**
- Reduce number of worker processes in Gunicorn
- Check for infinite loops in code
- Monitor active calls
- Use profiling tools

---

## Logging

Logs are stored in the `logs/` directory:

```bash
# View application logs
tail -f logs/app.log

# View call logs
tail -f logs/calls.log

# View error logs
tail -f logs/error.log
```

---

## Performance Optimization

1. **Database Optimization**
   - Add indexes to frequently queried columns
   - Archive old call logs regularly

2. **Caching**
   - Cache common bot responses
   - Use Redis for session management

3. **Asterisk Tuning**
   - Adjust buffer sizes
   - Optimize codec settings

4. **API Rate Limiting**
   - Implement rate limiting for API endpoints
   - Monitor OpenAI API usage

---

## Security Best Practices

1. **Environment Variables**
   - Never commit .env file
   - Use strong secret keys
   - Rotate API keys regularly

2. **Database Security**
   - Use strong passwords
   - Enable SSL for PostgreSQL
   - Regular backups

3. **API Security**
   - Use HTTPS in production
   - Keep admin credentials and the Asterisk webhook token private
   - Restrict Asterisk/SIP access at the firewall
   - Apply rate limiting at the hosting provider or reverse proxy

4. **Asterisk Security**
   - Change default credentials
   - Restrict SIP access
   - Enable firewall rules

---

## Additional Resources

- [Asterisk Documentation](https://www.asterisk.org/)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy ORM](https://www.sqlalchemy.org/)
- [WebRTC](https://webrtc.org/)

---

## Support & Community

- 📧 Email: support@voicebot.local
- 🐛 GitHub Issues: https://github.com/siddubhumireddy72-code/voice-bot/issues
- 💬 Discussions: https://github.com/siddubhumireddy72-code/voice-bot/discussions
- 📖 Wiki: https://github.com/siddubhumireddy72-code/voice-bot/wiki

---

**Last Updated**: January 2024
**Version**: 1.0.0
