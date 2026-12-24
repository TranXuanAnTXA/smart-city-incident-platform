# Smart City Incident Platform

**Đề tài:** Citizen Urban Incident Reporting System with Image Moderation (Hệ thống báo cáo sự cố đô thị, có kiểm duyệt ảnh)

Hệ thống cho phép công dân gửi báo cáo sự cố đô thị kèm ảnh và tọa độ để tự động kiểm duyệt nội dung, gợi ý loại sự cố và định tuyến tới cơ quan phụ trách. Dự án được xây dựng theo kiến trúc serverless trên AWS (AWS Learner Lab, region `us-east-1`, sử dụng `LabRole`) với các dịch vụ: S3, API Gateway, Lambda, Step Functions, Rekognition, DynamoDB, SNS và CloudWatch.

## Thông tin chung

- **Tác giả:** Trần Xuân An - MSSV: 24110153
- **Tag AWS bắt buộc:** `Project = SmartCity-GovCitizen`, `Owner = [TranXuanAn]`
- **Region:** `us-east-1`
- **IAM Role:** `LabRole` (không tạo IAM user hay role mới)
- **GitHub:** https://github.com/TranXuanAnTXA/smart-city-incident-platform

## Cấu trúc thư mục

- `docs/` — Sơ đồ kiến trúc, đặc tả API, bảng ánh xạ nhãn, nhật ký làm việc và minh chứng triển khai.
- `docs/architecture.drawio` và `docs/architecture.png` — Sơ đồ kiến trúc Phase 1 ở dạng có thể chỉnh sửa và ảnh xem nhanh.
- `docs/evidence/week1/` — Thư mục lưu ảnh chụp minh chứng thực hành AWS Learner Lab Tuần 1.
- `infrastructure/` — Khung định nghĩa hạ tầng IaC bằng AWS SAM / CloudFormation (`template.yaml`).
- `src/validate_init/` — Lambda kiểm tra dữ liệu đầu vào và tạo báo cáo ban đầu.
- `src/get_upload_url/` — Lambda tạo presigned URL cho upload ảnh lên S3.
- `src/moderate_image/` — Lambda kiểm duyệt ảnh bằng Rekognition và xử lý nhánh ảnh vi phạm.
- `src/classify_incident/` — Lambda gợi ý loại sự cố từ label mapping.
- `src/save_result/` — Lambda lưu kết quả xử lý và cập nhật trạng thái báo cáo.
- `infrastructure/step-functions-moderation.asl.json` — Định nghĩa workflow Step Functions có Retry/Catch.
- `infrastructure/step-functions-moderation.md` — Hướng dẫn dữ liệu giữa các state và ARN Lambda.
- `tests/` — Unit test cho moderation, classification và SaveResult.
- `tests/sample-images/` — Ảnh mẫu dùng để thử nghiệm nhận diện.

## Kiến trúc hệ thống (Phase 1)

![Kiến trúc Phase 1](docs/architecture.png)

File `docs/architecture.drawio` là bản nguồn chi tiết có thể chỉnh sửa; `docs/architecture.png` dùng để xem nhanh và sơ lược trong repository.

## Trạng thái

- **Hiện tại:** Hoàn thành phần lớn Tuần 2 / Phase 1 — đã kiểm thử upload, Rekognition, validate report, moderation, classification, SaveResult, Step Functions, SNS, DynamoDB, CloudWatch và S3 workflow. Tuần 3 tập trung integration end-to-end, security, monitoring và tự động hóa IaC.

## Buổi 4–5: CloudWatch và IaC

`infrastructure/template.yaml` chứa phần monitoring có thể triển khai an toàn cùng các tài nguyên đã tạo thủ công:

- Metric tùy chỉnh `SmartCity/Reports/ReportStatus` với dimension `Status` (`RECEIVED`, `PROCESSED`, `REJECTED`, `FAILED`). Lambda chỉ ghi `reportId`, `executionArn` và trạng thái; không ghi email, mô tả, tọa độ, presigned URL hay thông tin xác thực.
- Alarm cho `AWS/States:ExecutionsFailed`, lỗi của các Lambda xử lý và `AWS/ApiGateway:5xx`/`5XXError`, gửi hành động tới `FailureTopicArn`.
- Dashboard `${ProjectTag}-Monitoring` hiển thị các metric trạng thái và lỗi Lambda.
- Log group do template tạo dùng retention 7 hoặc 14 ngày. Với log group đã tồn tại, kiểm tra tên trước khi bật `ProvisionLogGroups=true` để tránh lỗi trùng tài nguyên.

### Kiểm tra và build

Chạy tại thư mục gốc repository:

```powershell
$env:AWS_DEFAULT_REGION = "us-east-1"
sam validate --template-file infrastructure/template.yaml --lint
sam build --template-file infrastructure/template.yaml
```

### Deploy với SAM

`FailureTopicArn` và `StateMachineArn` phải là tài nguyên thực tế trong tài khoản. Không đặt `ProvisionSecuredBucket=true`, `ProvisionLogGroups=true` hoặc `ProvisionStateMachine=true` nếu chưa kiểm tra tên tương ứng không bị trùng.

```powershell
sam deploy `
  --template-file .aws-sam/build/template.yaml `
  --stack-name smartcity-monitoring `
  --region us-east-1 `
  --capabilities CAPABILITY_IAM `
  --parameter-overrides `
    ProjectTag=SmartCity-GovCitizen `
    OwnerTag=TranXuanAn `
    ReportsTableName=Reports `
    FailureTopicArn="arn:aws:sns:us-east-1:<ACCOUNT_ID>:<TOPIC_NAME>" `
    StateMachineArn="arn:aws:states:us-east-1:<ACCOUNT_ID>:stateMachine:<STATE_MACHINE_NAME>" `
    ExistingHttpApiId=<HTTP_API_ID> `
    ApiStageName=test `
    LogRetentionDays=14 `
    ProvisionLogGroups=false `
    ProvisionStateMachine=false
```

Sau khi deploy, kiểm tra stack ở trạng thái `CREATE_COMPLETE` hoặc `UPDATE_COMPLETE`, sau đó chạy lại một ca end-to-end. Các bước gây lỗi có kiểm soát và danh sách ảnh minh chứng nằm trong [`docs/cloudwatch-monitoring.md`](docs/cloudwatch-monitoring.md).
