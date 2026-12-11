-- as_of 날짜 끝까지 받지 않은 부품 신청
SELECT pr.request_no, pr.part_id, p.part_name, pr.request_id, r.equipment_id,
       pr.requested_at, pr.status,
       CAST(julianday(:as_of) - julianday(date(pr.requested_at)) AS INTEGER) AS waiting_days
FROM part_request AS pr
JOIN part AS p ON p.part_id = pr.part_id
JOIN maintenance_request AS r ON r.request_id = pr.request_id
WHERE date(pr.requested_at) <= :as_of
  AND (pr.received_at IS NULL OR date(pr.received_at) > :as_of)
ORDER BY waiting_days DESC, pr.request_no;
