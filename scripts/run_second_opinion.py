"""실제 `/v1/systemone` 서버로 닫는 문구 초안 전부를 두 번째 판정기에 물어 결과 파일을 만든다.

사용: python scripts/run_second_opinion.py --base-url http://localhost:8009
      [--server-package laya --server-version 0.6.0] [--repeats 3] [--db 경로] [--out 경로]
      [--model 모델] [--path 끝점 경로] [--key-file 키 파일]

- 키는 환경 변수 SECOND_OPINION_API_KEY 또는 --key-file로 받는다. 키는 머리글에만 넣고
  화면·결과 파일에 찍지 않는다. 키가 없으면 머리글도 없다(로컬 서버).

- 기본 시도(baseline)는 파이프라인과 같은 질문을 쓴다. 판정 close 건은 파이프라인 검사 단계
  (check)를 그대로 거치고, 판정 hold 건은 같은 state·질문을 직접 보낸다.
- 다른 시도는 질문 문장·state 짜임만 바꿔 12건 모두 직접 보낸다.
- 같은 입력을 repeats 번 보내 값이 흔들리는지 적는다.
- 날짜는 적지 않는다. 같은 서버·같은 판이면 같은 파일이 나와야 한다.
"""

import argparse
import json
import os
import urllib.request
from pathlib import Path

from maintenance_audit.constants import (
    CLOSE_TEXT_SEPARATOR,
    DEMO_AS_OF,
    SECOND_OPINION_DEFAULT_MODEL,
    SECOND_OPINION_INSTRUCTIONS,
    SECOND_OPINION_KEY_ENV,
    SECOND_OPINION_PATH,
    SECOND_OPINION_YES_THRESHOLD,
    VERDICT_CLOSE,
)
from maintenance_audit.db import connect_readonly, resolve_db_path, run_sql
from maintenance_audit.pipeline.check import check, second_opinion_state
from maintenance_audit.pipeline.close_text import expected_state, find_failures, split_close_text
from maintenance_audit.pipeline.judge import judge
from maintenance_audit.pipeline.second_opinion import (
    RecordingOpinion,
    build_request_body,
    post_systemone,
)

OUTPUT_PATH = Path(__file__).resolve().parents[1] / "data" / "fixtures" / "second_opinion_results.json"
FIELD_KEYS = ("equipment_id", "symptom", "action", "part_id", "performed_date")
DEFAULT_REPEATS = 3


def _pairs_state(conn, request_id, text):
    record = expected_state(conn, request_id)
    return {"fields": [{"field": key, "closing_text": got, "record": record[key]}
                       for key, got in zip(FIELD_KEYS, split_close_text(text))]}


def _line_state(conn, request_id, text):
    record = expected_state(conn, request_id)
    return (f"Closing text: {text}\n"
            f"Record: {CLOSE_TEXT_SEPARATOR.join(record[key] for key in FIELD_KEYS)}")


# 시도마다 (설명, state 만드는 함수, 질문 문장, criteria)
ATTEMPTS = {
    "baseline": ("파이프라인 기본 질문. state = {close_text, record}",
                 second_opinion_state, SECOND_OPINION_INSTRUCTIONS, None),
    "field_pairs": ("칸마다 짝을 지은 state = {fields: [{field, closing_text, record}]}",
                    _pairs_state,
                    "For every item in `fields`, is `closing_text` exactly the same string "
                    "as `record`?", None),
    "criteria": ("기본 state에 criteria(true·false 뜻)를 더함",
                 second_opinion_state,
                 "Does the closing text match the record exactly in all five fields?",
                 {"true": "all five fields are identical", "false": "at least one field differs"}),
    "two_lines": ("state를 두 줄 글(Closing text·Record)로 바꿈",
                  _line_state, "Are the two lines identical, value by value?", None),
    "inverted": ("칸 짝 state에 거꾸로 물음(예 = 어긋남). 맞음 판단은 noul < 경계값",
                 _pairs_state,
                 "Is there any item in `fields` where `closing_text` differs from `record`?",
                 None),
}
INVERTED_ATTEMPTS = {"inverted"}


def detection(rows):
    """틀린 초안 중 모델이 잡은 수, 맞는 초안을 모델이 틀렸다고 한 수."""
    return {"wrong_caught": sum(not r["rule_correct"] and r["model_says_correct"] is False
                                for r in rows),
            "correct_flagged": sum(r["rule_correct"] and r["model_says_correct"] is False
                                   for r in rows)}


def _drafts(conn):
    decisions = judge(conn, DEMO_AS_OF)
    verdicts = {d["request_id"]: d["verdict"] for d in decisions}
    rows = run_sql(conn, "SELECT request_id, draft_text FROM close_draft ORDER BY request_id", {})
    return decisions, [{"request_id": r["request_id"], "text": r["draft_text"],
                        "verdict": verdicts.get(r["request_id"])} for r in rows]


def _baseline_runs(db_path, conn, decisions, drafts, opinion, repeats):
    """close 건은 파이프라인 check로, hold 건은 같은 state·질문을 직접 보낸다."""
    runs = {d["request_id"]: [] for d in drafts}
    for _ in range(repeats):
        for result in check(db_path, decisions, opinion=opinion):
            runs[result["request_id"]].append(result["second_opinion"]["noul"])
        for draft in drafts:
            if draft["verdict"] != VERDICT_CLOSE:
                state = second_opinion_state(conn, draft["request_id"], draft["text"])
                runs[draft["request_id"]].append(opinion.ask(state))
    return runs


def _direct_runs(conn, drafts, opinion, attempt, repeats):
    _, make_state, instructions, criteria = ATTEMPTS[attempt]
    return {d["request_id"]: [opinion.ask(make_state(conn, d["request_id"], d["text"]),
                                          instructions, criteria)
                              for _ in range(repeats)]
            for d in drafts}


def summarize(rows):
    """건별 값에서 요약 수를 다시 센다(시험도 이 함수로 대조한다)."""
    answered = [r for r in rows if r["model_says_correct"] is not None]
    return {
        "drafts": len(rows),
        "rule_correct": sum(r["rule_correct"] for r in rows),
        "rule_wrong": sum(not r["rule_correct"] for r in rows),
        "model_correct": sum(r["model_says_correct"] is True for r in rows),
        "model_wrong": sum(r["model_says_correct"] is False for r in rows),
        "no_answer": len(rows) - len(answered),
        "agree_with_rule": sum(r["agrees_with_rule"] is True for r in rows),
        "disagree_with_rule": sum(r["agrees_with_rule"] is False for r in rows),
        "disagreements": [r["request_id"] for r in rows if r["agrees_with_rule"] is False],
        "unstable": sum(not r["stable"] for r in rows),
    }


def build_rows(conn, drafts, runs, inverted, threshold, via_pipeline=False):
    rows = []
    for draft in drafts:
        values = runs[draft["request_id"]]
        failures = find_failures(conn, draft["request_id"], draft["text"])
        noul = values[0]
        says = None if noul is None else (noul < threshold if inverted else noul >= threshold)
        rows.append({
            "request_id": draft["request_id"], "judge_verdict": draft["verdict"],
            "path": ("pipeline_check" if via_pipeline and draft["verdict"] == VERDICT_CLOSE
                     else "direct"),
            "draft_text": draft["text"], "rule_correct": not failures,
            "rule_failures": failures, "runs": values,
            "stable": len(set(values)) == 1, "noul": noul, "model_says_correct": says,
            "agrees_with_rule": None if says is None else says == (not failures),
        })
    return rows


def _server_info(base_url, opinion, conn, drafts):
    """응답 model 칸과(있으면) 서버가 밝히는 경로·검사점 판을 적는다."""
    draft = drafts[0]
    body = build_request_body(opinion.model, second_opinion_state(
        conn, draft["request_id"], draft["text"]), SECOND_OPINION_INSTRUCTIONS)
    payload = post_systemone(base_url, opinion.api_key, body, path=opinion.path) or {}
    routing = payload.get("routing") or {}
    info = {"response_model": payload.get("model"), "routed_checkpoint": routing.get("repo")}
    if opinion.api_key:  # 유료 공급처: 공급처 이름만 적고 /health는 묻지 않는다
        return {**info, "provider": payload.get("provider")}
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/health", timeout=5) as response:
            info["checkpoint_revisions"] = json.loads(response.read()).get("revisions")
    except (OSError, ValueError):
        info["checkpoint_revisions"] = None
    return info


def run(base_url, server_package, server_version, repeats, db_path=None,
        model=SECOND_OPINION_DEFAULT_MODEL, threshold=SECOND_OPINION_YES_THRESHOLD,
        api_key=None, path=SECOND_OPINION_PATH):
    source = resolve_db_path(db_path)
    opinion = RecordingOpinion(base_url=base_url, api_key=api_key, model=model,
                               threshold=threshold, path=path)
    conn = connect_readonly(source)
    try:
        decisions, drafts = _drafts(conn)
        attempts = []
        for name, (description, _, instructions, criteria) in ATTEMPTS.items():
            if name == "baseline":
                runs = _baseline_runs(source, conn, decisions, drafts, opinion, repeats)
                rows = build_rows(conn, drafts, runs, False, threshold, via_pipeline=True)
            else:
                runs = _direct_runs(conn, drafts, opinion, name, repeats)
                rows = build_rows(conn, drafts, runs, name in INVERTED_ATTEMPTS, threshold)
            attempts.append({"id": name, "description": description,
                             "instructions": instructions, "criteria": criteria,
                             "inverted": name in INVERTED_ATTEMPTS,
                             "drafts": rows, "summary": summarize(rows),
                             "detection": detection(rows), "measure": opinion.take_measure()})
        server = {"package": server_package, "package_version": server_version,
                  **_server_info(base_url, opinion, conn, drafts)}
    finally:
        conn.close()
    conditions = {"endpoint": path, "request_model": model,
                  "question_type": "noul", "yes_threshold": threshold, "repeats": repeats,
                  "drafts": len(drafts),
                  "judge_close": sum(d["verdict"] == VERDICT_CLOSE for d in drafts),
                  "as_of": DEMO_AS_OF}
    return {"conditions": conditions, "server": server, "attempts": attempts}


def read_key(key_file, environ=None):
    """--key-file이 있으면 그 파일, 없으면 환경 변수. 키 값은 돌려주기만 하고 찍지 않는다."""
    if key_file:
        return Path(key_file).expanduser().read_text(encoding="utf-8").strip() or None
    return (os.environ if environ is None else environ).get(SECOND_OPINION_KEY_ENV) or None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--server-package", default=None)
    parser.add_argument("--server-version", default=None)
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS)
    parser.add_argument("--db", default=None)
    parser.add_argument("--out", default=str(OUTPUT_PATH))
    parser.add_argument("--model", default=SECOND_OPINION_DEFAULT_MODEL)
    parser.add_argument("--path", default=SECOND_OPINION_PATH)
    parser.add_argument("--key-file", default=None)
    args = parser.parse_args(argv)
    result = run(args.base_url, args.server_package, args.server_version, args.repeats, args.db,
                 model=args.model, api_key=read_key(args.key_file), path=args.path)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
    for attempt in result["attempts"]:
        print(attempt["id"], json.dumps(attempt["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
