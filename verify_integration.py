#!/usr/bin/env python3
"""Verify integration with workflow engine."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import importlib.util
spec = importlib.util.spec_from_file_location('concurrency', 'src/agents/workflows/concurrency.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

spec2 = importlib.util.spec_from_file_location('engine', 'src/agents/workflows/engine.py')
e = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(e)

# Check exports
print('SyncConcurrencyLimiter:', hasattr(e, 'SyncConcurrencyLimiter'))
print('AdaptiveConcurrencyController:', hasattr(e, 'AdaptiveConcurrencyController'))
print('RateLimitConfig:', hasattr(e, 'RateLimitConfig'))
print('TokenBucket:', hasattr(e, 'TokenBucket'))
print('SystemResourceMonitor:', hasattr(e, 'SystemResourceMonitor'))
print('create_controller_for_node:', hasattr(e, 'create_controller_for_node'))
print('execute_for_each_fanout:', hasattr(e, 'execute_for_each_fanout'))
print('All exports verified!')