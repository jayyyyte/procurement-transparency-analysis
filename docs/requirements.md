# Đặc tả yêu cầu dự án phân tích minh bạch đấu thầu đầu tư công Việt Nam

**Phiên bản 2.3** · Cập nhật ngày 15/12/2026 · Khởi tạo ngày 25/09/2026

Đồ án môn Introduction to Data Science (IT4142E), SOICT – Đại học Bách khoa Hà Nội. [Bản Word](requirements_specification.docx) trình bày chi tiết các yêu cầu và sơ đồ thiết kế.

## 1. Mục tiêu

Từ dữ liệu công khai do nhóm tự thu thập, xây dựng bảng dữ liệu cấp gói thầu để trả lời ba câu hỏi.

1. Quy mô, hình thức lựa chọn nhà thầu và mức tiết kiệm khác nhau thế nào theo thời gian, địa phương và lĩnh vực?
2. Tại thời điểm đăng thông báo, có thể dự đoán gói cạnh tranh sẽ chỉ có một nhà thầu tham dự hay không?
3. Khi đã có kết quả, những gói nào có tín hiệu cạnh tranh khác thường và tín hiệu nào giải thích thứ hạng của chúng?

Hai bài toán mô hình dùng **hai tập gói khác nhau**. Dự đoán trước mở thầu chỉ dùng thông tin sẵn có khi đăng. Chấm điểm sau công bố kết quả có thể dùng giá trúng và lịch sử thắng thầu. Điểm số chỉ mô tả bất thường thống kê, không chứng minh vi phạm hay gian lận.

## 2. Phạm vi

### 2.1 Trong phạm vi

Thu thập toàn quốc, mọi lĩnh vực, từ **27/02/2024 đến hết 02/10/2026**. Phạm vi ngân sách nhà nước (NSNN) gồm cả đầu tư phát triển và chi thường xuyên theo quy ước tại mục 3.5. Pipeline xử lý ba loại thông tin.

| Ký hiệu | Loại thông tin | Vai trò |
|---|---|---|
| TBMT | Thông báo mời thầu | Mô tả gói, thời điểm mời thầu và kết quả cập nhật trên thông báo |
| KHLCNT | Kế hoạch lựa chọn nhà thầu | Bổ sung dự án, loại kế hoạch, địa điểm và tổng mức đầu tư |
| KQLCNT | Kết quả lựa chọn nhà thầu | Bổ sung các kết quả công bố cùng kế hoạch theo chiến lược S2 |

### 2.2 Ngoài phạm vi

- Không dùng bộ dữ liệu có sẵn, mạng xã hội, nguồn yêu cầu đăng nhập hoặc biện pháp vượt CAPTCHA và giới hạn truy cập.
- Loại lựa chọn nhà đầu tư, dự án PPP và các gói ngoài bộ lọc ở mục 3.5.
- Không xây dựng hệ thống giám sát thời gian thực hoặc đưa ra kết luận về sai phạm của cá nhân, tổ chức.

### 2.3 Các giai đoạn và điều kiện chuyển bước

| Giai đoạn | Điều kiện kiểm tra | Bằng chứng |
|---|---|---|
| 0. Khảo sát | Thử 50–100 TBMT, xác minh ≥ 80% trường mục tiêu và chốt phương án truy cập trước khi thu thập toàn bộ | [Báo cáo khả thi, mục 1 và 6](../reports/phase0_feasibility.md) |
| 1. Thu thập | Kiểm tra độ phủ theo nguồn và ngày, lỗi và tiến độ | `data/raw/`, `data/checkpoint.sqlite`, `logs/` |
| 2. Tích hợp | Mỗi mã thông báo còn một dòng, có thống kê ghép, loại và thiếu dữ liệu | `packages.parquet`, `data_quality.md` |
| 3. Phân tích khám phá (EDA) | Có ít nhất 5 biểu đồ kèm nhận định | `figures/`, `eda_insights.md` |
| 4. Mô hình | So sánh phân loại trên cùng tập kiểm tra và đo đồng thuận giữa các cách chấm điểm | `tables/single_bidder_*`, `tables/anomaly_*` |
| 5. Đóng gói | Cài đặt và chạy lại theo hướng dẫn trên máy sạch | Mã nguồn ZIP, `readme.txt` và báo cáo viết |

## 3. Nguồn và cấu trúc dữ liệu

### 3.1 Nguồn chính

Hệ thống mạng đấu thầu quốc gia tại [muasamcong.mof.gov.vn](https://muasamcong.mof.gov.vn). Tên miền `muasamcong.mpi.gov.vn` trong báo cáo khảo sát là địa chỉ cũ.

### 3.2 Kết quả khảo sát

Ngày 25/09/2026, nhóm khảo sát 100 TBMT, 50 KQLCNT và 50 KHLCNT. API danh sách cung cấp 15/16 trường mục tiêu nếu tính cả chỉ báo thay thế cho nguồn vốn, hoặc 14/16 nếu chỉ tính trường trực tiếp. Nhóm chọn phương án A ngày 02/10/2026 và cập nhật phạm vi thời gian ngày 28/11/2026.

### 3.3 Cách thu thập đã xác minh

- Gửi POST JSON tới `/o/egp-portal-home/services/smart/search` của trang chủ. Không cần dựng trang bằng JavaScript hay tải từng trang chi tiết. Loại trừ tìm kiếm nâng cao có reCAPTCHA.
- Chia truy vấn theo nguồn và ngày, tối đa 10 bản ghi mỗi trang và 10.000 kết quả mỗi truy vấn. Khi chạm giới hạn cần kiểm tra độ phủ trước khi coi ngày đó là đầy đủ.
- Với S2, lấy kết quả đã cập nhật trên TBMT và chỉ truy vấn KQLCNT riêng khi `caseKHKQ=1`. TBMT lấy quá sớm có thể thiếu kết quả. Phải kiểm tra lại các tháng cuối kỳ, kể cả sau khi thu thập bổ sung.

### 3.4 Các trường chính của `data/processed/packages.parquet`

| Nhóm | Trường | Ý nghĩa và quy tắc |
|---|---|---|
| Định danh | `ma_tbmt`, `ma_khlcnt` | `notifyNo` xác định dòng gói thầu. `planNo` nối nhiều gói với một kế hoạch. |
| Mô tả | `ten_goi_thau`, `ten_du_an`, `chu_dau_tu` | Lấy tên dự án từ kế hoạch, ưu tiên `pname` rồi `name`. |
| Bên mời thầu | `ben_moi_thau`, `ma_ben_moi_thau` | Dùng thông tin chủ đầu tư nếu thiếu thông tin bên mời thầu. |
| Địa bàn | `tinh_thanh_63`, `tinh_thanh_34`, `tinh_thanh` | Giữ hai cách phân địa bàn nếu xác định được. Phân tích chung theo 34 tỉnh/thành. |
| Phân loại | `linh_vuc`, `hinh_thuc_lua_chon_nha_thau`, `hinh_thuc_nhom`, `phuong_thuc`, `qua_mang` | Phân biệt hình thức lựa chọn với phương thức đấu thầu. |
| Ngân sách | `plan_type`, `nguon_von`, `dau_hieu_von_vay` | Mã kế hoạch, nhãn tương ứng và cờ từ khóa theo mục 3.5. |
| Giá | `gia_goi_thau`, `gia_trung_thau`, `co_ket_qua` | Đơn vị VNĐ. Có giá trúng thì `co_ket_qua` là đúng. |
| Tỷ lệ | `ty_le_trung_thau`, `tiet_kiem_pct` | Chia giá trúng cho giá gói dương. Mức tiết kiệm lưu bằng 1 trừ tỷ lệ này, nhân 100 khi hiển thị %. |
| Nhà thầu | `so_nha_thau_tham_du`, `nha_thau_trung_thau`, `nha_thau_key`, `so_nha_thau_trung` | Tách số tham dự khỏi số trúng. Một gói có thể có nhiều đơn vị trúng. |
| Thời gian | `ngay_dang_tai`, `thoi_diem_dong_mo_thau`, `thoi_diem_mo_thau`, `ngay_dang_kqlcnt` | Lần lượt là ngày đăng, hạn đóng, lúc mở và ngày công bố kết quả theo giờ Việt Nam. |
| Trường thiếu | `thoi_gian_thuc_hien_hop_dong` | Giữ cột để tương thích. API danh sách không cung cấp giá trị trong bộ dữ liệu đã chốt. |

### 3.5 Quy tắc xác định phạm vi

- Cấu hình tại [config/config.yaml](../config/config.yaml). Tham số `--start` và `--end` ghi đè ngày cấu hình. Chỉ dùng `months_back` (24 tháng) khi không đặt ngày bắt đầu.
- Dùng `planType` làm chỉ báo gần đúng cho NSNN. Giữ `DTPT` (đầu tư phát triển), `TX` (chi thường xuyên) và `DTMS` (dự toán mua sắm). Loại `KHAC` và mã còn thiếu sau khi ghép. Muốn phân tích riêng đầu tư phát triển, đặt `clean.nsnn_plan_types` thành `[DTPT]`.
- Không xác định được chính xác nguồn vốn từng gói. Từ khóa ODA, vốn vay, trái phiếu trong tên dự án hoặc gói chỉ phục vụ phân tích độ nhạy.

## 4. Yêu cầu chức năng

| Mã | Yêu cầu | Đầu ra hoặc cách kiểm tra |
|---|---|---|
| FR-1 | Chọn nguồn và khoảng ngày, chỉ chạy khi `crawl.approved_option` là `A` và có email liên hệ trong `PTVN_CONTACT_EMAIL`. Ghi tiến độ theo nguồn, khoảng ngày và trang. | Kiểm tra nhật ký yêu cầu, lỗi, lần thử lại và khả năng tiếp tục từ SQLite. |
| FR-2 | Lưu phản hồi JSON nén theo đợt tối đa 500 phản hồi, có thời điểm thu thập. Cho phép phân tích lại từ dữ liệu thô. | `data/raw/` → `data/interim/` gồm `notices.parquet`, `plans.parquet`, `plan_packages.parquet`. |
| FR-3 | Chuẩn hóa, loại trùng, ghép kế hoạch, lọc theo mục 3.5 và định danh nhà thầu. | `data/processed/packages.parquet` và `reports/data_quality.md` ghi số dòng bị loại, tỷ lệ ghép, tỷ lệ thiếu và ngoại lai. |
| FR-4 | Phân tích quy mô theo tỉnh, lĩnh vực, thời gian, cơ cấu hình thức, mức tiết kiệm và nhà thầu dẫn đầu theo số gói và giá trị trúng. | `reports/eda_insights.md`, bảng CSV và biểu đồ PNG. |
| FR-5 | So sánh mô hình phân loại và phương pháp chấm điểm theo mục 7. Bỏ qua từng bài toán nếu có dưới 200 dòng đủ điều kiện theo cấu hình mặc định. | Bảng so sánh, kết quả đánh giá và giải thích trong `reports/tables/`. |
| FR-6 | Cho phép chạy riêng từng bước hoặc chạy liên tiếp từ `parse` đến `report` bằng `python run_pipeline.py all`. Chạy `crawl` riêng. | `reports/report_assets.md` tổng hợp số liệu và hình cho báo cáo viết. |

**Quy tắc tích hợp của FR-3**

1. Gộp TBMT và KQLCNT vào bảng thông báo. Với mỗi `ma_tbmt`, ưu tiên bước xa nhất trong quy trình, sau đó phiên bản cao nhất rồi lần công bố mới nhất. Giữ phiên bản cao nhất của mỗi `ma_khlcnt`.
2. Ghép trái thông báo với kế hoạch theo `ma_khlcnt`. Bổ sung chủ đầu tư, địa bàn và loại kế hoạch còn thiếu. Báo cáo đo tỷ lệ ghép qua số dòng có tên dự án từ kế hoạch trước khi lọc NSNN.
3. Ưu tiên mã hệ thống của nhà thầu. Nếu thiếu mã, dùng tên chuẩn hóa trong phạm vi từng bên mời thầu. Không ghép mã với tên theo vị trí trong danh sách. Tách từng đơn vị khi đếm số lần thắng của liên danh hoặc gói nhiều phần.
4. Giữ ngoại lai trong bảng gốc đã tích hợp. Khi phân tích giá trúng và tiết kiệm, chỉ dùng tỷ lệ trúng thầu từ 0,3 đến 1,2, kể cả hai biên. Không dùng điều kiện này để chọn mẫu dự đoán trước mở thầu.

## 5. Yêu cầu phi chức năng

| Mã | Yêu cầu và cách kiểm tra |
|---|---|
| NFR-1 | Tôn trọng `robots.txt`, khai báo User-Agent và email liên hệ. Mặc định chờ 1,5–2 giây giữa các yêu cầu, thử lại tối đa 5 lần với thời gian chờ tăng dần, dừng sau 10 lỗi liên tiếp. |
| NFR-2 | Sau gián đoạn, chạy lại cùng tham số phải bỏ qua trang đã hoàn tất. Đối chiếu checkpoint và số dòng sau loại trùng. |
| NFR-3 | Ghi phiên bản thư viện, cấu hình và nguồn đầu vào. Dùng hạt giống ngẫu nhiên 42 để tái lập trên cùng dữ liệu. |
| NFR-4 | Lưu nhật ký thu thập và huấn luyện trong `logs/` để truy vết lỗi và kích thước mẫu. |
| NFR-5 | Dùng Parquet cho bảng lớn. Giới hạn mẫu huấn luyện LOF ở 150.000 dòng và chấm điểm toàn tập đủ điều kiện. |
| NFR-6 | Đặt đường dẫn, thời gian thu thập và ngưỡng phân tích chính trong cấu hình. |
| NFR-7 | Chạy `python -m pytest` không cần mạng. Tách đầu ra `sample` và `fixture` khỏi kết quả chính thức. |
| NFR-8 | Chỉ sử dụng dữ liệu công khai. Nêu giới hạn diễn giải khi trình bày điểm bất thường. |

## 6. Công nghệ và cách chạy

Python, requests và PyYAML phục vụ thu thập và cấu hình. SQLite lưu tiến độ. pandas, NumPy và PyArrow xử lý dữ liệu. Matplotlib tạo biểu đồ. scikit-learn, LightGBM và NetworkX phục vụ mô hình và phân tích mạng.

Xem [hướng dẫn cài đặt](../readme.txt) và [danh sách thư viện](../requirements.txt). Sau khi cài đặt, có thể kiểm tra ngoại tuyến bằng các lệnh sau.

~~~bash
python -m pytest
python scripts/generate_fixture.py
python run_pipeline.py all --data fixture
python run_pipeline.py all --data sample
~~~

Kết quả thử nằm trong `reports/_fixture/` và `reports/_sample/`. Dữ liệu tổng hợp chỉ dùng để kiểm thử. Mẫu khảo sát nhỏ có thể không đủ để chạy mô hình. Với dữ liệu thật, chạy `python run_pipeline.py crawl` rồi `python run_pipeline.py all`. Nếu đã có dữ liệu thô, chỉ cần lệnh thứ hai.

## 7. Phương pháp và đánh giá

### 7.1 Dự đoán gói cạnh tranh chỉ có một nhà thầu

Nhóm chọn phân loại thay cho hồi quy mức tiết kiệm ngày 03/12/2026. [Nhật ký mục 3.4](work-log.md) ghi kết quả so sánh.

- **Mẫu và nhãn.** Chọn nhóm Cạnh tranh, giá gói dương, có ngày đăng, mã bên mời thầu và số nhà thầu tham dự ≥ 1. Gán 1 nếu đúng một đơn vị tham dự, 0 nếu từ hai đơn vị. Loại bản ghi thiếu số tham dự hoặc ghi 0.
- **Đặc trưng.** Dùng lĩnh vực, tỉnh, hình thức, loại kế hoạch, phương thức, log giá gói, năm, tháng, đấu thầu qua mạng, tỷ lệ một nhà thầu và số gói đã mở của bên mời thầu, số gói đăng trong 30 ngày và tỷ trọng giá gói trong tổng mức đầu tư kế hoạch.
- **Kiểm soát rò rỉ.** Lịch sử chỉ tính nhãn đã biết trước lúc đăng gói đang xét. Dùng giờ mở thầu, nếu thiếu thì dùng giờ đóng, và không tính trước ngày đăng. Loại giá trúng, mức tiết kiệm và số tham dự hiện tại khỏi đầu vào. Chỉ thử thời gian mời thầu trong phân tích bổ sung vì hạn đóng có thể đã được gia hạn.
- **So sánh.** Đối chiếu Logistic Regression, Random Forest và LightGBM với hai mốc tham chiếu là lớp đa số và lịch sử bên mời thầu. Nếu thiếu LightGBM, ghi rõ việc dùng HistGradientBoosting thay thế.
- **Đánh giá.** Giữ 6 tháng cuối theo ngày đăng làm tập kiểm tra. Loại khỏi tập huấn luyện các nhãn chưa biết tại mốc chia. Chọn mô hình bằng kiểm định chéo 5 phần theo thời gian trên tập huấn luyện. Báo cáo ROC-AUC chính cùng PR-AUC, accuracy, precision, recall, F1 và Brier. Đánh giá đóng góp của đặc trưng bằng hoán vị và thử bỏ từng nhóm.

### 7.2 Chấm điểm bất thường sau khi có kết quả

Chọn gói đã có giá trúng, tỷ lệ hợp lệ theo FR-3, có định danh nhà thầu trúng và bên mời thầu. Dùng ngày đăng kết quả, thay bằng ngày đăng thông báo nếu thiếu. Tập này bao gồm cả chỉ định thầu.

| Thành phần điểm quy tắc | Trọng số | Cách tính mặc định |
|---|---|---|
| Một nhà thầu | 40% | Bằng 1 khi gói cạnh tranh có đúng một nhà thầu tham dự, còn lại bằng 0. |
| Giá trúng sát giá gói | 30% | Tăng tuyến tính từ 0 ở mức 95% đến 1 ở mức 99%, giới hạn trong khoảng 0–1. |
| Thắng lặp lại | 30% | Số lần thắng tại cùng bên mời thầu trong 180 ngày chia cho 6, tối đa 1. Giải thích tín hiệu từ 3 lần thắng. Với nhiều đơn vị trúng, lấy số lần lớn nhất. |

So sánh điểm quy tắc với **Isolation Forest** và **Local Outlier Factor (LOF)**. Mỗi phương pháp gắn cờ 5% gói có điểm cao nhất. Tính Jaccard giữa các tập gắn cờ và tương quan Spearman giữa các dãy điểm. Xếp hạng theo số phương pháp đồng thuận rồi theo phân vị trung bình, trình bày 20 gói đầu kèm giải thích. Không có nhãn vi phạm để suy ra độ chính xác phát hiện gian lận.

### 7.3 Phân tích mở rộng

Hai tùy chọn `optional.kmeans` và `optional.network` mặc định bật. K-means phân nhóm theo giá, tiết kiệm, số nhà thầu và hình thức lựa chọn, chọn số cụm bằng silhouette. NetworkX phân tích cộng đồng trên mạng bên mời thầu – nhà thầu trúng.

## 8. Sản phẩm bàn giao

Nộp một tệp ZIP mã nguồn, `readme.txt` và báo cáo viết. Báo cáo phải mô tả bài toán, dữ liệu tự thu thập, các mô-đun chính, phương pháp, đánh giá thực nghiệm, kết luận, khó khăn và cách xử lý. Bảng và hình do pipeline tạo là tài liệu đầu vào cho báo cáo.

## 9. Giới hạn của bộ dữ liệu đã chốt

Theo [nhật ký mục 3.1–3.3](work-log.md), lần tích hợp ngày 02/12/2026 có **1.390.405 gói**, trong đó **1.348.771 gói có giá trúng**. Đây là mốc đối chiếu cho lần chạy đó. Dữ liệu công khai có thể thay đổi khi thu thập lại.

- Sau khi thu thập bổ sung, tỷ lệ TBMT có kết quả tháng 09/2026 là 83,5% và từ 01 đến 02/10/2026 là 72,4%. Ghi rõ tháng 10 chỉ có hai ngày và tách TBMT khỏi KQLCNT khi đánh giá độ phủ.
- Sai lệch có thể phát sinh từ chỉ báo nguồn vốn, kế hoạch không ghép được, tên nhà thầu thiếu mã và giá nhập sai. Báo cáo số dòng còn lại sau mỗi bộ lọc, tránh dùng tổng số gói làm mẫu số cho cả hai mô hình.

## 10. Tiêu chí nghiệm thu

Các đường dẫn báo cáo dưới đây tính từ `reports/` sau khi chạy trên dữ liệu thật.

- [ ] Đối chiếu quyết định Phase 0, phạm vi ba nguồn, nhật ký lỗi và tiến độ với cấu hình.
- [ ] Xác minh `ma_tbmt` duy nhất, loại kế hoạch hợp lệ và số dòng khớp `data_quality.md`. Kiểm tra tỷ lệ thiếu và ngoại lai.
- [ ] Có ít nhất 5 biểu đồ trong `figures/` kèm nhận định trong `eda_insights.md`.
- [ ] `tables/single_bidder_comparison.csv` có hai mốc tham chiếu và ba mô hình. Kiểm tra ngày chia, số dòng và các thước đo trong `tables/single_bidder_metrics.json`.
- [ ] `tables/anomaly_agreement.csv` so sánh đủ ba cặp phương pháp. `tables/anomaly_top.csv` có giải thích tín hiệu. Báo cáo nêu giới hạn diễn giải.
- [ ] Kiểm tra `report_assets.md`, tài liệu hướng dẫn, khai báo thư viện và gói mã nguồn. Chạy kiểm thử và tái lập pipeline trên máy sạch trước khi nghiệm thu.
