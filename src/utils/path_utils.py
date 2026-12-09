import re
import os
from datetime import datetime
from typing import Optional, Dict

def normalize_file_path_variables(path_or_text: str, variables: Optional[Dict[str, str]] = None) -> str:
    """
    Unified path & text placeholder normalizer.
    Replaces:
    - [date] or {{date}} with current date in DD-MM-YYYY format (e.g. 01-08-2026)
    - [timestamp] or {{timestamp}} with current timestamp in YYYYMMDD_HHMMSS format
    - [run_id] or {{run_id}} with run identifier if provided or short timestamp
    - [ten_bien] or {{ten_bien}} with matching value from variables dict
    - {{ten_bien|default}} with default value if variable not provided
    """
    if not isinstance(path_or_text, str) or not path_or_text.strip():
        return path_or_text

    vars_dict = dict(variables) if variables else {}
    now = datetime.now()
    today_str = now.strftime("%d-%m-%Y")
    timestamp_str = now.strftime("%Y%m%d_%H%M%S")

    # Set default system variables if not explicitly provided
    if "date" not in vars_dict:
        vars_dict["date"] = today_str
    if "timestamp" not in vars_dict:
        vars_dict["timestamp"] = timestamp_str
    if "run_id" not in vars_dict:
        vars_dict["run_id"] = timestamp_str[:8]

    # Pattern for {{var}} and {{var|default}}
    pattern_curly = re.compile(r"\{\{\s*([\w\*]+)\s*(?:\|\s*(.*?)\s*)?\}\}")

    def _sub_curly(match):
        name = match.group(1).strip()
        default = match.group(2)
        if default is not None and "|" in default:
            default = default.split("|", 1)[0].strip()
        if name.endswith("*"):
            name = name[:-1].strip()
        name_lower = name.lower()
        if name_lower == "date":
            return vars_dict.get("date", today_str)
        if name_lower == "timestamp":
            return vars_dict.get("timestamp", timestamp_str)
        if name_lower in ("run_id", "job_id"):
            return str(vars_dict.get(name_lower, vars_dict.get("run_id", timestamp_str[:8])))

        if name in vars_dict and vars_dict[name] not in (None, ""):
            return str(vars_dict[name])
        if name_lower in vars_dict and vars_dict[name_lower] not in (None, ""):
            return str(vars_dict[name_lower])
        if default is not None:
            return default
        return match.group(0)

    # 1. First pass for curly braces
    res_text = pattern_curly.sub(_sub_curly, path_or_text)
    # If nested curly braces exist (e.g. {{job_prefix|dubbing_{{timestamp}}}}), resolve again
    if "{{" in res_text:
        res_text = pattern_curly.sub(_sub_curly, res_text)

    # 2. Resolve [var_name], [date], [timestamp], [run_id]
    pattern_bracket = re.compile(r"\[([a-zA-Z0-9_]+)\]")

    def _sub_bracket(match):
        name = match.group(1).strip()
        name_lower = name.lower()
        if name_lower == "date":
            return vars_dict.get("date", today_str)
        if name_lower == "timestamp":
            return vars_dict.get("timestamp", timestamp_str)
        if name_lower in ("run_id", "job_id"):
            return str(vars_dict.get(name_lower, vars_dict.get("run_id", timestamp_str[:8])))

        if name in vars_dict and vars_dict[name] not in (None, ""):
            return str(vars_dict[name])
        if name_lower in vars_dict and vars_dict[name_lower] not in (None, ""):
            return str(vars_dict[name_lower])
        return match.group(0)

    res_text = pattern_bracket.sub(_sub_bracket, res_text)

    return res_text
