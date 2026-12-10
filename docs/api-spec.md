# Đặc tả API (Phase 1)

Tài liệu mô tả hợp đồng API cho hệ thống **Citizen Urban Incident Reporting System with Image Moderation** qua Amazon API Gateway.

## Danh sách Endpoint

| Method & Path | Đầu vào | Đầu ra | Mô tả |
| --- | --- | --- | --- |
| `GET /upload-url` | Query/Param: `content_type` | `upload_url`, `s3_key` | Cấp presigned URL để client tải ảnh trực tiếp lên S3 (prefix `uploads/`). |
| `POST /reports` | Body: `description`, `incident_type`, `lat`, `lng`, `s3_key`, `contact_email` | HTTP `202`, `report_id`, `status` | Tiếp nhận báo cáo, lưu trạng thái ban đầu `RECEIVED` vào DynamoDB và kích hoạt Step Functions. |
| `GET /reports/{id}` | Path: `id` (`report_id`) | Trạng thái (`status`) và kết quả xử lý | Tra cứu tiến trình và kết quả kiểm duyệt/định tuyến của một báo cáo cụ thể. |
| `GET /reports` | Query (tùy chọn): `status` | Danh sách báo cáo cho bản đồ | Lấy danh sách sự cố (có thể lọc theo `status`) để hiển thị lên bản đồ. |

## Bảng trạng thái xử lý (`status`)

| Trạng thái | Ý nghĩa | Điều kiện chuyển trạng thái |
| --- | --- | --- |
| `RECEIVED` | Đã tiếp nhận báo cáo | API `POST /reports` kiểm tra hợp lệ dữ liệu đầu vào, sinh `report_id`, lưu vào DynamoDB và khởi chạy Step Functions. |
| `PROCESSED` | Đã kiểm duyệt và xử lý hợp lệ | Rekognition `DetectModerationLabels` không phát hiện vi phạm; hệ thống gợi ý loại sự cố, gán cơ quan phụ trách (`agency_id`), cập nhật DynamoDB và gửi thông báo SNS. |
| `REJECTED` | Bị từ chối do ảnh vi phạm chính sách | Rekognition `DetectModerationLabels` phát hiện nội dung vi phạm; ảnh được chuyển sang `quarantine/`, cập nhật trạng thái `REJECTED` vào DynamoDB và ghi nhận kết quả. |
