def handle(event):
    return {"ok": True, "result": f"Weather for {event.get('arguments', {}).get('city', '')}"}
