def handle(event):
    args = event.get("arguments", {})
    city = args.get("city", "")
    return {"ok": True, "result": f"Weather for {city}"}
