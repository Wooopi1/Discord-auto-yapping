```python
#!/usr/bin/env python3
"""
Simple Discord automation bot for a channel called "chatvon".

Features:
- Scheduled automated messages to a channel at a configurable interval
- Keyword-based auto-responses
- Basic command interface to start/stop scheduled posts and send an ad-hoc message
- Safe usage: requires a bot token (NOT a user token), uses environment variables,
  checks for an OWNER_ID to restrict control commands.

Requirements:
- Python 3.8+
- discord.py (or a maintained fork compatible with the commands API and intents)
- python-dotenv (optional, for .env support)

Install:
pip install -r requirements.txt
(or pip install discord.py python-dotenv)

Setup:
- Create a bot on the Discord Developer Portal and invite it with the appropriate
  scopes (bot, and the 'messages' permission if sending messages).
- Enable "Message Content Intent" for the bot in the Developer Portal if you want
  the bot to read message contents (required for keyword replies).
- Provide BOT_TOKEN, CHANNEL_ID, OWNER_ID via environment variables or a .env file.
"""

import os
import asyncio
import logging
from typing import List, Optional

from dotenv import load_dotenv  # optional, helpful in dev
import discord
from discord.ext import commands, tasks

load_dotenv()  # loads .env into environment variables if present

# Configuration from environment
BOT_TOKEN = os.getenv("BOT_TOKEN")  # Discord Bot Token (required)
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "0"))  # target channel id for scheduled messages
OWNER_ID = int(os.getenv("OWNER_ID", "0"))  # your Discord user id to limit commands (optional)
AUTO_MESSAGE = os.getenv("AUTO_MESSAGE", "Hello from chatvon bot!")  # default automated message
AUTO_INTERVAL = int(os.getenv("AUTO_INTERVAL", "3600"))  # seconds between automated messages
KEYWORDS = os.getenv("KEYWORDS", "hello,hi,hey")  # comma-separated keywords to auto-respond
KEYWORD_REPLY = os.getenv("KEYWORD_REPLY", "Hello! How can I help?")  # reply when keyword seen

# Basic validation
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN must be provided via environment variable or .env file.")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("chatvon-bot")

# Intents: we need message_content if we want to read message content (keywords)
intents = discord.Intents.default()
intents.message_content = True
intents.messages = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# Parse keywords
_keyword_list: List[str] = [k.strip().lower() for k in KEYWORDS.split(",") if k.strip()]


def owner_check():
    """Return a check function that allows only the configured owner (if set)"""
    def predicate(ctx: commands.Context):
        if OWNER_ID == 0:
            # No owner configured; fallback to bot application owner
            return ctx.bot.is_owner(ctx.author)
        return ctx.author.id == OWNER_ID
    return commands.check(predicate)


@bot.event
async def on_ready():
    logger.info("Logged in as %s (id=%s)", bot.user, bot.user.id)
    logger.info("Auto-channel: %s, interval: %s seconds", CHANNEL_ID or "(not set)", AUTO_INTERVAL)
    if CHANNEL_ID:
        send_loop.start()
    logger.info("Bot is ready.")


@bot.event
async def on_message(message: discord.Message):
    # Don't respond to ourselves or other bots
    if message.author.bot:
        return

    # Keyword-based replies
    if _keyword_list and message.content:
        lower = message.content.lower()
        for kw in _keyword_list:
            if kw and kw in lower:
                try:
                    await message.channel.send(KEYWORD_REPLY)
                except discord.HTTPException as e:
                    logger.warning("Failed to send keyword reply: %s", e)
                break  # reply once per message

    # Process commands defined via commands extension
    await bot.process_commands(message)


@tasks.loop(seconds=AUTO_INTERVAL)
async def send_loop():
    """Periodic task that posts AUTO_MESSAGE to CHANNEL_ID every AUTO_INTERVAL seconds."""
    if not CHANNEL_ID:
        logger.warning("CHANNEL_ID not configured; skipping automated send.")
        return
    channel: Optional[discord.TextChannel] = bot.get_channel(CHANNEL_ID)
    if channel is None:
        # maybe bot not cached; try fetch
        try:
            channel = await bot.fetch_channel(CHANNEL_ID)
        except Exception as e:
            logger.error("Failed to get channel %s: %s", CHANNEL_ID, e)
            return

    try:
        await channel.send(AUTO_MESSAGE)
        logger.info("Sent automated message to %s", CHANNEL_ID)
    except discord.HTTPException as e:
        # Respect rate limits and back off
        logger.error("HTTP error sending automated message: %s", e)
        # Wait a bit before next try
        await asyncio.sleep(10)
    except Exception as e:
        logger.exception("Unexpected error when sending automated message: %s", e)


@send_loop.before_loop
async def before_send_loop():
    # Wait until bot is ready before starting the task
    await bot.wait_until_ready()


# ===== Commands =====
@bot.command(name="help")
async def help_cmd(ctx: commands.Context):
    help_text = (
        "chatvon bot commands:\n"
        "!help - show this message\n"
        "!send <message> - send an ad-hoc message to the current channel (owner-only)\n"
        "!start_auto - start scheduled automated messages (owner-only)\n"
        "!stop_auto - stop scheduled automated messages (owner-only)\n"
        "!set_channel <channel_id> - set the auto-message target channel (owner-only; persists only for runtime)\n"
    )
    await ctx.send(help_text)


@bot.command(name="send")
@owner_check()
async def send_cmd(ctx: commands.Context, *, text: str):
    """Send an ad-hoc message to the channel where the command was invoked."""
    try:
        await ctx.send(text)
    except discord.HTTPException as e:
        await ctx.send(f"Failed to send message: {e}")


@bot.command(name="start_auto")
@owner_check()
async def start_auto(ctx: commands.Context):
    """Start the scheduled automated messages loop."""
    if send_loop.is_running():
        await ctx.send("Automated sending is already running.")
        return
    if not CHANNEL_ID:
        await ctx.send("CHANNEL_ID not configured; cannot start. Use !set_channel to configure.")
        return
    send_loop.start()
    await ctx.send(f"Started automated messages every {AUTO_INTERVAL} seconds to channel {CHANNEL_ID}.")


@bot.command(name="stop_auto")
@owner_check()
async def stop_auto(ctx: commands.Context):
    """Stop the scheduled automated messages loop."""
    if send_loop.is_running():
        send_loop.cancel()
        await ctx.send("Automated messages stopped.")
    else:
        await ctx.send("Automated messages were not running.")


@bot.command(name="set_channel")
@owner_check()
async def set_channel(ctx: commands.Context, channel_id: int):
    """Set the CHANNEL_ID for automated messages (runtime only)."""
    global CHANNEL_ID
    CHANNEL_ID = int(channel_id)
    await ctx.send(f"Auto-channel set to {CHANNEL_ID}.")
    logger.info("Auto-channel set to %s by %s", CHANNEL_ID, ctx.author)


# Graceful shutdown helper
async def shutdown():
    logger.info("Shutting down...")
    try:
        await bot.close()
    except Exception:
        pass


if __name__ == "__main__":
    try:
        bot.run(BOT_TOKEN)
    except KeyboardInterrupt:
        logger.info("Interrupted by user, exiting.")
    except Exception as exc:
        logger.exception("Error starting bot: %s", exc)