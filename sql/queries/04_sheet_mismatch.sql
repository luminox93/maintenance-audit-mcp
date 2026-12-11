-- 정비 시트 행과 정비 요청의 어긋남 4종
SELECT 'missing_in_sheet' AS kind, NULL AS row_no, r.request_id,
       NULL AS sheet_value, r.equipment_id AS request_value
FROM maintenance_request AS r
WHERE NOT EXISTS (SELECT 1 FROM sheet_row AS s WHERE s.request_id = r.request_id)
UNION ALL
SELECT 'unknown_request', s.row_no, s.request_id, s.request_id, NULL
FROM sheet_row AS s
LEFT JOIN maintenance_request AS r ON r.request_id = s.request_id
WHERE s.request_id IS NOT NULL AND r.request_id IS NULL
UNION ALL
SELECT 'equipment_mismatch', s.row_no, s.request_id, s.equipment_id, r.equipment_id
FROM sheet_row AS s
JOIN maintenance_request AS r ON r.request_id = s.request_id
WHERE s.equipment_id <> r.equipment_id
UNION ALL
SELECT 'status_mismatch', s.row_no, s.request_id, s.status, r.status
FROM sheet_row AS s
JOIN maintenance_request AS r ON r.request_id = s.request_id
WHERE s.status <> r.status
ORDER BY kind, row_no, request_id;
