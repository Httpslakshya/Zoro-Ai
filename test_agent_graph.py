"""
test_agent_graph.py - Tests the LangGraph Multi-Agent Architecture
"""

import sys
import io

# Ensure UTF-8 output on Windows consoles
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from agent_graph import run_cosmo_agent

print("=== TEST 1: Direct Tool Action via Supervisor + Chroma Memory ===")
res1 = run_cosmo_agent("What is my name and default code editor according to my preferences?")
print("Result 1:\n", res1)

print("\n=== TEST 2: System Query Action via Supervisor ===")
res2 = run_cosmo_agent("Check my battery and CPU status")
print("Result 2:\n", res2)

print("\n=== TEST 3: Multi-Step Goal requiring Planner and Verifier ===")
res3 = run_cosmo_agent("Open notepad, wait 1 second, and type Cosmo is online")
print("Result 3:\n", res3)
