"""가짜 자료 생성 진입점. seed 값이 고정이라 몇 번을 돌려도 결과가 같다.

사용: python data/generate.py
결과: data/fixtures/ 아래 고정 파일 3개, data/maintenance.db
"""

from pathlib import Path

from maintenance_audit.sample.output import write_outputs

DATA_DIR = Path(__file__).resolve().parent


def main():
    planted = write_outputs(DATA_DIR / "fixtures", DATA_DIR / "maintenance.db")
    for table, count in planted["counts"].items():
        print(f"{table}: {count}")


if __name__ == "__main__":
    main()
