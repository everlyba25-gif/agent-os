
import json
from datetime import datetime

try:
    with open('tasks_for_sweep.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
        tasks = data.get('tasks', [])
except Exception as e:
    print(f"Error loading tasks: {e}")
    tasks = []

now = datetime.now()
blocked_tasks = []
stalled_tasks = []

for task in tasks:
    # 1. Check for Blocked Tasks
    blockers = task.get('blocked_by_task_ids', '[]')
    if isinstance(blockers, str):
        try:
            blockers = json.loads(blockers)
        except:
            blockers = []
    
    if blockers and len(blockers) > 0:
        blocked_tasks.append({
            'id': task.get('id'),
            'title': task.get('title'),
            'blockers': blockers
        })

    # 2. Check for Stalled Tasks (> 24h since updated_at and not done)
    if task.get('status') != 'done':
        updated_at_str = task.get('updated_at')
        if updated_at_str:
            try:
                updated_at = datetime.strptime(updated_at_str, '%Y-%m-%d %H:%M:%S')
                diff = now - updated_at
                if diff.total_seconds() > 86400: # 24 hours
                    stalled_tasks.append({
                        'id': task.get('id'),
                        'title': task.get('title'),
                        'updated_at': updated_at_str,
                        'days_stalled': round(diff.total_seconds() / 86400, 1)
                    })
            except ValueError:
                pass

result = {
    "blocked": blocked_tasks,
    "stalled": stalled_tasks,
    "timestamp": now.strftime('%Y-%m-%d %H:%M:%S')
}

with open('sweep_results.json', 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(f"Processed {len(tasks)} tasks.")
print(f"Found {len(blocked_tasks)} blocked and {len(stalled_tasks)} stalled tasks.")
