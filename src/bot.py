import discord
from discord.ext import commands, tasks
import os
import random
import json
from datetime import datetime, time
import asyncio
from dotenv import load_dotenv
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from data.blind75_problems import get_all_problems, get_problems_by_difficulty, get_problems_by_category
from src.database import UserDatabase
from src.progress_viz import (
    create_difficulty_breakdown_embed,
    create_category_breakdown_embed, 
    create_recent_activity_embed,
    create_leaderboard_embed
)

load_dotenv()

class LeetCodeBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.reactions = True
        super().__init__(command_prefix='!', intents=intents, help_command=None)
        
        channel_id_str = os.getenv('CHANNEL_ID')
        if not channel_id_str:
            print("❌ CHANNEL_ID not found in environment variables!")
            print("Please add CHANNEL_ID=your_numeric_channel_id to your .env file")
            raise ValueError("CHANNEL_ID not configured")
        
        try:
            self.channel_id = int(channel_id_str)
        except ValueError:
            print(f"❌ CHANNEL_ID must be a number, got: {channel_id_str}")
            print("Right-click your Discord channel and select 'Copy Channel ID'")
            print("Make sure Developer Mode is enabled in Discord settings")
            raise ValueError("Invalid CHANNEL_ID format")
        self.all_problems = get_all_problems()
        self.used_problems = self.load_used_problems()
        self.db = UserDatabase()
        
    def load_used_problems(self):
        """Load previously sent problems from file"""
        try:
            with open('used_problems.json', 'r') as f:
                return set(json.load(f))
        except FileNotFoundError:
            return set()
    
    def save_used_problems(self):
        """Save used problems to file"""
        with open('used_problems.json', 'w') as f:
            json.dump(list(self.used_problems), f)
    
    def get_daily_problems(self, count=2):
        """Get 2-3 random problems that haven't been sent recently"""
        # If we've used most problems, reset the used list
        if len(self.used_problems) >= len(self.all_problems) * 0.8:
            self.used_problems.clear()
        
        # Get unused problems
        unused_problems = [p for p in self.all_problems 
                          if p['title'] not in self.used_problems]
        
        if len(unused_problems) < count:
            unused_problems = self.all_problems
            self.used_problems.clear()
        
        # Select random problems with different difficulties
        selected = []
        difficulties = ['Easy', 'Medium', 'Hard']
        
        for difficulty in difficulties:
            available = [p for p in unused_problems 
                        if p['difficulty'] == difficulty and p not in selected]
            if available and len(selected) < count:
                selected.append(random.choice(available))
        
        # Fill remaining slots if needed
        while len(selected) < count:
            remaining = [p for p in unused_problems if p not in selected]
            if remaining:
                selected.append(random.choice(remaining))
            else:
                break
        
        # Mark as used
        for problem in selected:
            self.used_problems.add(problem['title'])
        
        self.save_used_problems()
        return selected
    
    def create_problem_embed(self, problem):
        """Create a Discord embed for a problem"""
        # Color based on difficulty
        colors = {
            'Easy': 0x00ff00,    # Green
            'Medium': 0xffa500,  # Orange
            'Hard': 0xff0000     # Red
        }
        
        embed = discord.Embed(
            title=f"🧠 {problem['title']}",
            description=problem['description'],
            url=problem['url'],
            color=colors.get(problem['difficulty'], 0x0099ff)
        )
        
        embed.add_field(name="Difficulty", value=problem['difficulty'], inline=True)
        embed.add_field(name="Category", value=problem['category'], inline=True)
        embed.add_field(name="LeetCode Link", value=f"[Solve Problem]({problem['url']})", inline=False)
        
        embed.set_footer(text=f"Blind 75 • {datetime.now().strftime('%Y-%m-%d')}")
        
        return embed
    
    async def on_ready(self):
        print(f'{self.user} has connected to Discord!')
        print(f'Bot is in {len(self.guilds)} guilds')
        
        # Start the daily problem task
        if not self.daily_problems.is_running():
            self.daily_problems.start()
    
    @tasks.loop(time=time(9, 0))  # 9:00 AM daily
    async def daily_problems(self):
        """Send daily problems at 9 AM"""
        try:
            channel = self.get_channel(self.channel_id)
            if not channel:
                print(f"Could not find channel with ID {self.channel_id}")
                return
            
            problems = self.get_daily_problems(count=random.randint(2, 3))
            
            # Send intro message
            intro_messages = [
                "🌅 Good morning! Here are today's LeetCode challenges from the Blind 75:",
                "☀️ Rise and grind! Time for your daily dose of algorithm practice:",
                "🚀 Ready to level up your coding skills? Here are today's problems:",
                "💪 Let's tackle these problems together! Today's Blind 75 selection:",
                "🎯 Focus mode activated! Here are your interview prep problems for today:"
            ]
            
            await channel.send(random.choice(intro_messages))
            
            # Send each problem as an embed with reaction buttons
            for i, problem in enumerate(problems, 1):
                embed = self.create_problem_embed(problem)
                message = await channel.send(f"**Problem {i}:**", embed=embed)
                # Add reaction buttons for tracking
                await message.add_reaction("✅")  # Solved
                await message.add_reaction("❌")  # Skip/couldn't solve
                await message.add_reaction("💡")  # Need help
                await asyncio.sleep(1)  # Small delay between messages
            
            # Send motivational footer
            footer_messages = [
                "💡 **Tip**: Try to solve each problem in multiple ways!",
                "🎯 **Remember**: Focus on understanding the pattern, not just the solution.",
                "⏰ **Challenge**: Can you solve these in under 30 minutes each?",
                "🔄 **Practice**: Review your solutions and optimize them!",
                "🤝 **Share**: Discuss your approaches with the team!"
            ]
            
            await channel.send(f"{random.choice(footer_messages)}\n\nGood luck! 🍀")
            
        except Exception as e:
            print(f"Error sending daily problems: {e}")
    
    @commands.command(name='problem')
    async def random_problem(self, ctx, difficulty=None):
        """Get a random problem, optionally filtered by difficulty"""
        if difficulty:
            if difficulty.capitalize() not in ['Easy', 'Medium', 'Hard']:
                await ctx.send("❌ Invalid difficulty. Use: Easy, Medium, or Hard")
                return
            problems = get_problems_by_difficulty(difficulty.capitalize())
        else:
            problems = self.all_problems
        
        if not problems:
            await ctx.send("❌ No problems found!")
            return
        
        problem = random.choice(problems)
        embed = self.create_problem_embed(problem)
        await ctx.send("🎲 **Random Problem:**", embed=embed)
    
    @commands.command(name='category')
    async def problems_by_category(self, ctx, *, category=None):
        """Get a random problem from a specific category"""
        if not category:
            categories = list({p['category'] for p in self.all_problems})
            await ctx.send(f"📚 **Available categories:**\n{', '.join(sorted(categories))}")
            return
        
        # Find matching category (case insensitive)
        matching_category = None
        for cat in {p['category'] for p in self.all_problems}:
            if cat.lower() == category.lower():
                matching_category = cat
                break
        
        if not matching_category:
            await ctx.send(f"❌ Category '{category}' not found!")
            return
        
        problems = get_problems_by_category(matching_category)
        problem = random.choice(problems)
        embed = self.create_problem_embed(problem)
        await ctx.send(f"📂 **{matching_category} Problem:**", embed=embed)
    
    @commands.command(name='stats')
    async def bot_stats(self, ctx):
        """Show bot statistics"""
        total_problems = len(self.all_problems)
        used_problems = len(self.used_problems)
        remaining = total_problems - used_problems
        
        categories = {}
        difficulties = {}
        
        for problem in self.all_problems:
            cat = problem['category']
            diff = problem['difficulty']
            categories[cat] = categories.get(cat, 0) + 1
            difficulties[diff] = difficulties.get(diff, 0) + 1
        
        embed = discord.Embed(
            title="📊 Bot Statistics",
            color=0x0099ff
        )
        
        embed.add_field(
            name="Problems Progress", 
            value=f"Total: {total_problems}\nSent: {used_problems}\nRemaining: {remaining}",
            inline=True
        )
        
        embed.add_field(
            name="By Difficulty",
            value=f"Easy: {difficulties.get('Easy', 0)}\nMedium: {difficulties.get('Medium', 0)}\nHard: {difficulties.get('Hard', 0)}",
            inline=True
        )
        
        embed.add_field(
            name="Categories",
            value=f"Total Categories: {len(categories)}",
            inline=True
        )
        
        await ctx.send(embed=embed)
    
    @commands.command(name='reset')
    @commands.has_permissions(administrator=True)
    async def reset_used_problems(self, ctx):
        """Reset the used problems list (Admin only)"""
        self.used_problems.clear()
        self.save_used_problems()
        await ctx.send("✅ Used problems list has been reset!")
    
    @commands.command(name='solved')
    async def mark_solved(self, ctx, *, problem_title=None):
        """Mark a problem as solved"""
        if not problem_title:
            await ctx.send("❌ Please specify the problem title: `!solved Two Sum`")
            return
        
        # Find the problem in our database
        matching_problems = [p for p in self.all_problems 
                           if problem_title.lower() in p['title'].lower()]
        
        if not matching_problems:
            await ctx.send(f"❌ Problem '{problem_title}' not found in Blind 75 list!")
            return
        
        if len(matching_problems) > 1:
            titles = [p['title'] for p in matching_problems]
            await ctx.send(f"❌ Multiple matches found: {', '.join(titles)}\nPlease be more specific!")
            return
        
        problem = matching_problems[0]
        user_id = ctx.author.id
        username = ctx.author.display_name
        
        self.db.mark_problem_solved(
            user_id, username, problem['title'], 
            problem['difficulty'], problem['category']
        )
        
        await ctx.send(f"🎉 Congratulations! Marked '{problem['title']}' as solved!")
    
    @commands.command(name='progress', aliases=['profile', 'me'])
    async def show_progress(self, ctx, user: discord.Member = None):
        """Show user's progress and statistics"""
        target_user = user or ctx.author
        stats = self.db.get_user_stats(target_user.id)
        
        if not stats:
            if target_user == ctx.author:
                await ctx.send("📊 You haven't solved any problems yet! Use `!solved <problem>` to track your progress.")
            else:
                await ctx.send(f"📊 {target_user.display_name} hasn't solved any problems yet!")
            return
        
        # Send multiple embeds for comprehensive progress view
        embeds = [
            create_difficulty_breakdown_embed(stats),
            create_category_breakdown_embed(stats),
            create_recent_activity_embed(stats)
        ]
        
        for embed in embeds:
            await ctx.send(embed=embed)
            await asyncio.sleep(0.5)
    
    @commands.command(name='leaderboard', aliases=['top', 'rankings'])
    async def show_leaderboard(self, ctx):
        """Show the server leaderboard"""
        leaderboard = self.db.get_leaderboard(limit=10)
        embed = create_leaderboard_embed(leaderboard)
        await ctx.send(embed=embed)
    
    @commands.command(name='unsolved')
    async def get_unsolved_problem(self, ctx, difficulty=None):
        """Get a random unsolved problem for the user"""
        user_id = ctx.author.id
        unsolved = self.db.get_unsolved_problems(user_id, self.all_problems)
        
        if not unsolved:
            await ctx.send("🎉 Congratulations! You've solved all Blind 75 problems!")
            return
        
        if difficulty:
            if difficulty.capitalize() not in ['Easy', 'Medium', 'Hard']:
                await ctx.send("❌ Invalid difficulty. Use: Easy, Medium, or Hard")
                return
            unsolved = [p for p in unsolved if p['difficulty'] == difficulty.capitalize()]
            
            if not unsolved:
                await ctx.send(f"🎉 You've solved all {difficulty.capitalize()} problems!")
                return
        
        problem = random.choice(unsolved)
        embed = self.create_problem_embed(problem)
        message = await ctx.send("🎯 **Here's an unsolved problem for you:**", embed=embed)
        
        # Add reaction buttons
        await message.add_reaction("✅")  # Solved
        await message.add_reaction("❌")  # Skip
        await message.add_reaction("💡")  # Need help
    
    @commands.command(name='streak')
    async def show_streak(self, ctx, user: discord.Member = None):
        """Show user's current streak"""
        target_user = user or ctx.author
        stats = self.db.get_user_stats(target_user.id)
        
        if not stats:
            await ctx.send(f"📊 {target_user.display_name} hasn't started their coding journey yet!")
            return
        
        from src.progress_viz import create_streak_visualization
        
        embed = discord.Embed(
            title=f"🔥 {stats['username']}'s Streak",
            color=0xff4500
        )
        
        streak_text = create_streak_visualization(stats['current_streak'], stats['max_streak'])
        embed.add_field(name="Current Streak", value=streak_text, inline=False)
        embed.add_field(name="Best Streak", value=f"🏆 {stats['max_streak']} days", inline=True)
        embed.add_field(name="Total Solved", value=f"📊 {stats['total_solved']} problems", inline=True)
        
        await ctx.send(embed=embed)
    
    async def on_reaction_add(self, reaction, user):
        """Handle reactions to problem messages"""
        if user.bot or not reaction.message.embeds:
            return
        
        embed = reaction.message.embeds[0]
        if not embed.title or "🧠" not in embed.title:
            return
        
        # Extract problem title from embed
        problem_title = embed.title.replace("🧠 ", "")
        
        if reaction.emoji == "✅":
            # User marked as solved
            matching_problems = [p for p in self.all_problems 
                               if p['title'] == problem_title]
            
            if matching_problems:
                problem = matching_problems[0]
                self.db.mark_problem_solved(
                    user.id, user.display_name, problem['title'],
                    problem['difficulty'], problem['category']
                )
                
                # Send congratulations in the channel
                channel = reaction.message.channel
                await channel.send(f"🎉 {user.mention} solved **{problem_title}**! Great job! 🔥")
        
        elif reaction.emoji == "💡":
            # User needs help - could implement hint system here
            channel = reaction.message.channel
            await channel.send(f"💡 {user.mention} needs help with **{problem_title}**! Who can assist? 🤝")
    
    @commands.command(name='ping')
    async def ping(self, ctx):
        """Test if bot is responding"""
        await ctx.send("🏓 Pong! Bot is working!")
    
    @commands.command(name='help')
    async def bot_help(self, ctx):
        """Show available commands"""
        embed = discord.Embed(
            title="🤖 LeetCode Bot Commands",
            description="Your daily interview prep companion!",
            color=0x0099ff
        )
        
        commands_list = [
            ("!problem [difficulty]", "Get a random problem (Easy/Medium/Hard)"),
            ("!category [name]", "Get a problem from specific category"),
            ("!solved <title>", "Mark a problem as solved"),
            ("!progress [@user]", "Show your progress and stats"),
            ("!unsolved [difficulty]", "Get an unsolved problem"),
            ("!streak [@user]", "Show current solving streak"),
            ("!leaderboard", "Show top problem solvers"),
            ("!stats", "Show bot statistics"),
            ("!reset", "Reset used problems (Admin only)")
        ]
        
        for command, description in commands_list:
            embed.add_field(name=command, value=description, inline=False)
        
        embed.add_field(
            name="💡 Tracking Tips",
            value="React with ✅ on problems to mark as solved!\nUse `!solved <problem>` to manually track progress.",
            inline=False
        )
        embed.set_footer(text="Daily problems are sent automatically at 9:00 AM!")
        await ctx.send(embed=embed)

def main():
    bot = LeetCodeBot()
    
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN not found in environment variables!")
        print("Please create a .env file with your bot token.")
        return
    
    try:
        bot.run(token)
    except discord.LoginFailure:
        print("❌ Invalid bot token!")
    except Exception as e:
        print(f"❌ Error starting bot: {e}")

if __name__ == "__main__":
    main()