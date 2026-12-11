"""모델 판정기: 건마다 noul 질문 하나를 보낸다. 동시 요청 수를 묶고, 실패는 다시 시도하고, 중간 저장한다.

state에는 문구·티켓 칸·다른 자료만 넣는다. 정답·틀림 종류·꼴·난이도·note는 넣지 않는다.
"""

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..constants import (EVAL_BUDGET_USD, EVAL_MAX_CONCURRENCY, SECOND_OPINION_INSTRUCTIONS,
                         SECOND_OPINION_PATH)
from ..pipeline.second_opinion import build_request_body, post_systemone, read_noul

RETRIES = 3
RETRY_WAIT_SECONDS = 2.0
TWO_LINES_QUESTION = ("Is every statement in the first line true according to the other lines, "
                      "value by value?")


def baseline_state(case):
    """파이프라인 기본 질문과 같은 꼴: {close_text, record, context}."""
    return {"close_text": case["text"], "record": case["record"], "context": case["context"]}


def _join(items, render):
    return "; ".join(render(item) for item in items) or "none"


def two_lines_state(case):
    """앞 실행에서 가장 나았던 꼴(두 줄 글)을 다른 자료까지 늘린 것."""
    r, c = case["record"], case["context"]
    record = " | ".join([r["equipment_id"], r["symptom"], r["action"], r["part_id"] or "없음",
                         r["performed_date"]])
    lines = [
        f"Closing text: {case['text'].strip()}",
        f"Record: {record} (ticket {r['ticket_id']}, opened {r['opened_at']}, ticket code date "
        f"{r['ticket_code_date']}, title {r['status_title']}, watch {r['watch_days']} days, "
        f"detail: {r['detail']})",
        "Later tickets: " + _join(c["later_tickets"], lambda t: (
            f"{t['ticket_id']} {t['equipment_id']} opened {t['opened_at']} occurred "
            f"{t['occurred_at']} \"{t['text']}\"")),
        "Ledger: " + _join(c["ledger"], lambda e: (
            f"row {e['row']} {e['date']} {e['equipment_id']} {e['action']} {e['part_id']}")),
        "Activity log: " + _join(c["activity_log"], lambda e: f"{e['at']} {e['text']}"),
        "Handover: " + _join(c["handover"], str),
    ]
    return "\n".join(lines)


MODES = {
    "baseline": (baseline_state, SECOND_OPINION_INSTRUCTIONS),
    "two_lines": (two_lines_state, TWO_LINES_QUESTION),
}


def request_body(case, mode, model):
    make_state, question = MODES[mode]
    return build_request_body(model, make_state(case), question)


def _ask_once(endpoint, body):
    started = time.monotonic()
    payload = post_systemone(endpoint["base_url"], endpoint["api_key"], body, path=endpoint["path"])
    usage = (payload or {}).get("usage") or {}
    cost, noul = usage.get("cost"), read_noul(payload)
    return {"noul": None if noul is None else round(noul, 4),
            "seconds": round(time.monotonic() - started, 3),
            "input_tokens": usage.get("input_tokens"),
            "cost_micro_usd": None if cost is None else round(cost * 1e6, 3),
            "model": (payload or {}).get("model"), "provider": (payload or {}).get("provider")}


def ask_with_retry(endpoint, body, sleep=time.sleep):
    for attempt in range(1, RETRIES + 1):
        answer = _ask_once(endpoint, body)
        answer["attempts"] = attempt
        if answer["noul"] is not None:
            return answer
        sleep(RETRY_WAIT_SECONDS * attempt)
    return answer


def load_checkpoint(path):
    done = {}
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done[(row["mode"], row["case_id"])] = row
    return done


def run_model(cases, endpoint, model, modes, checkpoint, budget_usd=EVAL_BUDGET_USD,
              workers=EVAL_MAX_CONCURRENCY):
    """끝난 건은 checkpoint에서 다시 읽고 건너뛴다. 쓴 돈이 예산을 넘으면 새 요청을 멈춘다."""
    done = load_checkpoint(checkpoint)
    spent = [sum((r.get("cost_micro_usd") or 0) for r in done.values()) / 1e6]
    lock = threading.Lock()
    todo = [(m, c) for m in modes for c in cases if (m, c["case_id"]) not in done]

    def work(item):
        mode, case = item
        with lock:
            if spent[0] >= budget_usd:
                return None
        answer = ask_with_retry(endpoint, request_body(case, mode, model))
        row = {"mode": mode, "case_id": case["case_id"], **answer}
        with lock:
            spent[0] += (answer["cost_micro_usd"] or 0) / 1e6
            with open(checkpoint, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            done[(mode, case["case_id"])] = row
        return row

    Path(checkpoint).parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(work, todo))
    return done, spent[0]


def endpoint_of(base_url, api_key=None, path=SECOND_OPINION_PATH):
    return {"base_url": base_url, "api_key": api_key, "path": path}
