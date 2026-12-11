"""데모 페이지 끝에서 끝 확인 중 '더 보기' 탭의 두 번째 판정기 표와 문장(결과 파일과 견줌)."""


def check_second_opinion(c, opinion, jev):
    """두 번째 판정기 표의 행 수와 요약 문장의 수치가 결과 파일과 같은지 본다."""
    base = next(a for a in opinion["attempts"] if a["id"] == "baseline")
    rows = c.js("document.querySelectorAll('#opinion-cases tbody tr').length")
    c.expect("두 번째 판정기 건별 표 = 결과 파일 건수", rows == len(base["drafts"]), str(rows))
    wrong = [d for d in base["drafts"] if not d["rule_correct"]]
    missed = sum(1 for d in wrong if d["model_says_correct"])
    text = c.js("document.getElementById('opinion-summary').textContent")
    needle = f"틀린 문구 {len(wrong)}건 중 {missed}건을 놓쳤다"
    c.expect(f"두 번째 판정기 요약 '{needle}'", needle in text, text)
    attempts = c.js("document.querySelectorAll('#opinion-attempts tbody tr').length")
    c.expect("두 번째 판정기 시도 표 = 결과 파일 시도 수", attempts == len(opinion["attempts"]), str(attempts))
    jev_text = c.js("document.getElementById('opinion-jev-text').textContent")
    jev_parts = [f"{a['id']} 규칙과 같음 {a['summary']['agree_with_rule']}" for a in jev["attempts"]]
    c.expect("두 번째 판정기 Jev 비교 한 줄 = Jev 결과 파일", all(p in jev_text for p in jev_parts), jev_text)
    link = c.js("document.querySelector('#panel-more a.button-link').textContent")
    c.expect("더 보기: 기록 폼 링크가 단추 꼴로 보임", link == "기록 폼 열기", str(link))
