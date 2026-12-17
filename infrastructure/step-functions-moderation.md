# Step Functions: ModerateImage workflow

Definition ASL: `step-functions-moderation.asl.json`

## ARN Lambda đã cấu hình

Definition đã dùng `arn:aws:states:::lambda:invoke` và đặt ARN đầy đủ trong `Parameters.FunctionName`:

| Lambda | ARN |
| --- | --- |
| `ModerateImage` | `arn:aws:lambda:us-east-1:891376926827:function:SmartCity-ModerateImage` |
| `ClassifyIncident` | `arn:aws:lambda:us-east-1:891376926827:function:SmartCity-ClassifyIncident` |
| `SaveResult` | `arn:aws:lambda:us-east-1:891376926827:function:SmartCity-SaveResult` |

Nếu tên hoặc Account ID trên AWS khác, lấy ARN thực tế bằng:

```powershell
aws lambda get-function --function-name <TEN_FUNCTION> --query 'Configuration.FunctionArn' --output text --region us-east-1
```

Mỗi Lambda Task nhận object JSON bên trong `Parameters.Payload`. Kết quả Lambda nằm trong `Payload` của output `lambda:invoke`.

## Dữ liệu giữa các state

Input ban đầu:

```json
{
  "reportId": "R001",
  "imageKey": "uploads/R001.jpg"
}
```

`ModerateImage` nhận `reportId` và `imageKey`, sau đó lưu output vào `$.moderation`. Handler hiện tại trả `PASSED` cho ảnh sạch hoặc `REJECTED` kèm `quarantineKey` cho ảnh bị cách ly.

`CheckModerationResult` rẽ nhánh theo:

- `$.moderation.Payload.status == "PASSED"` → `ClassifyIncident`.
- `$.moderation.Payload.status == "REJECTED"` → `SaveResult`.
- Giá trị khác hoặc thiếu trường → `ProcessingFailed`.

`ClassifyIncident` nhận lại `reportId` và `imageKey`, lưu output vào `$.classification`. Vì `SaveResult` dùng `InputPath: "$"`, nó nhận toàn bộ state và có thể xử lý cả hai trường hợp: ảnh bị reject không có `classification`, ảnh hợp lệ có `classification` với `suggestedType`, `confidence` và `rekognitionLabels`.

## Kiểm tra cú pháp và đường dẫn

PowerShell:

```powershell
Get-Content .\infrastructure\step-functions-moderation.asl.json -Raw | ConvertFrom-Json | Out-Null
if ($?) { Write-Host "ASL JSON is valid" }
```

Workflow Studio vẫn cần ARN thật trước khi tạo state machine. Hiện repository đã có `moderate_image` và `classify_incident`; cần có Lambda `SaveResult` thực tế trước khi deploy toàn bộ workflow.
