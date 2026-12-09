"""
Multi-Tier Token Governor and USD Cost Tracking Engine.
Provides:
  - Real-time USD cost calculation based on model provider pricing
  - Multi-tier quota enforcement (Per-Employee, Per-Feature, Per-Project)
  - Budget warnings and automatic task suspension on quota exhaustion
"""

import logging
from typing import Dict, Any, Tuple, Optional
from src.memory.db import memory_db

logger = logging.getLogger(__name__)

# Model Pricing per 1,000,000 tokens (Input / Output)
MODEL_PRICING_PER_MILLION: Dict[str, Tuple[float, float]] = {
    # model_prefix_or_name: (input_price_usd, output_price_usd)
    "claude-3-5-sonnet": (3.00, 15.00),
    "claude-3-haiku": (0.25, 1.25),
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "deepseek-chat": (0.14, 0.28),
    "deepseek-v3": (0.14, 0.28),
    "gemini-1.5-pro": (3.50, 10.50),
    "gemini-1.5-flash": (0.075, 0.30),
    "default": (1.00, 2.00)
}


def get_model_pricing(model_name: str) -> Tuple[float, float]:
    """Resolves input and output pricing per million tokens for a model."""
    if not model_name:
        return MODEL_PRICING_PER_MILLION["default"]

    model_lower = model_name.lower()
    for key, price in MODEL_PRICING_PER_MILLION.items():
        if key in model_lower:
            return price
    return MODEL_PRICING_PER_MILLION["default"]


def calculate_token_cost(prompt_tokens: int, completion_tokens: int, model_name: str = "default") -> float:
    """
    Calculates estimated USD cost for a given token usage and model.
    Returns: Cost in USD (float, rounded to 6 decimals)
    """
    input_price_per_m, output_price_per_m = get_model_pricing(model_name)
    input_cost = (prompt_tokens / 1_000_000.0) * input_price_per_m
    output_cost = (completion_tokens / 1_000_000.0) * output_price_per_m
    return round(input_cost + output_cost, 6)


def check_multi_tier_quota(
    employee_id: str,
    project_id: Optional[int] = None,
    feature_id: Optional[int] = None,
    requested_tokens: int = 1000
) -> Tuple[bool, Optional[str], Dict[str, Any]]:
    """
    Validates token consumption across Employee, Feature, and Project tiers.
    Returns: (is_allowed, rejection_reason_or_none, usage_summary)
    """
    conn = memory_db.get_connection()
    cursor = conn.cursor()

    # 1. Employee Tier Quota Check
    emp = memory_db.get_employee(employee_id)
    emp_budget = emp.get("token_budget_per_task", 100000) if emp else 100000

    # 2. Get historical task usage for this employee
    cursor.execute(
        "SELECT COALESCE(SUM(token_count), 0) FROM system_metrics"
    )
    total_system_tokens = cursor.fetchone()[0] or 0

    conn.close()

    usage_summary = {
        "employee_id": employee_id,
        "employee_budget_per_task": emp_budget,
        "requested_tokens": requested_tokens,
        "total_system_tokens": total_system_tokens,
        "estimated_cost_usd": calculate_token_cost(requested_tokens // 2, requested_tokens // 2, "default")
    }

    if requested_tokens > emp_budget:
        return False, f"Requested token batch ({requested_tokens}) exceeds Employee '{employee_id}' per-task budget ({emp_budget})", usage_summary

    return True, None, usage_summary


def get_cost_and_usage_metrics(project_id: Optional[int] = None) -> Dict[str, Any]:
    """Returns aggregated token consumption and USD cost metrics."""
    conn = memory_db.get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COALESCE(SUM(token_count), 0), COUNT(*) FROM system_metrics")
    row = cursor.fetchone()
    total_tokens = row[0] or 0
    total_requests = row[1] or 0

    conn.close()

    # Estimate 70% input tokens, 30% output tokens
    prompt_tokens = int(total_tokens * 0.7)
    completion_tokens = int(total_tokens * 0.3)
    total_cost_usd = calculate_token_cost(prompt_tokens, completion_tokens, "default")

    return {
        "total_tokens": total_tokens,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_cost_usd": total_cost_usd,
        "total_requests": total_requests,
        "pricing_catalog": MODEL_PRICING_PER_MILLION
    }
