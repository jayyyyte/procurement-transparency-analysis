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

## Suy luận thống kê cho hình 07

Sau bước `clean`, chạy `python run_pipeline.py inference` để tạo
[`reports/statistical_inference.md`](reports/statistical_inference.md).
Chạy tiếp `python run_pipeline.py report` để đưa kết quả vào mục 3.1. Lệnh `all` đã gồm cả hai bước.

Khoảng tin cậy bootstrap theo bên mời thầu cho biết chênh lệch trung vị tiết kiệm giữa hai nhóm gói
biến động bao nhiêu khi lấy mẫu lại. Kiểm định dấu hai phía trả lời câu hỏi khác
về mức độ phổ biến của chênh lệch dương trong cùng một bên mời thầu.
Báo cáo cũng so sánh theo năm, lĩnh vực và các nhóm cùng đơn vị, năm, lĩnh vực.
