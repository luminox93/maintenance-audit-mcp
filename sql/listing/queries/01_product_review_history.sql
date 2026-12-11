-- 상품 한 개의 검수 이력(정정 반영). 검수 기록이 없는 대기 요청도 한 줄로 나온다.
SELECT q.request_id, q.requested_at, q.status AS request_status,
       e.reviewed_at, e.outcome, e.reason_code, q.decided_at
FROM listing_request AS q
LEFT JOIN v_effective_review AS e ON e.request_id = q.request_id
WHERE q.product_id = :product_id
ORDER BY q.requested_at, q.request_id, e.reviewed_at, e.record_id;
