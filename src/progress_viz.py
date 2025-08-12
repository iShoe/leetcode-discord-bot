"""
Progress visualization utilities for the Discord bot
"""

import discord
from datetime import datetime, timedelta

def create_progress_bar(current: int, total: int, length: int = 20) -> str:
    """Create a visual progress bar"""
    if total == 0:
        return "░" * length
    
    filled = int((current / total) * length)
    bar = "█" * filled + "░" * (length - filled)
    percentage = (current / total) * 100
    return f"{bar} {percentage:.1f}%"

def create_streak_visualization(current_streak: int, max_streak: int) -> str:
    """Create streak visualization with fire emojis"""
    if current_streak == 0:
        return "❄️ No active streak"
    elif current_streak < 3:
        return f"🔥 {current_streak} day streak!"
    elif current_streak < 7:
        return f"🔥🔥 {current_streak} day streak!"
    elif current_streak < 14:
        return f"🔥🔥🔥 {current_streak} day streak! You're on fire!"
    elif current_streak < 30:
        return f"🚀🔥🔥🔥 {current_streak} day streak! Incredible!"
    else:
        return f"👑🚀🔥🔥🔥 {current_streak} day streak! LEGENDARY!"

def create_difficulty_breakdown_embed(stats: dict) -> discord.Embed:
    """Create an embed showing difficulty breakdown"""
    embed = discord.Embed(
        title=f"📊 {stats['username']}'s Progress",
        color=0x0099ff
    )
    
    total = stats['total_solved']
    easy = stats['easy_solved']
    medium = stats['medium_solved']
    hard = stats['hard_solved']
    
    # Progress bars for each difficulty
    easy_bar = create_progress_bar(easy, 25, 15)  # Assuming 25 easy problems in Blind 75
    medium_bar = create_progress_bar(medium, 35, 15)  # Assuming 35 medium problems
    hard_bar = create_progress_bar(hard, 15, 15)  # Assuming 15 hard problems
    
    embed.add_field(
        name="🟢 Easy Problems",
        value=f"{easy_bar}\n{easy}/25 solved",
        inline=False
    )
    
    embed.add_field(
        name="🟡 Medium Problems", 
        value=f"{medium_bar}\n{medium}/35 solved",
        inline=False
    )
    
    embed.add_field(
        name="🔴 Hard Problems",
        value=f"{hard_bar}\n{hard}/15 solved", 
        inline=False
    )
    
    # Overall progress
    total_bar = create_progress_bar(total, 75, 20)
    embed.add_field(
        name="🎯 Overall Progress",
        value=f"{total_bar}\n{total}/75 Blind 75 problems solved",
        inline=False
    )
    
    # Streak info
    streak_text = create_streak_visualization(stats['current_streak'], stats['max_streak'])
    embed.add_field(
        name="🔥 Current Streak",
        value=streak_text,
        inline=True
    )
    
    embed.add_field(
        name="🏆 Best Streak", 
        value=f"{stats['max_streak']} days",
        inline=True
    )
    
    # Join date
    join_date = datetime.strptime(stats['join_date'], '%Y-%m-%d').strftime('%B %d, %Y')
    embed.add_field(
        name="📅 Member Since",
        value=join_date,
        inline=True
    )
    
    return embed

def create_category_breakdown_embed(stats: dict) -> discord.Embed:
    """Create an embed showing category breakdown"""
    embed = discord.Embed(
        title=f"📚 {stats['username']}'s Category Progress",
        color=0x9932cc
    )
    
    categories = stats.get('categories', {})
    if not categories:
        embed.description = "No problems solved yet! Start with some easy Array problems! 🚀"
        return embed
    
    # Sort categories by count
    sorted_categories = sorted(categories.items(), key=lambda x: x[1], reverse=True)
    
    category_text = ""
    for category, count in sorted_categories:
        bar = create_progress_bar(count, 10, 10)  # Assuming max 10 per category
        category_text += f"**{category}**: {bar} ({count})\n"
    
    embed.description = category_text
    
    # Add some category-specific tips
    if sorted_categories:
        top_category = sorted_categories[0][0]
        tips = {
            "Array": "🎯 Great start! Arrays are fundamental to many algorithms.",
            "String": "📝 String manipulation is crucial for many coding interviews!",
            "Tree": "🌳 Tree problems help with recursive thinking.",
            "Dynamic Programming": "🧠 DP problems show advanced problem-solving skills!",
            "Graph": "🗺️ Graph algorithms are highly valued in interviews."
        }
        
        tip = tips.get(top_category, "Keep practicing different problem types!")
        embed.set_footer(text=f"💡 {tip}")
    
    return embed

def create_recent_activity_embed(stats: dict) -> discord.Embed:
    """Create an embed showing recent activity"""
    embed = discord.Embed(
        title=f"📈 {stats['username']}'s Recent Activity",
        color=0x32cd32
    )
    
    recent_activity = stats.get('recent_activity', [])
    if not recent_activity:
        embed.description = "No recent activity. Time to solve some problems! 💪"
        return embed
    
    activity_text = ""
    for date_str, problems_count in recent_activity:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        formatted_date = date_obj.strftime('%m/%d')
        
        # Create visual representation
        dots = "🟢" * min(problems_count, 5)  # Max 5 dots
        if problems_count > 5:
            dots += f" (+{problems_count - 5})"
        
        activity_text += f"**{formatted_date}**: {dots} ({problems_count} problems)\n"
    
    embed.description = activity_text
    
    # Calculate weekly total
    weekly_total = sum(count for _, count in recent_activity)
    embed.set_footer(text=f"📊 Total this week: {weekly_total} problems")
    
    return embed

def create_leaderboard_embed(leaderboard: list) -> discord.Embed:
    """Create leaderboard embed"""
    embed = discord.Embed(
        title="🏆 Leaderboard - Top Problem Solvers",
        color=0xffd700
    )
    
    if not leaderboard:
        embed.description = "No one has solved problems yet! Be the first! 🚀"
        return embed
    
    leaderboard_text = ""
    medals = ["🥇", "🥈", "🥉"]
    
    for entry in leaderboard:
        rank = entry['rank']
        username = entry['username']
        total = entry['total_solved']
        streak = entry['current_streak']
        
        medal = medals[rank - 1] if rank <= 3 else f"**{rank}.**"
        streak_emoji = "🔥" if streak > 0 else ""
        
        leaderboard_text += f"{medal} {username} - {total} problems {streak_emoji}{streak if streak > 0 else ''}\n"
    
    embed.description = leaderboard_text
    embed.set_footer(text="🎯 Keep solving to climb the ranks!")
    
    return embed