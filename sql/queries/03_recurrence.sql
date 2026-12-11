-- 재발: 같은 장비·같은 증상에서 앞 요청의 마지막 정비 일시(정정 반영) 뒤
-- window_days일 안에 바로 다음 요청이 열린 경우
WITH last_work AS (
    SELECT request_id, MAX(performed_at) AS last_performed_at
    FROM v_effective_record
    GROUP BY request_id
),
req AS (
    SELECT r.request_id, r.equipment_id, r.symptom, r.opened_at, w.last_performed_at
    FROM maintenance_request AS r
    JOIN last_work AS w ON w.request_id = r.request_id
)
SELECT a.equipment_id, a.symptom,
       a.request_id AS first_request_id, b.request_id AS next_request_id,
       a.last_performed_at AS first_performed_at, b.opened_at AS next_opened_at,
       ROUND(julianday(b.opened_at) - julianday(a.last_performed_at), 1) AS gap_days
FROM req AS a
JOIN maintenance_request AS b
  ON b.equipment_id = a.equipment_id
 AND b.symptom = a.symptom
 AND b.opened_at > a.opened_at
WHERE b.opened_at > a.last_performed_at
  AND julianday(b.opened_at) - julianday(a.last_performed_at) <= :window_days
  AND NOT EXISTS (
      SELECT 1 FROM maintenance_request AS c
      WHERE c.equipment_id = a.equipment_id AND c.symptom = a.symptom
        AND c.opened_at > a.opened_at AND c.opened_at < b.opened_at
  )
ORDER BY a.equipment_id, a.symptom, a.opened_at;
