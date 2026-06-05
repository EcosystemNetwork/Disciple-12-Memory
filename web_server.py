#!/usr/bin/env python3
"""
Rex Deus Command Center - Web Interface
Disciple 12 build for the G.O.D. head
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import cgi

DB_PATH = Path.home() / "command-center" / "data" / "rex_deus.db"
PORT = 8765

class RexDeusDB:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
    
    def get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_dashboard(self):
        with self.get_conn() as conn:
            now = datetime.now().isoformat()[:10]
            goals_active = conn.execute("SELECT COUNT(*) FROM goals WHERE status='active'").fetchone()[0]
            tasks_pending = conn.execute("SELECT COUNT(*) FROM tasks WHERE status='pending'").fetchone()[0]
            tasks_today = conn.execute("SELECT COUNT(*) FROM tasks WHERE due_date=? AND status='pending'", (now,)).fetchone()[0]
            habits_active = conn.execute("SELECT COUNT(*) FROM habits WHERE active=1").fetchone()[0]
            projects_active = conn.execute("SELECT COUNT(*) FROM projects WHERE status IN ('planning','active')").fetchone()[0]
            notes_total = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
            today_habits = conn.execute("""
                SELECT h.*, COALESCE(hl.completed, 0) as done_today
                FROM habits h
                LEFT JOIN habit_logs hl ON h.id=hl.habit_id AND hl.date=date('now')
                WHERE h.active=1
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
    
    def get_goals(self):
        with self.get_conn() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM goals ORDER BY priority DESC, created_at DESC").fetchall()]
    
    def get_tasks(self):
        with self.get_conn() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM tasks ORDER BY due_date, created_at").fetchall()]
    
    def get_habits(self):
        with self.get_conn() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM habits WHERE active=1 ORDER BY category, name").fetchall()]
    
    def get_projects(self):
        with self.get_conn() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM projects ORDER BY priority DESC, created_at").fetchall()]
    
    def get_notes(self):
        with self.get_conn() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM notes ORDER BY updated_at DESC").fetchall()]
    
    def get_metrics(self):
        with self.get_conn() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM metrics ORDER BY date DESC LIMIT 50").fetchall()]
    
    def add_goal(self, title, category, priority, deadline, notes):
        with self.get_conn() as conn:
            conn.execute("INSERT INTO goals (title, category, priority, deadline, notes) VALUES (?, ?, ?, ?, ?)",
                        (title, category, priority, deadline, notes))
            conn.commit()
    
    def add_task(self, title, frequency, due_date, notes):
        with self.get_conn() as conn:
            conn.execute("INSERT INTO tasks (title, frequency, due_date, notes) VALUES (?, ?, ?, ?)",
                        (title, frequency, due_date, notes))
            conn.commit()
    
    def complete_task(self, task_id):
        with self.get_conn() as conn:
            conn.execute("UPDATE tasks SET status='completed', completed_at=CURRENT_TIMESTAMP WHERE id=?", (task_id,))
            conn.commit()
    
    def log_habit(self, habit_id):
        with self.get_conn() as conn:
            today = datetime.now().isoformat()[:10]
            conn.execute("INSERT OR REPLACE INTO habit_logs (habit_id, date, completed) VALUES (?, ?, 1)",
                        (habit_id, today))
            conn.execute("""UPDATE habits SET 
                total_completions=total_completions+1,
                last_completed=?,
                current_streak=CASE WHEN last_completed=date(?,'-1 day') THEN current_streak+1 ELSE 1 END,
                best_streak=CASE WHEN current_streak+1>best_streak THEN current_streak+1 ELSE best_streak END
                WHERE id=?""", (today, today, habit_id))
            conn.commit()
    
    def add_project(self, name, description, priority, deadline):
        with self.get_conn() as conn:
            conn.execute("INSERT INTO projects (name, description, priority, deadline, progress_percent) VALUES (?, ?, ?, ?, 0)",
                        (name, description, priority, deadline))
            conn.commit()
    
    def update_project_progress(self, project_id, progress):
        with self.get_conn() as conn:
            conn.execute("UPDATE projects SET progress_percent=? WHERE id=?", (progress, project_id))
            conn.commit()
    
    def add_note(self, title, content, tags, category):
        with self.get_conn() as conn:
            conn.execute("INSERT INTO notes (title, content, tags, category) VALUES (?, ?, ?, ?)",
                        (title, content, tags, category))
            conn.commit()
    
    def add_metric(self, name, category, value, unit, notes):
        with self.get_conn() as conn:
            conn.execute("INSERT INTO metrics (name, category, value, unit, date, notes) VALUES (?, ?, ?, ?, date('now'), ?)",
                        (name, category, value, unit, notes))
            conn.commit()

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Rex Deus Command Center</title>
    <style>
        :root {
            --bg: #0a0a0f;
            --bg-card: #12121a;
            --bg-hover: #1a1a2e;
            --border: #2a2a3e;
            --text: #e0e0e0;
            --text-dim: #888;
            --accent: #ffd700;
            --accent-dim: #b8860b;
            --success: #00ff88;
            --danger: #ff4444;
            --warning: #ffaa00;
            --info: #4488ff;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: var(--bg);
            color: var(--text);
            font-family: 'Segoe UI', system-ui, sans-serif;
            min-height: 100vh;
        }
        .header {
            background: linear-gradient(135deg, #1a1a2e 0%, #0a0a0f 100%);
            border-bottom: 2px solid var(--accent-dim);
            padding: 20px 40px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .header h1 {
            font-size: 1.8rem;
            color: var(--accent);
            text-shadow: 0 0 20px rgba(255,215,0,0.3);
        }
        .header .subtitle {
            color: var(--text-dim);
            font-size: 0.9rem;
        }
        .nav {
            display: flex;
            gap: 10px;
            padding: 15px 40px;
            background: var(--bg-card);
            border-bottom: 1px solid var(--border);
            flex-wrap: wrap;
        }
        .nav button {
            background: var(--bg-hover);
            border: 1px solid var(--border);
            color: var(--text);
            padding: 8px 20px;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s;
            font-size: 0.9rem;
        }
        .nav button:hover, .nav button.active {
            background: var(--accent);
            color: #000;
            border-color: var(--accent);
        }
        .container {
            padding: 30px 40px;
            max-width: 1400px;
            margin: 0 auto;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 24px;
            transition: transform 0.2s, border-color 0.2s;
        }
        .card:hover {
            transform: translateY(-2px);
            border-color: var(--accent-dim);
        }
        .card h3 {
            color: var(--accent);
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 12px;
        }
        .card .value {
            font-size: 2.5rem;
            font-weight: 700;
            color: var(--text);
        }
        .card .label {
            color: var(--text-dim);
            font-size: 0.9rem;
            margin-top: 4px;
        }
        .section {
            display: none;
        }
        .section.active {
            display: block;
        }
        .section-title {
            font-size: 1.5rem;
            color: var(--accent);
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 1px solid var(--border);
        }
        .item-list {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        .item {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 16px 20px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
        }
        .item:hover {
            border-color: var(--accent-dim);
        }
        .item-info {
            flex: 1;
        }
        .item-title {
            font-weight: 600;
            margin-bottom: 4px;
        }
        .item-meta {
            color: var(--text-dim);
            font-size: 0.85rem;
        }
        .badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
        }
        .badge-p5 { background: #ff444433; color: var(--danger); border: 1px solid var(--danger); }
        .badge-p4 { background: #ffaa0033; color: var(--warning); border: 1px solid var(--warning); }
        .badge-p3 { background: #4488ff33; color: var(--info); border: 1px solid var(--info); }
        .badge-active { background: #00ff8833; color: var(--success); border: 1px solid var(--success); }
        .badge-pending { background: #ffaa0033; color: var(--warning); border: 1px solid var(--warning); }
        .badge-done { background: #00ff8833; color: var(--success); border: 1px solid var(--success); }
        .progress-bar {
            width: 120px;
            height: 8px;
            background: var(--bg);
            border-radius: 4px;
            overflow: hidden;
        }
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--accent-dim), var(--accent));
            transition: width 0.3s;
        }
        .btn {
            padding: 6px 16px;
            border-radius: 6px;
            border: none;
            cursor: pointer;
            font-size: 0.85rem;
            font-weight: 600;
            transition: all 0.2s;
        }
        .btn-primary {
            background: var(--accent);
            color: #000;
        }
        .btn-primary:hover {
            background: #ffec8b;
        }
        .btn-success {
            background: var(--success);
            color: #000;
        }
        .btn-danger {
            background: var(--danger);
            color: #fff;
        }
        .form-group {
            margin-bottom: 16px;
        }
        .form-group label {
            display: block;
            margin-bottom: 6px;
            color: var(--text-dim);
            font-size: 0.9rem;
        }
        .form-group input, .form-group select, .form-group textarea {
            width: 100%;
            padding: 10px 14px;
            background: var(--bg);
            border: 1px solid var(--border);
            border-radius: 6px;
            color: var(--text);
            font-size: 0.95rem;
        }
        .form-group input:focus, .form-group select:focus, .form-group textarea:focus {
            outline: none;
            border-color: var(--accent);
        }
        .form-group textarea {
            min-height: 100px;
            resize: vertical;
        }
        .modal {
            display: none;
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0,0,0,0.8);
            z-index: 1000;
            align-items: center;
            justify-content: center;
        }
        .modal.active {
            display: flex;
        }
        .modal-content {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 30px;
            width: 90%;
            max-width: 500px;
            max-height: 90vh;
            overflow-y: auto;
        }
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        .modal-header h2 {
            color: var(--accent);
        }
        .close-btn {
            background: none;
            border: none;
            color: var(--text-dim);
            font-size: 1.5rem;
            cursor: pointer;
        }
        .close-btn:hover {
            color: var(--text);
        }
        .habit-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
        }
        .habit-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 20px;
            text-align: center;
        }
        .habit-card h4 {
            margin-bottom: 8px;
        }
        .habit-card .streak {
            font-size: 2rem;
            font-weight: 700;
            color: var(--accent);
        }
        .habit-card .streak-label {
            color: var(--text-dim);
            font-size: 0.85rem;
        }
        .calendar-grid {
            display: grid;
            grid-template-columns: repeat(7, 1fr);
            gap: 8px;
        }
        .calendar-day {
            aspect-ratio: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 8px;
            font-weight: 600;
        }
        .calendar-day.today {
            background: var(--accent);
            color: #000;
        }
        .calendar-day.other {
            color: var(--text-dim);
        }
        .calendar-header {
            text-align: center;
            color: var(--accent);
            font-weight: 600;
            padding: 8px;
        }
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>REX DEUS COMMAND CENTER</h1>
            <div class="subtitle">Disciple 12 :: Local Offline Mode :: {date}</div>
        </div>
    </div>
    
    <div class="nav">
        <button class="active" onclick="showSection('dashboard')">Dashboard</button>
        <button onclick="showSection('goals')">Goals</button>
        <button onclick="showSection('tasks')">Tasks</button>
        <button onclick="showSection('habits')">Habits</button>
        <button onclick="showSection('projects')">Projects</button>
        <button onclick="showSection('notes')">Notes</button>
        <button onclick="showSection('metrics')">Metrics</button>
        <button onclick="showSection('calendar')">Calendar</button>
    </div>
    
    <div class="container">
        <!-- Dashboard -->
        <div id="dashboard" class="section active">
            <div class="grid">
                <div class="card">
                    <h3>Active Goals</h3>
                    <div class="value">{goals_active}</div>
                    <div class="label">Monthly objectives</div>
                </div>
                <div class="card">
                    <h3>Pending Tasks</h3>
                    <div class="value">{tasks_pending}</div>
                    <div class="label">Need attention</div>
                </div>
                <div class="card">
                    <h3>Due Today</h3>
                    <div class="value">{tasks_today}</div>
                    <div class="label">Immediate action</div>
                </div>
                <div class="card">
                    <h3>Active Habits</h3>
                    <div class="value">{habits_active}</div>
                    <div class="label">Daily practices</div>
                </div>
                <div class="card">
                    <h3>Projects</h3>
                    <div class="value">{projects_active}</div>
                    <div class="label">In progress</div>
                </div>
                <div class="card">
                    <h3>Notes</h3>
                    <div class="value">{notes_total}</div>
                    <div class="label">Ideas captured</div>
                </div>
            </div>
            
            <h2 class="section-title">Today's Habits</h2>
            <div class="habit-grid">
                {habit_cards}
            </div>
        </div>
        
        <!-- Goals -->
        <div id="goals" class="section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
                <h2 class="section-title" style="margin:0; border:none;">Goals</h2>
                <button class="btn btn-primary" onclick="openModal('goalModal')">+ Add Goal</button>
            </div>
            <div class="item-list">
                {goal_items}
            </div>
        </div>
        
        <!-- Tasks -->
        <div id="tasks" class="section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
                <h2 class="section-title" style="margin:0; border:none;">Tasks</h2>
                <button class="btn btn-primary" onclick="openModal('taskModal')">+ Add Task</button>
            </div>
            <div class="item-list">
                {task_items}
            </div>
        </div>
        
        <!-- Habits -->
        <div id="habits" class="section">
            <h2 class="section-title">Habit Tracker</h2>
            <div class="habit-grid">
                {habit_tracker_cards}
            </div>
        </div>
        
        <!-- Projects -->
        <div id="projects" class="section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
                <h2 class="section-title" style="margin:0; border:none;">Projects</h2>
                <button class="btn btn-primary" onclick="openModal('projectModal')">+ Add Project</button>
            </div>
            <div class="item-list">
                {project_items}
            </div>
        </div>
        
        <!-- Notes -->
        <div id="notes" class="section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
                <h2 class="section-title" style="margin:0; border:none;">Notes & Ideas</h2>
                <button class="btn btn-primary" onclick="openModal('noteModal')">+ Add Note</button>
            </div>
            <div class="item-list">
                {note_items}
            </div>
        </div>
        
        <!-- Metrics -->
        <div id="metrics" class="section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
                <h2 class="section-title" style="margin:0; border:none;">Metrics</h2>
                <button class="btn btn-primary" onclick="openModal('metricModal')">+ Log Metric</button>
            </div>
            <div class="item-list">
                {metric_items}
            </div>
        </div>
        
        <!-- Calendar -->
        <div id="calendar" class="section">
            <h2 class="section-title">{month_year}</h2>
            <div class="calendar-grid">
                <div class="calendar-header">Mo</div>
                <div class="calendar-header">Tu</div>
                <div class="calendar-header">We</div>
                <div class="calendar-header">Th</div>
                <div class="calendar-header">Fr</div>
                <div class="calendar-header">Sa</div>
                <div class="calendar-header">Su</div>
                {calendar_days}
            </div>
        </div>
    </div>
    
    <!-- Modals -->
    <div id="goalModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h2>Add Goal</h2>
                <button class="close-btn" onclick="closeModal('goalModal')">&times;</button>
            </div>
            <form action="/api/goals" method="POST">
                <div class="form-group">
                    <label>Title</label>
                    <input type="text" name="title" required>
                </div>
                <div class="form-group">
                    <label>Category</label>
                    <select name="category">
                        <option value="spiritual">Spiritual</option>
                        <option value="physical">Physical</option>
                        <option value="mental">Mental</option>
                        <option value="financial">Financial</option>
                        <option value="creative">Creative</option>
                        <option value="social">Social</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Priority</label>
                    <select name="priority">
                        <option value="5">5 - Critical</option>
                        <option value="4">4 - High</option>
                        <option value="3" selected>3 - Medium</option>
                        <option value="2">2 - Low</option>
                        <option value="1">1 - Minimal</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Deadline</label>
                    <input type="date" name="deadline">
                </div>
                <div class="form-group">
                    <label>Notes</label>
                    <textarea name="notes"></textarea>
                </div>
                <button type="submit" class="btn btn-primary">Add Goal</button>
            </form>
        </div>
    </div>
    
    <div id="taskModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h2>Add Task</h2>
                <button class="close-btn" onclick="closeModal('taskModal')">&times;</button>
            </div>
            <form action="/api/tasks" method="POST">
                <div class="form-group">
                    <label>Title</label>
                    <input type="text" name="title" required>
                </div>
                <div class="form-group">
                    <label>Frequency</label>
                    <select name="frequency">
                        <option value="daily">Daily</option>
                        <option value="weekly">Weekly</option>
                        <option value="monthly">Monthly</option>
                        <option value="once">Once</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Due Date</label>
                    <input type="date" name="due_date">
                </div>
                <div class="form-group">
                    <label>Notes</label>
                    <textarea name="notes"></textarea>
                </div>
                <button type="submit" class="btn btn-primary">Add Task</button>
            </form>
        </div>
    </div>
    
    <div id="projectModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h2>Add Project</h2>
                <button class="close-btn" onclick="closeModal('projectModal')">&times;</button>
            </div>
            <form action="/api/projects" method="POST">
                <div class="form-group">
                    <label>Name</label>
                    <input type="text" name="name" required>
                </div>
                <div class="form-group">
                    <label>Description</label>
                    <textarea name="description"></textarea>
                </div>
                <div class="form-group">
                    <label>Priority</label>
                    <select name="priority">
                        <option value="5">5 - Critical</option>
                        <option value="4">4 - High</option>
                        <option value="3" selected>3 - Medium</option>
                        <option value="2">2 - Low</option>
                        <option value="1">1 - Minimal</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Deadline</label>
                    <input type="date" name="deadline">
                </div>
                <button type="submit" class="btn btn-primary">Add Project</button>
            </form>
        </div>
    </div>
    
    <div id="noteModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h2>Add Note</h2>
                <button class="close-btn" onclick="closeModal('noteModal')">&times;</button>
            </div>
            <form action="/api/notes" method="POST">
                <div class="form-group">
                    <label>Title</label>
                    <input type="text" name="title" required>
                </div>
                <div class="form-group">
                    <label>Content</label>
                    <textarea name="content" required></textarea>
                </div>
                <div class="form-group">
                    <label>Tags (comma separated)</label>
                    <input type="text" name="tags">
                </div>
                <div class="form-group">
                    <label>Category</label>
                    <input type="text" name="category" value="general">
                </div>
                <button type="submit" class="btn btn-primary">Add Note</button>
            </form>
        </div>
    </div>
    
    <div id="metricModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h2>Log Metric</h2>
                <button class="close-btn" onclick="closeModal('metricModal')">&times;</button>
            </div>
            <form action="/api/metrics" method="POST">
                <div class="form-group">
                    <label>Name</label>
                    <input type="text" name="name" required>
                </div>
                <div class="form-group">
                    <label>Category</label>
                    <input type="text" name="category">
                </div>
                <div class="form-group">
                    <label>Value</label>
                    <input type="number" name="value" step="0.01" required>
                </div>
                <div class="form-group">
                    <label>Unit</label>
                    <input type="text" name="unit">
                </div>
                <div class="form-group">
                    <label>Notes</label>
                    <textarea name="notes"></textarea>
                </div>
                <button type="submit" class="btn btn-primary">Log Metric</button>
            </form>
        </div>
    </div>
    
    <script>
        function showSection(id) {{
            document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
            document.querySelectorAll('.nav button').forEach(b => b.classList.remove('active'));
            document.getElementById(id).classList.add('active');
            event.target.classList.add('active');
        }}
        function openModal(id) {{
            document.getElementById(id).classList.add('active');
        }}
        function closeModal(id) {{
            document.getElementById(id).classList.remove('active');
        }}
        document.querySelectorAll('.modal').forEach(m => {{
            m.addEventListener('click', e => {{
                if (e.target === m) closeModal(m.id);
            }});
        }});
    </script>
</body>
</html>"""

class Handler(BaseHTTPRequestHandler):
    db = RexDeusDB()
    
    def log_message(self, format, *args):
        pass
    
    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_dashboard()
        elif self.path.startswith('/api/'):
            self.handle_api_get()
        else:
            self.send_error(404)
    
    def do_POST(self):
        if self.path.startswith('/api/'):
            self.handle_api_post()
        else:
            self.send_error(404)
    
    def send_dashboard(self):
        dash = self.db.get_dashboard()
        goals = self.db.get_goals()
        tasks = self.db.get_tasks()
        habits = self.db.get_habits()
        projects = self.db.get_projects()
        notes = self.db.get_notes()
        metrics = self.db.get_metrics()
        
        # Build habit cards for dashboard
        habit_cards = ""
        for h in dash['today_habits']:
            status = "DONE" if h['done_today'] else "PENDING"
            color = "var(--success)" if h['done_today'] else "var(--warning)"
            habit_cards += f"""
                <div class="habit-card">
                    <h4>{h['name']}</h4>
                    <div class="streak" style="color:{color}">{h['current_streak']}</div>
                    <div class="streak-label">day streak</div>
                    <div style="margin-top:12px;">
                        <span class="badge badge-{status.lower()}">{status}</span>
                    </div>
                </div>
            """
        
        # Build goal items
        goal_items = ""
        for g in goals:
            badge = f"badge-p{g['priority']}"
            goal_items += f"""
                <div class="item">
                    <div class="item-info">
                        <div class="item-title">{g['title']}</div>
                        <div class="item-meta">{g['category']} | Due: {g['deadline'] or 'No deadline'}</div>
                    </div>
                    <span class="badge {badge}">P{g['priority']}</span>
                    <span class="badge badge-active">{g['status']}</span>
                </div>
            """
        
        # Build task items
        task_items = ""
        for t in tasks:
            status_badge = "badge-done" if t['status'] == 'completed' else "badge-pending"
            complete_btn = ""
            if t['status'] == 'pending':
                complete_btn = '<button class="btn btn-success" onclick="fetch(\'/api/tasks/complete?id=' + str(t['id']) + '\').then(()=>location.reload())">Complete</button>'
            task_items += f"""
                <div class="item">
                    <div class="item-info">
                        <div class="item-title">{t['title']}</div>
                        <div class="item-meta">{t['frequency']} | Due: {t['due_date'] or 'No date'}</div>
                    </div>
                    <span class="badge {status_badge}">{t['status']}</span>
                    {complete_btn}
                </div>
            """
        
        # Build habit tracker cards
        habit_tracker_cards = ""
        for h in habits:
            habit_tracker_cards += f"""
                <div class="habit-card">
                    <h4>{h['name']}</h4>
                    <div class="streak">{h['current_streak']}</div>
                    <div class="streak-label">current streak</div>
                    <div style="margin-top:8px; color:var(--text-dim); font-size:0.85rem;">
                        Best: {h['best_streak']} | Total: {h['total_completions']}
                    </div>
                    <button class="btn btn-success" style="margin-top:12px;" onclick="fetch('/api/habits/log?id={h['id']}').then(()=>location.reload())">Log Today</button>
                </div>
            """
        
        # Build project items
        project_items = ""
        for p in projects:
            bar = "█" * (p['progress_percent'] // 10) + "░" * (10 - p['progress_percent'] // 10)
            project_items += f"""
                <div class="item">
                    <div class="item-info">
                        <div class="item-title">{p['name']}</div>
                        <div class="item-meta">{p['status']} | Due: {p['deadline'] or 'No deadline'}</div>
                    </div>
                    <div style="display:flex; align-items:center; gap:12px;">
                        <div class="progress-bar">
                            <div class="progress-fill" style="width:{p['progress_percent']}%"></div>
                        </div>
                        <span>{p['progress_percent']}%</span>
                    </div>
                </div>
            """
        
        # Build note items
        note_items = ""
        for n in notes:
            note_items += f"""
                <div class="item">
                    <div class="item-info">
                        <div class="item-title">{n['title']}</div>
                        <div class="item-meta">[{n['category']}] {n['tags']}</div>
                    </div>
                </div>
            """
        
        # Build metric items
        metric_items = ""
        for m in metrics:
            metric_items += f"""
                <div class="item">
                    <div class="item-info">
                        <div class="item-title">{m['name']}</div>
                        <div class="item-meta">{m['date']} | {m['category']}</div>
                    </div>
                    <span class="badge badge-p3">{m['value']} {m['unit']}</span>
                </div>
            """
        
        # Build calendar
        now = datetime.now()
        month_year = now.strftime("%B %Y").upper()
        import calendar
        cal = calendar.monthcalendar(now.year, now.month)
        calendar_days = ""
        for week in cal:
            for day in week:
                if day == 0:
                    calendar_days += '<div class="calendar-day other"></div>'
                elif day == now.day:
                    calendar_days += f'<div class="calendar-day today">{day}</div>'
                else:
                    calendar_days += f'<div class="calendar-day">{day}</div>'
        
        html = HTML_TEMPLATE.format(
            date=dash['date'],
            goals_active=dash['goals_active'],
            tasks_pending=dash['tasks_pending'],
            tasks_today=dash['tasks_today'],
            habits_active=dash['habits_active'],
            projects_active=dash['projects_active'],
            notes_total=dash['notes_total'],
            habit_cards=habit_cards,
            goal_items=goal_items,
            task_items=task_items,
            habit_tracker_cards=habit_tracker_cards,
            project_items=project_items,
            note_items=note_items,
            metric_items=metric_items,
            month_year=month_year,
            calendar_days=calendar_days
        )
        
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def handle_api_get(self):
        if self.path.startswith('/api/tasks/complete'):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            task_id = query.get('id', [None])[0]
            if task_id:
                self.db.complete_task(int(task_id))
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok": true}')
        elif self.path.startswith('/api/habits/log'):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            habit_id = query.get('id', [None])[0]
            if habit_id:
                self.db.log_habit(int(habit_id))
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok": true}')
        else:
            self.send_error(404)
    
    def handle_api_post(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length).decode()
        params = urllib.parse.parse_qs(post_data)
        
        if self.path == '/api/goals':
            self.db.add_goal(
                params.get('title', [''])[0],
                params.get('category', ['general'])[0],
                int(params.get('priority', ['3'])[0]),
                params.get('deadline', [''])[0] or None,
                params.get('notes', [''])[0]
            )
        elif self.path == '/api/tasks':
            self.db.add_task(
                params.get('title', [''])[0],
                params.get('frequency', ['daily'])[0],
                params.get('due_date', [''])[0] or None,
                params.get('notes', [''])[0]
            )
        elif self.path == '/api/projects':
            self.db.add_project(
                params.get('name', [''])[0],
                params.get('description', [''])[0],
                int(params.get('priority', ['3'])[0]),
                params.get('deadline', [''])[0] or None
            )
        elif self.path == '/api/notes':
            self.db.add_note(
                params.get('title', [''])[0],
                params.get('content', [''])[0],
                params.get('tags', [''])[0],
                params.get('category', ['general'])[0]
            )
        elif self.path == '/api/metrics':
            self.db.add_metric(
                params.get('name', [''])[0],
                params.get('category', [''])[0],
                float(params.get('value', ['0'])[0]),
                params.get('unit', [''])[0],
                params.get('notes', [''])[0]
            )
        
        self.send_response(302)
        self.send_header('Location', '/')
        self.end_headers()

def run_server(port=PORT):
    server = HTTPServer(('127.0.0.1', port), Handler)
    print(f"Rex Deus Command Center running at http://127.0.0.1:{port}")
    server.serve_forever()

if __name__ == '__main__':
    run_server()
