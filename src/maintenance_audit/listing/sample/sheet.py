"""운영 시트 행을 만들고 등록 시스템과의 어긋남 8곳(4종 × 2)을 심는다."""

from ...constants import LISTING_MISMATCH_KINDS

MISMATCH_PER_KIND = 2
UNKNOWN_REQUEST_RANGE = (60, 99)  # 요청 번호는 L-0052까지라서 이 범위는 시스템에 없다


def build_sheet(requests, products, candidate_ids, rng):
    """반환: (시트 행 목록, 어긋남 정답 목록). candidate_ids는 어긋남을 심어도 되는 요청 번호."""
    vendor_of = {p["product_id"]: p["vendor_id"] for p in products}
    rows = [{"sheet_date": r["requested_at"][:10], "request_id": r["request_id"],
             "product_id": r["product_id"], "vendor_id": vendor_of[r["product_id"]],
             "status": r["status"]} for r in requests]
    picked = rng.sample(sorted(candidate_ids), 3 * MISMATCH_PER_KIND)
    missing, swapped, stale = (picked[i:i + MISMATCH_PER_KIND]
                               for i in range(0, len(picked), MISMATCH_PER_KIND))
    product_ids = sorted(vendor_of)
    rows = [row for row in rows if row["request_id"] not in missing]
    for row in rows:
        if row["request_id"] in swapped:
            others = [p for p in product_ids if p != row["product_id"]]
            row["product_id"] = rng.choice(others)
        if row["request_id"] in stale:
            row["status"] = "pending"
    unknown_numbers = rng.sample(range(*UNKNOWN_REQUEST_RANGE), MISMATCH_PER_KIND)
    for number in unknown_numbers:
        template = rng.choice(rows)
        rows.insert(rng.randint(0, len(rows)),
                    {**template, "request_id": f"L-{number:04d}", "status": "pending"})
    for row_no, row in enumerate(rows, 1):
        row["row_no"] = row_no
    by_kind = {
        "missing_in_sheet": [{"row_no": None, "request_id": r} for r in missing],
        "unknown_request": [{"row_no": r["row_no"], "request_id": r["request_id"]} for r in rows
                            if r["request_id"] in {f"L-{n:04d}" for n in unknown_numbers}],
        "product_mismatch": [{"row_no": r["row_no"], "request_id": r["request_id"]}
                             for r in rows if r["request_id"] in swapped],
        "status_mismatch": [{"row_no": r["row_no"], "request_id": r["request_id"]}
                            for r in rows if r["request_id"] in stale],
    }
    mismatches = [{"kind": kind, **item} for kind in LISTING_MISMATCH_KINDS
                  for item in by_kind[kind]]
    columns = ("row_no", "sheet_date", "request_id", "product_id", "vendor_id", "status")
    return [{c: row[c] for c in columns} for row in rows], mismatches
