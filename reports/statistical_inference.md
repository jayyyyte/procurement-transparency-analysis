# Suy luận thống kê — cạnh tranh và tiết kiệm (hình 07)

Trong 369,040 gói cạnh tranh, giữ **317,124** gói của 33,672 bên mời thầu. Loại 51,916 gói thiếu mã đơn vị, có tỷ lệ tiết kiệm không xác định hoặc số nhà thầu không hợp lệ. Tiết kiệm = 100 × (1 − giá trúng / giá gói). Mỗi gói có trọng số bằng nhau.

**Chênh lệch trung vị Δ = nhóm ≥2 trừ nhóm 1 nhà thầu.**

| Phạm vi | Số gói 1 | Số gói ≥2 | Trung vị 1 (%) | Trung vị ≥2 (%) | Δ (điểm %) |
|---|---:|---:|---:|---:|---:|
| Toàn bộ | 174,994 | 142,130 | 0.73 | 7.43 | +6.70 |
| 2024 | 89,465 | 68,766 | 0.79 | 8.37 | +7.58 |
| 2025 | 50,589 | 47,833 | 0.75 | 7.32 | +6.58 |
| 2026 | 34,940 | 25,531 | 0.60 | 5.67 | +5.08 |
| Hàng hóa | 51,175 | 63,352 | 0.80 | 8.20 | +7.40 |
| Hỗn hợp | 1,496 | 972 | 0.64 | 2.08 | +1.44 |
| Phi tư vấn | 24,382 | 21,310 | 1.03 | 12.04 | +11.01 |
| Tư vấn | 24,964 | 14,608 | 2.79 | 13.13 | +10.35 |
| Xây lắp | 72,977 | 41,888 | 0.46 | 4.44 | +3.98 |

Các hàng theo năm đăng tải và lĩnh vực chỉ mô tả độ nhạy. Năm đầu và cuối có thể thiếu tháng. Dấu — chỉ nhóm thiếu đối chứng.

**Độ bất định của Δ gộp theo gói.** Δ = +6.70 điểm phần trăm, khoảng tin cậy bootstrap 95% **[6.34, 7.07]**, sai số chuẩn 0.188 điểm phần trăm. Lấy mẫu có hoàn lại 1,999 lần (seed 42). Mỗi lần rút bằng số đơn vị ban đầu, giữ toàn bộ gói của mỗi đơn vị theo số lần được rút và tính lại Δ. Hai đầu khoảng là phân vị 2,5% và 97,5% của các Δ này. Khoảng không chứa 0, cho thấy chiều chênh lệch ổn định khi thay đổi mẫu đơn vị.

**Kiểm định dấu hai phía theo bên mời thầu.** Với mỗi đơn vị có cả hai nhóm, tính chênh lệch hai trung vị trong đơn vị. Mỗi đơn vị có một phiếu. Gọi p là xác suất chênh lệch dương khi hai trung vị khác nhau. H₀: p = 0,5. H₁: p ≠ 0,5. Mức ý nghĩa 5%. Kiểm định này xét chiều chênh lệch giữa các đơn vị, khác với Δ gộp theo gói.

Có 13,753 đơn vị đủ hai nhóm, gồm 11,121 dương, 2,599 âm và 33 hòa (loại khỏi kiểm định sau khi làm tròn đến 10 chữ số thập phân).
Tỷ lệ dương trong các đơn vị không hòa là **81.06%** (KTC nhị thức chính xác 95% [80.39%, 81.71%]). Kiểm định nhị thức chính xác cho p-value < 0,0001. **Bác bỏ H₀**.

**Độ nhạy khi so sánh cùng năm và lĩnh vực.** Chỉ giữ các tổ hợp đơn vị × năm × lĩnh vực có cả hai nhóm. Tính chênh lệch trong từng tổ hợp, sau đó lấy trung vị theo đơn vị. Trong 10,760 đơn vị còn lại, 79.3% có chênh lệch dương (tính cả hòa trong mẫu số). Trung vị các chênh lệch theo đơn vị là +2.97 điểm phần trăm. Con số này có thể khác Δ gộp vì mẫu thu hẹp và mỗi đơn vị có trọng số bằng nhau, kể cả khi số gói rất khác nhau. Không thể quy toàn bộ khác biệt cho năm hay lĩnh vực.

**Giới hạn và ứng dụng.** Đây là phân tích thăm dò sau EDA. Khoảng tin cậy và kiểm định giả định các bên mời thầu độc lập và đại diện cho các đơn vị tương tự. Chúng đo biến động khi thay đổi mẫu đơn vị, không đo sai lệch do thiếu dữ liệu hay cú sốc chung. So sánh nội bộ chỉ áp dụng cho đơn vị có cả hai nhóm. Quy mô, độ khó và điều kiện thị trường có thể đồng thời ảnh hưởng đến số người dự thầu và giá. Dùng kết quả để chọn nhóm gói cần rà soát điều kiện tham gia. Không suy ra mức tiết kiệm nhân quả khi thêm nhà thầu hay kết luận vi phạm.
