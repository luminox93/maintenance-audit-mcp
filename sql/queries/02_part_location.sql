-- 부품의 지금 위치(가장 늦은 이동 기준). part_id가 NULL이면 모든 부품
SELECT part_id, part_name, location, equipment_id, moved_at
FROM v_part_location
WHERE :part_id IS NULL OR part_id = :part_id
ORDER BY part_id;
