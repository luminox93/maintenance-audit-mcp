-- 장비 한 대의 정비 이력(정정 기록을 반영한 정비 기록 기준)
SELECT r.request_id, r.opened_at, r.symptom, r.status,
       e.performed_at, e.action, e.part_id, r.closed_at
FROM maintenance_request AS r
LEFT JOIN v_effective_record AS e ON e.request_id = r.request_id
WHERE r.equipment_id = :equipment_id
ORDER BY r.opened_at, e.performed_at, e.record_id;
