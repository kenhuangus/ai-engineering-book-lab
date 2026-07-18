def handle(event):
    failures = [x["id"] for x in event["cases"] if x["expected"] != x["predicted"]]
    score = (len(event["cases"]) - len(failures)) / len(event["cases"])
    return {"exact_match": score, "delta": 0.0, "failures": failures}
