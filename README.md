# Smart City Incident Platform

Hệ thống báo cáo sự cố đô thị có kiểm duyệt hình ảnh, xây dựng theo kiến trúc serverless trên AWS. Người dân gửi ảnh, mô tả và tọa độ. Hệ thống tiếp nhận báo cáo ngay, sau đó kiểm duyệt ảnh, gợi ý loại sự cố, lưu kết quả và gửi thông báo.

| Thông tin | Chi tiết |
| --- | --- |
| Đề tài | Citizen Urban Incident Reporting System with Image Moderation |
| Môn học | Cloud Computing, đợt 2, HK1 2026–2027 |
| Sinh viên | Trần Xuân An · MSSV 24110153 |
| Môi trường | AWS Learner Lab · `us-east-1` · `LabRole` |
| Tag dự án | `Project=SmartCity-GovCitizen`, `Owner=TranXuanAn` |

[Báo cáo cuối kỳ](docs/Báo%20cáo%20cuối%20kỳ.docx) · [Sơ đồ Draw.io](docs/ard-smart-city.drawio) · [Worklog Tuần 1–4](docs/worklog.md) · [Minh chứng Tuần 4](docs/evidence/week4/)

## Kiến trúc và luồng xử lý

![Đường đi của một báo cáo sự cố đô thị](docs/ard-01-tong-quan-duong-di-bao-cao.png)

1. Máy khách gọi `GET /upload-url` qua API Gateway. **GetUploadUrl** cấp URL ký sẵn và `s3_key`. Máy khách tải JPEG trực tiếp vào `uploads/` trên S3.
2. Máy khách gửi `POST /reports` với `imageKey` nhận được. **ValidateInit** kiểm tra đầu vào, ghi `RECEIVED` vào DynamoDB, khởi chạy Step Functions và trả HTTP `202` kèm `reportId` và `executionArn`.
3. **ModerateImage** dùng Rekognition để kiểm duyệt ảnh. Step Functions chọn nhánh xử lý theo kết quả.
4. Ảnh hợp lệ đi qua **ClassifyIncident** để gợi ý loại sự cố bằng bảng ánh xạ nhãn. **SaveResult** ghi `PROCESSED` và gửi thông báo qua SNS.
5. Ảnh vi phạm được **ModerateImage** chuyển sang `quarantine/`. Workflow bỏ qua phân loại, gọi **SaveResult** để lưu `REJECTED` và gửi thông báo.
6. Khi `Catch` bắt lỗi tác vụ, **HandleFailure** ghi `FAILED` và gửi cảnh báo qua SNS. Execution kết thúc ở `ProcessingFailed`.

[Luồng xử lý chi tiết](docs/ard-02-luong-xu-ly-chi-tiet.png) · [Sáu hàm Lambda](docs/ard-03-luong-sau-lambda.png) · [Sơ đồ tuần tự ba nhánh](docs/ard-04-tuan-tu-hop-nhat.png)

## Phạm vi API

| Route trên stack SAM | Dữ liệu gửi | Kết quả |
| --- | --- | --- |
| `GET /upload-url` | `content_type=image/jpeg` | `upload_url` và `s3_key` để tải ảnh. |
| `POST /reports` | JSON gồm `description`, `type`, `lat`, `lng`, `imageKey` và `email` | HTTP `202`, `reportId`, `status=RECEIVED` và `executionArn`. |

HTTP `202` xác nhận báo cáo đã được tiếp nhận để xử lý bất đồng bộ. Kết quả cuối được kiểm tra trong DynamoDB và lịch sử execution của Step Functions. `PROCESSED` và `REJECTED` đều có thể kết thúc với execution `Succeeded`. Ca lỗi kỹ thuật đã kiểm thử kết thúc với execution `Failed`.

Các route GET tra cứu báo cáo và danh sách trên bản đồ thuộc thiết kế Phase 1. Stack SAM hiện khai báo hai route trong bảng. Gợi ý loại sự cố dùng bảng ánh xạ nhãn, và SNS gửi thông báo tới đăng ký của topic đã xác nhận.

[Đặc tả API Phase 1](docs/api-spec.md) · [Schema DynamoDB](docs/dynamodb-schema.md) · [Bảng ánh xạ nhãn](docs/label-mapping.csv)

## Cấu trúc repository

| Đường dẫn | Nội dung |
| --- | --- |
| [`src/`](src/) | Sáu hàm Lambda và bảng ánh xạ đóng gói cho ClassifyIncident. |
| [`infrastructure/`](infrastructure/) | Template AWS SAM, định nghĩa ASL và hướng dẫn workflow. |
| [`tests/`](tests/) | Unit test, dữ liệu sự kiện và ảnh kiểm thử mẫu. |
| [`scripts/`](scripts/) | Script PowerShell gửi báo cáo lên stack kiểm thử và script Python tổng hợp unit test. |
| [`docs/`](docs/) | Kiến trúc, hợp đồng API, schema DynamoDB, tài liệu bảo mật, giám sát và báo cáo. |
| [`docs/evidence/`](docs/evidence/) | Ảnh minh chứng AWS theo từng tuần. |

## Kiểm thử cục bộ

Dùng Python 3.13 tại thư mục gốc. Script tổng hợp ghi mã commit, số test đạt và thời gian chạy. Có thể chạy một trong hai lệnh sau.

```powershell
python -m unittest discover -s tests -p 'test_*.py'
python scripts/test_report.py
```

## Triển khai trên AWS Learner Lab

Cần AWS CLI, AWS SAM CLI, Python 3.13 và một phiên Learner Lab còn hiệu lực. Các Lambda và state machine dùng `LabRole` có sẵn.

```powershell
aws sts get-caller-identity --region us-east-1
sam validate --template-file infrastructure/template.yaml --lint --region us-east-1
sam build --template-file infrastructure/template.yaml
sam deploy `
  --template-file .aws-sam/build/template.yaml `
  --stack-name smartcity-week3-iac `
  --region us-east-1 `
  --resolve-s3 `
  --no-execute-changeset `
  --parameter-overrides OwnerTag=TranXuanAn
```

Lệnh deploy trên chuẩn bị change set để rà trước khi thực thi. Nếu muốn dựng stack riêng, đổi tên stack trong lệnh. Kiểm tra danh sách tài nguyên và stack đích trong CloudFormation rồi thực thi change set phù hợp. Nếu cần nhận email thử nghiệm, truyền tham số `NotificationEmail` khi deploy và xác nhận đăng ký SNS.

[Template SAM](infrastructure/template.yaml) · [Định nghĩa ASL](infrastructure/step-functions-moderation.asl.json) · [Hợp đồng dữ liệu workflow](infrastructure/step-functions-moderation.md)

### Chạy thử trên stack SAM

Sau khi stack sẵn sàng, xem tab **Outputs** trong CloudFormation để lấy `ApiBaseUrl`, tên bucket, tên bảng và ARN workflow. Script bên dưới mặc định đọc stack `smartcity-week3-iac` tại `us-east-1`. Nếu dùng tên khác, cập nhật biến `$stack` trong script trước khi nạp. Hai lệnh gửi báo cáo tạo dữ liệu thử trên AWS.

```powershell
. .\scripts\Send-Week4Report.ps1
$processed = Send-Week4Report -Case PROCESSED -ImagePath '.\tests\sample-images\flood-01.jpg'
$failed = Send-Week4Report -Case FAILED
```

Để chạy ca `REJECTED`, dùng `Send-Week4Report -Case REJECTED -ImagePath $rejectedPhoto` với `$rejectedPhoto` là đường dẫn đến ảnh JPEG đã xác nhận có nhãn kiểm duyệt. Tham số `-Case` chọn dữ liệu thử, còn Rekognition và workflow quyết định kết quả. Ca `FAILED` dùng một `imageKey` chưa có object trên S3.

Đối chiếu `executionArn` trong Step Functions, item `REPORT#<reportId>` với sort key `METADATA` trong DynamoDB, và ảnh cách ly hoặc email SNS theo ca. [Script kiểm thử Tuần 4](scripts/Send-Week4Report.ps1)

## Bảo mật và giám sát

- S3 bật Block Public Access, policy từ chối truyền qua HTTP và CORS giới hạn origin theo tham số. Quy tắc xóa ảnh cách ly mặc định tắt. API kiểm tra trường bắt buộc, tọa độ, kích thước request và cấu hình throttling. [Ghi chú bảo mật](docs/week3-security.md)
- CloudWatch dùng log có mã báo cáo và ARN execution để truy vết. Dashboard hiển thị metric trạng thái theo namespace `SmartCity/<tên-stack>`. Alarm gửi cảnh báo đến SNS topic của stack. [Ghi chú giám sát](docs/cloudwatch-monitoring.md)

## Kết quả, minh chứng và báo cáo

- Trên stack SAM, Tuần 4 đã kiểm thử `PROCESSED`, `REJECTED` và `FAILED`, chạy hồi quy và ghi nhận **32/32 unit test đạt**. [Minh chứng kiểm thử](docs/evidence/week4/)
- Chi phí tháng 12/2026 ghi theo Cost Explorer ở **cấp tài khoản Learner Lab**. Phí sử dụng **1,49 USD** được bù bằng **1,49 USD credit**. [Minh chứng chi phí và kiểm kê](docs/evidence/week4/work4/)
- Báo cáo cuối kỳ trình bày thiết kế, triển khai, kiểm thử, bảo mật, giám sát, chi phí và giới hạn đánh giá. Báo cáo Tuần 4 có liên kết video demo và kế hoạch dọn tài nguyên. [Báo cáo cuối kỳ](docs/Báo%20cáo%20cuối%20kỳ.docx) · [Báo cáo Tuần 4](docs/weekly-reports/Báo%20cáo%20tiến%20độ%20Tuần%204.docx) · [Báo cáo các tuần](docs/weekly-reports/)
- Tiến độ, thời gian, commit liên quan và phần khai báo sử dụng AI được ghi theo từng tuần. [Worklog](docs/worklog.md)

## Dọn tài nguyên

Báo cáo Tuần 4 ghi nhận đã kiểm kê trước khi dọn và có kế hoạch giữ stack để demo, vấn đáp. Khi đã xác nhận không còn cần hệ thống, đối chiếu tài nguyên theo tên vật lý trong CloudFormation, lưu minh chứng và sao lưu dữ liệu cần giữ. Template đặt `Retain` cho bucket ảnh S3, bucket policy và bảng DynamoDB. Kiểm tra lại ba tài nguyên này sau khi xóa stack và ghi rõ tài nguyên đã dọn hoặc còn giữ trong hồ sơ. [Bảng kiểm kê và kế hoạch dọn](docs/weekly-reports/Báo%20cáo%20tiến%20độ%20Tuần%204.docx)
