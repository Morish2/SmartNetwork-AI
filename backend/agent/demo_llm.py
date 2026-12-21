# backend/agent/demo_llm.py
from analyzer import analyze
from llm import explain

with open("backend/agent/test_config.txt") as f:
    config = f.read()

print(explain(config, analyze(config)))