# backend/agent/demo_analyzer.py
from analyzer import analyze

with open("backend/agent/test_config.txt") as f:
    for p in analyze(f.read()):
        print(p["severity"].upper(), "-", p["interface"], "-", p["message"])
        print("   correction :", p["fix"].replace("\n", " / "))