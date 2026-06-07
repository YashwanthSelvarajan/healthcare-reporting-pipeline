-- =============================================================================
-- Healthcare Reporting Pipeline - SQL Transformation Queries
-- Purpose: Build ADS (Analytical Data Store) layer for RCM and KPI reporting
-- =============================================================================


-- -----------------------------------------------------------------------------
-- Step 1: Deduplicate raw claims data
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE healthcare_kpi.staging_deduped AS
SELECT DISTINCT
    claim_id,
    patient_id,
    department,
    claim_amount,
    claim_status,
    service_date,
    payer_type,
    CURRENT_TIMESTAMP AS ingestion_ts
FROM healthcare_kpi.raw_claims
WHERE claim_id IS NOT NULL
  AND service_date IS NOT NULL;


-- -----------------------------------------------------------------------------
-- Step 2: Apply RCM business rules and normalize
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE healthcare_kpi.staging_normalized AS
SELECT
    claim_id,
    patient_id,
    UPPER(TRIM(department))                     AS department,
    GREATEST(claim_amount, 0)                   AS claim_amount,
    UPPER(TRIM(claim_status))                   AS claim_status,
    service_date,
    UPPER(TRIM(payer_type))                     AS payer_type,
    ingestion_ts
FROM healthcare_kpi.staging_deduped
WHERE claim_status IN ('SUBMITTED', 'APPROVED', 'DENIED', 'PENDING', 'PAID');


-- -----------------------------------------------------------------------------
-- Step 3: Build ADS curated layer with derived KPI columns
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE healthcare_kpi.curated_claims AS
SELECT
    claim_id,
    patient_id,
    department,
    claim_amount,
    claim_status,
    service_date,
    payer_type,
    ingestion_ts,

    -- Derived: claim outcome category
    CASE
        WHEN claim_status IN ('APPROVED', 'PAID') THEN 'Collected'
        WHEN claim_status = 'DENIED'              THEN 'Denied'
        WHEN claim_status = 'PENDING'             THEN 'Pending'
        ELSE 'Submitted'
    END AS claim_outcome,

    -- Derived: billing tier
    CASE
        WHEN claim_amount >= 10000 THEN 'High'
        WHEN claim_amount >= 3000  THEN 'Medium'
        ELSE 'Low'
    END AS billing_tier

FROM healthcare_kpi.staging_normalized;


-- -----------------------------------------------------------------------------
-- Step 4: Data validation checks
-- -----------------------------------------------------------------------------

-- Check 1: Null claim IDs
SELECT COUNT(*) AS null_claim_ids
FROM healthcare_kpi.curated_claims
WHERE claim_id IS NULL;

-- Check 2: Negative claim amounts
SELECT COUNT(*) AS negative_amounts
FROM healthcare_kpi.curated_claims
WHERE claim_amount < 0;

-- Check 3: Invalid claim status values
SELECT DISTINCT claim_status
FROM healthcare_kpi.curated_claims
WHERE claim_status NOT IN ('SUBMITTED','APPROVED','DENIED','PENDING','PAID');

-- Check 4: Duplicate claim IDs
SELECT claim_id, COUNT(*) AS cnt
FROM healthcare_kpi.curated_claims
GROUP BY claim_id
HAVING COUNT(*) > 1;


-- -----------------------------------------------------------------------------
-- Step 5: Department-level KPI summary (dashboard source query)
-- -----------------------------------------------------------------------------
SELECT
    department,
    payer_type,
    claim_outcome,
    billing_tier,
    COUNT(claim_id)                                             AS total_claims,
    ROUND(SUM(claim_amount), 2)                                AS total_billed,
    ROUND(AVG(claim_amount), 2)                                AS avg_claim_amount,
    SUM(CASE WHEN claim_status = 'DENIED' THEN 1 ELSE 0 END)  AS denied_claims,
    ROUND(
        SUM(CASE WHEN claim_status = 'DENIED' THEN 1 ELSE 0 END) * 100.0
        / COUNT(claim_id), 2
    )                                                           AS denial_rate_pct,
    service_date
FROM healthcare_kpi.curated_claims
WHERE service_date >= DATEADD(day, -30, CURRENT_DATE)
GROUP BY department, payer_type, claim_outcome, billing_tier, service_date
ORDER BY service_date DESC, denial_rate_pct DESC;
