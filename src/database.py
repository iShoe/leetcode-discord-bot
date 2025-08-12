import sqlite3
import json
from datetime import datetime, date
from typing import List, Dict, Optional

class UserDatabase:
    def __init__(self, db_path="user_progress.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                join_date DATE DEFAULT CURRENT_DATE,
                current_streak INTEGER DEFAULT 0,
                max_streak INTEGER DEFAULT 0,
                last_activity DATE,
                total_solved INTEGER DEFAULT 0,
                easy_solved INTEGER DEFAULT 0,
                medium_solved INTEGER DEFAULT 0,
                hard_solved INTEGER DEFAULT 0
            )
        ''')
        
        # User problem progress table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_problems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                problem_title TEXT NOT NULL,
                solved_date DATE DEFAULT CURRENT_DATE,
                difficulty TEXT,
                category TEXT,
                time_taken INTEGER, -- in minutes
                attempts INTEGER DEFAULT 1,
                rating INTEGER, -- 1-5 user rating
                notes TEXT,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                UNIQUE(user_id, problem_title)
            )
        ''')
        
        # Daily activity table for streak tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                activity_date DATE DEFAULT CURRENT_DATE,
                problems_solved INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                UNIQUE(user_id, activity_date)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_user(self, user_id: int, username: str):
        """Add a new user to the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR IGNORE INTO users (user_id, username)
            VALUES (?, ?)
        ''', (user_id, username))
        
        conn.commit()
        conn.close()
    
    def mark_problem_solved(self, user_id: int, username: str, problem_title: str, 
                           difficulty: str, category: str, time_taken: Optional[int] = None):
        """Mark a problem as solved by a user"""
        self.add_user(user_id, username)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if already solved
        cursor.execute('''
            SELECT attempts FROM user_problems 
            WHERE user_id = ? AND problem_title = ?
        ''', (user_id, problem_title))
        
        result = cursor.fetchone()
        today = date.today()
        
        if result:
            # Update attempts
            cursor.execute('''
                UPDATE user_problems 
                SET attempts = attempts + 1, solved_date = ?
                WHERE user_id = ? AND problem_title = ?
            ''', (today, user_id, problem_title))
        else:
            # New problem solved
            cursor.execute('''
                INSERT INTO user_problems 
                (user_id, problem_title, difficulty, category, time_taken)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, problem_title, difficulty, category, time_taken))
            
            # Update user stats
            cursor.execute(f'''
                UPDATE users 
                SET total_solved = total_solved + 1,
                    {difficulty.lower()}_solved = {difficulty.lower()}_solved + 1,
                    last_activity = ?
                WHERE user_id = ?
            ''', (today, user_id))
        
        # Update daily activity
        cursor.execute('''
            INSERT OR REPLACE INTO daily_activity (user_id, activity_date, problems_solved)
            VALUES (?, ?, COALESCE((
                SELECT problems_solved FROM daily_activity 
                WHERE user_id = ? AND activity_date = ?
            ), 0) + 1)
        ''', (user_id, today, user_id, today))
        
        # Update streak
        self._update_streak(cursor, user_id)
        
        conn.commit()
        conn.close()
    
    def _update_streak(self, cursor, user_id: int):
        """Update user's streak based on daily activity"""
        today = date.today()
        
        # Get consecutive days with activity
        cursor.execute('''
            SELECT activity_date FROM daily_activity 
            WHERE user_id = ? AND problems_solved > 0
            ORDER BY activity_date DESC
        ''', (user_id,))
        
        dates = [datetime.strptime(row[0], '%Y-%m-%d').date() for row in cursor.fetchall()]
        
        current_streak = 0
        if dates and dates[0] == today:
            current_streak = 1
            for i in range(1, len(dates)):
                if (dates[i-1] - dates[i]).days == 1:
                    current_streak += 1
                else:
                    break
        
        # Update user streak
        cursor.execute('''
            UPDATE users 
            SET current_streak = ?,
                max_streak = MAX(max_streak, ?)
            WHERE user_id = ?
        ''', (current_streak, current_streak, user_id))
    
    def get_user_stats(self, user_id: int) -> Optional[Dict]:
        """Get comprehensive user statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get basic user info
        cursor.execute('''
            SELECT username, join_date, current_streak, max_streak, 
                   total_solved, easy_solved, medium_solved, hard_solved
            FROM users WHERE user_id = ?
        ''', (user_id,))
        
        user_data = cursor.fetchone()
        if not user_data:
            conn.close()
            return None
        
        # Get category breakdown
        cursor.execute('''
            SELECT category, COUNT(*) as count
            FROM user_problems 
            WHERE user_id = ?
            GROUP BY category
        ''', (user_id,))
        
        categories = dict(cursor.fetchall())
        
        # Get recent activity
        cursor.execute('''
            SELECT activity_date, problems_solved
            FROM daily_activity 
            WHERE user_id = ? AND problems_solved > 0
            ORDER BY activity_date DESC
            LIMIT 7
        ''', (user_id,))
        
        recent_activity = cursor.fetchall()
        
        conn.close()
        
        return {
            'username': user_data[0],
            'join_date': user_data[1],
            'current_streak': user_data[2],
            'max_streak': user_data[3],
            'total_solved': user_data[4],
            'easy_solved': user_data[5],
            'medium_solved': user_data[6],
            'hard_solved': user_data[7],
            'categories': categories,
            'recent_activity': recent_activity
        }
    
    def get_user_solved_problems(self, user_id: int) -> List[str]:
        """Get list of problems solved by user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT problem_title FROM user_problems 
            WHERE user_id = ?
        ''', (user_id,))
        
        problems = [row[0] for row in cursor.fetchall()]
        conn.close()
        return problems
    
    def get_leaderboard(self, limit: int = 10) -> List[Dict]:
        """Get top users by total problems solved"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT username, total_solved, current_streak, max_streak
            FROM users 
            WHERE total_solved > 0
            ORDER BY total_solved DESC, current_streak DESC
            LIMIT ?
        ''', (limit,))
        
        leaderboard = []
        for i, row in enumerate(cursor.fetchall(), 1):
            leaderboard.append({
                'rank': i,
                'username': row[0],
                'total_solved': row[1],
                'current_streak': row[2],
                'max_streak': row[3]
            })
        
        conn.close()
        return leaderboard
    
    def rate_problem(self, user_id: int, problem_title: str, rating: int, notes: str = ""):
        """Allow user to rate and add notes to a solved problem"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE user_problems 
            SET rating = ?, notes = ?
            WHERE user_id = ? AND problem_title = ?
        ''', (rating, notes, user_id, problem_title))
        
        conn.commit()
        conn.close()
    
    def get_unsolved_problems(self, user_id: int, all_problems: List[Dict]) -> List[Dict]:
        """Get problems that user hasn't solved yet"""
        solved = set(self.get_user_solved_problems(user_id))
        return [p for p in all_problems if p['title'] not in solved]