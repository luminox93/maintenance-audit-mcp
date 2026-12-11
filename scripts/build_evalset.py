"""평가 묶음 data/fixtures/evalset/cases.jsonl을 만든다.

사용: python scripts/build_evalset.py [--seed 값] [--out 경로]
같은 seed 값이면 바이트까지 같은 파일이 나온다. 건수 표를 화면에 찍는다.
"""

import argparse
import json
from pathlib import Path

from maintenance_audit.constants import EVALSET_DIR, EVALSET_SEED
from maintenance_audit.evalset.build import build_cases, composition, dumps_cases

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / EVALSET_DIR / "cases.jsonl"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=EVALSET_SEED)
    parser.add_argument("--out", default=str(OUTPUT_PATH))
    args = parser.parse_args(argv)
    cases = build_cases(args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(dumps_cases(cases), encoding="utf-8")
    print(f"{out.name}: {len(cases)}건, {out.stat().st_size} 바이트")
    print(json.dumps(composition(cases), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
