# CloudWatch Monitoring và IaC — Buổi 4–5

## 1. Hợp đồng log và metric

Các Lambda không ghi dữ liệu nhạy cảm vào CloudWatch. Log vận hành chỉ dùng các trường:

```json
{"event":"report_status","reportId":"<id>","status":"PROCESSED","executionArn":"<arn>"}
```

Metric tùy chỉnh:

| Namespace | Metric | Dimensions | Unit |
|---|---|---|---|
| `SmartCity/Reports` | `ReportStatus` | `Status`, `Project` | `Count` |

`LabRole` cần có thêm `cloudwatch:PutMetricData` để ba Lambda ghi được metric tùy chỉnh. Quyền đọc/ghi log cần có cho việc xem log; quyền delivery log của Step Functions cũng phải được LabRole hỗ trợ trong Learner Lab.

Giá trị `Status` được ghi tại các điểm sau:

- `RECEIVED`: sau khi ghi report ban đầu vào DynamoDB.
- `PROCESSED` hoặc `REJECTED`: sau khi `SaveResult` cập nhật kết quả cuối.
- `FAILED`: sau khi `HandleFailure` ghi lỗi workflow.

Nếu CloudWatch tạm thời lỗi, Lambda vẫn tiếp tục xử lý nghiệp vụ và ghi lỗi monitoring. Vì vậy metric không làm thay đổi kết quả upload/report.

## 2. Cấu hình log retention

Với log group đã tồn tại của Lambda, xem trước danh sách:

```powershell
aws logs describe-log-groups `
  --log-group-name-prefix /aws/lambda/SmartCity- `
  --region us-east-1
```

Đặt retention 14 ngày cho từng log group đã xác nhận:

```powershell
aws logs put-retention-policy `
  --log-group-name /aws/lambda/SmartCity-ValidateInit `
  --retention-in-days 14 `
  --region us-east-1
```

Lặp lại cho `SmartCity-GetUploadUrl`, `SmartCity-ModerateImage`, `SmartCity-ClassifyIncident`, `SmartCity-SaveResult` và `SmartCity-HandleFailure`. Nếu log group chưa tồn tại, Lambda sẽ tạo nó sau lần chạy đầu tiên; khi đó có thể dùng `ProvisionLogGroups=true` trong SAM, nhưng chỉ sau khi kiểm tra không bị trùng tên.

## 3. Bật log Step Functions

Nếu dùng state machine đã tạo tay, mở Step Functions → state machine → Edit → Logging, chọn CloudWatch Logs với log group `/aws/vendedlogs/states/<tên-workflow>`, mức `ALL`, và tắt `Include execution data` để hạn chế dữ liệu nhạy cảm.

Nếu tạo state machine mới bằng template, đặt:

```text
ProvisionStateMachine=true
ProvisionLogGroups=true
```

Template sẽ gắn `LabRole`, tạo log group 14 ngày và đặt `IncludeExecutionData=false`.

## 4. Alarm và dashboard

Các alarm trong template:

- Step Functions `ExecutionsFailed`.
- Lambda `Errors` cho ModerateImage, ClassifyIncident, SaveResult và HandleFailure.
- API Gateway `5xx` cho HTTP API; dùng `ApiGatewayMetricName=5XXError` nếu API là REST API.

Tất cả alarm dùng `FailureTopicArn` làm `AlarmActions`. Dashboard có tên `<ProjectTag>-Monitoring` và hiển thị bốn trạng thái report cùng lỗi Lambda.

Template mặc định tái sử dụng DynamoDB, SNS topic và HTTP API đã tạo tay. Nếu muốn IaC tạo mới, dùng `ProvisionDataResources=true` (Reports + SNS) và chỉ dùng API mới khi đã bổ sung route/integration tương ứng; không bật các cờ provision khi tên resource đang tồn tại.

Kiểm tra sau deploy:

```powershell
aws cloudwatch describe-alarms `
  --alarm-name-prefix SmartCity `
  --region us-east-1

aws cloudwatch get-dashboard `
  --dashboard-name SmartCity-GovCitizen-Monitoring `
  --region us-east-1
```

## 5. Gây lỗi có kiểm soát và thu evidence

Không dùng dữ liệu thật hoặc làm hỏng bucket. Có thể gửi một execution test với `imageKey` không tồn tại dưới `uploads/` để Lambda moderation thất bại; workflow phải đi qua `HandleFailure`, report chuyển thành `FAILED`, và email SNS được gửi.

Evidence cần chụp:

1. CloudWatch Logs: dòng JSON có `reportId`, `executionArn`, `status` và dòng lỗi không chứa email/presigned URL.
2. CloudWatch Metrics: `ReportStatus` có điểm dữ liệu `FAILED` và các trạng thái thành công.
3. CloudWatch Dashboard: widget trạng thái và lỗi Lambda.
4. CloudWatch Alarm: alarm chuyển `ALARM`, sau đó về `OK` khi cửa sổ đánh giá không còn lỗi.
5. SNS subscription/email: thông báo lỗi có `reportId`, `failureCode`, `executionArn`.
6. Step Functions: execution `FAILED` và state `HandleFailure` đã được gọi.

## 6. Quy trình deploy an toàn

Trước khi xóa hoặc thay thế resource thủ công:

1. Chụp ARN, cấu hình, trạng thái và dữ liệu quan trọng.
2. Sao lưu dữ liệu DynamoDB/S3 cần giữ.
3. Chọn tên resource IaC khác hoặc để parameter `Provision...=false`.
4. Chỉ xóa resource cũ sau khi xác nhận stack mới hoạt động.

Các lệnh kiểm tra template và deploy đầy đủ được ghi trong phần CloudWatch/IaC của [`README.md`](../README.md).
