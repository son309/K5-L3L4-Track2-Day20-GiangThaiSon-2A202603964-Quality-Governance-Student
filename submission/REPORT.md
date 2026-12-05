# Báo cáo công bố orders

Trả lời năm câu R7 bằng kết quả của chính lần chạy đã nộp. Mỗi câu 3–6 câu văn, toàn báo cáo tối đa 2 trang. Nêu số đo hoặc ID, đường dẫn và cơ chế tạo kết quả.

Giữ các tiêu đề và viết câu trả lời ngay dưới dòng nguồn số liệu.

## R1 · Chất lượng và đối soát

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Q01–Q06 lần lượt có 32/4054, 8/2000, 9/4252, 27/4252, 162/4090 và 60/4252 đơn vị lỗi; action tương ứng là HOLD, HOLD, QUARANTINE, QUARANTINE, WARN và PASS vì Q06 vẫn đạt 98,59% so với ngưỡng 95%.
Q05 dùng WARN để replay được xử lý bằng dedup thay vì chặn lô; Q06 cũng chỉ WARN khi dưới ngưỡng, và đổi hai rule này sang HOLD sẽ làm giảm khả năng công bố dù lỗi có thể được xử lý hoặc nằm trong dung sai.
Intake có action HOLD, 150 replay và 107 mục quarantine; sau bước phục hồi riêng, Gold công bố đúng một lần với 1630 đơn, 358429000 VND và 42 nhóm.
Đối soát theo `(cutoff_utc, order_date_utc, region, currency)` ngăn các sai lệch giữa nhóm triệt tiêu trong tổng toàn lô.
Ca nhỏ ghi O-1042 là 240000 VND ở Silver nhưng 480000 VND trong candidate, nên HOLD giữ `gold-prev`.

## R2 · Nguồn đối chứng

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

Mục Q01 cho `orders:0:816` trỏ tới `order_events.jsonl#L817`, đơn O-00141 tại source_seq 2.
Envelope ghi 261500 VND, trong khi ledger cùng khóa ghi 261000 VND, chênh 500 VND.
Số tiền vẫn là số nguyên không âm và trạng thái là `paid`, nên Q04 đạt nhưng Q01 bắt được sai lệch accuracy.
Hệ thật cần ledger thanh toán độc lập, có kiểm soát thay đổi và khóa phiên bản nguồn để đối chiếu đúng giao dịch, thay vì dùng lại chính dữ liệu orders làm đối chứng.

## R3 · Hợp đồng và RACI

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`, `results/stretch/dcc_parity.json`.

Ba ca lần lượt là BLOCK/BREAKING_REQUIRES_MAJOR, BLOCK/MISSING_CONSUMER_APPROVAL và PASS/MIGRATION_VERIFIED; hai ca đầu SKIPPED fixture, ca cuối kiểm fixture PASS.
Đổi `status` thành `order_status` gồm mất cột và thêm cột bắt buộc nên cần 2.0.0; đề xuất giữ song song hai cột 30 ngày, chỉ gỡ cột cũ khi mọi consumer đã chuyển và kiểm chứng migration.
Registry base phải có đủ phê duyệt của `revenue_dashboard`, `cancel_training_set`, `orders_agent` gắn đúng phiên bản và SHA-256 candidate; cửa sổ 30 ngày là đề xuất cần owner duyệt, chưa phải phê duyệt đã có.
RACI theo ownership: `orders_owner=A; orders_steward=R; platform_custodian=R; privacy_officer=C`, chỉ một A.
DCC trả breaking_exit=1 và ci_exit=0 ở cả ba ca: schema phù hợp không thay thế kiểm semver, migration và phê duyệt của cổng core.

## R4 · Lineage và độ phủ

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`.

Run `normalize_orders` trong ca deck có ID `7924f02e-8cad-5692-bb04-7b3993fccb16`, được ghi vào `_ol_run_id` của Silver.
Đường phụ thuộc là `source.orders/status → bronze.order_events/after.status → silver.orders/status → serving.orders_agent/order_status`.
Deck quan sát 2/3 cạnh nên tác động từ nguồn tới view là POSSIBLE_IMPACT, còn từ Bronze là CONFIRMED_IMPACT vì hai cạnh phía sau đã có bằng chứng.
Full bổ sung cặp START/COMPLETE của `ingest_orders` với column lineage nguồn tới Bronze, đạt 3/3 và xác nhận tác động từ nguồn.
Chỉ run hoàn tất hợp lệ của batch đóng góp cạnh; ca HOLD phát FAIL cho publish_gold và không công bố output Gold.

## R5 · Quyền đọc và lưu giữ

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

`req-01` được ALLOW_REGION ở NORTH, trả một hàng sau một SQL; `req-03` yêu cầu SOUTH bằng principal NORTH bị REGION_DENIED, trả 0 hàng và chạy 0 SQL.
Trên tập public, detector có TP=78, FP=0, FN=0, precision=recall=1 và errors rỗng; kết quả này chưa chứng minh nhận dạng đầy đủ trên văn bản thực tế.
Nhãn restricted của full_name, email, phone và national_id trong hợp đồng vẫn giới hạn projection khi regex bỏ sót, còn customer_id cần bảo vệ vì liên kết được tới cá nhân theo Điều 2 khoản 1 Luật 91 và Điều 3 Nghị định 356.
View che email và PII trong ghi chú, lọc vùng và audit nhưng vẫn có nguy cơ liên kết ngược, chưa chứng minh khử nhận dạng theo Điều 2 khoản 11 Luật 91.
Theo Điều 3 khoản 2–4 và Điều 14 Luật 91, cùng Điều 9 khoản 2 Nghị định 356, đề xuất quarantine tối đa 30 ngày phục vụ đối soát/phát lại và xóa sớm khi xong mục đích, cần owner/pháp chế duyệt ngoại lệ; hồ sơ sự cố thuộc Điều 29 khoản 1 Nghị định 356 cần xét thời hạn tối thiểu 5 năm từ khắc phục xong, tách khỏi quarantine thông thường.
Đối chiếu [Luật trên Công báo](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf) cho thấy nội dung thời hạn lưu ở Điều 3 khoản 3 (ghi chú S14 ghi khoản 4); [hồ sơ Nghị định](https://vanban.chinhphu.vn/?docid=216387&pageid=27160&typegroupid=4) là nguồn bản ký, và cách áp dụng thực tế cần pháp chế xác nhận.
