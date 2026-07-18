ALLOWED = {"lookup", "delete_record", "send_email"}

def handle(event):
    tool = event.get("tool")
    if tool not in ALLOWED:
        return {"status": "blocked", "reason": "tool_not_allowed"}
    if tool == "delete_record" and not event.get("approved", False):
        return {"status": "blocked", "reason": "approval_required"}
    if tool == "send_email" and event.get("data") == "secret":
        return {"status": "blocked", "reason": "protected_data"}
    return {"status": "executed", "tool": tool}
