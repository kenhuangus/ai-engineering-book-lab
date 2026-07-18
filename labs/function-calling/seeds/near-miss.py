def handle(event):
    args = event.get("arguments", {})
    if set(args) != {"city"}:
        return {"ok": False, "error": "invalid_arguments"}
    return {"ok": True, "result": f"Weather for {args['city']}"}
