# Smart City Incident Platform

**Đề tài:** Citizen Urban Incident Reporting System with Image Moderation (Hệ thống báo cáo sự cố đô thị, có kiểm duyệt ảnh)

Hệ thống tiếp nhận báo cáo sự cố đô thị kèm ảnh và tọa độ, tự động kiểm duyệt ảnh, gợi ý loại sự cố và gửi thông báo kết quả. Dự án được xây dựng theo kiến trúc serverless trên AWS (AWS Learner Lab, region `us-east-1`, sử dụng `LabRole`) với S3, API Gateway, Lambda, Step Functions, Rekognition, DynamoDB, SNS và CloudWatch.

## Thông tin chung

- **Tác giả:** Trần Xuân An - MSSV: 24110153
- **Tag AWS bắt buộc:** `Project = SmartCity-GovCitizen`, `Owner = [TranXuanAn]`
- **Region:** `us-east-1`
- **IAM Role:** `LabRole` (không tạo IAM user hay role mới)
- **GitHub:** https://github.com/TranXuanAnTXA/smart-city-incident-platform

## Cấu trúc thư mục

- `docs/` — Sơ đồ kiến trúc, đặc tả API, bảng ánh xạ nhãn, nhật ký làm việc và minh chứng triển khai.
- [`docs/ard-smart-city.drawio`](docs/ard-smart-city.drawio) — Bộ sơ đồ kiến trúc hiện tại, có thể chỉnh sửa trong Draw.io.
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

## Kiến trúc hệ thống

![Tổng quan đường đi của một báo cáo sự cố đô thị](docs/ard-01-tong-quan-duong-di-bao-cao.png)

Máy khách tải JPEG trực tiếp lên S3 qua URL ký sẵn, sau đó gửi thông tin sự cố qua API Gateway. Lambda kiểm tra dữ liệu, ghi `RECEIVED` vào DynamoDB, khởi chạy Step Functions và trả HTTP `202` kèm mã báo cáo. Workflow xử lý bất đồng bộ và ghi kết quả `PROCESSED`, `REJECTED` hoặc `FAILED`.

Mở [bộ ARD trong Draw.io](docs/ard-smart-city.drawio) để xem và chỉnh sửa các sơ đồ. Các ảnh dưới đây dùng để xem nhanh hoặc chèn vào slide.

- [Tổng quan đường đi của báo cáo](docs/ard-01-tong-quan-duong-di-bao-cao.png)
- [Luồng xử lý chi tiết trên AWS](docs/ard-02-luong-xu-ly-chi-tiet.png)
- [Luồng xử lý của sáu Lambda](docs/ard-03-luong-sau-lambda.png)
- [Sơ đồ tuần tự hợp nhất ba nhánh](docs/ard-04-tuan-tu-hop-nhat.png)

## Trạng thái

- **Hiện tại:** Hoàn thành phần lớn Tuần 2 / Phase 1 — đã kiểm thử upload, Rekognition, validate report, moderation, classification, SaveResult, Step Functions, SNS, DynamoDB, CloudWatch và S3 workflow. Tuần 3 tập trung integration end-to-end, security, monitoring và tự động hóa IaC.

## Buổi 4–5: CloudWatch và IaC

Template SAM tạo pipeline riêng tại `us-east-1` gồm HTTP API, sáu Lambda, Step Functions, S3, DynamoDB, SNS và CloudWatch. Lambda và state machine dùng `LabRole`. S3, DynamoDB và bucket policy có chính sách giữ lại dữ liệu khi stack bị xóa hoặc tài nguyên bị thay thế. Quy tắc hết hạn ảnh cách ly mặc định tắt.

Các alarm gửi về SNS topic của stack. Dashboard dùng namespace `SmartCity/<tên-stack>` để phân biệt số liệu của stack với pipeline tạo thủ công.

AWS SAM thay các placeholder ARN trong `infrastructure/step-functions-moderation.asl.json` khi deploy. Để kiểm tra một state bằng TestState, lấy định nghĩa đã được thay ARN từ workflow đã deploy, hoặc thay các placeholder trong bản sao dùng riêng cho phép thử.

### Kiểm tra và build

Chạy tại thư mục gốc repo với AWS SAM CLI và Python 3.13:

```powershell
sam validate --template-file infrastructure/template.yaml --lint --region us-east-1
sam build --template-file infrastructure/template.yaml
python -m unittest discover -s tests -p 'test_*.py'
```

Để tạo báo cáo kiểm thử có kèm commit Git hiện tại và thời gian chạy:

```powershell
python scripts/test_report.py
```

Script tự động trả về exit code `0` khi toàn bộ test đạt và exit code `1` nếu có failure hoặc error. File được đặt ngoài `tests/` để không bị `unittest discover` nhận nhầm là test case.

### Xem trước change set và deploy

Kết nối AWS CLI với phiên Learner Lab hiện tại. Dùng tên stack mới, tối đa 40 ký tự để các tên Lambda tạo từ tên stack nằm trong giới hạn AWS.

```powershell
aws sts get-caller-identity --region us-east-1
sam deploy `
  --template-file .aws-sam/build/template.yaml `
  --stack-name smartcity-week3-iac `
  --region us-east-1 `
  --resolve-s3 `
  --no-execute-changeset `
  --parameter-overrides OwnerTag=TranXuanAn
```

Nếu cần email minh chứng, thêm `NotificationEmail=<email nhận thử>` vào tham số rồi xác nhận subscription do SNS gửi. Vào CloudFormation xem change set và chỉ thực thi khi đúng stack đích, đúng tài nguyên và không động tới tài nguyên tạo tay.

### Kiểm thử sau khi stack hoàn tất

```powershell
aws cloudformation describe-stacks `
  --stack-name smartcity-week3-iac --region us-east-1 `
  --query 'Stacks[0].{Status:StackStatus,Outputs:Outputs}' --output table
```

Dùng `ApiBaseUrl` cho cả hai route. Gọi `GET /upload-url?content_type=image%2Fjpeg`, PUT JPEG với header `Content-Type: image/jpeg`, rồi gửi `POST /reports` với key vừa upload. Kiểm tra HTTP 202 và ghi lại `reportId` cùng `executionArn`. Tra execution trong `IncidentWorkflowArn`, xác nhận item `REPORT#<reportId>` trong `ReportsTableName` chuyển `PROCESSED`, rồi kiểm tra dashboard của stack. Che presigned URL và dữ liệu người dùng trong ảnh minh chứng.
