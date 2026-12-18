# Nhật ký công việc – Tuần 1 và Tuần 2

- **Đề tài:** Citizen Urban Incident Reporting System with Image Moderation
- **Tác giả:** Trần Xuân An, MSSV 24110153
- **Tag AWS:** `Project = SmartCity-GovCitizen`, `Owner = TranXuanAn`
- **Môi trường:** AWS Learner Lab, `us-east-1`, `LabRole`
- **GitHub:** https://github.com/TranXuanAnTXA/smart-city-incident-platform

## Tuần 1

Chi tiết thiết kế nền tảng, kiến trúc, API, DynamoDB, SNS và khung IaC được trình bày trong báo cáo tiến độ Tuần 1. Nhật ký dưới đây tập trung cập nhật tiến độ thực tế của Tuần 2.

## Tiến độ Tuần 2

Thời gian thực hiện: **11/12/2026 – 18/12/2026**. Tổng thời gian thực tế khai báo: **8 giờ**.

| Buổi | Ngày | Công việc thực hiện | Sản phẩm hoặc kết quả | Giờ thực tế | Commit liên quan |
| --- | --- | --- | --- | ---: | --- |
| 1 | 11/12/2026 | Rà soát phạm vi Tuần 2, repo, API, DynamoDB và checklist evidence | Kế hoạch triển khai và danh sách đầu việc | 0,5 | Chưa tạo commit |
| 2 | 12/12/2026 | Chuẩn bị tài nguyên AWS, bucket ảnh, prefix uploads và dữ liệu kiểm thử | S3 bucket, nhóm ảnh mẫu và cấu hình ban đầu | 1,0 | Chưa tạo commit |
| 3 | 13/12/2026 | Chuẩn bị CORS, presigned URL và luồng gọi API upload | Luồng upload trực tiếp lên S3 được kiểm tra | 0,5 | Chưa tạo commit |
| 4 | 14/12/2026 | Chuẩn bị batch DetectLabels/DetectModerationLabels và dữ liệu Rekognition | Bộ JSON/CSV kết quả và mapping nhãn | 1,0 | Chưa tạo commit |
| 5 | 15/12/2026 | Chuẩn bị validate_init, POST /reports và dữ liệu DynamoDB | Khung kiểm tra report và trạng thái RECEIVED | 0,5 | Chưa tạo commit |
| 6 | 16/12/2026 | Hoàn thiện GetUploadUrl, evidence upload, validate_init và kiểm thử POST /reports | Presigned URL, CORS, API Gateway, Lambda validate và evidence Công việc 1–3 | 2,0 | `57f93bb`, `dc72ed5`, `608e04b` |
| 7 | 17/12/2026 | Hoàn thiện Rekognition, label mapping, moderate_image và classify_incident | 24 ảnh thử nghiệm, mapping, Lambda kiểm duyệt/phân loại và 9 evidence Công việc 4 | 1,5 | `9cee205`, `bfee5ea`, `617f772`, `97b3b0a`, `3c7e8e0`, `6b3949b` |
| 8 | 18/12/2026 | Hoàn thiện SaveResult, Step Functions, SNS, CloudWatch, DynamoDB, S3 và evidence | Workflow execution thành công, trạng thái PROCESSED, email SNS và 16 evidence Công việc 5 | 1,0 | `e104c55`, `916ae44`, `c69fac9`, `3f82e4c` |
|  |  | **Tổng cộng** |  | **8,0** | **13 commit trong giai đoạn 16–18/12** |

## Tổng hợp Tuần 2

- **GitHub:** https://github.com/TranXuanAnTXA/smart-city-incident-platform
- **Tổng giờ thực tế:** 8 giờ.
- **Số commit:** 13 commit trong giai đoạn 16/12/2026–18/12/2026.
- **Evidence:** 55 ảnh trong `docs/evidence/week2/`.
- **Thành phần đã cập nhật:** GetUploadUrl, validate_init, Rekognition, moderate_image, classify_incident, SaveResult, Step Functions, DynamoDB, SNS, CloudWatch và S3 workflow.
- **Sản phẩm mới:** `src/save_result/handler.py`, `tests/test_save_result.py`, `infrastructure/step-functions-moderation.asl.json` và `infrastructure/step-functions-moderation.md`.
- **Việc tiếp theo:** Tích hợp end-to-end, security hardening, CloudWatch monitoring và chuẩn hóa SAM/CloudFormation.

## Khai báo AI hỗ trợ

| Thời gian | Công cụ | Nội dung hỗ trợ | Phần tự kiểm tra |
| --- | --- | --- | --- |
| 11–18/12/2026 | Claude | Sinh cấu trúc dự án, đề xuất flow báo cáo, khung Lambda, test và hướng IaC. | Người thực hiện tự kiểm tra mã nguồn, test, ARN, cấu hình AWS và evidence. |
| 11–18/12/2026 | ChatGPT 5.6 Luna | Soạn và chỉnh sửa báo cáo Tuần 2, worklog, nội dung evidence và kế hoạch Tuần 3. | Người thực hiện đối chiếu repo, commit, ảnh AWS và chịu trách nhiệm về nội dung cuối cùng. |

