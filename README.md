# Smart City Incident Platform

**Đề tài:** Citizen Urban Incident Reporting System with Image Moderation (Hệ thống báo cáo sự cố đô thị, có kiểm duyệt ảnh)

Hệ thống cho phép công dân gửi báo cáo sự cố đô thị kèm ảnh và tọa độ để tự động kiểm duyệt nội dung, gợi ý loại sự cố và định tuyến tới cơ quan phụ trách. Dự án được xây dựng theo kiến trúc serverless trên AWS (AWS Learner Lab, region `us-east-1`, sử dụng `LabRole`) với các dịch vụ: S3, API Gateway, Lambda, Step Functions, Rekognition, DynamoDB, SNS và CloudWatch.

## Thông tin chung

- **Tác giả:** Trần Xuân An - MSSV: 24110153
- **Tag AWS bắt buộc:** `Project = SmartCity-GovCitizen`, `Owner = [TranXuanAn]`
- **Region:** `us-east-1`
- **IAM Role:** `LabRole` (không tạo IAM user hay role mới)

## Cấu trúc thư mục

- `docs/` — Sơ đồ kiến trúc, đặc tả API, bảng ánh xạ nhãn, nhật ký làm việc và minh chứng triển khai.
- `docs/architecture.drawio` và `docs/architecture.png` — Sơ đồ kiến trúc Phase 1 ở dạng có thể chỉnh sửa và ảnh xem nhanh.
- `docs/evidence/week1/` — Thư mục lưu ảnh chụp minh chứng thực hành AWS Learner Lab Tuần 1.
- `infrastructure/` — Khung định nghĩa hạ tầng IaC bằng AWS SAM / CloudFormation (`template.yaml`).
- `src/validate_init/` — Lambda kiểm tra dữ liệu đầu vào và tạo báo cáo ban đầu.
- `src/save_result/` — Lambda lưu kết quả xử lý và cập nhật trạng thái báo cáo.
- `src/shared/` — Module dùng chung cho các Lambda.
- `tests/sample-events/` — Dữ liệu sự kiện mẫu cho kiểm thử workflow.
- `tests/sample-images/` — Ảnh mẫu dùng để thử nghiệm nhận diện.

## Kiến trúc hệ thống (Phase 1)

![Kiến trúc Phase 1](docs/architecture.png)

File `docs/architecture.drawio` là bản nguồn chi tiết có thể chỉnh sửa; `docs/architecture.png` dùng để xem nhanh và sơ lược trong repository.

## Trạng thái

- **Hiện tại:** Tuần 1 / Phase 1 — Khởi tạo cấu trúc repository, chuẩn hóa hợp đồng API, worklog và khung IaC.
