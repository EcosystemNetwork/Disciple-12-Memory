#!/usr/bin/env python3
"""
Rex Deus Command Center - Local Offline Monthly Planning System
Disciple 12 build for the G.O.D. head
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional, List
import calendar

DB_PATH = Path.home() / "command-center" / "data" / "rex_deus.db"

@dataclass
class Goal:
    id: Optional[int] = None
    title: str = ""
    category: str = ""  # spiritual, physical, mental, financial, creative, social
    priority: int = 1  # 1-5, 5 being highest
    deadline: Optional[str] = None
    status: str = "active"  # active, completed, archived
    notes: str = ""
    created_at: Optional[str] = None

@dataclass
class Task:
    id: Optional[int] = None
    title: str = ""
    goal_id: Optional[int] = None
    frequency: str = "daily"  # daily, weekly, monthly, once
    day_of_week: Optional[int] = None  # 0-6 for weekly
    status: str = "pending"  # pending, in_progress, completed, cancelled
    due_date: Optional[str] = None
    completed_at: Optional[str] = None
    notes: str = ""
    created_at: Optional[str] = None

@dataclass
class Habit:
    id: Optional[int] = None
    name: str = ""
    category: str = ""
    target_per_week: int = 7
    current_streak: int = 0
    best_streak: int = 0
    total_completions: int = 0
    last_completed: Optional[str] = None
    active: bool = True

@dataclass
class HabitLog:
    id: Optional[int] = None
    habit_id: int = 0
    date: str = ""
    completed: bool = False
    notes: str = ""

@dataclass
class Project:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    status: str = "planning"  # planning, active, on_hold, completed
    priority: int = 3
    start_date: Optional[str] = None
    deadline: Optional[str] = None
    progress_percent: int = 0
    notes: str = ""
    created_at: Optional[str] = None

@dataclass
class Note:
    id: Optional[int] = None
    title: str = ""
    content: str = ""
    tags: str = ""  # comma separated
    category: str = "general"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

@dataclass
class Metric:
    id: Optional[int] = None
    name: str = ""
    category: str = ""
    value: float = 0.0
    unit: str = ""
    date: str = ""
    notes: str = ""

class RexDeusDB:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()
    
    def get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        with self.get_conn() as conn:
            # Goals
            conn.execute("""
                CREATE TABLE IF NOT EXISTS goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    priority INTEGER DEFAULT 3,
                    deadline TEXT,
                    status TEXT DEFAULT 'active',
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Tasks
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    goal_id INTEGER,
                    frequency TEXT DEFAULT 'daily',
                    day_of_week INTEGER,
                    status TEXT DEFAULT 'pending',
                    due_date TEXT,
                    completed_at TEXT,
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (goal_id) REFERENCES goals(id)
                )
            """)
            
            # Habits
            conn.execute("""
                CREATE TABLE IF NOT EXISTS habits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    target_per_week INTEGER DEFAULT 7,
                    current_streak INTEGER DEFAULT 0,
                    best_streak INTEGER DEFAULT 0,
                    total_completions INTEGER DEFAULT 0,
                    last_completed TEXT,
                    active INTEGER DEFAULT 1
                )
            """)
            
            # Habit Logs
            conn.execute("""
                CREATE TABLE IF NOT EXISTS habit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    habit_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    completed INTEGER DEFAULT 0,
                    notes TEXT,
                    FOREIGN KEY (habit_id) REFERENCES habits(id)
                )
            """)
            
            # Projects
            conn.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'planning',
                    priority INTEGER DEFAULT 3,
                    start_date TEXT,
                    deadline TEXT,
                    progress_percent INTEGER DEFAULT 0,
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Notes
            conn.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT,
                    tags TEXT,
                    category TEXT DEFAULT 'general',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Metrics
            conn.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    value REAL DEFAULT 0,
                    unit TEXT,
                    date TEXT DEFAULT CURRENT_DATE,
                    notes TEXT
                )
            """)
            
            conn.commit()
    
    # Goals
    def add_goal(self, goal: Goal) -> int:
        with self.get_conn() as conn:
            cursor = conn.execute(
                "INSERT INTO goals (title, category, priority, deadline, status, notes) VALUES (?, ?, ?, ?, ?, ?)",
                (goal.title, goal.category, goal.priority, goal.deadline, goal.status, goal.notes)
            )
            return cursor.lastrowid
    
    def get_goals(self, status: Optional[str] = None, category: Optional[str] = None) -> List[dict]:
        with self.get_conn() as conn:
            query = "SELECT * FROM goals WHERE 1=1"
            params = []
            if status:
                query += " AND status = ?"
                params.append(status)
            if category:
                query += " AND category = ?"
                params.append(category)
            query += " ORDER BY priority DESC, created_at DESC"
            return [dict(row) for row in conn.execute(query, params).fetchall()]
    
    # Tasks
    def add_task(self, task: Task) -> int:
        with self.get_conn() as conn:
            cursor = conn.execute(
                "INSERT INTO tasks (title, goal_id, frequency, day_of_week, status, due_date, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (task.title, task.goal_id, task.frequency, task.day_of_week, task.status, task.due_date, task.notes)
            )
            return cursor.lastrowid
    
    def get_tasks(self, status: Optional[str] = None, frequency: Optional[str] = None) -> List[dict]:
        with self.get_conn() as conn:
            query = "SELECT * FROM tasks WHERE 1=1"
            params = []
            if status:
                query += " AND status = ?"
                params.append(status)
            if frequency:
                query += " AND frequency = ?"
                params.append(frequency)
            query += " ORDER BY due_date, created_at"
            return [dict(row) for row in conn.execute(query, params).fetchall()]
    
    def complete_task(self, task_id: int):
        with self.get_conn() as conn:
            conn.execute(
                "UPDATE tasks SET status = 'completed', completed_at = CURRENT_TIMESTAMP WHERE id = ?",
                (task_id,)
            )
    
    # Habits
    def add_habit(self, habit: Habit) -> int:
        with self.get_conn() as conn:
            cursor = conn.execute(
                "INSERT INTO habits (name, category, target_per_week) VALUES (?, ?, ?)",
                (habit.name, habit.category, habit.target_per_week)
            )
            return cursor.lastrowid
    
    def get_habits(self, active_only: bool = True) -> List[dict]:
        with self.get_conn() as conn:
            query = "SELECT * FROM habits"
            if active_only:
                query += " WHERE active = 1"
            query += " ORDER BY category, name"
            return [dict(row) for row in conn.execute(query).fetchall()]
    
    def log_habit(self, habit_id: int, date: str, completed: bool = True, notes: str = ""):
        with self.get_conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO habit_logs (habit_id, date, completed, notes) VALUES (?, ?, ?, ?)",
                (habit_id, date, int(completed), notes)
            )
            if completed:
                conn.execute(
                    """UPDATE habits SET 
                        total_completions = total_completions + 1,
                        last_completed = ?,
                        current_streak = CASE 
                            WHEN last_completed = date(?, '-1 day') THEN current_streak + 1
                            ELSE 1
                        END,
                        best_streak = CASE
                            WHEN current_streak + 1 > best_streak THEN current_streak + 1
                            ELSE best_streak
                        END
                    WHERE id = ?""",
                    (date, date, habit_id)
                )
            conn.commit()
    
    def get_habit_logs(self, habit_id: int, days: int = 30) -> List[dict]:
        with self.get_conn() as conn:
            return [dict(row) for row in conn.execute(
                "SELECT * FROM habit_logs WHERE habit_id = ? AND date >= date('now', ?) ORDER BY date DESC",
                (habit_id, f'-{days} days')
            ).fetchall()]
    
    # Projects
    def add_project(self, project: Project) -> int:
        with self.get_conn() as conn:
            cursor = conn.execute(
                "INSERT INTO projects (name, description, status, priority, start_date, deadline, progress_percent, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (project.name, project.description, project.status, project.priority, project.start_date, project.deadline, project.progress_percent, project.notes)
            )
            return cursor.lastrowid
    
    def get_projects(self, status: Optional[str] = None) -> List[dict]:
        with self.get_conn() as conn:
            query = "SELECT * FROM projects"
            if status:
                query += " WHERE status = ?"
                return [dict(row) for row in conn.execute(query, (status,)).fetchall()]
            return [dict(row) for row in conn.execute(query + " ORDER BY priority DESC, created_at").fetchall()]
    
    def update_project_progress(self, project_id: int, progress: int):
        with self.get_conn() as conn:
            conn.execute(
                "UPDATE projects SET progress_percent = ? WHERE id = ?",
                (progress, project_id)
            )
    
    # Notes
    def add_note(self, note: Note) -> int:
        with self.get_conn() as conn:
            cursor = conn.execute(
                "INSERT INTO notes (title, content, tags, category) VALUES (?, ?, ?, ?)",
                (note.title, note.content, note.tags, note.category)
            )
            return cursor.lastrowid
    
    def get_notes(self, category: Optional[str] = None, tag: Optional[str] = None) -> List[dict]:
        with self.get_conn() as conn:
            query = "SELECT * FROM notes WHERE 1=1"
            params = []
            if category:
                query += " AND category = ?"
                params.append(category)
            if tag:
                query += " AND tags LIKE ?"
                params.append(f'%{tag}%')
            query += " ORDER BY updated_at DESC"
            return [dict(row) for row in conn.execute(query, params).fetchall()]
    
    # Metrics
    def add_metric(self, metric: Metric) -> int:
        with self.get_conn() as conn:
            cursor = conn.execute(
                "INSERT INTO metrics (name, category, value, unit, date, notes) VALUES (?, ?, ?, ?, ?, ?)",
                (metric.name, metric.category, metric.value, metric.unit, metric.date, metric.notes)
            )
            return cursor.lastrowid
    
    def get_metrics(self, name: Optional[str] = None, days: int = 30) -> List[dict]:
        with self.get_conn() as conn:
            query = "SELECT * FROM metrics WHERE date >= date('now', ?)"
            params = [f'-{days} days']
            if name:
                query += " AND name = ?"
                params.append(name)
            query += " ORDER BY date DESC"
            return [dict(row) for row in conn.execute(query, params).fetchall()]
    
    # Dashboard stats
    def get_dashboard(self) -> dict:
        with self.get_conn() as conn:
            now = datetime.now().isoformat()[:10]
            
            goals_active = conn.execute("SELECT COUNT(*) FROM goals WHERE status = 'active'").fetchone()[0]
            tasks_pending = conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'pending'").fetchone()[0]
            tasks_today = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE due_date = ? AND status = 'pending'", (now,)
            ).fetchone()[0]
            habits_active = conn.execute("SELECT COUNT(*) FROM habits WHERE active = 1").fetchone()[0]
            projects_active = conn.execute("SELECT COUNT(*) FROM projects WHERE status IN ('planning', 'active')").fetchone()[0]
            notes_total = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
            
            # Today's habits
            today_habits = conn.execute("""
                SELECT h.*, COALESCE(hl.completed, 0) as done_today
                FROM habits h
                LEFT JOIN habit_logs hl ON h.id = hl.habit_id AND hl.date = date('now')
                WHERE h.active = 1
            """).fetchall()
            
            return {
                "goals_active": goals_active,
                "tasks_pending": tasks_pending,
                "tasks_today": tasks_today,
                "habits_active": habits_active,
                "projects_active": projects_active,
                "notes_total": notes_total,
                "today_habits": [dict(row) for row in today_habits],
                "date": now
            }


class CommandCenterCLI:
    def __init__(self):
        self.db = RexDeusDB()
        self.banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║           REX DEUS COMMAND CENTER v1.0                       ║
    ║           Disciple 12 :: Local Offline Mode                  ║
    ╚══════════════════════════════════════════════════════════════╝
        """
    
    def clear(self):
        os.system('clear' if os.name != 'nt' else 'cls')
    
    def print_menu(self):
        print(self.banner)
        print("    [1] Dashboard Overview")
        print("    [2] Goals Manager")
        print("    [3] Tasks Manager")
        print("    [4] Habits Tracker")
        print("    [5] Projects Hub")
        print("    [6] Notes & Ideas")
        print("    [7] Metrics & Progress")
        print("    [8] Monthly Calendar View")
        print("    [0] Exit")
        print("\n" + "="*64)
    
    def dashboard(self):
        self.clear()
        stats = self.db.get_dashboard()
        print("\n    ╔══════════════════ DASHBOARD ══════════════════╗")
        print(f"    ║  Date: {stats['date']:<36} ║")
        print("    ╠═════════════════════════════════════════════╣")
        print(f"    ║  Active Goals:     {stats['goals_active']:<28} ║")
        print(f"    ║  Pending Tasks:     {stats['tasks_pending']:<28} ║")
        print(f"    ║  Tasks Due Today:   {stats['tasks_today']:<28} ║")
        print(f"    ║  Active Habits:     {stats['habits_active']:<28} ║")
        print(f"    ║  Active Projects:   {stats['projects_active']:<28} ║")
        print(f"    ║  Total Notes:       {stats['notes_total']:<28} ║")
        print("    ╚═════════════════════════════════════════════╝\n")
        
        if stats['today_habits']:
            print("    Today's Habits:")
            for h in stats['today_habits']:
                status = "✓ DONE" if h['done_today'] else "○ PENDING"
                print(f"      [{status}] {h['name']} (streak: {h['current_streak']})")
        input("\n    Press Enter to continue...")
    
    def goals_menu(self):
        while True:
            self.clear()
            print("\n    ╔════════════════ GOALS MANAGER ════════════════╗")
            goals = self.db.get_goals(status='active')
            for g in goals[:10]:
                print(f"    ║  [{g['priority']}] {g['title'][:40]:<40} ║")
            print("    ╚═════════════════════════════════════════════╝")
            print("\n    [1] Add Goal  [2] View All  [3] Complete  [4] Back")
            choice = input("    > ")
            
            if choice == '1':
                title = input("    Title: ")
                cat = input("    Category (spiritual/physical/mental/financial/creative/social): ")
                pri = int(input("    Priority (1-5): ") or "3")
                deadline = input("    Deadline (YYYY-MM-DD) or blank: ") or None
                notes = input("    Notes: ")
                self.db.add_goal(Goal(title=title, category=cat, priority=pri, deadline=deadline, notes=notes))
                print("    Goal added.")
                input("    Press Enter...")
            elif choice == '2':
                all_goals = self.db.get_goals()
                for g in all_goals:
                    print(f"\n    ID:{g['id']} | [{g['status']}] {g['title']}")
                    print(f"       Cat: {g['category']} | Priority: {g['priority']} | Due: {g['deadline']}")
                input("\n    Press Enter...")
            elif choice == '4':
                break
    
    def tasks_menu(self):
        while True:
            self.clear()
            print("\n    ╔════════════════ TASKS MANAGER ════════════════╗")
            tasks = self.db.get_tasks(status='pending')
            for t in tasks[:10]:
                print(f"    ║  [{t['frequency']}] {t['title'][:40]:<38} ║")
            print("    ╚═════════════════════════════════════════════╝")
            print("\n    [1] Add Task  [2] View All  [3] Complete  [4] Back")
            choice = input("    > ")
            
            if choice == '1':
                title = input("    Title: ")
                freq = input("    Frequency (daily/weekly/monthly/once): ") or "daily"
                due = input("    Due date (YYYY-MM-DD) or blank: ") or None
                notes = input("    Notes: ")
                self.db.add_task(Task(title=title, frequency=freq, due_date=due, notes=notes))
                print("    Task added.")
                input("    Press Enter...")
            elif choice == '3':
                tid = int(input("    Task ID to complete: "))
                self.db.complete_task(tid)
                print("    Task completed.")
                input("    Press Enter...")
            elif choice == '4':
                break
    
    def habits_menu(self):
        while True:
            self.clear()
            print("\n    ╔═══════════════ HABITS TRACKER ════════════════╗")
            habits = self.db.get_habits()
            for h in habits:
                print(f"    ║  {h['name'][:30]:<30} | Streak: {h['current_streak']:<3} ║")
            print("    ╚═════════════════════════════════════════════╝")
            print("\n    [1] Add Habit  [2] Log Today  [3] View Logs  [4] Back")
            choice = input("    > ")
            
            if choice == '1':
                name = input("    Habit name: ")
                cat = input("    Category: ")
                target = int(input("    Target per week (default 7): ") or "7")
                self.db.add_habit(Habit(name=name, category=cat, target_per_week=target))
                print("    Habit added.")
                input("    Press Enter...")
            elif choice == '2':
                hid = int(input("    Habit ID: "))
                self.db.log_habit(hid, datetime.now().isoformat()[:10])
                print("    Habit logged for today.")
                input("    Press Enter...")
            elif choice == '4':
                break
    
    def projects_menu(self):
        while True:
            self.clear()
            print("\n    ╔════════════════ PROJECTS HUB ═════════════════╗")
            projects = self.db.get_projects()
            for p in projects:
                bar = "█" * (p['progress_percent'] // 10) + "░" * (10 - p['progress_percent'] // 10)
                print(f"    ║  {p['name'][:25]:<25} |{bar}| {p['progress_percent']}% ║")
            print("    ╚═════════════════════════════════════════════╝")
            print("\n    [1] Add Project  [2] Update Progress  [3] Back")
            choice = input("    > ")
            
            if choice == '1':
                name = input("    Project name: ")
                desc = input("    Description: ")
                deadline = input("    Deadline (YYYY-MM-DD): ") or None
                self.db.add_project(Project(name=name, description=desc, deadline=deadline))
                print("    Project added.")
                input("    Press Enter...")
            elif choice == '2':
                pid = int(input("    Project ID: "))
                prog = int(input("    Progress %: "))
                self.db.update_project_progress(pid, prog)
                print("    Progress updated.")
                input("    Press Enter...")
            elif choice == '3':
                break
    
    def notes_menu(self):
        while True:
            self.clear()
            print("\n    ╔══════════════ NOTES & IDEAS ══════════════════╗")
            notes = self.db.get_notes()
            for n in notes[:10]:
                print(f"    ║  [{n['category']}] {n['title'][:35]:<35} ║")
            print("    ╚═════════════════════════════════════════════╝")
            print("\n    [1] Add Note  [2] View All  [3] Back")
            choice = input("    > ")
            
            if choice == '1':
                title = input("    Title: ")
                print("    Content (Ctrl+D or empty line to finish):")
                lines = []
                while True:
                    line = input()
                    if not line:
                        break
                    lines.append(line)
                content = "\n".join(lines)
                tags = input("    Tags (comma separated): ")
                cat = input("    Category: ") or "general"
                self.db.add_note(Note(title=title, content=content, tags=tags, category=cat))
                print("    Note saved.")
                input("    Press Enter...")
            elif choice == '2':
                all_notes = self.db.get_notes()
                for n in all_notes:
                    print(f"\n    === {n['title']} ===")
                    print(f"    [{n['category']}] Tags: {n['tags']}")
                    print(f"    {n['content'][:200]}...")
                input("\n    Press Enter...")
            elif choice == '3':
                break
    
    def metrics_menu(self):
        while True:
            self.clear()
            print("\n    ╔════════════ METRICS & PROGRESS ═══════════════╗")
            print("\n    [1] Log Metric  [2] View History  [3] Back")
            choice = input("    > ")
            
            if choice == '1':
                name = input("    Metric name: ")
                cat = input("    Category: ")
                val = float(input("    Value: "))
                unit = input("    Unit: ")
                notes = input("    Notes: ")
                self.db.add_metric(Metric(name=name, category=cat, value=val, unit=unit, notes=notes))
                print("    Metric logged.")
                input("    Press Enter...")
            elif choice == '2':
                name = input("    Metric name to view (or blank for all): ") or None
                metrics = self.db.get_metrics(name=name)
                for m in metrics:
                    print(f"    {m['date']}: {m['name']} = {m['value']} {m['unit']}")
                input("\n    Press Enter...")
            elif choice == '3':
                break
    
    def calendar_view(self):
        self.clear()
        now = datetime.now()
        print(f"\n    ╔══════════════ {now.strftime('%B %Y').upper()} ════════════════╗\n")
        cal = calendar.monthcalendar(now.year, now.month)
        print("    Mo   Tu   We   Th   Fr   Sa   Su")
        print("    " + "="*35)
        for week in cal:
            line = "    "
            for day in week:
                if day == 0:
                    line += "     "
                elif day == now.day:
                    line += f"[{day:2}] "
                else:
                    line += f" {day:2}  "
            print(line)
        print("\n    ╚═════════════════════════════════════════════╝")
        input("\n    Press Enter...")
    
    def run(self):
        while True:
            self.clear()
            self.print_menu()
            choice = input("    Rex Deus> ")
            
            if choice == '1':
                self.dashboard()
            elif choice == '2':
                self.goals_menu()
            elif choice == '3':
                self.tasks_menu()
            elif choice == '4':
                self.habits_menu()
            elif choice == '5':
                self.projects_menu()
            elif choice == '6':
                self.notes_menu()
            elif choice == '7':
                self.metrics_menu()
            elif choice == '8':
                self.calendar_view()
            elif choice == '0':
                print("\n    Command Center offline. Hail Rex Deus.")
                break


if __name__ == "__main__":
    cc = CommandCenterCLI()
    cc.run()
