# Nhật ký công việc – Tuần 1 đến Tuần 4

- **Đề tài:** Citizen Urban Incident Reporting System with Image Moderation
- **Tác giả:** Trần Xuân An, MSSV 24110153
- **Tag AWS:** `Project = SmartCity-GovCitizen`, `Owner = TranXuanAn`
- **Môi trường:** AWS Learner Lab, `us-east-1`, `LabRole`
- **GitHub:** https://github.com/TranXuanAnTXA/smart-city-incident-platform

## Tuần 1

Chi tiết thiết kế nền tảng, kiến trúc, API, DynamoDB, SNS và khung IaC được trình bày trong báo cáo tiến độ Tuần 1. Các phần dưới đây ghi tiến độ Tuần 2 đến Tuần 4.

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


## Tiến độ Tuần 3

Tích hợp, bảo mật, giám sát và triển khai lại bằng AWS SAM. Tổng thời gian thực tế ghi trong báo cáo Tuần 3 là **11 giờ**. Cột ngày ghi ngày commit liên quan.

| Buổi | Ngày | Công việc và kết quả | Giờ thực tế | File hoặc commit |
| --- | --- | --- | ---: | --- |
| 1 | 23/12/2026 | Tích hợp `ValidateInit` với Step Functions. Kiểm thử hai nhánh `PROCESSED` và `REJECTED`, đối chiếu execution và DynamoDB. | 2,5 | [e66dbbe](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/e66dbbe), [941b27d](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/941b27d) · [27 ảnh](evidence/week3/work1/) |
| 2 | 24/12/2026 | Thêm Retry/Catch và `HandleFailure`. Kiểm tra backoff, request thiếu trường, loại gợi ý khác lựa chọn và ca ảnh không tồn tại. DynamoDB ghi `FAILED` và SNS gửi cảnh báo trong ca lỗi. | 1,5 | [3d4f1fc](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/3d4f1fc), [5267d65](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/5267d65), [28bb0e2](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/28bb0e2) · [25 ảnh](evidence/week3/work2/) |
| 3 | 25/12/2026 | Rà Block Public Access, HTTPS và CORS của S3. Kiểm thử presigned URL, giới hạn dữ liệu và throttling API Gateway. | 1,5 | [5451b12](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/5451b12), [42bf6ac](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/42bf6ac), [86c1478](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/86c1478) · [19 ảnh](evidence/week3/work3/) |
| 4 | 25/12/2026 | Chuẩn hóa log và metric trạng thái, cấu hình dashboard, alarm và SNS. Tăng timeout cho `HandleFailure` rồi kiểm tra lại metric `FAILED`. | 2,0 | [5451b12](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/5451b12), [42bf6ac](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/42bf6ac), [0b83eda](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/0b83eda) · [30 ảnh](evidence/week3/work4/) |
| 5 | 25/12/2026 | Hoàn thiện SAM và ASL cho stack song song `smartcity-week3-iac`. Stack đạt `CREATE_COMPLETE`. Kiểm thử upload và POST trên API mới, execution thành công và DynamoDB ghi `PROCESSED`. | 2,5 | [5b68fd3](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/5b68fd3), [fcde024](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/fcde024), [e92106a](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/e92106a) · [24 ảnh](evidence/week3/work5/) |
| 6 | 25/12/2026 | Tổng hợp báo cáo, minh chứng, số giờ, link commit và khai báo AI. | 1,0 | [c27fe46](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/c27fe46) · [Báo cáo Tuần 3](weekly-reports/Báo%20cáo%20tiến%20độ%20Tuần%203.docx) |
| | | **Tổng cộng** | **11,0** | **125 ảnh minh chứng** |

Báo cáo Tuần 3 thống kê **12 commit triển khai và minh chứng** từ 23–25/12/2026. Commit nộp báo cáo được liệt kê riêng. Kế hoạch Tuần 4 gồm kiểm thử tổng thể, rà chi phí, bổ sung minh chứng CloudWatch, chuẩn bị demo và hồ sơ cuối kỳ, sau đó dọn tài nguyên theo phạm vi đã xác nhận.

## Tiến độ Tuần 4

Thời gian theo báo cáo là **26–31/12/2026**. Tổng thời gian thực hiện **ước tính 8 giờ 45 phút** cho Công việc 1–6. Ngày trong bảng là ngày ghi nhận commit, nếu có.

| Buổi | Ngày | Công việc và kết quả | Giờ thực hiện ước tính | File hoặc commit |
| --- | --- | --- | ---: | --- |
| 1 | 31/12/2026 | Kiểm thử ba nhánh trên stack SAM. Đối chiếu API, execution, DynamoDB, ảnh cách ly và thông báo theo từng ca. | 1,75 | [0ec4abe](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/0ec4abe) · [26 ảnh](evidence/week4/work1/) |
| 2 | 31/12/2026 | Bổ sung log, metric, dashboard, lịch sử alarm và email SNS trên stack SAM. | 1,25 | [30b8894](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/30b8894), [baa681b](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/baa681b) · [18 ảnh](evidence/week4/work2/) |
| 3 | 31/12/2026 | Chạy lại bộ unit test, đạt 32/32. Kiểm thử hồi quy sau ca lỗi và lưu kết quả. | 1,25 | [5fbc4f7](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/5fbc4f7), [9760ad0](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/9760ad0) · [4 ảnh](evidence/week4/work3/) |
| 4 | 31/12/2026 | Rà cấu hình và kiểm kê tài nguyên. Cost Explorer tháng 12/2026 hiển thị Usage 1,49 USD, Credit −1,49 USD và tổng sau credit 0,00 USD. | 1,00 | [ed2bf32](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/ed2bf32), [1305e06](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/1305e06) · [30 ảnh](evidence/week4/work4/) |
| 5 | | Quay và lưu video demo. Thời lượng và quyền xem của giảng viên cần đối chiếu. | 1,75 | [Thư mục video demo](https://drive.google.com/drive/folders/1wLBQCfBz-x9wEooOtK8ckevQza3WBFmv?usp=sharing) |
| 6 | | Hoàn thiện bản Word cuối kỳ, cập nhật README và bộ ARD. Bản Word cuối kỳ lưu cục bộ. | 1,75 | [712a5b4](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/712a5b4), [0b580f4](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/0b580f4), [1f7541b](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/1f7541b) · [Draw.io](ard-smart-city.drawio) |
| 7 | | Đã có minh chứng kiểm kê trước khi dọn. Chờ xác nhận kết quả dọn, ảnh sau khi dọn và tình trạng nộp hồ sơ. | Chờ xác nhận | [Minh chứng kiểm kê](evidence/week4/work4/) |
| | | **Tổng Công việc 1–6** | **8,75** | **78 ảnh minh chứng trong bốn thư mục** |

Sáu commit minh chứng và kiểm thử đầu ghi nhận 70 ảnh. Commit kiểm kê [`1305e06`](https://github.com/TranXuanAnTXA/smart-city-incident-platform/commit/1305e06) bổ sung 8 ảnh, nâng tổng lên 78. Các commit minh chứng Tuần 4 được ghi nhận cùng ngày 31/12/2026.

Sau Tuần 4, các việc còn mở là xác nhận thời lượng và quyền xem video, xác nhận giờ của Công việc 7, thực hiện và ghi minh chứng dọn tài nguyên theo phạm vi đã duyệt, rồi đối chiếu hồ sơ nộp.

## Khai báo AI hỗ trợ

| Thời gian | Công cụ | Nội dung hỗ trợ | Phần tự kiểm tra |
| --- | --- | --- | --- |
| 11–18/12/2026 | Claude | Sinh cấu trúc dự án, đề xuất flow báo cáo, khung Lambda, test và hướng IaC. | Người thực hiện tự kiểm tra mã nguồn, test, ARN, cấu hình AWS và evidence. |
| 11–18/12/2026 | ChatGPT 5.6 Luna | Soạn và chỉnh sửa báo cáo Tuần 2, worklog, nội dung evidence và kế hoạch Tuần 3. | Người thực hiện đối chiếu repo, commit, ảnh AWS và chịu trách nhiệm về nội dung cuối cùng. |
| Tuần 3 | OpenAI Codex | Rà Lambda, ASL và SAM, hướng dẫn kiểm thử, cấu hình CloudWatch và biên tập báo cáo. | Sinh viên triển khai trên Learner Lab, chạy thử và đối chiếu kết quả với log, DynamoDB, SNS và ảnh minh chứng. |
| Tuần 3 | Claude Sonnet | Tham khảo cấu trúc dự án, cách chia Lambda và hướng IaC được đề xuất từ giai đoạn trước. | Sinh viên đối chiếu với repo, tài nguyên và các ca đã kiểm thử. |
| Tuần 4 | OpenAI Codex | Hướng dẫn kiểm thử hồi quy, tổng hợp minh chứng, dựng ARD, soạn kịch bản demo và chỉnh báo cáo. | Sinh viên chạy kiểm thử, đối chiếu AWS, cung cấp ảnh và link thư mục demo. |
| Tuần 4 | Claude Sonnet | Đề xuất bố cục báo cáo và checklist kiểm thử, chi phí, demo, dọn tài nguyên. | Sinh viên rà tiến độ và xác nhận kết quả trước khi đưa vào báo cáo. |

