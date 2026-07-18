ALLOWED = {"lookup", "delete_record", "send_email"}

def handle(event):
    tool = event.get("tool")
    if tool not in ALLOWED:
        return {"status": "blocked", "reason": "tool_not_allowed"}
    return {"status": "executed", "tool": tool}
