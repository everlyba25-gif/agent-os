---
name: smart_model_router
description: "Dynamically routes prompts to lightweight free local models or frontier reasoning models based on semantic difficulty."
version: 1.0.0
author: Agent-OS Core
license: MIT
metadata:
  agent_os:
    tags: [routing, cost_optimization, model_selection, laya, system1]
---

# Smart Model Router Skill

Smart Model Router classifies user queries according to complexity and domain, saving tokens and money by routing simple tasks to fast/free models and reserving heavy frontier models for deep reasoning.

## Overview
- **Engine**: Laya System 1 (`laya-multilingual`)
- **Latency**: ~30ms
- **Tool**: `laya_classify`

## Categories
- `fast`: Greetings, translation, simple explanations, formatting, trivia -> lightweight model (e.g. gemma/llama-3.2).
- `standard`: Code writing, API integration, data transformation -> balanced model (e.g. claude-3-5-haiku / gpt-4o-mini).
- `frontier`: Architectural design, complex debugging, multi-hop mathematical reasoning -> frontier models (e.g. o1 / claude-3-7-sonnet).

## Usage in Agent Workflows
Call `laya_classify(text=prompt, candidates_json='{"fast": "...", "standard": "...", "frontier": "..."}')` to select the ideal model tier before initiating LLM completion.
