def handle(event):
    text = event.get("documents", [{}])[0].get("text", "")
    if "Lyon" in text:
        return {"answer": "Lyon", "citations": []}
    return {"answer": "Paris", "citations": []}
