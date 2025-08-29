# Personal Agent (Experiment)

A prototype personal assistant agent built with Google's ADK (Agent Development Kit). This experimental agent demonstrates conversational AI capabilities with OAuth integration for Google services.

## ⚠️ Warning ⚠️

This is a prototype/experimental implementation for learning and demonstration purposes. I haven't check if the ADK actually passes the OAuth credential to the LLM. Not recommended to run with LLM API that may use your data for training.

## Features

- Natural language conversation interface
- Google Calendar integration via OAuth
- Session management for conversation history

## Prerequisites

- Python 3.13 or higher
- Google OAuth credentials for Calendar API access

## Setup

1. **Clone the repository** (if not already done):

   ```bash
   git clone https://github.com/yoelsusanto/personal-agent
   cd personal-agent
   ```

2. **Install dependencies**:

   Using uv:

   ```bash
   uv venv
   uv sync
   ```

3. **Configure environment variables**:
   Create a `.env` file based on example in `.env.example`.

4. **Google OAuth Setup**:
   - Go to the [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select an existing one
   - Enable the Google Calendar API
   - Create OAuth 2.0 credentials
   - Add `http://localhost:8000/oauth_callback` as an authorized redirect URI
   - Copy the client ID and secret to your `.env` file

## Running the Agent

Switch to the Python virtual environment:

```bash
source .venv/bin/activate
```

Start the interactive agent (inside the virtual environment):

```bash
python src/agent.py
```

The agent will start and prompt you for input. You can:

- Request calendar operations (will trigger OAuth flow)
  - Example: `Help me check my calendar (<your_email>@gmail.com) schedule on 4th September 2025`
- Have general conversations

Type `quit` or `exit` to stop the agent.

## How it Works

- The agent uses Google's Gemini 2.5 Flash model for conversation
- OAuth authentication opens a browser for Google services authorization
- Session state is maintained in memory during the conversation
- The callback server handles OAuth redirects on `localhost:8000`

## Project Structure

```text
src/
├── agent.py              # Main agent implementation
├── callback_server.py    # OAuth callback handler
├── helpers.py            # Authentication helper functions
└── __init__.py
```
