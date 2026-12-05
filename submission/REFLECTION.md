# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | Trong lượt kiểm toàn bộ, pytest không truy cập được thư mục Temp mặc định của Windows; đã chuyển basetemp vào `.work/` và chạy lại, giữ nguyên test. Khi rà soát policy Rego, đã bổ sung kiểm principal có danh tính hợp lệ và dùng giá trị mặc định cho trường thiếu để tránh cho phép do dữ liệu không đầy đủ. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Bộ detector chỉ xử lý các định dạng trong POLICY; điểm 1,0 trên fixture không bảo đảm nhận dạng mọi PII trong thực tế. S11 mô phỏng sự kiện provider, chưa chạy Airflow thật; Docker daemon không phản hồi nên chưa xác nhận S4 Marquez và Pushgateway/Prometheus chạy thật. Phần retention mô hình hóa theo fixture, chưa phải chính sách pháp lý đã phê duyệt. |
| Mức dùng AI theo RULES, công cụ và phần đã dùng nếu có, cùng cách tự kiểm. | Có dùng OpenAI Codex để đọc yêu cầu, sinh mã CP1–CP5 và S1–S14, soạn báo cáo/phản tư, chạy kiểm và chuẩn bị Git theo yêu cầu người dùng. Bản ghi này do AI soạn, không xác nhận thay người học rằng đã tự hiểu hoặc tự thực hiện mọi bước. Bằng chứng kiểm gồm test công khai, pipeline tích hợp, đối chiếu frozen, DCC/GX/OPA/MLflow và chấm D công khai; người nộp cần đọc mã, tự chạy các lệnh trong SUBMISSION.md và giải thích các quyết định trước khi nộp LMS. |
