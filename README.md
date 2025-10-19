```markdown
# chatvon Discord Automation Bot

A minimal Python bot to automate posting and light automation in a Discord channel named "chatvon".

Features
- Periodic automated messages (configurable interval + channel).
- Keyword-based auto-replies.
- Commands to start/stop automation and send ad-hoc messages.
- Owner-only controls to avoid misuse.

Important safety notes
- NEVER use a user account token (self-bot). Use a Bot token created via the Discord Developer Portal.
- Respect Discord's Terms of Service and rate limits. This project is intended for useful automation (announcements, reminders, helpers), not spam.
- If you enable message content intent, enable it in the Developer Portal and ensure your bot has permissions only where needed.

Requirements
- Python 3.8 or later
- discord.py (or compatible maintained fork)
- python-dotenv (optional, for local .env usage)

Example installation
1. Create a virtualenv (optional):
   python -m venv .venv
   source .venv/bin/activate

2. Install packages:
   pip install discord.py python-dotenv

3. Create a .env with configuration (see `.env.example`).

4. Run:
   python bot.py

Configuration (via environment variables or .env)
- BOT_TOKEN: (required) Bot token from the Discord Developer Portal.
- CHANNEL_ID: Channel ID where automated messages should be sent (optional; you can set at runtime with !set_channel).
- OWNER_ID: Your user ID to restrict control commands (optional).
- AUTO_MESSAGE: The message to send periodically.
- AUTO_INTERVAL: Interval in seconds for automated messages.
- KEYWORDS: Comma-separated keywords the bot should listen for to auto-reply.
- KEYWORD_REPLY: The reply when a keyword is detected.

Example .env
BOT_TOKEN=your_bot_token_here
CHANNEL_ID=123456789012345678
OWNER_ID=987654321098765432
AUTO_MESSAGE=Daily reminder: be kind to each other!
AUTO_INTERVAL=3600
KEYWORDS=hello,help,chatvon
KEYWORD_REPLY=Hi! Need help? Try `!help`

Commands
- !help - show commands
- !send <message> - send message in the channel (owner-only)
- !start_auto - start sending automated messages (owner-only)
- !stop_auto - stop sending automated messages (owner-only)
- !set_channel <channel_id> - set the target channel in runtime (owner-only)

Extending the bot
- Add more cogs/CMDs for moderation, logging, or richer scheduling (APScheduler).
- Persist configuration to a file or database if you want settings to survive restarts.
- Add more robust error handling and monitoring.

If you'd like, I can:
- Add persistence (JSON/SQLite) for channel/config storage.
- Add cron-like scheduling (e.g., APScheduler) to send messages at specific times.
- Provide a Dockerfile for running the bot in a container.
```