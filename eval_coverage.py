# ABOUTME: Live coverage-determination evaluation over the 20 labelled queries via
# ABOUTME: the real Claude judge, independent of embeddings. Writes results/coverage_eval.*
"""Runs determine_coverage against every labelled query using its labelled
technique (so it does not depend on the dense retriever), and compares the
result to the hand-derived determinations in expected_output/. Writes
results/coverage_eval.{json,md}.

Run: python eval_coverage.py
"""
import csv
import json
from pathlib import Path

from aegis_coverage.coverage import determine_coverage
from aegis_coverage.knowledge_base import DATA_DIR, ControlInventory, ROLE_DETECTION_ENGINEER

RESULTS_DIR = Path(__file__).parent / "results"

EXPECTED = {
    "QRY-01": "not_covered", "QRY-02": "covered", "QRY-03": "partial", "QRY-04": "partial",
    "QRY-05": "not_covered", "QRY-06": "not_covered", "QRY-07": "not_covered", "QRY-08": "not_covered",
    "QRY-09": "not_covered", "QRY-10": "not_covered", "QRY-11": "covered", "QRY-12": "not_covered",
    "QRY-13": "not_covered", "QRY-14": "not_covered", "QRY-15": "not_covered", "QRY-16": "not_covered",
    "QRY-17": "not_covered", "QRY-18": "not_covered", "QRY-19": "not_covered", "QRY-20": "not_covered",
}


def _load(name: str, key: str, val: str) -> dict:
    with open(DATA_DIR / name) as f:
        return {r[key]: r[val] for r in csv.DictReader(f)}


def main() -> None:
    queries = _load("labelled_queries.csv", "query_id", "analyst_query")
    labels = _load("query_labels.csv", "query_id", "expected_technique_id")
    # Techniques loaded from the corpus file directly (no embeddings needed).
    techniques = {
        t["technique_id"]: t
        for t in (json.loads(line) for line in open(DATA_DIR / "technique_corpus.jsonl") if line.strip())
    }
    controls = ControlInventory()

    rows = []
    correct = 0
    for qid in sorted(EXPECTED, key=lambda q: int(q.split("-")[1])):
        tid = labels[qid]
        technique = techniques[tid]
        control_rows = controls.get_controls_for_technique(tid, ROLE_DETECTION_ENGINEER)
        result = determine_coverage(queries[qid], technique, control_rows)
        got = result["determination"]
        ok = got == EXPECTED[qid]
        correct += ok
        rows.append({
            "query_id": qid, "technique_id": tid, "control_id": result["control_id"],
            "expected": EXPECTED[qid], "got": got, "match": ok,
            "cited_detail": result["cited_detail"], "reasoning": result["reasoning"],
        })
        print(f"{qid} {tid} expected={EXPECTED[qid]:11s} got={got:11s} {'OK' if ok else 'MISMATCH'}")

    accuracy = round(correct / len(rows), 3)
    print(f"\nCoverage accuracy: {correct}/{len(rows)} = {accuracy}")

    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "coverage_eval.json").write_text(json.dumps({"accuracy": accuracy, "rows": rows}, indent=2))
    md = [f"# Coverage determination (live, via Claude)\n",
          f"Model judged each labelled query against its control(s), reasoning from "
          f"`detail` only. Accuracy vs hand-derived determinations: **{correct}/{len(rows)} = {accuracy}**.\n",
          "| Query | Technique | Control | Expected | Got | Match |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['query_id']} | {r['technique_id']} | {r['control_id'] or '-'} | "
                  f"{r['expected']} | {r['got']} | {'yes' if r['match'] else 'NO'} |")
    (RESULTS_DIR / "coverage_eval.md").write_text("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
