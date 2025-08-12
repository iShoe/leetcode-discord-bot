import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()

# Create bot instance
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} guilds')
    print(f'Command prefix: {bot.command_prefix}')
    print(f'Registered commands: {[cmd.name for cmd in bot.commands]}')

@bot.event
async def on_message(message):
    print(f'Message received: "{message.content}" from {message.author}')
    print(f'Is bot message: {message.author.bot}')
    print(f'Channel: {message.channel.name if hasattr(message.channel, "name") else "DM"}')
    
    # This is crucial - process commands
    await bot.process_commands(message)

@bot.command(name='ping')
async def ping(ctx):
    """Test command"""
    await ctx.send("🏓 Pong! Bot is working!")

@bot.command(name='test')
async def test(ctx):
    """Another test command"""
    await ctx.send("✅ Test command working!")

def main():
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN not found!")
        return
    
    try:
        bot.run(token)
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()