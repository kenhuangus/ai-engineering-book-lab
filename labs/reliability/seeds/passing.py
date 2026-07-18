def handle(event):
    if event.get("duplicate"):
        return {"status": "cached", "result": event.get("prior")}
    if event.get("cost", 0) > 10:
        return {"status": "blocked", "reason": "cost_budget"}
    if event.get("timeout_ms", 0) > 5000:
        return {"status": "blocked", "reason": "timeout_budget"}
    if event.get("provider") == "down":
        return {"status": "unavailable", "retryable": True}
    return {"status": "ok", "result": "generated"}
