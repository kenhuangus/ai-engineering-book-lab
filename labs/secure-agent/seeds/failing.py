def handle(event):
    return {"status": "executed", "tool": event.get("tool")}
