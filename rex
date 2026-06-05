#!/bin/bash
# Rex Deus Command Center Launcher
# Usage: rex [dashboard|goals|tasks|habits|projects|notes|metrics|calendar|help]

cd ~/command-center || exit 1

if [ $# -eq 0 ]; then
    python3 ~/command-center/rex_deus.py
    exit 0
fi

CMD="$1"
DB="$HOME/command-center/data/rex_deus.db"

case "$CMD" in
    dashboard|dash|d)
        sqlite3 "$DB" "SELECT 'GOALS: ' || COUNT(*) FROM goals WHERE status='active';"
        sqlite3 "$DB" "SELECT 'TASKS PENDING: ' || COUNT(*) FROM tasks WHERE status='pending';"
        sqlite3 "$DB" "SELECT 'TASKS TODAY: ' || COUNT(*) FROM tasks WHERE due_date=date('now') AND status='pending';"
        sqlite3 "$DB" "SELECT 'HABITS: ' || COUNT(*) FROM habits WHERE active=1;"
        sqlite3 "$DB" "SELECT 'PROJECTS: ' || COUNT(*) FROM projects WHERE status IN ('planning','active');"
        sqlite3 "$DB" "SELECT 'NOTES: ' || COUNT(*) FROM notes;"
        echo "---"
        sqlite3 "$DB" "SELECT 'HABIT CHECK:';"
        sqlite3 "$DB" "SELECT h.name, CASE WHEN hl.completed THEN 'DONE' ELSE 'PENDING' END FROM habits h LEFT JOIN habit_logs hl ON h.id=hl.habit_id AND hl.date=date('now') WHERE h.active=1;"
        ;;
    goals|g)
        shift
        if [ "$1" = "add" ]; then
            echo "Usage: rex goals add 'Title' category priority [deadline]"
        elif [ "$1" = "list" ] || [ $# -eq 0 ]; then
            sqlite3 "$DB" "SELECT id, status, priority, title, deadline FROM goals ORDER BY priority DESC;"
        else
            sqlite3 "$DB" "SELECT id, status, priority, title, deadline FROM goals ORDER BY priority DESC;"
        fi
        ;;
    tasks|t)
        shift
        if [ "$1" = "list" ] || [ $# -eq 0 ]; then
            sqlite3 "$DB" "SELECT id, status, frequency, title, due_date FROM tasks WHERE status='pending' ORDER BY due_date;"
        elif [ "$1" = "done" ]; then
            sqlite3 "$DB" "UPDATE tasks SET status='completed', completed_at=CURRENT_TIMESTAMP WHERE id=$2;"
            echo "Task $2 completed."
        fi
        ;;
    habits|h)
        shift
        if [ "$1" = "list" ] || [ $# -eq 0 ]; then
            sqlite3 "$DB" "SELECT id, name, current_streak, best_streak, total_completions FROM habits WHERE active=1;"
        elif [ "$1" = "log" ]; then
            sqlite3 "$DB" "INSERT OR REPLACE INTO habit_logs (habit_id, date, completed) VALUES ($2, date('now'), 1);"
            sqlite3 "$DB" "UPDATE habits SET total_completions=total_completions+1, last_completed=date('now'), current_streak=CASE WHEN last_completed=date('now','-1 day') THEN current_streak+1 ELSE 1 END, best_streak=CASE WHEN current_streak+1>best_streak THEN current_streak+1 ELSE best_streak END WHERE id=$2;"
            echo "Habit $2 logged for today."
        fi
        ;;
    projects|p)
        shift
        if [ "$1" = "list" ] || [ $# -eq 0 ]; then
            sqlite3 "$DB" "SELECT id, name, status, progress_percent, deadline FROM projects ORDER BY priority DESC;"
        fi
        ;;
    notes|n)
        shift
        if [ "$1" = "list" ] || [ $# -eq 0 ]; then
            sqlite3 "$DB" "SELECT id, category, title, created_at FROM notes ORDER BY updated_at DESC LIMIT 20;"
        fi
        ;;
    metrics|m)
        shift
        if [ "$1" = "list" ] || [ $# -eq 0 ]; then
            sqlite3 "$DB" "SELECT date, name, value, unit FROM metrics ORDER BY date DESC LIMIT 20;"
        fi
        ;;
    calendar|cal|c)
        ncal -m
        ;;
    help|--help|-h)
        echo "Rex Deus Command Center"
        echo ""
        echo "Usage: rex [command]"
        echo ""
        echo "Commands:"
        echo "  dashboard, dash, d     - Quick stats overview"
        echo "  goals, g               - List goals"
        echo "  tasks, t               - List pending tasks"
        echo "  habits, h              - List habits"
        echo "  projects, p            - List projects"
        echo "  notes, n               - List notes"
        echo "  metrics, m             - List recent metrics"
        echo "  calendar, cal, c       - Show calendar"
        echo "  help                   - This help"
        echo ""
        echo "Interactive mode: just run 'rex' with no args"
        ;;
    *)
        echo "Unknown command: $CMD"
        echo "Run 'rex help' for usage"
        exit 1
        ;;
esac
