-- 운영 시트 행과 등록 시스템 검수 요청의 어긋남 4종
SELECT 'missing_in_sheet' AS kind, NULL AS row_no, q.request_id,
       NULL AS sheet_value, q.product_id AS system_value
FROM listing_request AS q
WHERE NOT EXISTS (SELECT 1 FROM listing_sheet_row AS s WHERE s.request_id = q.request_id)
UNION ALL
SELECT 'unknown_request', s.row_no, s.request_id, s.request_id, NULL
FROM listing_sheet_row AS s
LEFT JOIN listing_request AS q ON q.request_id = s.request_id
WHERE s.request_id IS NOT NULL AND q.request_id IS NULL
UNION ALL
SELECT 'product_mismatch', s.row_no, s.request_id, s.product_id, q.product_id
FROM listing_sheet_row AS s
JOIN listing_request AS q ON q.request_id = s.request_id
WHERE s.product_id <> q.product_id
UNION ALL
SELECT 'status_mismatch', s.row_no, s.request_id, s.status, q.status
FROM listing_sheet_row AS s
JOIN listing_request AS q ON q.request_id = s.request_id
WHERE s.status <> q.status
ORDER BY kind, row_no, request_id;
