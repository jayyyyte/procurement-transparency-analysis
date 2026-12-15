# Nhật ký làm việc (Work Log)

**Project:** Vietnam Procurement Transparency Analysis — IT4142E, SOICT – HUST
**Phạm vi nhật ký:** 25/09/2026 → 07/12/2026 · **Cập nhật lần cuối:** 07/12/2026
**Cách dùng:** mỗi mốc có *việc đã làm → cách làm → kết quả → commit*. Phần cuối là các vấn đề còn mở. Khi có việc mới, thêm một mục ở cuối §2 và cập nhật §1, §4.

> Các thư mục `data/raw/`, `data/interim/`, `data/processed/`, `logs/`, `reports/figures/`, `reports/tables/` bị `.gitignore`, nên **không có trong repo**. Số liệu kết quả bên dưới được ghi lại ở đây để không mất khi dữ liệu bị sinh lại. Nguồn của từng con số xem §5.

---

## 1. Tóm tắt nhanh

| Mốc | Ngày | Trạng thái | Kết quả chính |
|---|---|---|---|
| Khung dự án, tài liệu, crawler, code pipeline | 25–27/09 | ✅ Xong | 13 commit, đủ 5 module `crawler/parse/clean/eda/model/report` |
| Phase 0 — POC crawl & feasibility | 25/09 | ✅ Xong | 200 bản ghi mẫu thật, 15/16 field có dữ liệu |
| Chốt gate D1–D5 | 27/09 (D3), 02/10 (còn lại) | ✅ Xong | Phương án A, chiến lược S2, đợt 1 = 24 tháng |
| Full crawl đợt 1 (24 tháng) | 02–06/10 | ✅ Xong | 206.621 request, 2.056.114 bản ghi, **0 lỗi** |
| Parse → clean → EDA → model → report trên dữ liệu thật | 12/10 | ✅ Chạy hết | 1.108.989 gói thầu; LightGBM R² test 0,153; 903 gói được cả 3 thuật toán gắn cờ (sau Việc 17) |
| Chốt lại phạm vi D2: 27/02/2024 → 02/10/2026 | 28/11 | ✅ Xong | Bắt đầu từ ngày Nghị định 24/2024 có hiệu lực (Việc 18, có đính chính) |
| Crawl đợt 2 (27/02/2024 → 01/10/2024) | 30/11–01/12 | ✅ Xong | 489.242 bản ghi, đủ 218 ngày × 3 nguồn (Việc 20) |
| Crawl lại TBMT 01/07 → 02/10/2026 | 30/11 | ✅ Xong | 35.894 bản ghi; gói có KQ ở 09/2026: 88,8% → 96,8% (§3.3) |
| Chạy lại pipeline trên dataset final | 02/12 | ✅ Xong | 1.390.405 gói thầu; LightGBM R² test 0,168; 1.162 gói đồng thuận 3/3 (Việc 21) |
| Sao lưu dataset final | 03/12 | ✅ Xong (cùng ổ C:) | 560 file, ~1 GB, khớp SHA-256 (Việc 22) |
| Sửa K-means | 03/12 | ✅ Xong | Silhouette 0,678, không còn cụm 1 gói (Việc 23) |
| Bài toán 1: thay regression bằng phân loại gói 1 nhà thầu | 03/12 | ✅ Xong bước đầu | LightGBM ROC-AUC test 0,800 (Việc 24, §3.4) |
| **Đưa Bài toán 1 mới vào written report và slide final** | 06–07/12 | 🟡 Bản nháp xong | Slide final 32 + 3 backup, report nháp 29 trang; nhóm còn sửa (Việc 29, **§4.1** Việc C) |

---

## 2. Nhật ký theo ngày

### 25/09/2026 — Khởi tạo, crawler, Phase 0

**Việc 1. Dựng khung dự án và tài liệu** (`cfcbe2c`, 15:00)
- Viết `docs/requirements.md` (223 dòng: scope, phased plan, schema §3.4, mô hình §7), `docs/team-plan.md` (phân vai 5 người: Data Lead / Data Engineer / 2 AI / DevOps), `README.md`, `docs/README.md`, `requirements.txt`.
- Viết bản đầu `reports/phase0_feasibility.md`.

**Việc 2. Viết crawler** (`61b5891`, `2220eb6`)
- `src/crawler/client.py` — client "lịch sự": rate limit + jitter, retry/backoff theo `Retry-After`, đọc `robots.txt`, circuit breaker dừng hẳn khi gặp 403/challenge, `LegacyTLSAdapter` hạ SECLEVEL chỉ cho domain này (server dùng khoá DH 1024-bit, OpenSSL 3 từ chối) nhưng vẫn verify chứng chỉ.
- `src/crawler/es_query.py` (payload kiểu Elasticsearch), `sources.py` (3 nguồn TBMT / KQLCNT / KHLCNT), `checkpoint.py` (SQLite, theo cặp *nguồn × ngày × trang*), `raw_store.py` (gzip JSONL, 500 bản ghi/file).
- `src/config.py`, `src/logs.py`, `src/text.py` — đọc `config.yaml`, log ra `logs/`, helper chuẩn hoá chữ.

**Việc 3. Script hỗ trợ** (`d85b98d`)
- `scripts/phase0_probe.py` (249 dòng) — khảo sát tự động, ghi `reports/phase0/probe_results.json`.
- `scripts/generate_fixture.py` — sinh dữ liệu tổng hợp để chạy thử pipeline không cần Internet.
- `scripts/make_zip.py` — đóng gói nộp bài.

**Việc 4. Khảo sát Phase 0** (chạy `phase0_probe.py`)
- ~100 request đơn lẻ, cách nhau ≥ 2s, User-Agent ghi mục đích học thuật. Không có 403/429/challenge; 3 request cố ý test giới hạn đều nhận 400 như dự kiến.
- Đọc JavaScript của chính site để tìm endpoint thay vì đoán → phát hiện danh sách render bằng Vue, không nằm trong HTML.
- **Phát hiện chính:**
  - Tìm kiếm nâng cao gắn **reCAPTCHA v3** (gọi không token → HTTP 400). Không vượt, không dùng lại token.
  - Endpoint trang chủ `/o/egp-portal-home/services/smart/search` **không gắn CAPTCHA**, cùng index, nhưng `pageSize ≤ 10` và `totalElements` tối đa 10.000 → phải chia cửa sổ 1 ngày.
  - KQLCNT không có địa điểm → lấy tỉnh qua join KHLCNT theo `planNo`.
  - Không có field nguồn vốn và thời gian thực hiện hợp đồng ở API danh sách.
- **Kết quả:** mẫu 100 TBMT + 50 KQLCNT + 50 KHLCNT (`data/sample/phase0_*.jsonl`); 15/16 field mong muốn có dữ liệu (94%); ước lượng volume từ 16 ngày lấy mẫu trải đều 48 tháng: TB 442 TBMT / 1.510 KQLCNT / 946 KHLCNT mỗi ngày → 48 tháng ≈ 4,2 triệu bản ghi ≈ **9,9 ngày** ở 1 request/2s (S1), 8,4 ngày (S2), 5,2 ngày (S3).

**Việc 5. Chạy thử pipeline trên fixture và sample** (log `all_fixture_*`, `all_sample_*`, 14:39–14:50)
- `run_pipeline.py all --data fixture` chạy xong ~30s; `--data sample` (200 bản ghi thật) chạy được nhưng bước model tự bỏ qua vì dưới `min_rows: 200`.

---

### 27/09/2026 — Hoàn thiện module xử lý & chốt D3

**Việc 6. Hoàn thiện các module sau crawl** (`3333914` → `5c39c7c`, 14:41–14:44)

| Module | File chính | Nội dung |
|---|---|---|
| `src/parse/` | `records.py` (178 dòng) | raw JSONL → bảng phẳng cho TBMT / KQLCNT / KHLCNT |
| `src/clean/` | `normalize.py`, `dedupe.py`, `integrate.py`, `quality.py` | chuẩn hoá ngày/tiền/tỉnh (63 → 34), dedupe theo `ma_tbmt` giữ bản ở bước xa nhất, join KHLCNT, lọc NSNN, báo cáo chất lượng |
| `src/eda/` | `insights.py`, `plots.py` | số liệu insight + 8 biểu đồ EDA |
| `src/model/` | `features.py`, `regression.py`, `anomaly.py`, `clustering.py`, `network.py` | Linear Regression / Random Forest / LightGBM; Rule-based / Isolation Forest / LOF; K-means; Louvain |
| `src/report/` | `build_report.py` | gom số liệu + hình vào `reports/report_assets.md` |
| gốc | `run_pipeline.py`, `config/config.yaml`, `readme.txt`, `pytest.ini` | CLI `crawl/parse/clean/eda/model/report/all`; cấu hình tập trung |

- `config/province_mapping.csv` (63 tỉnh cũ → 34 tỉnh mới) vì sáp nhập hành chính 01/07/2025: giữ 2 cột `tinh_thanh_63` / `tinh_thanh_34`.
- Chọn **time-based split** (6 tháng cuối làm test) và `use_bidder_count: false` để tránh leakage, vì số nhà thầu chỉ biết sau mở thầu.

**Việc 7. Viết unit test** (`d6023a2`)
- `test_anomaly`, `test_clean`, `test_crawler` (resumability bằng client giả), `test_es_query`, `test_normalize` + `conftest.py`.

**Việc 8. Chốt D3 — định nghĩa "vốn ngân sách nhà nước"** (`13a1f74`)
- Quyết định: dùng proxy `planType ∈ {DTPT, TX, DTMS}`, loại `KHAC` (~18% mẫu, chủ yếu vốn tự có của DNNN và nguồn xã hội hoá). Không recon API chi tiết.
- Code: thêm cột heuristic `dau_hieu_von_vay` (từ khoá ODA, vốn vay, WB, ADB, JICA, trái phiếu…) để phân tích độ nhạy; sửa `normalize.py`, `integrate.py`, `quality.py`, `test_normalize.py`, `requirements.md`.

---

### 02/10/2026 — Gate Phase 0 và chuẩn bị full crawl

**Việc 9. Nhóm chốt D1, D2, D4, D5 → mở gate** (`dd4966e`, `e9d31cf`, `59c9abb`, `dcd0956`, `bbd2370`)

| Quyết định | Chốt |
|---|---|
| D1 — dùng endpoint trang chủ (không reCAPTCHA) ở quy mô lớn | Phương án **A** (`approved_option: "A"`), giữ ~1 request/2s, circuit breaker dừng khi 403/challenge |
| D2 — phạm vi & tốc độ | Chiến lược **S2**, 1 tiến trình, 2 đợt: 24 tháng rồi mở rộng 48 tháng; **bắt buộc crawl lại ~3 tháng cuối** trước dataset final |
| D4 — `thoi_gian_thuc_hien_hop_dong` | **Bỏ** khỏi crawl chính (thêm 1 request/gói ≈ gấp 6 lần thời gian) |
| D5 — email liên hệ | Đặt qua biến môi trường `PTVN_CONTACT_EMAIL`, không ghi vào repo |

- Config: `approved_option: "A"`, `months_back: 24`, `extra_filters.kqlcnt = caseKHKQ in [1]` (S2), `user_agent` dùng placeholder `{contact}`.
- `run_pipeline.py`: lệnh `crawl` tự dừng nếu gate đóng hoặc chưa có `PTVN_CONTACT_EMAIL`. Thêm test cho nhánh này.
- Cập nhật `phase0_feasibility.md` §1, §6, §8; `team-plan.md` (thêm việc "crawl lại 3 tháng cuối" cho Data Lead); `readme.txt`; `quality.py` (ghi chú field D4).

**Việc 10. Sự cố: unit test chạy crawl thật** (ghi nhận trong `phase0_feasibility.md` §8)
- *Hiện tượng:* ngay sau khi mở gate, test kiểm tra gate vô tình gọi crawl thật ~2 phút (~80 request, TBMT 30/09–02/10), User-Agent còn placeholder.
- *Xử lý:* dừng, sửa test để luôn ép gate đóng (`dd4966e`). Lượng request vẫn đúng rate limit; dữ liệu hợp lệ nên giữ lại. Checkpoint thử được tách ra `data/checkpoint_local_20261002.sqlite` (28 KB).
- *Bài học:* test không bao giờ được phụ thuộc vào config thật của gate.

**Việc 11. Vẽ sơ đồ thiết kế hệ thống** (`59054ae`)
- `docs/diagram_system_design/`: `diagram1_kien_truc_he_thong.png`, `diagram2_luong_tich_hop_du_lieu.png`, `diagram3_luong_crawler.png`.

**Việc 12. Chạy crawl trên workstation** (log `logs/workstation/`)
- Truy cập workstation qua tunnel pinggy (`ssh_tunnel.log`); full crawl (~4 ngày) chạy trên máy đó thay vì máy cá nhân.
- 17:39:41 — chạy thử 1 ngày (01/09/2026): 64 request, 64 OK, 623 bản ghi (32 TBMT + 200 KHLCNT + 391 KQLCNT), 110,8s, 0 lỗi. Xác nhận crawler chạy đúng trên máy này.
- 17:41:49 — bắt đầu full crawl, cửa sổ 02/10/2024 → 02/10/2026, 3 nguồn.

---

### 02–06/10/2026 — Full crawl đợt 1

**Việc 13. Full crawl 24 tháng** (`full_crawl.log`, `crawl_stats_20261002_174150.json`)
- Kết thúc 06/10 22:10:26. Tiến trình **không bị ngắt** giữa chừng (một lần chạy liên tục).

| Chỉ số | Giá trị |
|---|---|
| Thời gian | 361.716 s ≈ **100,5 giờ ≈ 4,2 ngày** (khớp ước lượng S2 24 tháng = 4,2 ngày) |
| Request | 206.621 · thành công 206.621 · **lỗi 0 · retry 0** · toàn bộ HTTP 200 |
| Bản ghi | 2.056.114 |
| Dung lượng response | 2.979.981.226 byte (~2,98 GB); sau gzip `data/raw` ≈ 432 MB |
| Tốc độ thực tế | ~1,75 s/request, nằm trong khoảng cấu hình `min_delay_s 1,5 + jitter 0,5` |

- Không có 403/429/challenge; circuit breaker không kích hoạt. Các dòng khớp `403`/`429` trong log chỉ là số bản ghi của ngày đó (vd. "403 records").
- Dữ liệu raw được đưa về máy local (thư mục `data/raw` ghi nhận lúc 12/10 12:47).

---

### 12/10/2026 — Chạy pipeline trên dữ liệu thật

**Việc 14. parse → clean → eda → model → report** (log `*_raw_20261012_*.log`)

| Bước | Thời gian | Thời lượng | Kết quả |
|---|---|---|---|
| `parse` | 12:48:36 | ~66 s | 293.560 TBMT · 960.989 KQLCNT · 802.188 KHLCNT (1.652.881 dòng plan-package) |
| `clean` | 12:50:15 | ~88 s | **1.108.989 gói**; join KHLCNT 96,9%; loại 145.560 gói `KHAC` |
| `eda` | 12:52:54 | ~12 s | 8 biểu đồ EDA |
| `model` | 12:53:12 | ~7 phút 47 s | regression, anomaly, K-means, network (chi tiết §3) |
| `report` | 13:01:01 | ~1 s | `reports/report_assets.md` |

Tổng cộng ~13 phút trên máy cá nhân, không cần PySpark. Ra 12 hình (`fig01`–`fig12`) và 12 bảng trong `reports/tables/`.

**Việc 15. Cập nhật tài liệu** (`6798c5b`, 11:51)
- Thêm `docs/requirements_specification.docx` (777 KB).
- Sửa mục 7 (đạo đức / pháp lý) của `readme.txt` — commit này để sót chữ `li` thừa ở đầu dòng 94, đã gỡ ở bước sau (xem §4 #8).

**Việc 16. Kiểm tra lại test** (12/10)
- `python -m pytest`: **27 passed** trong 23 s, không cần Internet.

**Việc 17. Định danh nhà thầu trúng + sửa lỗi `wins_in_window`** (12/10, chưa commit; xử lý vấn đề #4)

Kiểm tra vấn đề #4 trên `packages.parquet` cho thấy hậu tố tên chỉ là phần nhỏ nhất; có 3 lỗi, xếp theo mức ảnh hưởng:

| Lỗi | Quy mô | Cách sửa |
|---|---|---|
| `wins_in_window` gán lệch dòng: `anomaly_frame` gán kết quả `groupby().rolling()` theo vị trí, nhưng pandas 3.0.6 trả các nhóm theo thứ tự khác với frame | 534.383 gói (50,2%) sai số lần thắng; **269.848 gói (25,3%) sai cờ `repeat_winner`**, chỉ 48,2% số cờ đã xuất là đúng. Tổng số cờ không đổi (260.380) nên tỉ lệ 24,4% trông bình thường | `trailing_count()` trong `src/model/features.py`: đếm bằng `searchsorted` trên trục (nhóm, thời gian), không phụ thuộc thứ tự trả về |
| Khoá nhà thầu không ổn định: (a) 54.624 gói có nhiều mã (liên danh / gói nhiều phần) bị coi chuỗi ghép `A \| B` là một nhà thầu; (b) 15.182 gói của nhà thầu chưa đăng ký mang UUID / chuỗi hex sinh mới cho từng kết quả nên không bao giờ lặp | `repeat_winner` bị đếm thiếu: 260.380 → 283.168 gói (24,4% → 26,6%) sau khi sửa | `src/clean/contractors.py`: cột `nha_thau_key`, `so_nha_thau_trung`. Tách từng mã; nhà thầu chưa đăng ký định danh theo tên trong phạm vi một bên mời thầu |
| EDA nhóm theo tên thô: 4.417 mã được ghi dưới nhiều tên; ngược lại 1.146 tên dùng chung cho nhiều mã (vd 25 đơn vị cùng tên "Trung tâm Quan trắc tài nguyên và môi trường") | VNPT 3.340 → 3.351 gói khi gộp 12 cách viết; hậu tố `(LOẠI HÌNH DOANH NGHIỆP: …)` có ở 3.376 gói, gần như chỉ của VNPT (đó là tên đăng ký chính thức) | fig06, fig08, insight và network nhóm theo `nha_thau_key`; cột `nha_thau_chuan` là tên hiển thị đã gộp khoảng trắng và bỏ chú thích loại hình |

- Tên và mã trong API **không cùng thứ tự** (chỉ 12,5% khớp cùng vị trí, 99,2% khớp ở một vị trí nào đó), nên định danh chỉ dựa vào mã, không ghép tên với mã theo vị trí.
- Thay đổi cách đếm cần nêu trong report: thành viên liên danh / nhà thầu trúng một phần được tính một lần thắng; gói nhiều nhà thầu lấy tín hiệu của nhà thầu lặp lại nhiều nhất. Vì vậy top "số gói trúng" (fig06) có thêm các công ty dược. Top "tổng giá trúng" chỉ tính gói 1 nhà thầu vì giá của gói nhiều nhà thầu không tách được.
- Hạn chế còn lại: 7.910 mã chỉ xuất hiện trong gói nhiều nhà thầu nên chưa có tên hiển thị (bảng network in mã); 1.402 gói của nhà thầu chưa đăng ký trùng tên với một nhà thầu có mã tại cùng bên mời thầu nhưng chưa được gộp.
- Chạy lại `clean → eda → model → report` (~11 phút). Test: **50 passed** (thêm `tests/test_contractors.py`, test hồi quy cho lỗi lệch dòng). Số liệu §3.2, §3.5, §3.6 bên dưới đã cập nhật.

---

### 28/11/2026 — Chốt lại phạm vi thời gian (D2)

**Việc 18. Đổi phạm vi final từ "mục tiêu 48 tháng" sang 27/02/2024 → 02/10/2026**
- *Bối cảnh:* còn ~1 tuần tới báo cáo final. Crawl thêm 24 tháng cần ~4,5–5 ngày (1 tiến trình), không còn thời gian đệm cho chạy lại pipeline và cập nhật report.
- *Quyết định của nhóm:* bắt đầu từ **27/02/2024**, ngày Nghị định 24/2024/NĐ-CP (hướng dẫn Luật Đấu thầu 22/2023/QH15, hiệu lực 01/01/2024) có hiệu lực, để toàn bộ gói theo luật mới. Ngày cuối giữ 02/10/2026 như đợt 1. Lý do và giới hạn ghi ở `phase0_feasibility.md` §6 D2.
- *Ước tính* (theo tốc độ thật đợt 1, ~2.075 trang/giờ): ~7 tháng còn lại ≈ 1,5 ngày với 1 tiến trình, ≈ 1 ngày nếu tách 2 tiến trình theo `--sources`; crawl lại TBMT 01/07–02/10/2026 ≈ 2 giờ.
- `config.yaml`: `start_date: "2024-02-27"`, `end_date: "2026-10-02"` (trước là null + `months_back: 24`).
- **Đính chính (02/12):** (a) "toàn bộ gói theo luật mới" không có nghĩa là một khung pháp lý đồng nhất: Luật 90/2025/QH15 (từ 01/07/2025) và Nghị định 214/2025/NĐ-CP (thay Nghị định 24/2024 từ 04/08/2025) đổi quy định giữa kỳ dữ liệu; (b) `phase0_feasibility.md` từng ghi việc thu hẹp phạm vi "không do thiếu thời gian", trái với *Bối cảnh* ở trên. Cả hai đã sửa ở §6 D2.

**Việc 19. Sự cố: site đổi domain** (30/11)
- *Hiện tượng:* crawl đợt 2 dừng ngay request đầu với `HTTP 405 "Request method 'GET' not supported"`.
- *Nguyên nhân:* `muasamcong.mpi.gov.vn` trả `302` về **`muasamcong.mof.gov.vn`** (Bộ KH&ĐT sáp nhập vào Bộ Tài chính). `requests` đi theo redirect và đổi POST thành GET.
- *Kiểm tra domain mới (2 request):* `robots.txt` vẫn `Disallow:` rỗng; endpoint trang chủ trả 200, không reCAPTCHA, schema bản ghi giống hệt (KQLCNT 01/10/2024: 1.470 kết quả).
- *Sửa:* `crawl.base_url` → `https://muasamcong.mof.gov.vn`. `PoliteClient.post_json` không đi theo redirect nữa, và gặp 3xx thì báo lỗi kèm `Location`, để lần sau đổi domain thì thông báo rõ ràng.

---

### 30/11 – 02/12/2026 — Crawl đợt 2 và dataset final

**Việc 20. Crawl đợt 2 + crawl lại TBMT** (trên workstation, giờ lấy từ checkpoint)

| Phần | Bắt đầu → kết thúc | Bản ghi |
|---|---|---|
| KQLCNT 27/02 → 01/10/2024 | 30/11 15:48 → 01/12 01:00 | 187.847 |
| TBMT crawl lại 01/07 → 02/10/2026 | 30/11 15:58 → 17:44 | 35.894 |
| TBMT 27/02 → 01/10/2024 | 30/11 17:44 → 23:24 | 115.383 |
| KHLCNT 27/02 → 01/10/2024 | 30/11 23:24 → 01/12 08:30 | 186.012 |

- **Lệch so với D2 ban đầu:** từ 15:58 ngày 30/11 đến 01:00 ngày 01/12 chạy **2 tiến trình song song** (D2 gốc: 1 tiến trình), tổng tải ~1,1 request/giây. Report cần ghi đúng điều này.
- Có 1 `ReadTimeout` (30/11 20:29), thử lại thành công. Không ngày nào lệch giữa số bản ghi lấy được và tổng server báo; checkpoint đủ 949 ngày liên tục × 3 nguồn.
- 4 thư mục raw chỉ chứa 1 dòng lỗi 405 (trước khi đổi domain), parse tự bỏ qua.

**Việc 21. Chạy lại pipeline trên dataset final** (02/12)
- Lần `all` lúc 09:12 bị ngắt ở bước anomaly (parse, clean, EDA đã xong); 20:14 chạy lại `model` rồi `report`, xong 20:33. Đặt `PYTHONUTF8=1` để hết lỗi ghi log tiếng Việt trên Windows (chỉ ảnh hưởng log, không ảnh hưởng số liệu).
- Kết quả 24 tháng cũ lưu ở `reports/_archive_24m_20261012/` (không commit).

### 03/12/2026 — Dọn dữ liệu thử và sao lưu

**Việc 22. Dọn output chạy thử, sao lưu dataset final**
- Xoá output của `--data fixture` và `--data sample` (`data/fixture`, `data/{interim,processed}/{fixture,sample}`, `reports/_fixture`, `reports/_sample`; 9 MB, tạo lại được bằng script). Giữ `data/sample/` (mẫu thật Phase 0, có trong git). 50/50 test vẫn qua.
- Sao lưu `data/raw`, `data/processed`, `data/checkpoint.sqlite` vào `C:\Users\Tlinh\procurement-backups\final_20261203\` (560 file, ~1 GB). Đã đối chiếu SHA-256 toàn bộ; kiểm tra lại bằng `sha256sum -c SHA256SUMS` trong thư mục đó. Khôi phục: copy thư mục `data/` trong bản sao đè vào repo.
- ⚠️ Bản sao nằm **cùng ổ vật lý** với repo: chống được xoá nhầm và ghi đè, không chống được hỏng ổ hoặc mất máy. Cần thêm một bản ở ổ ngoài hoặc nơi khác.

**Việc 23. Sửa K-means** (việc A, §4.1)
- `src/model/clustering.py` lọc `ty_le_trung_thau` trong [0,3; 1,2] như hai mô hình kia, bỏ 5.885 gói (không chỉ 1 gói cực đoan). Thêm `tests/test_clustering.py` (fail trên code cũ, qua trên code mới); toàn bộ 51 test qua.
- Chạy lại riêng K-means và bước `report`; regression, anomaly, network không đổi. Kết quả ở §3.6.
- Mẫu 10.000 gói dùng tính silhouette cũ cũng chứa outlier khác (tiết kiệm −98.799.999), nên 0,725 không có giá trị so sánh.

**Việc 24. Bài toán 1: thay regression bằng phân loại gói chỉ có 1 nhà thầu** (việc B, §4.1; **nhóm đã chốt 03/12/2026**)
- *Lý do:* 68,3% gói tiết kiệm < 1%, regression có R² test 0,168 và MAE thua baseline trung vị. Số nhà thầu gắn trực tiếp với tính cạnh tranh và có nhãn thật để kiểm chứng.
- *Code:* thêm `src/model/single_bidder.py` và `single_bidder_frame` trong `src/model/features.py`; xoá `src/model/regression.py` (còn trong lịch sử git). `config.yaml`: thêm `history_prior_weight`, bỏ `target`, `use_bidder_count`, `max_train_rows` (giờ dùng toàn bộ dữ liệu, không lấy mẫu).
- *Chống leakage:* lịch sử bên mời thầu chỉ tính gói đã mở thầu trước lúc đăng; ngày mở thầu nhập sai (sớm hơn ngày đăng) được kéo về ngày đăng để gói không thấy nhãn của chính nó (phòng hờ, dữ liệu hiện tại không có trường hợp nào); gói mở thầu sau mốc chia 02/04/2026 bị bỏ khỏi train (2.625 gói). Thời gian mời thầu **không dùng** trong mô hình chính, chỉ có ở bảng ablation.
- *Chọn mô hình:* theo ROC-AUC của cross-validation theo thời gian trong tập train. `regression.py` cũ chọn theo kết quả trên test, nên đây cũng là một sửa đổi về phương pháp.
- *Kiểm tra:* thêm `tests/test_single_bidder.py` (4 test, trong đó có so lịch sử với cách tính vét cạn); toàn bộ 55 test qua. Chạy `all --data fixture` hết pipeline; trên fixture, nơi số nhà thầu không phụ thuộc bên mời thầu, AUC ra 0,50–0,55, đúng như mong đợi khi không có leakage.
- *Dữ liệu thật:* chỉ chạy lại Bài toán 1 và bước `report`. Kết quả regression cũ (bảng, hình, `report_assets.md`) chuyển vào `reports/_archive_regression_20261203/` (không commit).
- *Tài liệu đã sửa:* `requirements.md` (§2.1, §2.3, FR-5, §7.1, §10), `team-plan.md`, `requirements_specification.docx` (v2.2), `diagram1_kien_truc_he_thong.png`, `diagram2_luong_tich_hop_du_lieu.png`, `phase0_feasibility.md` (D4), `README.md`, `docs/README.md`, `readme.txt`. Slide và script progress giữ nguyên vì là bản đã dùng cho mốc giữa kỳ.

**Việc 25. Sửa sơ đồ 3** — `diagram3_luong_crawler.png` (và bản trong `requirements_specification.docx`) ghi "Gọi API (GET)"; sửa thành **POST**, đúng với `src/crawler/sources.py`.

**Việc 26. Sơ đồ kiến trúc bản tiếng Anh, chi tiết hơn** — `docs/diagram_system_design/diagram1_system_architecture_en.png` (slide, báo cáo) và `.pdf` (vector, để in). Sửa chữ trong file `.html` cùng tên rồi chạy `python scripts/render_diagram.py` (cần Chrome hoặc Edge). Bản tiếng Việt giữ lại cho `requirements_specification.docx`.

**Việc 27. Gói report mới cho GitHub release** — `dist/share_20261203/` gồm `reports_20261203.zip` (Bài toán 1 và K-means mới) và `SHA256SUMS.txt`. Dataset không đổi (SHA-256 trùng với release `data-20261202`), nên chỉ cần thay 2 file này trên release.

**Việc 28. Sửa vấn đề #10, #11 và đóng gói lại report**
- #10: mùa vụ giờ là trung bình mỗi tháng lịch, chỉ tính tháng đủ ngày (`month_of_year_share` trong `src/eda/insights.py`): tháng 12 (12,7%), 11 (10,6%), 6 (9,2%), thấp nhất tháng 2 (4,4%).
- #11: dòng ghi nguồn trên hình và `report_assets.md` lấy từ `crawl.base_url`; README, `readme.txt`, `docs/README.md`, `requirements.md` đổi sang `mof.gov.vn`. Chưa đổi: sơ đồ 1 tiếng Việt và `requirements_specification.docx`.
- fig03: bỏ tháng chưa đủ ngày ở hai đầu (02/2024 và 10/2026 làm đường "rơi" giả tạo), tô xám quý chưa đủ ngày, canh cột đúng vị trí quý.
- Chạy lại `eda` và `report`; thêm `tests/test_eda.py` (3 test), toàn bộ 58 test qua. `reports_20261203.zip` được đóng gói lại **cùng tên**: bản đúng có SHA-256 bắt đầu bằng `df18b8d5`, bản đầu tiên (`7673ab0c`) bỏ.

### 06–07/12/2026 — Slide final và bản nháp written report

**Việc 29. Slide final, script, bản nháp report** (việc C, §4.1; các file mới chưa đưa vào git)
- *Quyết định của nhóm (06/12):* slide ~30 trang, trình bày ~20 phút (có thể được kéo dài); report tiếng Anh, định dạng đơn giản, không giới hạn trang; viết nháp đầy đủ để từng người sửa; **ghi rõ tên tổ chức** trong case anomaly (không ẩn danh), vẫn trình bày là tín hiệu thống kê.
- `reports/vietnam_procurement_transparency_final_slides.pptx`: 32 slide chính + 3 backup, giữ template HUST của v4 (giữ lại slide title, nguồn dữ liệu, schema, thank-you và cập nhật số). Script đầy đủ trong speaker notes và `reports/final_presentation_script.md` (~25 phút nếu đọc hết; bản rút gọn ✂ ở 12 slide → ~18 phút + 3 phút demo).
- `reports/final_report_draft.docx`: 29 trang, ~9.400 từ, 15 hình, 14 bảng, phụ lục data dictionary 56 cột.
- *Số liệu mới lấy thêm (không có ở §3):* checkpoint sau crawl final có 2.545.968 bản ghi (KHLCNT 988.200 · TBMT 408.932 · KQLCNT 1.148.836); tổng request ≈ 259.467 (đợt 1: 206.621 · đợt 2: 49.214 · crawl lại TBMT: 3.632). Trong `pages`, dòng `page = -1` là dòng tổng của cả ngày, phải loại khi đếm request.
- *Kiểm tra lại case A/B của slide v4 trên dữ liệu final:* vẫn đúng, nhưng sửa cách mô tả. Case A: bên mời thầu là công ty tư vấn CP Kiến trúc và Xây dựng Cát Tường làm cho 15 trường khác nhau ở Thanh Hóa (không phải "một bên mua"), 14/15 gói được cả 3 thuật toán gắn cờ. Case B: 14 gói sửa chữa sau bão Yagi ở Vân Đồn (bên mời thầu Quang Bách, nhà thầu Anh Vinh), 14/14 được gắn cờ.
- Cặp lớn nhất theo giá trị trong top anomaly: bên mời thầu Hùng Mạnh → nhà thầu Nguyên Dũng (Nghệ An, xây lắp, 03–06/2025): thắng 12/13 gói có KQ, 152,9 tỷ, giá trúng 99,80–99,93% giá gói.

---

## 3. Kết quả

Số liệu dataset final (02/12/2026). Cột "24 tháng" là lần chạy 12/10/2026, để đối chiếu với slide progress.

### 3.1. Dataset

| Chỉ số | Final | 24 tháng |
|---|---|---|
| Phạm vi thời gian (ngày đăng tải) | 27/02/2024 – 02/10/2026 | 02/10/2024 – 02/10/2026 |
| Bản ghi notify thô (TBMT + KQLCNT) | 1.593.673 | 1.254.549 |
| Bị loại do trùng `ma_tbmt` (chủ yếu do crawl lại TBMT) | 35.650 | 0 |
| KHLCNT sau dedupe | 988.198 | 802.186 |
| Tỉ lệ join KHLCNT | 98,4% | 96,9% |
| Bị loại vì không phải NSNN | 167.618 | 145.560 |
| **Gói thầu cuối cùng** | **1.390.405** | 1.108.989 |
| Đã có kết quả (giá trúng) | 1.348.771 (97,0%) | 1.070.058 (96,5%) |
| Có dấu hiệu vốn vay (heuristic) | 605 | 504 |
| Tổng giá gói thầu (tỷ đồng) | ≈ 4.154.832 | ≈ 3.488.140 |

**Field thiếu:** `thoi_gian_thuc_hien_hop_dong` 100% (D4); `gia_trung_thau`, `nha_thau_trung_thau` 3,0% (gói chưa có KQ); `tinh_thanh` 1,8%; `ten_du_an` 1,7%; `so_nha_thau_tham_du` 1,6%; còn lại 0%.

**Bất hợp lệ / outlier:** `gia_trung_thau ≤ 0`: 119 · `gia_trung_thau > gia_goi_thau`: 3.211 · tỉ lệ < 0,3: 4.797 · tỉ lệ > 1,2: 1.088.

### 3.2. EDA

- **Địa lý:** top 5 tỉnh (Hà Nội, Hồ Chí Minh, Hải Phòng, Ninh Bình, Hưng Yên) chiếm 38,3% số gói.
- **Lĩnh vực:** Tư vấn 45%, Hàng hoá 24%, Xây lắp 16%, Phi tư vấn 14%.
- **Mùa vụ:** đỉnh tháng 12/2025. Tính trung bình mỗi tháng lịch (03/2024–09/2026, chỉ tháng đủ ngày): cao nhất là **tháng 12 (12,7%)**, rồi 11 (10,6%), 6 (9,2%); thấp nhất tháng 2 (4,4%).
- **Hình thức:** Chỉ định thầu 71% số gói nhưng chỉ 11,2% tổng giá trị; Cạnh tranh 26%.
- **Trước / từ 04/08/2025 (Nghị định 214/2025):** Chỉ định thầu 63,3% → 79,1% số gói, Cạnh tranh 34,8% → 18,0%; tiết kiệm trung vị nhóm Cạnh tranh 2,0% → 1,9%. Chỉ là mô tả: hai giai đoạn khác nhau về tháng trong năm và có thể có yếu tố khác, chưa kết luận được nguyên nhân là nghị định.
- **Tiết kiệm:** 68,3% gói tiết kiệm < 1%; trung vị Cạnh tranh 2,0%, Chỉ định thầu 0,0%.
- **Cạnh tranh:** trong đấu thầu cạnh tranh, 52,4% gói chỉ có 1 nhà thầu; tiết kiệm trung vị 0,7% (1 nhà thầu) so với 7,4% (≥ 2 nhà thầu).
- **Tập trung:** 13,0% trong 35.169 bên mời thầu (≥ 5 gói) có HHI > 0,25. Nhà thầu có mặt trong nhiều gói trúng nhất: Bảo hiểm Bảo Việt (3.838 gói; lần 24 tháng là VNPT).

### 3.3. Kiểm tra độ lệch dữ liệu ở các tháng gần đây (yêu cầu của `team-plan.md`)

| Tháng đăng | % có KQ (tất cả) | % có KQ (riêng TBMT) | Tất cả, lần 24 tháng |
|---|---|---|---|
| 02/2024 – 02/2026 | 95,9 – 97,9 | 88,3 – 92,0 | 95,9 – 97,9 (từ 10/2024) |
| 03 – 06/2026 (không crawl lại) | 96,9 – 97,6 | 86,9 – 88,9 | 95,9 – 97,9 |
| 07 – 08/2026 (crawl lại) | 97,7 | 89,2 – 89,7 | 08/2026: 95,6 |
| **09/2026** (crawl lại) | 96,8 | **83,5** | 88,8 |
| **10/2026**, đến 02/10 (crawl lại) | 96,4 | **72,4** | 88,9 |

→ Crawl lại có tác dụng, nhưng **TBMT tháng 09–10/2026 vẫn thiếu kết quả** so với mức ~90%. Tỉ lệ gộp che mất điều này vì KQLCNT luôn ~99%. Ghi vào phần hạn chế.

### 3.4. Bài toán 1 — dự đoán gói đấu thầu cạnh tranh chỉ có 1 nhà thầu

Kết quả 03/12/2026. 338.651 gói cạnh tranh có số nhà thầu ≥ 1 (55,1% chỉ có 1 nhà thầu). Train 285.396 (54,4%), test 50.630 gói đăng sau 02/04/2026 (59,4%). 13 feature (danh sách ở `requirements.md` §7.1).

| Mô hình | CV ROC-AUC | Test ROC-AUC | Test PR-AUC | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| Lớp đa số (tham chiếu) | 0,500 | 0,500 | 0,594 | 0,594 | 0,594 | 1,000 | 0,745 |
| Chỉ lịch sử bên mời thầu (tham chiếu) | 0,716 | 0,766 | 0,811 | 0,717 | 0,746 | 0,792 | 0,769 |
| Logistic Regression | 0,747 | 0,788 | 0,837 | 0,718 | 0,747 | 0,794 | **0,770** |
| Random Forest | 0,761 | **0,800** | 0,847 | 0,725 | **0,803** | 0,711 | 0,754 |
| **LightGBM** (chọn theo CV) | **0,764** | **0,800** | 0,847 | **0,726** | 0,799 | 0,721 | 0,758 |

| Nhóm đặc trưng (LightGBM) | Test ROC-AUC |
|---|---|
| Thông tin gói thầu (9 feature, trong đó `qua_mang` luôn = 1 nên không có tác dụng) | 0,727 |
| + lịch sử bên mời thầu | 0,799 |
| + tín hiệu chia nhỏ = mô hình chính | 0,800 |
| + thời gian mời thầu (có thể leakage, không dùng) | 0,812 |

- **Phân nhóm rủi ro:** 10% gói có xác suất dự đoán cao nhất: 93,7% thật sự chỉ có 1 nhà thầu; 10% thấp nhất: 17,6%. Tỉ lệ tăng đều qua 10 nhóm.
- **Feature quan trọng nhất** (permutation, mức giảm ROC-AUC): tỉ lệ gói 1 nhà thầu trong quá khứ của bên mời thầu 0,183; tỉnh 0,043; lĩnh vực 0,026. Tín hiệu chia nhỏ gói gần như không đóng góp, đừng trình bày như một phát hiện.
- **Đọc kết quả cho đúng:**
  - Random Forest và LightGBM ngang nhau; mô hình chỉ hơn mốc "chỉ lịch sử bên mời thầu" 0,034 AUC.
  - F1 ở ngưỡng 0,5 chỉ nhỉnh hơn lớp đa số và thấp hơn mốc lịch sử, nên dùng ROC-AUC làm số đo chính.
  - Xác suất dự đoán thấp hơn thực tế ở cả 10 nhóm, vì tỉ lệ 1 nhà thầu tăng từ 54,4% (train) lên 59,4% (test). Giai đoạn test nằm sau Nghị định 214/2025; chưa kết luận được đó là nguyên nhân.
  - 10,9% gói test thuộc bên mời thầu chưa có lịch sử: AUC 0,741, so với 0,805 ở nhóm có lịch sử.
  - Đây là quan hệ dự đoán, không phải nhân quả. Chỉ có 1 nhà thầu là dấu hiệu cạnh tranh thấp, **không phải bằng chứng vi phạm**.

**Regression % tiết kiệm (đã thay, giữ để giải thích trong report vì sao đổi hướng).** 300.000 dòng lấy mẫu, test 78.380 gói: LightGBM R² 0,168, RMSE 0,0545, MAE 0,0280; baseline trung vị có MAE 0,0243, tốt hơn cả 3 mô hình. Bảng đầy đủ ở `reports/_archive_regression_20261203/`.

### 3.5. Bài toán 2 — điểm bất thường thống kê

1.342.885 gói có kết quả; mỗi thuật toán gắn cờ top 5% = 67.144 gói.

| Số thuật toán đồng thuận | Số gói | 24 tháng |
|---|---|---|
| 0 | 1.162.172 | 921.590 |
| 1 | 161.156 | 128.771 |
| 2 | 18.395 | 14.168 |
| 3 | **1.162** | 903 |

| Cặp | Jaccard (gói bị gắn cờ) | Spearman (điểm) |
|---|---|---|
| Rule-based ↔ Isolation Forest | 0,052 | 0,088 |
| Rule-based ↔ LOF | 0,019 | −0,073 |
| Isolation Forest ↔ LOF | 0,104 | 0,284 |

- Ba thuật toán **ít trùng nhau** (như lần trước). Rule-based: 100% gói bị gắn cờ có 1 nhà thầu. LOF: 72,0% là chỉ định thầu (toàn bộ: 72,9%), nên gần như không chọn theo tín hiệu cạnh tranh. `repeat_winner` = 27,9% số gói.
- Danh sách top 20 **thay đổi nhiều**: chỉ 4/20 gói trùng với lần 24 tháng. Top 10 giờ thuộc **5 cặp bên mời thầu–nhà thầu** (trước là 2), 5–12 gói thắng trong 180 ngày, tỉ lệ giá trúng 98,8–99,9%. Slide nào nêu ví dụ cụ thể phải lấy lại từ `reports/tables/anomaly_top.csv`.
- ⚠️ Đây là **điểm bất thường thống kê**, không phải kết luận vi phạm. Bước *đối chiếu định tính với tin thanh tra/kiểm toán công khai* vẫn để trống (R5 bổ sung).

### 3.6. Tuỳ chọn — K-means và network

- **K-means** (chạy lại 03/12, sau khi lọc outlier): 1.342.886 gói, k tốt nhất = 3 trong khoảng thử 3–8, silhouette **0,678** (tính trên mẫu 10.000 gói).

| Cụm | Số gói | Giá gói trung vị (tỷ) | Tiết kiệm trung vị | Số nhà thầu TB | % chỉ định thầu | Lĩnh vực chính |
|---|---|---|---|---|---|---|
| 0: chỉ định thầu, gói nhỏ | 995.280 (74,1%) | 0,076 | 0,0% | 0,0 (*) | 97,9% | Tư vấn |
| 1: cạnh tranh, ít nhà thầu | 291.409 (21,7%) | 1,618 | 1,1% | 1,4 | 0,0% | Xây lắp |
| 2: nhiều nhà thầu, tiết kiệm cao | 56.197 (4,2%) | 0,987 | 27,8% | 4,8 | 7,8% | Hàng hoá |

  (*) Nguồn ghi `so_nha_thau_tham_du = 0` cho chỉ định thầu: nghĩa là không có số liệu dự thầu, không phải không có nhà thầu. Cụm 0 tách ra chủ yếu do hai cột hình thức lựa chọn nhà thầu, nên phần đáng nói là sự khác nhau giữa cụm 1 và 2. K-means chỉ mô tả, không giải thích nguyên nhân.
- **Network (Louvain):** 200.116 nút, 816.614 cạnh, 1.627 cộng đồng, trong đó 171 cộng đồng có ≥ 2 bên mời thầu (123 trong số này khép kín hoàn toàn, tỉ lệ 1,0).

---

## 4. Vấn đề còn mở / việc cần làm

### 4.1. Việc cần làm tiếp (cập nhật 03/12/2026 — đọc trước khi bắt đầu phiên mới)

Dataset final đã xong (`data/processed/packages.parquet`, 1.390.405 gói). File này **vẫn chứa outlier giá**: mọi phân tích dùng giá trúng hoặc % tiết kiệm phải tự lọc `ty_le_trung_thau` trong [0,3; 1,2].

**[x] Việc A. Sửa K-means** — xong 03/12/2026, xem Việc 23 và §3.6.

**[x] Việc B. Chốt Bài toán 1** — nhóm chốt 03/12/2026: thay regression bằng phân loại gói chỉ có 1 nhà thầu, đã triển khai bước đầu. Xem Việc 24 và §3.4.

**[~] Việc C. Đưa Bài toán 1 mới vào written report và slide final** — bản nháp xong 07/12/2026 (Việc 29). Còn lại:
- **09/12/2026: chia lại việc cho đều**, xem `team-plan.md` mục "Phân công giai đoạn cuối". Bảng owner trong report, bảng người nói trong script và tên người nói trong speaker notes của slide đã cập nhật theo bảng mới; tên thành viên đã điền vào bảng đóng góp §11.
- Từng thành viên sửa phần mình trong `reports/final_report_draft.docx` (bảng phân công ở trang "Notes for the team", xoá trang đó trước khi nộp), điền các chỗ **[TODO]**: nội dung đóng góp và tỷ lệ ở bảng §11.
- R5 (anomaly track): đối chiếu định tính top case với tin thanh tra/kiểm toán công khai, viết vào §5.7 của report.
- Tên người trình bày đã có trong `reports/final_presentation_script.md` (09/12); tập dượt theo bản rút gọn (✂) cho mốc 20 phút.

### 4.2. Danh sách vấn đề

| # | Vấn đề | Mức | Hướng xử lý |
|---|---|---|---|
| 1 | ~~KQ bị thiếu ở 09–10/2026~~ | Thấp | ✅ Đã crawl lại (Việc 20). Còn lại: TBMT 09–10/2026 mới đạt 83,5% / 72,4%, ghi vào hạn chế (§3.3) |
| 2 | ~~Chưa crawl đợt 2~~ | — | ✅ Đã xong 01/12/2026 (Việc 20) |
| 3 | ~~K-means bị outlier làm hỏng cụm, silhouette 0,725~~ | — | ✅ Đã sửa 03/12/2026 (Việc 23); silhouette mới 0,678 |
| 4 | ~~Tên nhà thầu còn hậu tố kiểu `(LOẠI HÌNH DOANH NGHIỆP: CÔNG TY TNHH)` (thấy ở top nhà thầu, 3.340 gói)~~ | — | ✅ Đã sửa 12/10/2026 (chưa commit), xem Việc 17. Hậu tố chỉ là phần nhỏ; lỗi chính là `wins_in_window` gán lệch dòng |
| 5 | Outlier giá chưa quyết định xử lý (3.211 gói giá trúng > giá gói; 119 gói giá ≤ 0; 4.835 gói có tỉ lệ hợp lệ nhưng giá gói < 1 triệu đồng, thấp nhất 1 đồng) | Thấp–TB | Xác định đây là lỗi nhập liệu hay có thật; ghi quyết định vào `config.yaml` (`ratio_outlier_*`) |
| 6 | ~~Regression R² thấp (0,168), baseline trung vị thắng về MAE~~ | — | ✅ Đã thay bằng phân loại gói 1 nhà thầu 03/12/2026 (Việc 24) |
| 7 | Anomaly: 3 phương pháp ít đồng thuận; chưa có đối chiếu định tính | Thấp | R5 tìm vài vụ có tin thanh tra/kiểm toán công khai để đối chiếu; trình bày theo "tín hiệu" chứ không "vi phạm" |
| 8 | ~~`readme.txt` dòng 94 có `li` thừa (commit `6798c5b`) và ghi "19 test" trong khi thực tế 27 test~~ | — | ✅ Đã sửa 12/10/2026 (chưa commit) |
| 9 | Written report chưa viết | — | Dùng `reports/report_assets.md` + §3 nhật ký này làm nguyên liệu |
| 10 | ~~Câu mùa vụ trong `eda_insights.md` ("tháng 6 chiếm 10,7%") bị lệch~~ | — | ✅ Đã sửa 03/12/2026 (Việc 28) |
| 11 | ~~Dòng ghi nguồn trên hình và `report_assets.md` vẫn là `mpi.gov.vn`~~ | — | ✅ Đã sửa 03/12/2026 (Việc 28) |

---

## 5. Nguồn số liệu & cách tái lập

| Số liệu | Nằm ở đâu |
|---|---|
| Khảo sát Phase 0 | `reports/phase0/probe_results.json`, `reports/phase0_feasibility.md` |
| Thống kê crawl | `logs/workstation/crawl_stats_20261002_174150.json`, `logs/workstation/full_crawl.log` |
| Parse / clean / model | `logs/parse_raw_*.log`, `clean_raw_*.log`, `model_raw_*.log` (12/10); `all_raw_20261202_*.log`, `model_raw_20261202_*.log` (final); `model_single_bidder_raw_20261203_*.log` (Bài toán 1 mới) |
| Chất lượng dữ liệu | `reports/data_quality.md` |
| Kết quả EDA, model, anomaly | `reports/report_assets.md`, `reports/tables/*.csv|json`, `reports/figures/*.png` |
| Tỉ lệ có KQ theo tháng (§3.3) | tính trực tiếp từ `data/processed/packages.parquet` (02/12) |

```bash
# Tái lập từ dữ liệu raw đã có
python run_pipeline.py all                 # parse → clean → eda → model → report (~13 phút)

# Crawl (cần đặt email liên hệ; gate đã mở: approved_option "A")
$env:PTVN_CONTACT_EMAIL="ten@sis.hust.edu.vn"
python run_pipeline.py crawl [--sources tbmt,kqlcnt,khlcnt] [--start YYYY-MM-DD --end YYYY-MM-DD]

# Kiểm thử, không cần Internet
python -m pytest                           # 58 passed
```

## 6. Lịch sử commit

| Ngày | Commit | Nội dung |
|---|---|---|
| 25/09 | `cfcbe2c` | Tài liệu ban đầu, requirements, team-plan |
| 25/09 | `61b5891` | Crawler: checkpoint, client, es_query, raw_store, sources |
| 25/09 | `2220eb6` | config, logs, text helper |
| 25/09 | `d85b98d` | scripts: generate_fixture, make_zip, phase0_probe |
| 27/09 | `3333914` | clean: dedupe, integrate, normalize, quality |
| 27/09 | `ec1baae` | eda: insights, plots |
| 27/09 | `8281fe1` | model: anomaly, clustering, network, regression, features |
| 27/09 | `f74bf73` | parse: records |
| 27/09 | `d1216c3` | report: build_report |
| 27/09 | `d6023a2` | unit tests |
| 27/09 | `10a2a69` | probe_results.json, sample data, province_mapping |
| 27/09 | `5c39c7c` | run_pipeline, config, readme.txt, .gitignore, pytest.ini |
| 27/09 | `13a1f74` | D3: proxy nguồn vốn, heuristic `dau_hieu_von_vay` |
| 02/10 | `dd4966e` | quality notes D4, test gate luôn đóng |
| 02/10 | `e9d31cf` | config: contact email, `months_back` |
| 02/10 | `59c9abb` | Docs: gate decision D1–D5 |
| 02/10 | `59054ae` | 3 sơ đồ thiết kế hệ thống |
| 02/10 | `dcd0956` | Email liên hệ qua biến môi trường + validate trong pipeline |
| 02/10 | `bbd2370` | Docs: biến môi trường, User-Agent |
| 12/10 | `6798c5b` | Thêm `requirements_specification.docx`, sửa mục đạo đức/pháp lý |
