import argparse
import json
import statistics
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from backend.config import settings
from backend.main import create_app

ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_SESSIONS_PATH = ROOT_DIR / "eval" / "sample_sessions.jsonl"
WALKTHROUGH_PATH = ROOT_DIR / "eval" / "walkthrough.txt"
OUTPUT_PATH = ROOT_DIR / "eval_results.json"


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    idx = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return round(sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac, 3)


def _check_invariants(state: dict[str, Any]) -> list[str]:
    violations: list[str] = []
    if len(state.get("inventory", [])) > 5:
        violations.append("inventory_exceeds_max_5")
    health = state.get("health", 0)
    if not (0 <= health <= 100):
        violations.append(f"health_out_of_bounds:{health}")
    coins = state.get("coins", 0)
    if not (0 <= coins <= 999):
        violations.append(f"coins_out_of_bounds:{coins}")
    total_items = (
        sum(len(v) for v in state.get("room_items", {}).values())
        + len(state.get("inventory", []))
        + sum(len(v) for v in state.get("shop_stock", {}).values())
        + len(state.get("consumed_items", []))
    )
    if total_items != 12:
        violations.append(f"item_conservation_broken:{total_items}")
    return violations


def _actions_match(actual: list[dict[str, Any]], expected: list[dict[str, Any]]) -> bool:
    if len(actual) != len(expected):
        return False
    for a, e in zip(actual, expected):
        if a.get("type") != e.get("type") or a.get("valid") != e.get("valid"):
            return False
        if a.get("args", {}) != e.get("args", {}):
            return False
    return True


def _state_matches(actual_state: dict[str, Any], expected_partial: dict[str, Any]) -> bool:
    for key, exp_val in expected_partial.items():
        if key == "flags":
            actual_flags = actual_state.get("flags", {})
            for fk, fv in exp_val.items():
                if actual_flags.get(fk) != fv:
                    return False
        elif actual_state.get(key) != exp_val:
            return False
    return True


def run_evaluation(output_path: Path = OUTPUT_PATH) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "eval.db"
        app = create_app(world_path=ROOT_DIR / "world.yaml", db_path=db_path)
        client = TestClient(app)

        all_latencies_ms: list[float] = []
        total_turns = 0
        action_matches = 0
        state_matches = 0
        rule_violations = 0
        unexpected_categories: Counter[str] = Counter()

        # 1. Replay sample_sessions.jsonl
        with open(SAMPLE_SESSIONS_PATH, "r", encoding="utf-8") as f:
            sessions = [json.loads(line) for line in f if line.strip()]

        for session in sessions:
            sid = session["session_id"]
            category = session.get("category", "standard")
            new_res = client.post("/api/new", json={"session_id": sid})
            assert new_res.status_code == 200
            prev_state = new_res.json()["state"]

            for turn in session["turns"]:
                t0 = time.perf_counter()
                res = client.post("/api/turn", json={"session_id": sid, "input": turn["input"]})
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                all_latencies_ms.append(elapsed_ms)
                total_turns += 1

                if res.status_code != 200:
                    unexpected_categories[f"http_{res.status_code}"] += 1
                    continue

                body = res.json()
                actual_actions = body["actions"]
                actual_clar = body["needs_clarification"]
                actual_state = body["state"]

                if _actions_match(actual_actions, turn["expected_actions"]) and actual_clar == turn["expected_needs_clarification"]:
                    action_matches += 1
                if _state_matches(actual_state, turn.get("expected_state", {})):
                    state_matches += 1

                violations = _check_invariants(actual_state)
                if actual_clar and actual_state != prev_state:
                    violations.append("clarification_mutated_state")
                rule_violations += len(violations)

                if category == "unexpected":
                    if actual_clar:
                        unexpected_categories["clarification_requested"] += 1
                    elif any(not a["valid"] for a in actual_actions):
                        unexpected_categories["rejected_by_rule_engine"] += 1
                    else:
                        unexpected_categories["accepted"] += 1

                prev_state = actual_state

        # 2. Replay walkthrough.txt
        walkthrough_lines = [
            line.strip()
            for line in WALKTHROUGH_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        wt_sid = "eval_walkthrough"
        wt_new = client.post("/api/new", json={"session_id": wt_sid})
        assert wt_new.status_code == 200

        wt_latencies_ms: list[float] = []
        wt_state = wt_new.json()["state"]
        for line in walkthrough_lines:
            t0 = time.perf_counter()
            res = client.post("/api/turn", json={"session_id": wt_sid, "input": line})
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            wt_latencies_ms.append(elapsed_ms)
            all_latencies_ms.append(elapsed_ms)
            if res.status_code == 200:
                wt_state = res.json()["state"]
                rule_violations += len(_check_invariants(wt_state))

        early_slice = wt_latencies_ms[:20]
        late_slice = wt_latencies_ms[-20:] if len(wt_latencies_ms) >= 20 else wt_latencies_ms

        limitations = []
        if settings.mock_llm:
            limitations.append(
                "Evaluated with MOCK_LLM=1 because a local Ollama server was not running at evaluation time. "
                "Metrics reflect deterministic mock parser/narrator + rule engine behavior, not live LLM inference."
            )

        results = {
            "mode": "mock" if settings.mock_llm else "llm",
            "llm_model": settings.llm_model if not settings.mock_llm else "mock",
            "sample_sessions_count": len(sessions),
            "sample_turns_count": total_turns,
            "action_accuracy": round(action_matches / total_turns, 4) if total_turns else 0.0,
            "state_match": round(state_matches / total_turns, 4) if total_turns else 0.0,
            "rule_violations": rule_violations,
            "walkthrough_turns": len(walkthrough_lines),
            "walkthrough_won": wt_state.get("status") == "won",
            "walkthrough_final_room": wt_state.get("room"),
            "walkthrough_final_health": wt_state.get("health"),
            "walkthrough_final_coins": wt_state.get("coins"),
            "latency_p50_ms": _percentile(all_latencies_ms, 50),
            "latency_p90_ms": _percentile(all_latencies_ms, 90),
            "early_vs_late_latency_ms": {
                "early_turns_count": len(early_slice),
                "early_avg_ms": round(statistics.mean(early_slice), 3) if early_slice else 0.0,
                "early_p50_ms": _percentile(early_slice, 50),
                "late_turns_count": len(late_slice),
                "late_avg_ms": round(statistics.mean(late_slice), 3) if late_slice else 0.0,
                "late_p50_ms": _percentile(late_slice, 50),
            },
            "unexpected_inputs_summary": dict(unexpected_categories),
            "limitations": limitations,
        }

        output_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AI Game Master evaluation harness.")
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    results = run_evaluation(args.output)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
