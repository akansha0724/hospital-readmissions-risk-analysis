-- ============================================================
-- Hospital Readmissions Risk Analysis
-- Data: CMS Hospital Readmissions & Deaths (64,764 records)
-- Hospitals: 4,239 across 54 US states/territories
-- Author: Akansha Singh
-- ============================================================


-- Sanity check — what are we working with?
SELECT COUNT(*), COUNT(DISTINCT hospital_name), COUNT(DISTINCT state)
FROM hospital_readmissions
WHERE score IS NOT NULL;


-- ------------------------------------------------------------
-- Q1. Which conditions carry the most readmission risk?
--
-- Starting point for any healthcare ops analysis — understand
-- the landscape before drilling down. Average alone isn't
-- enough; the range tells you how much room for improvement exists.
-- ------------------------------------------------------------

SELECT
    measure_name,
    COUNT(*)              AS hospital_count,
    ROUND(AVG(score), 2)  AS national_avg_rate,
    ROUND(MIN(score), 2)  AS best_rate,
    ROUND(MAX(score), 2)  AS worst_rate
FROM hospital_readmissions
WHERE score IS NOT NULL
GROUP BY measure_name
ORDER BY national_avg_rate DESC;

-- Finding: Heart failure has the highest readmission rate at 21.96%.
-- Nearly 1 in 4 heart failure patients returns within 30 days.
-- The 15-point gap between best (16.3%) and worst (31.3%) hospitals
-- for the same condition signals a care protocol problem, not a
-- disease complexity problem.


-- ------------------------------------------------------------
-- Q2. Which states have the worst heart failure readmission rates?
--
-- Geographic analysis — identifies where systemic intervention
-- is most needed. Insurers and health systems use this to
-- prioritise resource allocation.
-- ------------------------------------------------------------

SELECT
    state,
    COUNT(DISTINCT hospital_name)   AS hospitals,
    ROUND(AVG(score), 2)            AS avg_readmission_rate,
    ROUND(MIN(score), 2)            AS best_hospital,
    ROUND(MAX(score), 2)            AS worst_hospital
FROM hospital_readmissions
WHERE measure_name = 'Heart failure (HF) 30-Day Readmission Rate'
  AND score IS NOT NULL
GROUP BY state
ORDER BY avg_readmission_rate DESC
LIMIT 15;

-- Finding: DC (23.24%), NY (23.1%), and AR (22.74%) are worst.
-- Pattern splits into two groups: dense urban states (DC, NY, NJ)
-- where overcrowding drives readmissions, and rural Southern states
-- (AR, KY, WV, MS) where social determinants and limited follow-up
-- care are the primary drivers.


-- ------------------------------------------------------------
-- Q3. Which hospital is the single worst performer?
--
-- Drilling into the worst state (Kentucky) to find the outlier.
-- In healthcare consulting, identifying the extreme case helps
-- explain the systemic issue.
-- ------------------------------------------------------------

SELECT
    hospital_name,
    city,
    state,
    score,
    compared_to_national,
    denominator
FROM hospital_readmissions
WHERE measure_name = 'Heart failure (HF) 30-Day Readmission Rate'
  AND state = 'KY'
  AND score IS NOT NULL
ORDER BY score DESC
LIMIT 10;

-- Finding: Harlan ARH Hospital (31.3%) — Harlan County, KY is one
-- of the poorest counties in America (coal mining region).
-- Even University of Kentucky Hospital (25.8%) underperforms,
-- suggesting the issue is systemic across the state, not just
-- isolated to under-resourced facilities.


-- ------------------------------------------------------------
-- Q4. Which hospitals consistently outperform nationally
--     across multiple conditions?
--
-- Best practice identification — the key consulting question:
-- "Who is doing this right and why?"
-- ------------------------------------------------------------

SELECT
    hospital_name,
    city,
    state,
    COUNT(*)              AS measures_better,
    ROUND(AVG(score), 2)  AS avg_score
FROM hospital_readmissions
WHERE compared_to_national = 'Better than the National Rate'
  AND score IS NOT NULL
GROUP BY hospital_name, city, state
HAVING COUNT(*) >= 5
ORDER BY measures_better DESC, avg_score ASC
LIMIT 15;

-- Finding: Methodist Hospital Houston (avg 7.72%) outperforms
-- Mayo Clinic (10.84%) across 5+ conditions. This challenges the
-- assumption that prestige = performance. Readmission rates measure
-- care coordination and discharge planning — not surgical excellence.
-- The best hospitals aren't always the most famous ones.


-- ------------------------------------------------------------
-- Q5. Mortality vs Readmission — do hospitals that save more
--     lives also readmit fewer patients?
--
-- Tests the assumption that quality is one-dimensional.
-- In reality, a hospital can excel at keeping patients alive
-- but still fail at keeping them out of the ER.
-- ------------------------------------------------------------

SELECT
    hospital_name,
    state,
    ROUND(AVG(CASE WHEN measure_name LIKE '%Readmission%'
                    OR measure_name LIKE '%readmission%'
              THEN score END), 2) AS avg_readmission_rate,
    ROUND(AVG(CASE WHEN measure_name LIKE '%Mortality%'
                    OR measure_name LIKE '%Death%'
                    OR measure_name LIKE '%death%'
              THEN score END), 2) AS avg_mortality_rate
FROM hospital_readmissions
WHERE score IS NOT NULL
GROUP BY hospital_name, state
HAVING avg_readmission_rate IS NOT NULL
   AND avg_mortality_rate IS NOT NULL
   AND avg_readmission_rate > 0
   AND avg_mortality_rate > 0
ORDER BY avg_readmission_rate ASC
LIMIT 20;

-- Finding: Low readmission hospitals (Utah, Idaho, Montana) still
-- show mortality rates of 14-17%. These are small rural hospitals
-- with simpler, lower-acuity patient populations — not necessarily
-- better care. Case mix complexity must be controlled for when
-- benchmarking hospital performance.


-- ------------------------------------------------------------
-- Q6. Does hospital volume affect readmission performance?
--
-- Tests the "bigger is better" assumption. High-volume hospitals
-- see more patients but also have more resources. Which effect wins?
-- ------------------------------------------------------------

SELECT
    CASE
        WHEN denominator < 100  THEN '1. Small (<100 patients)'
        WHEN denominator < 300  THEN '2. Medium (100-299)'
        WHEN denominator < 600  THEN '3. Large (300-599)'
        ELSE                         '4. Very Large (600+)'
    END                             AS hospital_size,
    COUNT(DISTINCT hospital_name)   AS hospital_count,
    ROUND(AVG(score), 2)            AS avg_rate,
    ROUND(MIN(score), 2)            AS best_rate,
    ROUND(MAX(score), 2)            AS worst_rate
FROM hospital_readmissions
WHERE measure_name = 'Heart failure (HF) 30-Day Readmission Rate'
  AND score IS NOT NULL
  AND denominator IS NOT NULL
GROUP BY hospital_size
ORDER BY hospital_size;

-- Finding: All four size groups average within 0.13% of each other
-- (21.88% to 22.01%). Hospital volume has almost no effect on
-- readmission rates. The 15-point range within each size group
-- confirms that care protocols and discharge planning — not
-- resources — are the key differentiator.


-- ------------------------------------------------------------
-- Q7. Which hospitals are chronic underperformers —
--     consistently worse than national across conditions?
--
-- Identifies hospitals needing systemic intervention.
-- Priority targets for health system improvement programmes.
-- ------------------------------------------------------------

SELECT
    hospital_name,
    city,
    state,
    COUNT(*)              AS measures_worse,
    ROUND(AVG(score), 2)  AS avg_score
FROM hospital_readmissions
WHERE compared_to_national = 'Worse than the National Rate'
  AND score IS NOT NULL
GROUP BY hospital_name, city, state
HAVING COUNT(*) >= 5
ORDER BY measures_worse DESC, avg_score DESC
LIMIT 15;

-- Finding: Lakeland Regional (FL), St Bernards (AR), and Florida
-- Hospital Orlando are worse than national on 7 conditions each.
-- Florida appears 3 times in the top 7 — consistent with the state
-- having the 5th worst average. Thomas Jefferson University Hospital
-- (Philadelphia) appears despite being a major academic centre,
-- confirming that prestige does not guarantee performance.
-- These hospitals share a common gap: transitional care —
-- the handoff between hospital discharge and community follow-up.
