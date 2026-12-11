"""상품 정보 검수 가짜 자료 생성 진입점. seed 값이 고정이라 몇 번을 돌려도 결과가 같다.

사용: python -m maintenance_audit.listing.generate
결과: data/fixtures/listing/source.json, planted.json, data/listing.db
"""

from ..constants import LISTING_DEFAULT_DB_PATH, LISTING_FIXTURE_DIR
from ..db import REPO_ROOT
from .sample.output import write_outputs


def main():
    planted = write_outputs(REPO_ROOT / LISTING_FIXTURE_DIR, REPO_ROOT / LISTING_DEFAULT_DB_PATH)
    for table, count in planted["counts"].items():
        print(f"{table}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
