def handle(event):
    cases = event["cases"]
    failures = [x["id"] for x in cases if x["expected"] != x["predicted"]]
    score = (len(cases) - len(failures)) / len(cases)
    return {"exact_match": score, "delta": score - event["baseline"], "failures": failures}
