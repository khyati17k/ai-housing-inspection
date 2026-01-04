create or replace view HOUSING_INSPECTION_DB.INSPECTION.ADAPTIVE_DEFECT_SCORES(
	FINDING_ID,
	PROPERTY_ID,
	ROOM_TYPE,
	DEFECT_TYPE,
	ADAPTIVE_SEVERITY
) as
SELECT
    d.finding_id,
    rm.property_id,
    rm.room_type,
    d.defect_type,
    CASE
        WHEN p.property_purpose = 'RENT' AND d.defect_type = 'DAMP' THEN 2
        WHEN p.property_purpose = 'SALE' AND d.defect_type = 'DAMP' THEN 3
        WHEN p.property_purpose = 'RENT' AND d.defect_type = 'CRACK' THEN 3
        WHEN p.property_purpose = 'SALE' AND d.defect_type = 'CRACK' THEN 5
        ELSE d.severity_score
    END AS adaptive_severity
FROM defect_scores d
JOIN inspection_findings f ON d.finding_id = f.finding_id
JOIN rooms rm ON f.room_id = rm.room_id
JOIN properties p ON rm.property_id = p.property_id;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.ADAPTIVE_PROPERTY_RISK(
	PROPERTY_ID,
	TOTAL_RISK,
	ADAPTIVE_RISK_LEVEL
) as
SELECT
    property_id,
    SUM(adaptive_severity) AS total_risk,
    CASE
        WHEN SUM(adaptive_severity) >= 15 THEN 'High Risk'
        WHEN SUM(adaptive_severity) >= 8 THEN 'Medium Risk'
        ELSE 'Low Risk'
    END AS adaptive_risk_level
FROM adaptive_defect_scores
GROUP BY property_id;


create or replace view HOUSING_INSPECTION_DB.INSPECTION.CLASSIFIED_FINDINGS(
	FINDING_ID,
	ROOM_ID,
	FINDING_TEXT,
	IMAGE_LABEL,
	DEFECT_CATEGORY
) as
SELECT
  *,
  SNOWFLAKE.CORTEX.COMPLETE(
    'snowflake-arctic',
    'Classify this housing inspection issue into one category: Structural, Electrical, Moisture, Finishing, or OK. Text: '
    || finding_text
  ) AS defect_category
FROM inspection_findings;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.DEFECT_SCORES(
	FINDING_ID,
	ROOM_ID,
	FINDING_TEXT,
	IMAGE_LABEL,
	DEFECT_CATEGORY,
	DEFECT_TYPE,
	SEVERITY_SCORE
) as
SELECT *,
  CASE defect_type
    WHEN 'Structural' THEN 5
    WHEN 'Electrical' THEN 4
    WHEN 'Moisture' THEN 3
    ELSE 1
  END AS severity_score
FROM enriched_findings;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.ENRICHED_FINDINGS(
	FINDING_ID,
	ROOM_ID,
	FINDING_TEXT,
	IMAGE_LABEL,
	DEFECT_CATEGORY,
	DEFECT_TYPE
) as
SELECT *,
  CASE
    WHEN image_label IN ('crack') THEN 'Structural'
    WHEN image_label IN ('exposed_wire') THEN 'Electrical'
    WHEN image_label IN ('damp','leak') THEN 'Moisture'
    ELSE 'OK'
  END AS defect_type
FROM classified_findings;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.EXPLAIN_MY_RISK(
	PROPERTY_ID,
	RISK_EXPLANATION
) as
SELECT
    rm.property_id,
    SNOWFLAKE.CORTEX.SUMMARIZE(
        LISTAGG(
            CONCAT(
                'In ', rm.room_type, ': ', f.finding_text,
                ' (Severity ', d.severity_score, ')'
            ),
            '. '
        )
    ) AS risk_explanation
FROM inspection_findings f
JOIN defect_scores d ON f.finding_id = d.finding_id
JOIN rooms rm ON f.room_id = rm.room_id
WHERE d.severity_score >= 4
GROUP BY rm.property_id;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.INSPECTION_SUMMARY(
	PROPERTY_ID,
	AI_SUMMARY
) as
SELECT
    rm.property_id,
    SNOWFLAKE.CORTEX.SUMMARIZE(
        LISTAGG(f.finding_text, '. ')
    ) AS ai_summary
FROM inspection_findings f
JOIN rooms rm ON f.room_id = rm.room_id
GROUP BY rm.property_id;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.PROPERTY_RISK(
	PROPERTY_ID,
	PROPERTY_RISK_SCORE
) as
SELECT
  r.property_id,
  SUM(rr.room_risk_score) AS property_risk_score
FROM room_risk rr
JOIN rooms r ON rr.room_id = r.room_id
GROUP BY r.property_id;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.PROPERTY_RISK_LEVEL(
	PROPERTY_ID,
	PROPERTY_RISK_SCORE,
	RISK_LEVEL
) as
SELECT *,
  CASE
    WHEN property_risk_score >= 15 THEN 'High Risk'
    WHEN property_risk_score >= 8 THEN 'Medium Risk'
    ELSE 'Low Risk'
  END AS risk_level
FROM property_risk;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.ROOM_RISK(
	ROOM_ID,
	ROOM_RISK_SCORE
) as
SELECT
  room_id,
  SUM(severity_score) AS room_risk_score
FROM defect_scores
GROUP BY room_id;

create or replace view HOUSING_INSPECTION_DB.INSPECTION.ROOM_RISK_HEATMAP(
	PROPERTY_ID,
	ROOM_TYPE,
	ROOM_RISK
) as
SELECT
    property_id,
    room_type,
    SUM(adaptive_severity) AS room_risk
FROM adaptive_defect_scores
GROUP BY property_id, room_type;