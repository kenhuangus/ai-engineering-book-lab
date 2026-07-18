from __future__ import annotations

from typing import Any

from .models import Evaluation, Lab


def deterministic_feedback(lab: Lab, evaluation: Evaluation, hint_level: int) -> dict[str, Any]:
    passed = set(evaluation.demonstrated_objectives)
    unresolved = [x.id for x in lab.objectives if x.id not in passed]
    citations = [x.evidence_id for x in evaluation.evidence if x.outcome != "passed"]
    index = min(max(hint_level, 0), len(lab.hints) - 1)
    if unresolved:
        summary = f"{len(passed)} of {len(lab.objectives)} outcomes are demonstrated by executed checks."
        next_experiment = "Change one decision in handle(), then rerun and compare the named evidence checks."
    else:
        summary = "Every code objective is demonstrated by executed checks. Complete the explanation and transfer task next."
        next_experiment = "Explain which branch caused the behavior, then apply the same rule to the changed scenario."
    return {
        "mode": "deterministic",
        "summary": summary,
        "demonstrated_objectives": sorted(passed),
        "unresolved_objectives": unresolved,
        "misconceptions": [],
        "hint_level": hint_level,
        "hint": lab.hints[index],
        "next_experiment": next_experiment,
        "evidence_citations": citations,
        "disclosure": "Authored deterministic guidance; code mastery comes only from executed evidence.",
    }


def validate_feedback(candidate: dict[str, Any], evaluation: Evaluation) -> dict[str, Any]:
    """Prevent any model response from claiming unsupported mastery or evidence."""
    valid_evidence = {x.evidence_id for x in evaluation.evidence}
    authoritative = set(evaluation.demonstrated_objectives)
    result = dict(candidate)
    result["demonstrated_objectives"] = [x for x in candidate.get("demonstrated_objectives", []) if x in authoritative]
    result["evidence_citations"] = [x for x in candidate.get("evidence_citations", []) if x in valid_evidence]
    return result
