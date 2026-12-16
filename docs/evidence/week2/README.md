# Minh chứng Tuần 2

Các hình dưới đây được thu thập từ quá trình triển khai và kiểm thử thực tế trên AWS, lưu đồng nhất với báo cáo tiến độ Tuần 2.

## Công việc 1 – Get upload URL và CORS S3

| Hình | File | Nội dung |
| --- | --- | --- |
| Hình 1 | `week2-01-s3-buckets-list.png` | Danh sách S3 buckets (`smartcity-incident-images-891376926827` và `smartcity-incident-web-891376926827`) trong region `us-east-1` |
| Hình 2 | `week2-02-s3-bucket-folders.png` | Cấu trúc thư mục (`approved/`, `quarantine/`, `uploads/`) trong bucket ảnh |
| Hình 3 | `week2-03-s3-cors-config.png` | Cấu hình CORS (`PUT` từ `http://localhost:5173`) trên bucket `smartcity-incident-images-891376926827` |
| Hình 4 | `week2-04-lambda-getuploadurl-init.png` | Khởi tạo hàm Lambda `SmartCity-GetUploadUrl` trên AWS Lambda Console |
| Hình 5 | `week2-05-lambda-env-bucket.png` | Cấu hình biến môi trường `BUCKET_NAME` cho Lambda `SmartCity-GetUploadUrl` |
| Hình 6 | `week2-06-lambda-test-success.png` | Kiểm thử Lambda `SmartCity-GetUploadUrl` thành công (HTTP 200, trả về presigned URL và header CORS) |
| Hình 7 | `week2-07-presigned-put-test1.png` | Kiểm thử upload ảnh mẫu `control-01.jpg` qua presigned URL bằng PowerShell (`StatusCode 200`) |
| Hình 8 | `week2-08-s3-object-uploaded-1.png` | Chi tiết object `test-report-001-...jpg` trong thư mục `uploads/` trên S3 |
| Hình 9 | `week2-09-lambda-test-invalid-type.png` | Kiểm thử Lambda `SmartCity-GetUploadUrl` với `content_type` không hợp lệ (HTTP 400) |
| Hình 10 | `week2-10-apigw-http-api.png` | Cấu hình API Gateway `SmartCity-HTTP-API` (`pxs5dgjr9b`) và stage `test` |
| Hình 11 | `week2-11-apigw-route-upload-url.png` | Cấu hình route `GET /upload-url` trên API Gateway `SmartCity-HTTP-API` |
| Hình 12 | `week2-12-apigw-get-upload-url.png` | Gọi endpoint `GET /upload-url` qua API Gateway (`test-report-002`), nhận `upload_url` và `s3_key` |
| Hình 13 | `week2-13-presigned-put-test2.png` | Upload ảnh mẫu `control-01.jpg` bằng presigned URL nhận từ API Gateway (`StatusCode 200`) |
| Hình 14 | `week2-14-s3-uploads-verified.png` | Danh sách 2 object đã upload thành công trong thư mục `uploads/` trên S3 |

## Công việc 3 – Validate init và POST /reports

| Hình | File | Nội dung |
| --- | --- | --- |
| Hình 15 | `work3-01-dynamodb-reports-table.png` | Bảng DynamoDB `Reports` ở trạng thái `Active`, khóa `PK`/`SK`, chế độ On-demand |
| Hình 16 | `work3-02-lambda-functions-list.png` | Danh sách các Lambda function trong account tại thời điểm chụp |
| Hình 17 | `work3-03-lambda-validate-init-code.png` | Mã nguồn Lambda `SmartCity-ValidateInit` trong Lambda Console |
| Hình 18 | `work3-04-lambda-validate-init-environment.png` | Biến môi trường `REPORTS_TABLE=Reports` và `CORS_ALLOW_ORIGIN` |
| Hình 19 | `work3-05-lambda-validate-init-test-success.png` | Lambda test thành công, trả `Report accepted`, `reportId`, `RECEIVED`, `createdAt` và `imageKey` |
| Hình 20 | `work3-06-dynamodb-report-received.png` | Item DynamoDB có `PK`, `SK`, tọa độ, email, `imageKey` và thời gian tạo |
| Hình 21 | `work3-07-post-reports-response.png` | Kết quả gọi API `POST /reports` trả về report đã được tiếp nhận |
| Hình 22 | `work3-08-post-reports-request.png` | Lệnh PowerShell gọi endpoint `POST /reports` với JSON report hợp lệ |
| Hình 23 | `work3-09-cloudwatch-validate-init-logs.png` | CloudWatch log group `/aws/lambda/SmartCity-ValidateInit` |
| Hình 24 | `work3-10-post-reports-validation-errors.png` | Sáu trường hợp validation lỗi của `POST /reports` đều trả HTTP 400: thiếu trường, sai kiểu tọa độ, tọa độ ngoài phạm vi, email sai và body rỗng |

## Minh chứng còn thiếu

Hiện chưa có ảnh evidence Tuần 2 cho các phần sau:

- Công việc 2: kết quả `DetectModerationLabels`, `DetectLabels`, label, confidence và nhận xét trên ảnh thật.
- Công việc 3: đã có ảnh tổng hợp sáu request lỗi; nếu cần đối chiếu chi tiết từng request, có thể tách thành các ảnh riêng.
- Công việc 4: kết quả `moderate_image`, `classify_incident` và trạng thái `REJECTED` hoặc loại sự cố được gợi ý.
- Công việc 5: SNS subscription `Confirmed`, Step Functions execution và CloudWatch log của workflow.
