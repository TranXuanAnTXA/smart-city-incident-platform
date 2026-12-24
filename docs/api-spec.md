# Đặc tả API (Phase 1)

Tài liệu mô tả hợp đồng API ban đầu cho hệ thống **Citizen Urban Incident Reporting System with Image Moderation** qua Amazon API Gateway.

## Danh sách endpoint

| Method | Endpoint | Đầu vào | Đầu ra |
| --- | --- | --- | --- |
| `GET` | `/upload-url` | Query: `content_type` | `upload_url`, `s3_key` |
| `POST` | `/reports` | Body: `description`, `type`, `lat`, `lng`, `imageKey`, `email` | HTTP `202`, `reportId`, `status`, `executionArn` |
| `GET` | `/reports/{reportId}` | Path: `reportId` | Trạng thái và kết quả báo cáo |
| `GET` | `/reports` | Query tùy chọn: `status` | Danh sách báo cáo |

### `GET /upload-url`

Cấp presigned URL dùng `PUT` qua HTTPS để tải trực tiếp lên S3. Key được cấp có dạng `uploads/<tên>.jpg`. Giá trị `content_type` được hỗ trợ là `image/jpeg`. Lambda ký cả header `Content-Type`, vì vậy client phải dùng `Content-Type: image/jpeg` khi tải lên. Thời hạn mặc định là 300 giây. Loại nội dung sai trả `400`. Ràng buộc này kiểm tra header tải lên. Việc đọc và phân tích nội dung ảnh diễn ra trong workflow.

**Query parameter:**

```text
content_type: string
```

**Response `200 OK`:**

```json
{
  "upload_url": "https://example.com/presigned-url",
  "s3_key": "uploads/R001.jpg"
}
```

### `POST /reports`

Tiếp nhận báo cáo để xử lý bất đồng bộ. API kiểm tra dữ liệu đầu vào, sinh `reportId`, lưu trạng thái ban đầu `RECEIVED` vào DynamoDB và kích hoạt quy trình xử lý.

Body phải là JSON dạng văn bản UTF-8, tối đa 8.192 byte. Vượt giới hạn ứng dụng trả `413`. Thiếu trường bắt buộc, `lat` ngoài [-90, 90], `lng` ngoài [-180, 180] hoặc mô tả sau khi cắt khoảng trắng dài hơn 500 ký tự trả `400`. Nếu vượt ngưỡng throttling của stage, API Gateway có thể trả `429`.

`description` phải có từ 1 đến 500 ký tự sau khi bỏ khoảng trắng ở hai đầu.

**Request body:**

```json
{
  "description": "Nước ngập trước cổng trường",
  "type": "flood",
  "lat": 10.762622,
  "lng": 106.660172,
  "imageKey": "uploads/R001.jpg",
  "email": "citizen@example.com"
}
```

**Response `202 Accepted`:**

```json
{
  "reportId": "R001",
  "status": "RECEIVED",
  "executionArn": "arn:aws:states:us-east-1:123456789012:execution:reports:report-R001"
}
```

`executionArn` dùng để đối chiếu lần chạy trong Step Functions. Nếu API trả `500` kèm `reportId` sau khi ghi DynamoDB, dùng mã đó để kiểm tra bản ghi và lịch sử thực thi.

### `GET /reports/{reportId}`

Tra cứu tiến trình và kết quả kiểm duyệt/định tuyến của một báo cáo cụ thể.

**Response `200 OK`:** trả về item tương ứng trong bảng `Reports`, gồm `status` và các trường kết quả như `rekognitionLabels`, `suggestedType`, `confidence`, `agencyId` nếu đã có.

### `GET /reports`

Lấy danh sách báo cáo để hiển thị trên bản đồ. Có thể truyền `status` để lọc ở mức hợp đồng API; cơ chế truy vấn hiệu quả theo `status` có thể cần GSI ở phiên bản sau.

## Mã HTTP

| Mã | Ý nghĩa |
| --- | --- |
| `200 OK` | Lấy thông tin thành công |
| `202 Accepted` | Đã tiếp nhận báo cáo để xử lý bất đồng bộ |
| `400 Bad Request` | Dữ liệu đầu vào không hợp lệ |
| `404 Not Found` | Không tìm thấy báo cáo |
| `413 Payload Too Large` | Body báo cáo vượt 8.192 byte |
| `429 Too Many Requests` | API Gateway giới hạn tần suất request |
| `500 Internal Server Error` | Lỗi hệ thống |

## Trạng thái xử lý

| Trạng thái | Ý nghĩa |
| --- | --- |
| `RECEIVED` | Đã tiếp nhận báo cáo |
| `PROCESSED` | Đã kiểm duyệt và xử lý hợp lệ |
| `REJECTED` | Bị từ chối do ảnh vi phạm chính sách |
| `FAILED` | Workflow gặp lỗi kỹ thuật. Trạng thái này được ghi sau khi tích hợp `HandleFailure` vào state machine. |

Với `FAILED`, bản ghi có thể chứa `failureCode` và `failedExecutionArn` để đối chiếu lỗi.
