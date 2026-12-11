// 분야 설정: 정비 기록(maintenance)과 상품 정보 검수(listing). 화면 글과 입력 안내만 둔다.
// 판정·검사 규칙은 여기 없다. 실험대는 분야마다 저장소의 같은 Python 함수를 부른다.
(function (D) {
  "use strict";

  var maintenance = {
    id: "maintenance", name: "정비 기록", dataId: "demo-data",
    columnLabels: {}, valueLabels: {}, failureLabels: D.FAILURE_LABELS,
    titles: {
      "close-lab-title": "4. 닫는 문구 검사기",
      "pipeline-title": "5. 닫는 문구 판정·검사 파이프라인"
    },
    asides: {
      "close-lab-aside": "초안을 고르면 다섯 칸으로 나눠 채운다. 칸을 고쳐 검사하면 파이프라인의 독립 검사와 같은 함수가 원자료와 견준다."
    },
    note: function (c) {
      return "정비 자료: 장비 " + c.equipment + "대, 정비 요청 " + c.maintenance_request + "건, 정비 기록 " +
        c.maintenance_record + "건, 닫는 문구 초안 " + c.close_draft + "건.";
    },
    toolParams: {
      robot_history: [{ name: "equipment_id", hint: "꼴 R-000, 반드시 넣음" }],
      part_location: [{ name: "part_id", hint: "꼴 P-000, 빈 칸이면 모든 부품" }],
      open_issues: [{ name: "equipment_id", hint: "꼴 R-000, 빈 칸이면 모든 장비" }],
      recurrence_check: [{ name: "window_days", hint: "1~60 정수, 빈 칸이면 기본값 10" }],
      find_mismatch: [{ name: "kind", hint: "4종 가운데 하나, 빈 칸이면 모두", list: "mismatch-kinds" }],
      waiting_parts: [{ name: "as_of", hint: "YYYY-MM-DD, 빈 칸이면 기본값 2025-03-31" }]
    },
    mismatchKinds: ["missing_in_sheet", "unknown_request", "equipment_mismatch", "status_mismatch"],
    wrongExamples: [
      { label: "틀린 입력: 장비 번호 R-3", tool: "robot_history", params: { equipment_id: "R-3" } },
      { label: "틀린 입력: 재발 기준 61일", tool: "recurrence_check", params: { window_days: "61" } },
      { label: "틀린 입력: 없는 날짜 2025-02-30", tool: "waiting_parts", params: { as_of: "2025-02-30" } }
    ],
    queryPrefix: "sql/queries/",
    sqlExamples: [
      { id: "delete-readonly", label: "지워 보기: 읽기 전용 연결에서 DELETE", target: "readonly",
        sql: "DELETE FROM maintenance_record WHERE record_id = 1;" },
      { id: "update-practice", label: "정비 기록 고쳐 보기: 연습 복사본에서 UPDATE", target: "practice",
        sql: "UPDATE maintenance_record SET action = '고친 조치' WHERE record_id = 1;" },
      { id: "free-select", label: "자유 SELECT: 장비별 정비 요청 수", target: "readonly",
        sql: "SELECT equipment_id, COUNT(*) AS request_count\nFROM maintenance_request\n" +
          "GROUP BY equipment_id\nORDER BY request_count DESC, equipment_id;" }
    ],
    close: {
      module: "demo_close", source: "data/fixtures/source.json", draftTable: "close_draft", draftLabel: "닫는 문구 초안",
      fieldLabels: ["장비 번호", "증상", "조치", "부품 번호", "정비 날짜"]
    },
    pipeline: {
      module: "demo_pipeline", idLabel: "정비 요청 번호", draftWord: "닫는 문구 초안",
      verdictLabels: { close: "닫음 (close)", hold: "보류 (hold)" },
      reasonLabels: { recurrence: "재발", waiting_part: "부품 대기" },
      judgeText: function (j) { return "닫음 " + j.close + "건, 보류 " + j.hold + "건(보류는 실행 대상에서 빠짐)"; },
      checkSubject: "닫음 판정", executeText: "복사본 데이터베이스에서 닫음"
    }
  };

  var listingFailures = {
    expired_document: "유효 기간 지난 서류", other_product_document: "다른 상품 서류",
    missing_label: "필수 표시 칸 빠짐", banned_phrase: "금지 표현", wrong_category: "품목군",
    reason_mismatch: "반려 사유", missing_document: "필수 서류 없음", malformed_text: "칸 수"
  };

  var listing = {
    id: "listing", name: "상품 정보 검수", dataId: "demo-data-listing",
    columnLabels: {
      request_id: "검수 요청 번호", requested_at: "요청 일시", request_status: "검수 요청 상태",
      reviewed_at: "검수 일시", outcome: "검수 결과", reason_code: "반려 사유", decided_at: "결정 일시",
      product_id: "상품 번호", document_id: "서류 번호", doc_type: "서류 종류", issued_on: "발급 날짜",
      valid_until: "유효 기한", state: "서류 상태", days_left: "남은 날 수", vendor_id: "공급사 번호",
      category_id: "품목군 번호", has_draft: "판정 문구 초안", reject_count: "반려 건수",
      first_rejected_at: "첫 반려 일시", last_rejected_at: "마지막 반려 일시",
      row_no: "운영 시트 행 번호", sheet_value: "운영 시트 값", system_value: "등록 시스템 값",
      min_count: "기준 건수", status: "검수 요청 상태", draft_text: "판정 문구 초안"
    },
    valueLabels: {
      approved: "승인됨", rejected: "반려됨", pending: "대기", supplement_requested: "보완 요청",
      valid: "유효", expired: "기한 지남", missing_in_sheet: "운영 시트에 없음",
      unknown_request: "없는 검수 요청 번호", product_mismatch: "상품 번호 다름",
      status_mismatch: "상태 다름", missing_document: "필수 서류 없음",
      expired_document: "서류 유효 기간 지남", missing_label: "필수 표시 칸 빠짐", banned_phrase: "금지 표현"
    },
    failureLabels: listingFailures,
    titles: {
      "close-lab-title": "4. 판정 문구 검사기",
      "pipeline-title": "5. 승인·반려 판정·검사 파이프라인"
    },
    asides: {
      "close-lab-aside": "판정 문구 초안을 고르면 다섯 칸(상품, 품목군, 승인·반려, 반려 사유, 서류 번호)으로 나눠 채운다. 칸을 고쳐 검사하면 독립 검사와 같은 함수가 상품·규칙표·서류 원자료와 견준다."
    },
    note: function (c) {
      return "상품 자료: 품목군 " + c.category + "개, 공급사 " + c.vendor + "곳, 상품 " + c.product +
        "개, 검수 요청 " + c.listing_request + "건, 판정 문구 초안 " + c.decision_draft +
        "건. 품목군별 검수 규칙표는 예제 규칙이며 실제 규제가 아니다.";
    },
    toolParams: {
      listing_product_history: [{ name: "product_id", hint: "꼴 S-0000, 반드시 넣음" }],
      listing_document_status: [{ name: "product_id", hint: "꼴 S-0000, 빈 칸이면 모든 상품" },
        { name: "as_of", hint: "YYYY-MM-DD, 빈 칸이면 기본값 2025-03-31" },
        { name: "state", hint: "valid 또는 expired, 빈 칸이면 모두" }],
      listing_pending_reviews: [{ name: "vendor_id", hint: "꼴 V-00, 빈 칸이면 모든 공급사" }],
      listing_repeat_rejections: [{ name: "min_count", hint: "1~10 정수, 빈 칸이면 기본값 3" }],
      listing_sheet_mismatch: [{ name: "kind", hint: "4종 가운데 하나, 빈 칸이면 모두", list: "mismatch-kinds" }],
      listing_supplement_waiting: [{ name: "as_of", hint: "YYYY-MM-DD, 빈 칸이면 기본값 2025-03-31" }]
    },
    mismatchKinds: ["missing_in_sheet", "unknown_request", "product_mismatch", "status_mismatch"],
    wrongExamples: [
      { label: "틀린 입력: 상품 번호 S-31", tool: "listing_product_history", params: { product_id: "S-31" } },
      { label: "틀린 입력: 반복 기준 11건", tool: "listing_repeat_rejections", params: { min_count: "11" } },
      { label: "틀린 입력: 없는 날짜 2025-02-30", tool: "listing_supplement_waiting", params: { as_of: "2025-02-30" } }
    ],
    queryPrefix: "sql/listing/queries/",
    sqlExamples: [
      { id: "delete-readonly", label: "지워 보기: 읽기 전용 연결에서 DELETE", target: "readonly",
        sql: "DELETE FROM review_record WHERE record_id = 1;" },
      { id: "update-practice", label: "검수 기록 고쳐 보기: 연습 복사본에서 UPDATE", target: "practice",
        sql: "UPDATE review_record SET outcome = 'approved' WHERE record_id = 1;" },
      { id: "free-select", label: "자유 SELECT: 공급사별 검수 요청 수", target: "readonly",
        sql: "SELECT p.vendor_id, COUNT(*) AS request_count\nFROM listing_request AS q\n" +
          "JOIN product AS p ON p.product_id = q.product_id\nGROUP BY p.vendor_id\n" +
          "ORDER BY request_count DESC, p.vendor_id;" }
    ],
    close: {
      module: "demo_listing_close", source: "data/fixtures/listing/source.json", draftTable: "decision_draft", draftLabel: "판정 문구 초안",
      fieldLabels: ["상품 번호", "품목군 번호", "승인·반려", "반려 사유", "서류 번호(쉼표)"]
    },
    pipeline: {
      module: "demo_listing_pipeline", idLabel: "검수 요청 번호", draftWord: "판정 문구 초안",
      verdictLabels: { approve: "승인 (approve)", reject: "반려 (reject)", hold: "보류 (hold)" },
      reasonLabels: { supplement_pending: "보완 서류 대기", repeat_rejection: "같은 공급사 반복 반려" },
      judgeText: function (j) {
        return "승인 " + j.approve + "건, 반려 " + j.reject + "건, 보류 " + j.hold + "건(보류는 실행 대상에서 빠짐)";
      },
      checkSubject: "승인·반려 판정", executeText: "복사본 데이터베이스에 결정을 적음"
    }
  };

  D.DOMAINS = { maintenance: maintenance, listing: listing };
})(Demo);
