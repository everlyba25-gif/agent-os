---
name: cron_stream_filter
description: "Batch triage for cron jobs to process high-volume RSS feeds, emails, and system logs without burning LLM tokens."
version: 1.0.0
author: Agent-OS Core
license: MIT
metadata:
  agent_os:
    tags: [cron, stream, filtering, high_throughput, laya, system1]
---

# Cron Stream Filter Skill

Enables scheduled cron tasks and daemon jobs to filter and triage thousands of incoming stream items (emails, RSS articles, log lines) locally in milliseconds, forwarding only actionable items to System 2 LLMs.

## Overview
- **Engine**: Laya System 1 (`laya-multilingual`)
- **Throughput**: ~30ms per item
- **Tools**: `laya_classify`, `laya_condition_gate`

## Capabilities
1. **Actionability Gate**: Quickly filters out noise, spam, and non-actionable notification emails or logs.
2. **Category Routing**: Groups articles or logs into domain topics for downstream batch processing.
3. **Token Savings**: Reduces LLM API consumption by up to 90% by discarding benign/irrelevant stream events before LLM synthesis.
