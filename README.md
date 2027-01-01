# Smart City Incident Platform

**Đề tài:** Citizen Urban Incident Reporting System with Image Moderation (Hệ thống báo cáo sự cố đô thị, có kiểm duyệt ảnh)

Hệ thống tiếp nhận báo cáo sự cố đô thị kèm ảnh và tọa độ, tự động kiểm duyệt ảnh, gợi ý loại sự cố và gửi thông báo kết quả. Dự án được xây dựng theo kiến trúc serverless trên AWS (AWS Learner Lab, region `us-east-1`, sử dụng `LabRole`) với S3, API Gateway, Lambda, Step Functions, Rekognition, DynamoDB, SNS và CloudWatch.

## Thông tin chung

- **Tác giả:** Trần Xuân An - MSSV: 24110153
- **Tag AWS bắt buộc:** `Project = SmartCity-GovCitizen`, `Owner = TranXuanAn`
- **Region:** `us-east-1`
- **IAM Role:** `LabRole` (không tạo IAM user hay role mới)
- **GitHub:** https://github.com/TranXuanAnTXA/smart-city-incident-platform

## Cấu trúc thư mục

| Thư mục | Nội dung |
| --- | --- |
| [`docs/`](docs/) | Kiến trúc, đặc tả API, schema DynamoDB, ánh xạ nhãn, bảo mật và giám sát. |
| [`infrastructure/`](infrastructure/) | Template SAM và định nghĩa Step Functions có Retry/Catch. |
| [`src/`](src/) | Sáu Lambda gồm `get_upload_url`, `validate_init`, `moderate_image`, `classify_incident`, `save_result` và `handle_failure`. |
| [`tests/`](tests/) | Unit test cho sáu Lambda, sự kiện mẫu và ảnh kiểm thử. |
| [`scripts/`](scripts/) | Script chạy kiểm thử trên stack SAM và xuất kết quả unit test. |
| [`docs/evidence/`](docs/evidence/) | Ảnh minh chứng triển khai và kiểm thử theo từng tuần. |
| [`docs/weekly-reports/`](docs/weekly-reports/) | Báo cáo tiến độ Word từ Tuần 1 đến Tuần 4. |

## Kiến trúc hệ thống

![Tổng quan đường đi của một báo cáo sự cố đô thị](docs/ard-01-tong-quan-duong-di-bao-cao.png)

Máy khách tải JPEG trực tiếp lên S3 qua URL ký sẵn, sau đó gửi thông tin sự cố qua API Gateway. Lambda kiểm tra dữ liệu, ghi `RECEIVED` vào DynamoDB, khởi chạy Step Functions và trả HTTP `202` kèm mã báo cáo. Workflow xử lý bất đồng bộ và ghi kết quả `PROCESSED`, `REJECTED` hoặc `FAILED`.

Mở [bộ ARD trong Draw.io](docs/ard-smart-city.drawio) để xem và chỉnh sửa các sơ đồ. Các ảnh dưới đây dùng để xem nhanh hoặc chèn vào slide.

- [Tổng quan đường đi của báo cáo](docs/ard-01-tong-quan-duong-di-bao-cao.png)
- [Luồng xử lý chi tiết trên AWS](docs/ard-02-luong-xu-ly-chi-tiet.png)
- [Luồng xử lý của sáu Lambda](docs/ard-03-luong-sau-lambda.png)
- [Sơ đồ tuần tự hợp nhất ba nhánh](docs/ard-04-tuan-tu-hop-nhat.png)

## Phạm vi đã triển khai và kiểm thử

- API Gateway trên stack SAM có hai route `GET /upload-url` và `POST /reports`. Trong thử nghiệm, tra cứu kết quả theo `reportId` qua Step Functions và DynamoDB. [Đặc tả API](docs/api-spec.md) · [Schema DynamoDB](docs/dynamodb-schema.md)
- Stack `smartcity-week3-iac` đã được dùng để kiểm thử ba kết quả `PROCESSED`, `REJECTED` và `FAILED`. Kết quả Tuần 4 ghi nhận **32/32 unit test đạt**, có minh chứng log, alarm CloudWatch và thông báo SNS. [Minh chứng Tuần 4](docs/evidence/week4/) · [Giám sát CloudWatch](docs/cloudwatch-monitoring.md)
- Báo cáo Tuần 4 ghi nhận đã kiểm kê tài nguyên trước khi dọn, với kế hoạch giữ stack để phục vụ demo và vấn đáp. [Báo cáo Tuần 4](docs/weekly-reports/Báo%20cáo%20tiến%20độ%20Tuần%204.docx) · [Worklog](docs/worklog.md)

## Hạ tầng AWS SAM và CloudWatch

Template SAM tạo pipeline riêng tại `us-east-1` gồm HTTP API, sáu Lambda, Step Functions, S3, DynamoDB, SNS và CloudWatch. Lambda và state machine dùng `LabRole`. S3, DynamoDB và bucket policy có chính sách giữ lại dữ liệu khi stack bị xóa hoặc tài nguyên bị thay thế. Quy tắc hết hạn ảnh cách ly mặc định tắt.

Các alarm gửi về SNS topic của stack. Dashboard dùng namespace `SmartCity/<tên-stack>` để phân biệt số liệu của stack với pipeline tạo thủ công.

AWS SAM điền các tham chiếu khi triển khai từ [template SAM](infrastructure/template.yaml) và [định nghĩa ASL](infrastructure/step-functions-moderation.asl.json). Khi dùng TestState, lấy định nghĩa đã được điền ARN từ workflow đã triển khai hoặc thay các tham chiếu trong bản sao dành cho kiểm thử. [Hướng dẫn workflow](infrastructure/step-functions-moderation.md) · [Kiểm tra bảo mật](docs/week3-security.md)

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

Dùng `ApiBaseUrl` cho cả hai route. Xin URL ký sẵn bằng `GET /upload-url?content_type=image%2Fjpeg`, tải JPEG trực tiếp lên S3 với header `Content-Type: image/jpeg`, rồi gửi `POST /reports` với key vừa nhận. HTTP `202` trả `reportId` và `executionArn` để truy vết kết quả xử lý bất đồng bộ.

Có thể nạp [script kiểm thử Tuần 4](scripts/Send-Week4Report.ps1) vào phiên PowerShell hiện tại. Script đọc Outputs của stack `smartcity-week3-iac`. Hai lệnh gửi báo cáo bên dưới sẽ tạo dữ liệu thử trên AWS.

```powershell
. .\scripts\Send-Week4Report.ps1
Send-Week4Report -Case PROCESSED -ImagePath '.\tests\sample-images\flood-01.jpg'
Send-Week4Report -Case FAILED
```

Để kiểm tra `REJECTED`, gọi `Send-Week4Report -Case REJECTED -ImagePath <đường-dẫn-ảnh-JPEG>` với ảnh đã xác nhận có nhãn kiểm duyệt. Tham số `-Case` chọn dữ liệu thử. Xác nhận kết quả thực tế bằng `executionArn`, bản ghi `REPORT#<reportId>` trong DynamoDB và thông báo SNS nếu có. Che URL ký sẵn và dữ liệu người dùng khi lưu minh chứng.

## Dọn tài nguyên

Đối chiếu tài nguyên theo tên vật lý trong CloudFormation, lưu minh chứng và sao lưu dữ liệu trước khi dọn. Khi stack đã hết nhu cầu demo hoặc kiểm tra lại, chỉ xóa tài nguyên thuộc phạm vi đã xác nhận. Sau khi xóa stack, kiểm tra riêng bucket ảnh, bucket policy và bảng DynamoDB vì template đặt chính sách `Retain` cho các tài nguyên này. [Bảng kiểm kê và kế hoạch dọn trong báo cáo Tuần 4](docs/weekly-reports/Báo%20cáo%20tiến%20độ%20Tuần%204.docx)
