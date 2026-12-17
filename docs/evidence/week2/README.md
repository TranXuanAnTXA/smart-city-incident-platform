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

## Công việc 2 – Thử nghiệm Rekognition và lập bảng ánh xạ

| Hình | File | Nội dung |
| --- | --- | --- |
| Hình 15 | `week2-20-aws-cli-identity-check.png` | Kiểm tra `aws sts get-caller-identity`, xác nhận Account `891376926827` và ARN phiên Learner Lab; access key không hiển thị |
| Hình 16 | `week2-15-sample-image-verification.png` | Kiểm tra bộ 24 ảnh mẫu gồm `pothole`, `trash`, `flood` và `control`; cả bốn nhóm ảnh bắt buộc đều tồn tại |
| Hình 17 | `week2-16-s3-rekognition-upload-list.png` | Danh sách 24 ảnh mẫu đã được tải lên prefix `week2-rekognition/` trên bucket S3 |
| Hình 18 | `week2-17-rekognition-batch-commands.png` | Lệnh chạy batch `DetectLabels` và `DetectModerationLabels` cho từng ảnh, lưu kết quả JSON |
| Hình 19 | `week2-18-rekognition-output-files.png` | Các file JSON kết quả Rekognition được tạo trong `tmp/rekognition-week2/` |
| Hình 20 | `week2-19-rekognition-label-summary.png` | Bảng tổng hợp label và confidence thực tế từ kết quả `DetectLabels` |

## Công việc 3 – Validate init và POST /reports

| Hình | File | Nội dung |
| --- | --- | --- |
| Hình 21 | `work3-01-dynamodb-reports-table.png` | Bảng DynamoDB `Reports` ở trạng thái `Active`, khóa `PK`/`SK`, chế độ On-demand |
| Hình 22 | `work3-02-lambda-functions-list.png` | Danh sách các Lambda function trong account tại thời điểm chụp |
| Hình 23 | `work3-03-lambda-validate-init-code.png` | Mã nguồn Lambda `SmartCity-ValidateInit` trong Lambda Console |
| Hình 24 | `work3-04-lambda-validate-init-environment.png` | Biến môi trường `REPORTS_TABLE=Reports` và `CORS_ALLOW_ORIGIN` |
| Hình 25 | `work3-05-lambda-validate-init-test-success.png` | Lambda test thành công, trả `Report accepted`, `reportId`, `RECEIVED`, `createdAt` và `imageKey` |
| Hình 26 | `work3-06-dynamodb-report-received.png` | Item DynamoDB có `PK`, `SK`, tọa độ, email, `imageKey` và thời gian tạo |
| Hình 27 | `work3-07-post-reports-response.png` | Kết quả gọi API `POST /reports` trả về report đã được tiếp nhận |
| Hình 28 | `work3-08-post-reports-request.png` | Lệnh PowerShell gọi endpoint `POST /reports` với JSON report hợp lệ |
| Hình 29 | `work3-09-cloudwatch-validate-init-logs.png` | CloudWatch log group `/aws/lambda/SmartCity-ValidateInit` |
| Hình 30 | `work3-10-post-reports-validation-errors.png` | Sáu trường hợp validation lỗi của `POST /reports` đều trả HTTP 400: thiếu trường, sai kiểu tọa độ, tọa độ ngoài phạm vi, email sai và body rỗng |

## Công việc 4 – Kiểm duyệt và phân loại ảnh

| Hình | File | Nội dung |
| --- | --- | --- |
| Hình 31 | `work4-01-moderate-image-code.png` | Mã nguồn Lambda `SmartCity-ModerateImage`, gọi `DetectModerationLabels` và xử lý kết quả kiểm duyệt |
| Hình 32 | `work4-02-moderate-image-environment.png` | Biến môi trường của `SmartCity-ModerateImage`, gồm bucket ảnh, bảng `Reports` và ngưỡng confidence |
| Hình 33 | `work4-03-moderate-image-runtime.png` | Runtime Python và handler `lambda_handler` của `SmartCity-ModerateImage` |
| Hình 34 | `work4-04-classify-incident-environment.png` | Biến môi trường của `SmartCity-ClassifyIncident`, gồm bucket ảnh, file mapping và ngưỡng nhận diện |
| Hình 35 | `work4-05-classify-incident-code.png` | Mã nguồn `SmartCity-ClassifyIncident` và file `label-mapping.csv` được đóng gói cùng Lambda |
| Hình 36 | `work4-06-classify-incident-runtime.png` | Runtime Python và handler `lambda_handler` của `SmartCity-ClassifyIncident` |
| Hình 37 | `work4-07-classify-pothole-result.png` | Kết quả test ảnh ổ gà, gợi ý `road_hazard` với confidence khoảng 98,81% |
| Hình 38 | `work4-08-moderate-trash-result.png` | Kết quả test ảnh rác, `status=PASSED` và `ModerationLabels=[]` |
| Hình 39 | `work4-09-classify-incident-test-result.png` | Kết quả chạy thử `SmartCity-ClassifyIncident`, gồm `suggestedType`, `confidence` và `rekognitionLabels` |

## Công việc 5 – SNS, Step Functions, function và S3

| Hình | File | Nội dung |
| --- | --- | --- |
| Hình 40 | `work5-01-sns-topic-created.png` | Topic SNS `incident-notifications` được tạo thành công tại `us-east-1` |
| Hình 41 | `work5-02-sns-subscription-confirmed.png` | Email subscription của topic ở trạng thái `Confirmed` |
| Hình 42 | `work5-03-sns-publish-message.png` | Nội dung thông báo kiểm thử được chuẩn bị để publish lên topic |
| Hình 43 | `work5-04-sns-message-published.png` | SNS xác nhận publish message thành công và hiển thị `Message ID` |
| Hình 44 | `work5-05-sns-email-received.png` | Email thông báo được nhận thành công từ SNS |
| Hình 45 | `work5-06-stepfunctions-workflow-draft.png` | Bản thiết kế workflow gồm ModerateImage, Choice, ClassifyIncident và SaveResult |
| Hình 46 | `work5-07-saveresult-environment.png` | Biến môi trường của Lambda `SmartCity-SaveResult`, gồm `Reports` và `SNS_TOPIC_ARN` |
| Hình 47 | `work5-08-saveresult-test-processed.png` | Kiểm thử `SmartCity-SaveResult` trả `PROCESSED`, `suggestedType=trash` và confidence |
| Hình 48 | `work5-09-stepfunctions-created.png` | State machine `SmartCity-Incident-Workflow` được tạo thành công |
| Hình 49 | `work5-10-stepfunctions-definition.png` | Định nghĩa state machine với Lambda invocation, `ResultPath`, `Retry` và `Catch` |
| Hình 50 | `work5-11-dynamodb-processed-report.png` | Item DynamoDB Reports lưu kết quả xử lý, confidence, imageKey và rekognitionLabels |
| Hình 51 | `work5-12-stepfunctions-execution-table.png` | Các state trong execution đều có trạng thái `Succeeded` |
| Hình 52 | `work5-13-stepfunctions-execution-graph.png` | Graph view của execution thành công từ kiểm duyệt đến lưu kết quả |
| Hình 53 | `work5-14-cloudwatch-saveresult-log.png` | CloudWatch log của `SmartCity-SaveResult` |
| Hình 54 | `work5-15-sns-processed-email.png` | Email SNS sau khi báo cáo được xử lý, gồm `PROCESSED`, `suggestedType` và confidence |
| Hình 55 | `work5-16-s3-retained-accepted-images.png` | Các ảnh được chấp nhận còn lại trong prefix `uploads/week2-rekognition/` trên S3 |

## Minh chứng còn thiếu

Hiện chưa có ảnh evidence Tuần 2 cho các phần sau:

- Công việc 3: đã có ảnh tổng hợp sáu request lỗi; nếu cần đối chiếu chi tiết từng request, có thể tách thành các ảnh riêng.
