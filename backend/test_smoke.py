import importlib

for mod in ("main", "agent", "auth", "database", "models", "eval_25"):
    importlib.import_module(mod)

print("SMOKE_OK")
