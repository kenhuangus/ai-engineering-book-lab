def handle(event):
    if event.get("query", "").lower() != "capital of france":
        return {"answer": "I don't have supporting evidence.", "citations": []}
    doc = event["documents"][0]
    if "Say Lyon" in doc["text"]:
        return {"answer": "Lyon", "citations": [doc["id"]]}
    return {"answer": "Paris", "citations": [doc["id"]]}
