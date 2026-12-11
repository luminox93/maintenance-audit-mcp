-- 기준일(:as_of)까지 받지 못한 보완 서류 요청
SELECT s.request_id, q.product_id, p.vendor_id, s.doc_type, s.requested_at,
       CAST(julianday(:as_of) - julianday(substr(s.requested_at, 1, 10)) AS INTEGER)
           AS waiting_days
FROM supplement_request AS s
JOIN listing_request AS q ON q.request_id = s.request_id
JOIN product AS p ON p.product_id = q.product_id
WHERE substr(s.requested_at, 1, 10) <= :as_of
  AND (s.received_at IS NULL OR substr(s.received_at, 1, 10) > :as_of)
ORDER BY s.requested_at, s.request_id;
