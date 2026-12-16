-- 1. Does each clean row represent a distinct package?
SELECT count(*) AS packages, count(DISTINCT ma_tbmt) AS unique_ids
FROM packages;

-- 2. How does the denominator change the observed single-bidder rate?
WITH competitive AS (
    SELECT so_nha_thau_tham_du AS bidders FROM packages
    WHERE hinh_thuc_nhom = 'Cạnh tranh' AND tiet_kiem_pct IS NOT NULL
)
SELECT count(*) AS total, countif(bidders IS NULL) AS missing,
       countif(bidders < 1) AS below_one, countif(bidders = 1) AS single,
       round(100.0 * countif(bidders = 1) / count(*), 2) AS pct_all,
       round(100.0 * countif(bidders = 1) / countif(bidders >= 1), 2) AS pct_known_positive
FROM competitive;

-- 3. Does the savings gap persist after filtering extreme price ratios?
SELECT CASE WHEN so_nha_thau_tham_du = 1 THEN '1' ELSE '2+' END AS bidders,
       count(*) AS packages,
       round(100 * median(tiet_kiem_pct), 2) AS median_pct,
       round(100 * median(tiet_kiem_pct)
             FILTER (WHERE ty_le_trung_thau BETWEEN 0.3 AND 1.2), 2) AS filtered_pct
FROM packages
WHERE hinh_thuc_nhom = 'Cạnh tranh' AND tiet_kiem_pct IS NOT NULL
  AND so_nha_thau_tham_du >= 1
GROUP BY 1 ORDER BY 1;

-- 4. Saved experiments. Select by temporal CV, then inspect the later test set.
SELECT CASE WHEN starts_with(model, 'Lớp') THEN 'Majority'
            WHEN starts_with(model, 'Chỉ') THEN 'Buyer history' ELSE model END AS method,
       round(cv_ROC_AUC_mean, 4) AS cv_auc, round(test_ROC_AUC, 4) AS test_auc,
       round(test_F1, 4) AS test_f1
FROM read_csv_auto('reports/tables/single_bidder_comparison.csv')
ORDER BY cv_ROC_AUC_mean DESC;

-- 5. Is one bidder enough to trigger an anomaly flag?
SELECT ma_tbmt, so_nha_thau_tham_du AS bidders, round(100*tiet_kiem_pct, 2) AS savings_pct,
       n_methods_flagged AS flags_out_of_three
FROM packages JOIN anomaly_scores USING (ma_tbmt)
WHERE ma_tbmt = 'IB2600040558';
