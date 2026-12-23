# Thiết kế DynamoDB Reports (Phase 1)

Tài liệu chốt schema ban đầu cho bảng `Reports` của hệ thống **Citizen Urban Incident Reporting System with Image Moderation**.

## Khóa và thuộc tính

| Thuộc tính | Kiểu DynamoDB | Mục đích |
| --- | --- | --- |
| `PK` | String | Partition key, ví dụ `REPORT#R001` |
| `SK` | String | Sort key, giá trị metadata hiện tại là `METADATA` |
| `reportId` | String | Mã báo cáo, ví dụ `R001` |
| `type` | String | Loại sự cố do người dân chọn |
| `status` | String | `RECEIVED`, `PROCESSED`, `REJECTED` hoặc `FAILED` sau khi tích hợp nhánh lỗi |
| `failureCode` | String | Mã lỗi kỹ thuật được `HandleFailure` ghi khi workflow thất bại |
| `failedExecutionArn` | String | ARN của execution thất bại để đối chiếu trong Step Functions |
| `lat` | Number | Vĩ độ |
| `lng` | Number | Kinh độ |
| `imageKey` | String | Đường dẫn object trong S3 |
| `createdAt` | String | Thời gian theo ISO-8601 |
| `email` | String | Email người gửi |
| `rekognitionLabels` | List | Danh sách nhãn nhận diện |
| `suggestedType` | String | Loại sự cố được gợi ý |
| `confidence` | Number | Độ tin cậy của gợi ý |
| `agencyId` | String | Mã đơn vị tiếp nhận |

## Item mẫu

```json
{
  "PK": "REPORT#R001",
  "SK": "METADATA",
  "reportId": "R001",
  "type": "flood",
  "status": "RECEIVED",
  "lat": 10.762622,
  "lng": 106.660172,
  "imageKey": "uploads/R001.jpg",
  "createdAt": "2026-12-10T10:00:00Z",
  "email": "citizen@example.com",
  "rekognitionLabels": [],
  "suggestedType": null,
  "confidence": null,
  "agencyId": null
}
```

Các thuộc tính chưa có giá trị có thể được bỏ qua hoặc lưu bằng kiểu `NULL` của DynamoDB. Trong thiết kế ban đầu này, `PK` và `SK` giúp truy vấn một báo cáo theo ID thuận tiện.

## Giới hạn và mở rộng

Thiết kế hiện tại chưa có Global Secondary Index (GSI). Khi cần truy vấn tất cả báo cáo theo `status` hoặc lấy dữ liệu bản đồ theo khu vực với hiệu năng ổn định, có thể bổ sung GSI ở phiên bản sau.

