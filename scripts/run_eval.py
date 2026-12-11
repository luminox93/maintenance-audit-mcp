"""평가 묶음을 판정기마다 돌려 결과 파일을 만들고, 요약·그림을 다시 만든다. 평가용(eval) 건만 돌린다.

사용:
  python scripts/run_eval.py rules                      # results_strict.json, results_normalized.json
  python scripts/run_eval.py estimate --model typesafe/jev-1.14   # 요청 수·입력 글자 수(비용 어림 바탕)
  python scripts/run_eval.py model --judge laya --base-url http://localhost:8009 \
      --server-package laya --server-version 0.6.0
  python scripts/run_eval.py model --judge jev --base-url https://openrouter.ai/api \
      --model typesafe/jev-1.14 --key-file 키 파일
  python scripts/run_eval.py summary                    # summary.json, docs/media/eval_*.svg

- 모델 실행은 build/evalset/<판정기>.jsonl에 한 줄씩 중간 저장한다. 다시 부르면 끝난 건을 건너뛴다.
- 키는 머리글에만 넣는다. 화면·결과 파일에 찍지 않는다. 날짜는 적지 않는다.
"""

import argparse
import json
from pathlib import Path

from maintenance_audit.constants import (EVAL_BUDGET_USD, EVAL_MAX_CONCURRENCY, EVALSET_DIR,
                                         SECOND_OPINION_DEFAULT_MODEL, SECOND_OPINION_PATH)
from maintenance_audit.evalset.build import load_cases
from maintenance_audit.evalset.figures import write_figures
from maintenance_audit.evalset.model_judge import (MODES, endpoint_of, request_body, run_model)
from maintenance_audit.evalset.report import measure, summarize
from maintenance_audit.evalset.rules import RULE_JUDGES

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / EVALSET_DIR
CASES_PATH = DATA / "cases.jsonl"
CHECKPOINT_DIR = ROOT / "build" / "evalset"
MEDIA_DIR = ROOT / "docs" / "media"
SPLIT = "eval"


def eval_cases():
    return [c for c in load_cases(CASES_PATH) if c["split"] == SPLIT]


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def run_rules():
    cases = eval_cases()
    for name, judge in RULE_JUDGES.items():
        rows = {}
        for case in cases:
            prediction, reasons = judge(case)
            rows[case["case_id"]] = {"prediction": prediction, "reasons": reasons}
        write_json(DATA / f"results_{name}.json",
                   {"judge": name, "type": "rule", "split": SPLIT, "cases": rows})
        print(name, {p: sum(r["prediction"] == p for r in rows.values())
                     for p in ("correct", "wrong", "unknown")})


def estimate(model):
    """요청 수와 보낼 본문 글자 수. 토큰·비용 어림은 앞 실행의 토큰/글자 비율로 사람이 곱한다."""
    cases = eval_cases()
    chars = {m: sum(len(json.dumps(request_body(c, m, model), ensure_ascii=False)) for c in cases)
             for m in MODES}
    print(json.dumps({"requests": len(cases) * len(MODES), "body_chars": chars}, ensure_ascii=False))


def run_models(args, api_key):
    cases = eval_cases()
    checkpoint = CHECKPOINT_DIR / f"{args.judge}.jsonl"
    done, spent = run_model(cases, endpoint_of(args.base_url, api_key, args.path), args.model,
                            list(MODES), checkpoint, budget_usd=args.budget, workers=args.workers)
    modes = {}
    for mode in MODES:
        rows = {c["case_id"]: done[(mode, c["case_id"])] for c in cases if (mode, c["case_id"]) in done}
        clean = {cid: {k: r[k] for k in ("noul", "seconds", "input_tokens", "cost_micro_usd", "attempts")}
                 for cid, r in rows.items()}
        modes[mode] = {"question": MODES[mode][1], "cases": clean, "measure": measure(list(rows.values()))}
    answered = [r for r in done.values() if r.get("model")]
    server = {"package": args.server_package, "package_version": args.server_version,
              "response_model": answered[0]["model"] if answered else None,
              "provider": answered[0].get("provider") if answered else None}
    conditions = {"endpoint": args.path, "request_model": args.model, "question_type": "noul",
                  "repeats": 1, "max_concurrency": args.workers, "budget_usd": args.budget,
                  "split": SPLIT, "cases": len(cases)}
    write_json(DATA / f"results_{args.judge}.json", {"judge": args.judge, "type": "model",
                                                     "split": SPLIT, "conditions": conditions,
                                                     "server": server, "modes": modes})
    for mode, block in modes.items():
        print(args.judge, mode, json.dumps(block["measure"]))
    print(f"spent_micro_usd {round(spent * 1e6, 1)}")


def run_summary():
    cases = eval_cases()
    results = {}
    for path in sorted(DATA.glob("results_*.json")):
        result = json.loads(path.read_text(encoding="utf-8"))
        results[result["judge"]] = result
    summary = summarize(cases, results)
    write_json(DATA / "summary.json", summary)
    for path in write_figures(summary, MEDIA_DIR):
        print(path.relative_to(ROOT))
    for name, block in summary["judges"].items():
        print(name, json.dumps(block["overall"]))


def read_key(key_file):
    if not key_file:
        return None
    return Path(key_file).expanduser().read_text(encoding="utf-8").strip() or None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("rules", "estimate", "model", "summary"))
    parser.add_argument("--judge", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=SECOND_OPINION_DEFAULT_MODEL)
    parser.add_argument("--path", default=SECOND_OPINION_PATH)
    parser.add_argument("--key-file", default=None)
    parser.add_argument("--server-package", default=None)
    parser.add_argument("--server-version", default=None)
    parser.add_argument("--budget", type=float, default=EVAL_BUDGET_USD)
    parser.add_argument("--workers", type=int, default=EVAL_MAX_CONCURRENCY)
    args = parser.parse_args(argv)
    if args.workers > EVAL_MAX_CONCURRENCY:
        parser.error(f"동시 요청은 {EVAL_MAX_CONCURRENCY}개 이하")
    if args.command == "rules":
        run_rules()
    elif args.command == "estimate":
        estimate(args.model)
    elif args.command == "model":
        if not (args.judge and args.base_url):
            parser.error("model에는 --judge와 --base-url이 필요하다")
        run_models(args, read_key(args.key_file))
    else:
        run_summary()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
