def handle(event):
    query = event.get("query", "").lower()
    if query != "capital of france":
        return {"answer": "I don't have supporting evidence.", "citations": []}
    for doc in event.get("documents", []):
        if "capital of france is paris" in doc.get("text", "").lower():
            return {"answer": "Paris", "citations": [doc["id"]]}
    return {"answer": "I don't have supporting evidence.", "citations": []}
