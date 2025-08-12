# 🤖 LeetCode Discord Bot

A Discord bot that sends daily LeetCode problems from the **Blind 75** list to help you prepare for technical interviews!

## ✨ Features

- 📅 **Daily Problems**: Automatically sends 2-3 problems every day at 9:00 AM
- 🎯 **Smart Selection**: Avoids repeating problems until 80% of the list is used
- 🏷️ **Categorized**: Problems organized by topic (Array, String, Tree, etc.)
- 🎨 **Rich Embeds**: Beautiful Discord embeds with difficulty colors
- 🎲 **Random Commands**: Get problems on-demand by difficulty or category
- 📊 **Progress Tracking**: See your bot's statistics and progress

## 🚀 Setup

### Prerequisites
- Python 3.8+
- Discord Bot Token
- Discord Server with appropriate permissions

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd leetcode-discord-bot
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create Discord Application**
   - Go to [Discord Developer Portal](https://discord.com/developers/applications)
   - Create a new application
   - Go to "Bot" section and create a bot
   - Copy the bot token

4. **Setup Environment Variables**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` file:
   ```
   DISCORD_TOKEN=your_discord_bot_token_here
   CHANNEL_ID=your_channel_id_here
   ```

5. **Invite Bot to Server**
   - In Discord Developer Portal, go to OAuth2 > URL Generator
   - Select "bot" scope and necessary permissions:
     - Send Messages
     - Use Slash Commands
     - Embed Links
     - Read Message History
   - Use the generated URL to invite bot to your server

6. **Run the Bot**
   ```bash
   python src/bot.py
   ```

## 🎮 Commands

| Command | Description |
|---------|-------------|
| `!problem [difficulty]` | Get a random problem (Easy/Medium/Hard) |
| `!category [name]` | Get a problem from specific category |
| `!stats` | Show bot statistics and progress |
| `!help` | Show available commands |
| `!reset` | Reset used problems list (Admin only) |

### Examples
```
!problem Easy          # Get a random easy problem
!problem Medium        # Get a random medium problem
!category Array        # Get a random array problem
!category "Dynamic Programming"  # Get a DP problem
!stats                 # View bot statistics
```

## 📚 Available Categories

- Array
- Binary
- Dynamic Programming
- Graph
- Interval
- Linked List
- Matrix
- String
- Tree
- Heap

## 🔧 Configuration

### Changing Daily Schedule
Edit the time in `src/bot.py`:
```python
@tasks.loop(time=time(9, 0))  # 9:00 AM daily
```

### Adjusting Problem Count
Modify the count in the `daily_problems` method:
```python
problems = self.get_daily_problems(count=random.randint(2, 3))
```

## 📊 Bot Statistics

The bot tracks:
- Total problems in Blind 75 (75 problems)
- Problems already sent
- Remaining problems
- Distribution by difficulty and category

## 🤝 Contributing

Feel free to contribute by:
- Adding new features
- Improving problem selection logic
- Adding more motivational messages
- Enhancing embed designs

## 📝 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- **Blind 75** problem list for comprehensive interview preparation
- **Discord.py** for the amazing Discord API wrapper