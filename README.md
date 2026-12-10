# Smart City Incident Platform

**Đề tài:** Citizen Urban Incident Reporting System with Image Moderation (Hệ thống báo cáo sự cố đô thị, có kiểm duyệt ảnh)

Hệ thống cho phép công dân gửi báo cáo sự cố đô thị kèm ảnh và tọa độ để tự động kiểm duyệt nội dung, gợi ý loại sự cố và định tuyến tới cơ quan phụ trách. Dự án được xây dựng theo kiến trúc serverless trên AWS (AWS Learner Lab, region `us-east-1`, sử dụng `LabRole`) với các dịch vụ: S3, API Gateway, Lambda, Step Functions, Rekognition, DynamoDB, SNS và CloudWatch.

## Thông tin chung

- **Tác giả:** [Họ tên]
- **Tag AWS bắt buộc:** `Project = SmartCity-GovCitizen`, `Owner = [TenKhongDau]`
- **Region:** `us-east-1`
- **IAM Role:** `LabRole` (không tạo IAM user hay role mới)

## Cấu trúc thư mục

- `docs/` — Tài liệu đặc tả API (`api-spec.md`), nhật ký làm việc (`worklog.md`) và minh chứng triển khai.
- `docs/evidence/week1/` — Thư mục lưu ảnh chụp minh chứng thực hành AWS Learner Lab Tuần 1.
- `infrastructure/` — Khung định nghĩa hạ tầng IaC bằng AWS SAM / CloudFormation (`template.yaml`).
- `src/` — Mã nguồn các hàm Lambda và module dùng chung (bổ sung ở các tuần sau).
- `tests/` — Dữ liệu sự kiện mẫu, ảnh kiểm thử và kịch bản test (bổ sung ở các tuần sau).

## Kiến trúc hệ thống (Phase 1)

<!-- Sơ đồ kiến trúc sẽ được bổ sung sau:
![Kiến trúc Phase 1](docs/architecture-phase1.png)
-->

_Ghi chú: Sơ đồ kiến trúc `docs/architecture-phase1.png` và `docs/architecture.drawio` sẽ được cập nhật trực tiếp sau._

## Trạng thái

- **Hiện tại:** Tuần 1 / Phase 1 — Khởi tạo cấu trúc repository, chuẩn hóa hợp đồng API, worklog và khung IaC.
