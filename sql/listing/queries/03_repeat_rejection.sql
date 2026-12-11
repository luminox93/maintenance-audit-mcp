-- 같은 공급사·같은 반려 사유 반복(정정 반영). :min_count건 이상만 나온다.
SELECT p.vendor_id, e.reason_code, COUNT(*) AS reject_count,
       MIN(e.reviewed_at) AS first_rejected_at, MAX(e.reviewed_at) AS last_rejected_at
FROM v_effective_review AS e
JOIN listing_request AS q ON q.request_id = e.request_id
JOIN product AS p ON p.product_id = q.product_id
WHERE e.outcome = 'rejected'
GROUP BY p.vendor_id, e.reason_code
HAVING COUNT(*) >= :min_count
ORDER BY reject_count DESC, p.vendor_id, e.reason_code;
