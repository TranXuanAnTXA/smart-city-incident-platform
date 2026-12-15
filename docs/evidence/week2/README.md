# Minh chứng Tuần 2

Các hình dưới đây được thu thập từ quá trình triển khai và kiểm thử thực tế trên AWS, lưu đồng nhất với báo cáo trong `docs/weekly-reports/Bao-cao-tien-do-Tuan-2-v2.docx`.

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
