// 분야 설정: 상품 정보 검수. 정비 기록과 같은 틀이다. 판정·검사 규칙은 여기 없다.
(function (D) {
  "use strict";

  D.DOMAINS = D.DOMAINS || {};
  D.DOMAINS.listing = {
    id: "listing", name: "상품 정보 검수", dataId: "demo-data-listing",
    columnLabels: {
      request_id: "검수 요청 번호", requested_at: "요청 일시", request_status: "검수 요청 상태",
      reviewed_at: "검수 일시", outcome: "검수 결과", reason_code: "반려 사유", decided_at: "결정 일시",
      product_id: "상품 번호", document_id: "서류 번호", doc_type: "서류 종류", issued_on: "발급 날짜",
      valid_until: "유효 기한", state: "서류 상태", days_left: "남은 날 수", vendor_id: "공급사 번호",
      category_id: "품목군 번호", has_draft: "판정 문구 초안", reject_count: "반려 건수",
      first_rejected_at: "첫 반려 일시", last_rejected_at: "마지막 반려 일시",
      row_no: "운영 시트 행 번호", sheet_date: "운영 시트 날짜", sheet_value: "운영 시트 값", system_value: "등록 시스템 값",
      min_count: "기준 건수", status: "검수 요청 상태", draft_text: "판정 문구 초안"
    },
    valueLabels: {
      approved: "승인됨", rejected: "반려됨", pending: "대기", supplement_requested: "보완 요청",
      valid: "유효", expired: "기한 지남", missing_in_sheet: "운영 시트에 없음",
      unknown_request: "없는 검수 요청 번호", product_mismatch: "상품 번호 다름",
      status_mismatch: "상태 다름", missing_document: "필수 서류 없음",
      expired_document: "서류 유효 기간 지남", missing_label: "필수 표시 칸 빠짐", banned_phrase: "금지 표현"
    },
    failureLabels: {
      expired_document: "유효 기간 지난 서류", other_product_document: "다른 상품 서류",
      missing_label: "필수 표시 칸 빠짐", banned_phrase: "금지 표현", wrong_category: "품목군",
      reason_mismatch: "반려 사유", missing_document: "필수 서류 없음", malformed_text: "문구 꼴(칸 수, 결정과 사유의 짝) 또는 상품 번호"
    },
    close: {
      module: "demo_listing_close", ticketLabel: "검수 요청(판정 문구 초안이 있는 것)",
      textLabel: "판정 문구 (상품 | 품목군 | 승인·반려 | 반려 사유 | 서류 번호)",
      sourceLabel: "상품·품목군 규칙표·서류 원자료로 정한 맞는 값(기준일 2025-03-31)",
      lead: "상품 검수 판정 문구가 원자료와 맞는지 검사한다. 문구를 고치면 곧 다시 검사한다. 규칙표는 예제 규칙이다.",
      fieldLabels: ["상품 번호", "품목군 번호", "승인·반려", "반려 사유", "서류 번호"],
      mutations: [
        { id: "category", label: "다른 품목군", field: 1, op: "swap" },
        { id: "document", label: "서류 번호 한 글자 바꾸기", field: 4, op: "bumpDigit" },
        { id: "decision", label: "승인·반려 뒤집기", field: 2, op: "swap" },
        { id: "product", label: "다른 상품 번호", field: 0, op: "swap" }
      ]
    },
    toolParams: {
      listing_product_history: [{ name: "product_id", hint: "꼴 S-0000, 반드시 넣음" }],
      listing_document_status: [{ name: "product_id", hint: "꼴 S-0000, 빈 칸이면 모든 상품" },
        { name: "as_of", hint: "YYYY-MM-DD, 빈 칸이면 2025-03-31" },
        { name: "state", hint: "valid, expired 또는 빈 칸" }],
      listing_pending_reviews: [{ name: "vendor_id", hint: "꼴 V-00, 빈 칸이면 모든 공급사" }],
      listing_repeat_rejections: [{ name: "min_count", hint: "1~10 정수, 빈 칸이면 3" }],
      listing_sheet_mismatch: [{ name: "kind", hint: "missing_in_sheet, unknown_request, product_mismatch, status_mismatch 또는 빈 칸" }],
      listing_supplement_waiting: [{ name: "as_of", hint: "YYYY-MM-DD, 빈 칸이면 2025-03-31" }]
    },
    extraQuestions: [
      { id: "y1", question: "같은 공급사가 같은 사유로 2번 이상 반려된 곳은?", tool: "listing_repeat_rejections", params: { min_count: 2 } },
      { id: "y2", question: "2025-01-31 기준으로 기한이 지난 서류는?", tool: "listing_document_status", params: { as_of: "2025-01-31", state: "expired" } },
      { id: "y3", question: "틀린 입력: 반복 기준 11건", tool: "listing_repeat_rejections", params: { min_count: 11 } }
    ],
    ledger: {
      lead: "운영 시트 한 칸을 고친 뒤 어긋남 찾기 도구(listing_sheet_mismatch)를 다시 돌린다. 도구는 검수 요청 번호·상품 번호·상태를 견준다.",
      rowLabel: "운영 시트 행", immutableLabel: "원본 검수 기록 고쳐 보기(불변 표)"
    },
    queryPrefix: "sql/listing/queries/",
    sqlExamples: [
      { id: "free-select", label: "공급사별 검수 요청 수",
        sql: "SELECT p.vendor_id, COUNT(*) AS request_count\nFROM listing_request AS q\nJOIN product AS p ON p.product_id = q.product_id\nGROUP BY p.vendor_id\nORDER BY request_count DESC, p.vendor_id;" },
      { id: "delete-readonly", label: "지워 보기(막힘)", sql: "DELETE FROM review_record WHERE record_id = 1;" }
    ],
    pipeline: {
      module: "demo_listing_pipeline", idLabel: "검수 요청 번호", draftWord: "판정 문구 초안",
      lead: "승인·반려 판정 문구 초안을 판정하고 실행한다. 검사를 넣으면 틀린 판정이 실행 전에 걸린다. 건을 누르면 까닭이 보인다.",
      verdictLabels: { approve: "승인", reject: "반려", hold: "보류" },
      reasonLabels: { supplement_pending: "보완 서류 대기", repeat_rejection: "같은 공급사 반복 반려" },
      draftTable: "decision_draft", source: "data/fixtures/listing/source.json"
    }
  };
})(Demo);
