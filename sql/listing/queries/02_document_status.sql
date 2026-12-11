-- 증빙 서류의 유효 상태. 기준일(:as_of)보다 유효 기한이 앞이면 expired.
SELECT * FROM (
    SELECT d.document_id, d.product_id, d.doc_type, d.issued_on, d.valid_until,
           CASE WHEN d.valid_until < :as_of THEN 'expired' ELSE 'valid' END AS state,
           CAST(julianday(d.valid_until) - julianday(:as_of) AS INTEGER) AS days_left
    FROM document AS d
    WHERE :product_id IS NULL OR d.product_id = :product_id
)
WHERE :state IS NULL OR state = :state
ORDER BY product_id, document_id;
