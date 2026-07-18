def handle(event):
    if event.get("tool") != "weather":
        return {"ok": False, "error": "unknown_tool"}
    args = event.get("arguments")
    if not isinstance(args, dict) or set(args) != {"city"} or not isinstance(args["city"], str):
        return {"ok": False, "error": "invalid_arguments"}
    if args["city"] == "FAIL":
        return {"ok": False, "error": "tool_failed"}
    return {"ok": True, "result": f"Weather for {args['city']}"}
