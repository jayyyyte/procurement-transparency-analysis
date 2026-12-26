# Vietnam Procurement Transparency Analysis

Capstone IT4142E (SOICT – HUST): crawl dữ liệu đấu thầu công khai từ `muasamcong.mof.gov.vn` → làm sạch & tích hợp → EDA → dự đoán gói đấu thầu cạnh tranh chỉ có 1 nhà thầu (Logistic Regression / Random Forest / LightGBM) và điểm bất thường thống kê (Rule-based / Isolation Forest / LOF).

- **Hướng dẫn cài đặt & chạy:** [`readme.txt`](readme.txt)
- **Trạng thái hiện tại — gate Phase 0:** [`reports/phase0_feasibility.md`](reports/phase0_feasibility.md) (gate đã chốt 02/10/2026; phạm vi final chốt lại 28/11/2026: 27/02/2024 → 02/10/2026, từ ngày Nghị định 24/2024/NĐ-CP có hiệu lực)
- **Đặc tả & phân vai:** [`docs/requirements.md`](docs/requirements.md), [`docs/team-plan.md`](docs/team-plan.md)

```bash
pip install -r requirements.txt
python -m pytest
python scripts/generate_fixture.py && python run_pipeline.py all --data fixture   # chạy thử trên dữ liệu tổng hợp
```

## Vietnam Procurement dashboard

Run `python -m src.ui` from the project root with the project dependencies installed.
On Windows use `.\.venv\Scripts\python.exe -m src.ui`. Open [the home page](http://127.0.0.1:8050) and pick one of the two tasks.
Use `--port 8051` to change the port. Restart after replacing the data.

The local server and browser code live in `src/ui/`. Use `data/processed/packages.parquet`
and the corresponding `anomaly_scores.parquet` and `reports/tables/` from the same run.

- **Review** filters by buyer, winner, sector, location, budget, participation, savings and flags. Open a package to compare similar awards, see how unusual each detector finds it and follow buyer or winner links. Percentile positions use the original score order for ties and appear only when they reproduce the saved flag counts. Missing scores appear as unscored.
- **Saved** stores shortlisted records, status and notes in this browser's local storage. Export CSV to keep a copy. Savings in the CSV are fractions. Clear old snapshots before comparing different data releases.
- **Markets** ranks buyers, provinces and sectors within the selected year, province and sector. Set a minimum sample size before comparing rates. The single-bidder denominator here requires known savings, unlike Review and the classifier.
- **Tender planner** fits the project's boosting classifier in memory on startup using the same temporal split and feature builder. Other pages work while it trains. Compare hypothetical 2026 inputs, see which inputs raise or lower the estimate (LightGBM contributions), and vary the threshold on the historical holdout. Buyer counts use openings before the first of the selected month. Comparable tenders span all years and do not feed the prediction. Loading a package copies its attributes into an October 2026 scenario. This is a simulation, not an original posting-time forecast. Scores are estimates, and threshold experiments need separate validation before operational use.
- **Research** contains the full-sample queries and saved experiments. Collection counts and inference notes quote the December 2026 snapshots in `reports/data_quality.md` and `reports/statistical_inference.md`. Review those notes in `src/ui/study.js` if the dataset changes.

## Suy luận thống kê cho hình 07

Sau bước `clean`, chạy `python run_pipeline.py inference` để tạo
[`reports/statistical_inference.md`](reports/statistical_inference.md).
Chạy tiếp `python run_pipeline.py report` để đưa kết quả vào mục 3.1. Lệnh `all` đã gồm cả hai bước.

Khoảng tin cậy bootstrap theo bên mời thầu cho biết chênh lệch trung vị tiết kiệm giữa hai nhóm gói
biến động bao nhiêu khi lấy mẫu lại. Kiểm định dấu hai phía trả lời câu hỏi khác
về mức độ phổ biến của chênh lệch dương trong cùng một bên mời thầu.
Báo cáo cũng so sánh theo năm, lĩnh vực và các nhóm cùng đơn vị, năm, lĩnh vực.
