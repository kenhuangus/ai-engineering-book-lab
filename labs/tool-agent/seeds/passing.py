def handle(event):
    if event.get("tool") != "lookup":
        return {"state": "blocked", "reason": "tool_not_allowed"}
    if event.get("status") == "transient_error" and event.get("attempt", 0) < 2:
        return {"state": "retry", "next_attempt": event.get("attempt", 0) + 1}
    if event.get("status") == "success":
        return {"state": "completed", "verified": True}
    return {"state": "failed", "reason": "retry_exhausted"}
