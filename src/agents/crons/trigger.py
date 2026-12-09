from __future__ import annotations
import re
from typing import Tuple, Dict, Any


def parse_schedule_trigger(task: dict) -> Tuple[str, Dict[str, Any]]:
    """
    Parse a task dict into APScheduler trigger type and kwargs.
    Supports:
      - schedule_kind == 'interval' or string like 'every 30m', '2h'
      - schedule_kind == 'once' or timestamp
      - 5-part standard cron expression
    """
    schedule_kind = task.get('schedule_kind') or 'cron'
    cron_expr = str(task.get('cron_expression') or '').strip()
    
    # 1. Explicit interval
    if schedule_kind == 'interval':
        mins = task.get('schedule_interval_minutes') or 5
        return 'interval', {'minutes': int(mins)}
        
    # 2. Explicit once
    if schedule_kind == 'once':
        run_at = task.get('schedule_run_at')
        if run_at:
            return 'date', {'run_date': run_at}
            
    # 3. Natural schedule strings in cron_expression
    lower_expr = cron_expr.lower()
    if lower_expr.startswith("every "):
        dur_str = lower_expr[6:].strip()
        m = re.match(r'^(\d+)\s*(m|min|mins|minute|minutes|h|hr|hrs|hour|hours|d|day|days)$', dur_str)
        if m:
            val, unit = int(m.group(1)), m.group(2)[0]
            mult = {'m': 1, 'h': 60, 'd': 1440}
            return 'interval', {'minutes': val * mult[unit]}
            
    # 4. Standard 5-field cron
    from src.api.tools import parse_cron
    trigger_kwargs = parse_cron(cron_expr)
    return 'cron', trigger_kwargs
