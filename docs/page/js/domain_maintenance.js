// 분야 설정: 정비 기록. 화면 글·입력 안내·'틀리게 바꿔 보기' 꼴만 둔다. 판정·검사 규칙은 여기 없다.
(function (D) {
  "use strict";

  D.DOMAINS = D.DOMAINS || {};
  D.DOMAINS.maintenance = {
    id: "maintenance", name: "정비 기록", dataId: "demo-data",
    columnLabels: {}, valueLabels: {}, failureLabels: D.FAILURE_LABELS,
    close: {
      module: "demo_close", ticketLabel: "정비 요청(초안이 있는 것)", textLabel: "닫는 문구 (장비 | 증상 | 조치 | 부품 | 정비 날짜)",
      sourceLabel: "정비 요청과 마지막 정비 기록(정정 반영)에서 읽은 값",
      lead: "정비 요청을 닫는 문구가 원자료와 맞는지 검사한다. 문구를 고치면 곧 다시 검사한다.",
      fieldLabels: ["장비 번호", "증상", "조치", "부품 번호", "정비 날짜"],
      mutations: [
        { id: "date", label: "날짜 하루 밀기", field: 4, op: "nextDay" },
        { id: "part", label: "부품 번호 한 글자 바꾸기", field: 3, op: "bumpDigit" },
        { id: "equipment", label: "다른 장비 번호", field: 0, op: "swap" },
        { id: "action", label: "다른 조치", field: 2, op: "swap" }
      ]
    },
    toolParams: {
      robot_history: [{ name: "equipment_id", hint: "꼴 R-000, 반드시 넣음" }],
      part_location: [{ name: "part_id", hint: "꼴 P-000, 빈 칸이면 모든 부품" }],
      open_issues: [{ name: "equipment_id", hint: "꼴 R-000, 빈 칸이면 모든 장비" }],
      recurrence_check: [{ name: "window_days", hint: "1~60 정수, 빈 칸이면 10" }],
      find_mismatch: [{ name: "kind", hint: "missing_in_sheet, unknown_request, equipment_mismatch, status_mismatch 또는 빈 칸" }],
      waiting_parts: [{ name: "as_of", hint: "YYYY-MM-DD, 빈 칸이면 2025-03-31" }]
    },
    // 저장된 질문 6개(demo_results.json) 뒤에 붙는 질문. 결과는 실행 환경에서 실제로 돌린다.
    extraQuestions: [
      { id: "x1", question: "30일 안에 같은 증상이 다시 난 장비는?", tool: "recurrence_check", params: { window_days: 30 } },
      { id: "x2", question: "R-007 장비의 열린 정비 요청은?", tool: "open_issues", params: { equipment_id: "R-007" } },
      { id: "x3", question: "틀린 입력: 장비 번호 R-3", tool: "robot_history", params: { equipment_id: "R-3" } }
    ],
    ledger: {
      lead: "정비 시트 한 칸을 고친 뒤 어긋남 찾기 도구(find_mismatch)를 다시 돌린다. 도구는 장비 번호·정비 요청 번호·상태를 견준다.",
      rowLabel: "정비 시트 행", immutableLabel: "원본 정비 기록 고쳐 보기(불변 표)"
    },
    queryPrefix: "sql/queries/",
    sqlExamples: [
      { id: "free-select", label: "장비별 정비 요청 수",
        sql: "SELECT equipment_id, COUNT(*) AS request_count\nFROM maintenance_request\nGROUP BY equipment_id\nORDER BY request_count DESC, equipment_id;" },
      { id: "delete-readonly", label: "지워 보기(막힘)", sql: "DELETE FROM maintenance_record WHERE record_id = 1;" }
    ],
    pipeline: {
      module: "demo_pipeline", idLabel: "정비 요청 번호", draftWord: "닫는 문구 초안",
      lead: "닫는 문구 초안을 판정하고 실행한다. 검사를 넣으면 틀린 문구가 실행 전에 걸린다. 건을 누르면 까닭이 보인다.",
      verdictLabels: { close: "닫음", hold: "보류" },
      reasonLabels: { recurrence: "재발", waiting_part: "부품 대기" },
      draftTable: "close_draft", source: "data/fixtures/source.json"
    }
  };
})(Demo);
