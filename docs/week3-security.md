# Tuần 3 · Buổi 3 · Bảo mật

Thời lượng dự kiến 1,5 giờ. Thời gian thực tế [ ]. Thực hiện ở `us-east-1` trên AWS Learner Lab. Các kết quả bên dưới là tiêu chí kiểm thử. Điền HTTP status thực tế, ảnh và link commit sau khi chạy.

## 1. Xác định tài nguyên và cấu hình S3 · 25 phút

1. Mở **API Gateway → APIs → Routes và Stages**. Lấy invoke URL của stage `test` cho `GET /upload-url` và `POST /reports`. Nếu hai route thuộc hai API khác nhau, giữ hai URL riêng. Kiểm tra tag `Project=SmartCity-GovCitizen` và `Owner=[TenKhongDau]` trên các tài nguyên đang cấu hình có hỗ trợ tag.
2. Mở Lambda cấp URL, xác định bucket từ `UPLOAD_BUCKET_NAME` hoặc `BUCKET_NAME`. Kiểm tra `IMAGES_BUCKET` của ModerateImage và ClassifyIncident trỏ cùng bucket.
3. Vào **S3 → bucket → Permissions → Block public access**. Bật **Block all public access**, kiểm tra cả bốn tùy chọn. Chụp phần cấu hình.
4. Trong **Bucket policy**, sao lưu policy hiện tại rồi thêm statement dưới đây vào mảng `Statement`. Thay `TEN_BUCKET` ở cả hai chỗ. Policy giữ nguyên các statement hiện có.

~~~json
{
  "Sid": "DenyInsecureTransport",
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:*",
  "Resource": ["arn:aws:s3:::TEN_BUCKET", "arn:aws:s3:::TEN_BUCKET/*"],
  "Condition": {"Bool": {"aws:SecureTransport": "false"}}
}
~~~

5. Trong **Cross-origin resource sharing (CORS)**, dùng origin thật của frontend. Nếu đang chạy Vite tại `http://localhost:5173`, dùng cấu hình mẫu. Nếu test bằng PowerShell, dùng origin này làm cấu hình cho frontend local dự kiến và chạy preflight ở bước 4. Đồng bộ origin trong Lambda và HTTP API CORS nếu đã bật quản lý CORS ở API Gateway.

~~~json
[
  {
    "AllowedOrigins": ["http://localhost:5173"],
    "AllowedMethods": ["PUT"],
    "AllowedHeaders": ["Content-Type"],
    "ExposeHeaders": ["ETag"],
    "MaxAgeSeconds": 300
  }
]
~~~

6. Vào **Management → Lifecycle rules**. Kiểm tra rule và trạng thái Versioning hiện tại. Chụp evidence, liệt kê object có sẵn dưới `quarantine/` và sao lưu ảnh cần giữ. Sau khi xác nhận thời hạn lưu, cấu hình rule `ExpireQuarantineAfter7Days`, filter prefix chính xác `quarantine/`, expire phiên bản hiện tại sau 7 ngày. Có thể lưu rule ở trạng thái Disabled trong lúc chờ xác nhận. Rule có thể áp dụng cho cả object đã tồn tại. Nếu bucket bật Versioning, kiểm tra riêng phiên bản cũ trước khi cân nhắc một rule xóa khác. [S3 Lifecycle expiration](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-expire-general-considerations.html)

## 2. Cập nhật Lambda và throttling · 25 phút

1. Trong **Lambda → Code**, cập nhật `handler.py` từ `src/get_upload_url/` và `src/validate_init/` rồi bấm **Deploy** từng hàm. Giữ các biến bucket, table và state machine đang dùng. Với hàm cấp URL, vào **Configuration → Environment variables** và đặt `PRESIGNED_URL_EXPIRES_IN=300`. Đặt `CORS_ALLOW_ORIGIN` đúng origin ở cả hai hàm.
2. Cập nhật hai handler tương ứng trong `src/moderate_image/` và `src/classify_incident/` để loại key ảnh do client cung cấp ra khỏi log. Khi cập nhật ClassifyIncident, giữ file mapping đang dùng. Nếu API hoặc workflow gọi alias hoặc phiên bản Lambda cố định, cập nhật bản đích theo cách triển khai hiện có.
3. Vào **API Gateway → HTTP API → Stages → test**. Đặt throttling mặc định cho stage ở **2 request/giây, burst 2** để dễ tái hiện với ít request. Kiểm tra route có cấu hình ghi đè hay không. Nếu hai route ở hai API, làm tương tự cho stage của từng API. Xác nhận trên stage đang gọi. Đây là ngưỡng mục tiêu cho lab. [HTTP API throttling](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-throttling.html)
4. HTTP API có hạn mức payload 10 MB. Hệ thống chặn JSON báo cáo ở 8 KiB và kiểm tra các trường ngay trong ValidateInit. Khi kiểm tra CloudWatch, dùng dữ liệu giả. Soát log theo request hoặc report ID để chắc chắn log không chứa email, nội dung mô tả, tọa độ, URL có chữ ký hay credentials. Nếu Step Functions đã bật logging, kiểm tra `Include execution data` đang tắt để tránh ghi toàn bộ input/output. [HTTP API quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-quotas.html) · [HTTP API và REST API](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html)

## 3. PowerShell kiểm tra API · 20 phút

Thay hai invoke URL rồi chạy từ thư mục repo. Có thể dùng cùng một giá trị nếu cả hai route nằm trên một API.

~~~powershell
$uploadBase = 'https://[API-ID].execute-api.us-east-1.amazonaws.com/test'
$reportBase = 'https://[API-ID].execute-api.us-east-1.amazonaws.com/test'

function Get-HttpStatus {
    param([string]$Method, [string]$Uri, [string]$Body)
    $request = @{ Method = $Method; Uri = $Uri; TimeoutSec = 15; ErrorAction = 'Stop'; UseBasicParsing = $true }
    if ($PSBoundParameters.ContainsKey('Body')) {
        $request.Body = $Body
        $request.ContentType = 'application/json'
    }
    try { [int](Invoke-WebRequest @request).StatusCode }
    catch {
        if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode }
        else { throw }
    }
}

"File PNG: $(Get-HttpStatus GET "$uploadBase/upload-url?content_type=image%2Fpng")"

$report = @{
    description = 'Week 3 security test'
    type = 'flood'
    lat = 91
    lng = -181
    imageKey = 'uploads/security-validation.jpg'
    email = 'citizen@example.com'
}
"Toa do sai: $(Get-HttpStatus POST "$reportBase/reports" ($report | ConvertTo-Json -Compress))"
$report.lat = 10.5
$report.lng = 106.5
$report.description = 'a' * 501
"Mo ta 501 ky tu: $(Get-HttpStatus POST "$reportBase/reports" ($report | ConvertTo-Json -Compress))"
$report.description = 'Week 3 security test'
$report.Remove('imageKey')
"Thieu imageKey: $(Get-HttpStatus POST "$reportBase/reports" ($report | ConvertTo-Json -Compress))"
$report.padding = 'a' * 8192
"Body qua 8 KiB: $(Get-HttpStatus POST "$reportBase/reports" ($report | ConvertTo-Json -Compress))"
~~~

Mong đợi `400, 400, 400, 400, 413`. Chạy lại ca nhận `429` sau vài giây. Kiểm tra các ca lỗi validation không tạo item hay execution. Để test throttling, đợi vài giây, sau đó gửi 10 request song song trên stage của dự án. Dùng `image/png` để các request được chuyển tiếp chỉ trả `400` và không cấp URL.

~~~powershell
Add-Type -AssemblyName System.Net.Http
$http = [System.Net.Http.HttpClient]::new()
$http.Timeout = [TimeSpan]::FromSeconds(15)
try {
    $pending = 1..10 | ForEach-Object {
        $http.GetAsync("$uploadBase/upload-url?content_type=image%2Fpng")
    }
    $pending | ForEach-Object {
        $response = $_.GetAwaiter().GetResult()
        try { [int]$response.StatusCode } finally { $response.Dispose() }
    } | Group-Object | Select-Object Name, Count
} finally { $http.Dispose() }
~~~

Tìm ít nhất một `429`, sau đó gửi lại một request sau khi chờ để xác nhận API vẫn trả `400` cho PNG. Nếu mọi kết quả là `400`, kiểm tra override của route và đúng stage trước khi thử lại một lượt. Không lặp tự động.

## 4. Kiểm tra URL và truy cập S3 · 20 phút

1. Lấy một URL mới bằng PowerShell. Chỉ in thời hạn và kết quả PUT. Thay đường dẫn bằng một ảnh JPEG thử nghiệm hợp lệ.

~~~powershell
$photo = '.\tests\sample-images\flood-01.jpg'
if (-not (Test-Path -LiteralPath $photo -PathType Leaf)) { throw 'Chua tim thay anh JPEG mau' }
$upload = Invoke-RestMethod -Uri "$uploadBase/upload-url?content_type=image%2Fjpeg" -TimeoutSec 15 -ErrorAction Stop
$signedUri = [Uri]$upload.upload_url
if ($signedUri.Scheme -ne 'https') { throw 'Presigned URL phai dung HTTPS' }
$expires = [regex]::Match($signedUri.Query, '(?:[?&])X-Amz-Expires=(\d+)').Groups[1].Value
if (-not $expires) { throw 'Khong tim thay X-Amz-Expires' }
"TTL giay: $expires"
'PUT sai Content-Type'
curl.exe -sS --max-time 15 -o NUL -w "HTTP %{http_code}\n" -X PUT -H 'Content-Type: image/png' --upload-file "$photo" "$signedUri"
'PUT dung Content-Type'
curl.exe -sS --max-time 15 -o NUL -w "HTTP %{http_code}\n" -X PUT -H 'Content-Type: image/jpeg' --upload-file "$photo" "$signedUri"
$objectUri = $signedUri.GetLeftPart([UriPartial]::Path)
'GET an danh'
curl.exe -sS --max-time 15 -o NUL -w "HTTP %{http_code}\n" "$objectUri"
~~~

Mong đợi TTL `300`, PUT sai header `403`, PUT đúng `200`, GET object vừa tải bỏ phần chữ ký `403`. Chính sách chỉ ràng buộc giá trị header JPEG ở bước PUT. Nếu cần bảo đảm định dạng byte, cần xử lý riêng trong pipeline. [S3 presigned upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html)

2. Kiểm tra preflight với object URL không chữ ký. Origin đúng phải có `Access-Control-Allow-Origin` khớp. Origin khác phải bị từ chối hoặc không nhận được header cho phép origin đó.

~~~powershell
foreach ($origin in @('http://localhost:5173', 'https://example.invalid')) {
    "Origin: $origin"
    curl.exe -sS --max-time 15 -D - -o NUL -X OPTIONS -H "Origin: $origin" -H 'Access-Control-Request-Method: PUT' -H 'Access-Control-Request-Headers: content-type' "$objectUri"
}
~~~

3. Để kiểm tra hết hạn nhanh, đặt tạm TTL `15` trên Lambda dùng cho test rồi chạy đoạn dưới. Khôi phục TTL `300`, cấp URL mới và PUT ảnh hợp lệ để xác nhận lại `200`. Nếu đổi trên Lambda dùng chung, thực hiện trong lúc bạn đang kiểm thử một mình.

~~~powershell
$short = Invoke-RestMethod -Uri "$uploadBase/upload-url?content_type=image%2Fjpeg" -TimeoutSec 15 -ErrorAction Stop
$shortUri = [Uri]$short.upload_url
if ($shortUri.Scheme -ne 'https' -or $shortUri.Query -notmatch '(?:[?&])X-Amz-Expires=15(?:&|$)') {
    throw 'Can URL HTTPS moi co TTL 15 giay'
}
Start-Sleep -Seconds 18
curl.exe -sS --max-time 15 -o NUL -w "PUT sau khi het han: HTTP %{http_code}\n" -X PUT -H 'Content-Type: image/jpeg' --upload-file "$photo" "$shortUri"
~~~

Mong đợi `403` khi PUT URL đã hết hạn.

4. Kiểm tra HTTPS qua statement `DenyInsecureTransport` đã lưu và lần PUT HTTPS thành công. Giữ ảnh chụp cấu hình policy làm bằng chứng. Không gửi URL có chữ ký hay AWS credentials qua HTTP.

## Bảng nguy cơ, biện pháp và bằng chứng

Lưu ảnh vào `docs/evidence/week3/work3/`. Giữ Account ID, Region, thời gian theo yêu cầu báo cáo. Che email, dữ liệu cá nhân, URL có chữ ký và thông tin phiên AWS.

| Nguy cơ | Biện pháp | Bằng chứng cần lưu |
| --- | --- | --- |
| Tải ảnh riêng tư khi chưa có quyền | Block Public Access và thử GET ẩn danh trên object đã tồn tại | `01-block-public-access.png`, `02-anonymous-get-403.png` |
| Truyền dữ liệu qua HTTP | Bucket policy `aws:SecureTransport` và PUT qua HTTPS | `03-https-policy.png` |
| Website ngoài origin dự kiến gọi PUT qua trình duyệt | S3 CORS cho đúng origin, phương thức và header | `04-cors-preflight.png` |
| Giữ ảnh cách ly quá lâu | Rule hết hạn sau 7 ngày giới hạn đúng prefix, chờ xác nhận trước khi bật nếu có dữ liệu cần giữ | `05-quarantine-lifecycle.png` |
| Dùng lại URL hoặc đổi header được ký | TTL 300 giây, header JPEG ký bằng SigV4 | `06-presigned-url-tests.png` |
| Dữ liệu sai hoặc body quá lớn | Validation trường, giới hạn 8 KiB | `07-validation-400-413.png` |
| Gửi dồn request | Throttling HTTP API | `08-throttling-429.png` |
| Dữ liệu nhạy cảm xuất hiện trong log | Chỉ ghi lỗi cố định, mã báo cáo và thông tin truy vết cần thiết | `09-cloudwatch-log-review.png` |

Giới hạn của Learner Lab là các Lambda và state machine dùng chung `LabRole`, nên chưa tách được quyền tối thiểu theo thành phần. CORS điều khiển quyền truy cập từ trình duyệt. Nếu route chưa có authorizer, route vẫn có thể được gọi trực tiếp và throttling chỉ hạn chế lưu lượng.

## IaC và commit

`infrastructure/template.yaml` ghi cấu hình của một bucket mới tùy chọn (`ProvisionSecuredBucket=true`) và một stage `security` tùy chọn trên HTTP API đã có. Để tạo stage, điền ID HTTP API có cả hai route và đối chiếu tên Lambda, kể cả alias nếu integration dùng alias, với hai tham số mặc định. Đây là cấu hình chuẩn bị cho buổi IaC. Khi thử thủ công buổi này, cập nhật stage `test` và bucket hiện có trên Console. Lifecycle trong template mặc định Disabled. Bucket mới chưa được nối vào các Lambda đang chạy.

- `feat: harden report input and presigned uploads`
- `infra: add S3 and HTTP API security controls`
- `docs: add week 3 security guide and evidence`

Khai báo AI có thể ghi phần AI hỗ trợ rà code, đề xuất giới hạn, bổ sung kiểm thử và soạn checklist. Phần tự hoàn thiện ghi các cấu hình, kết quả, ảnh và thời gian bạn thực sự xác minh trên Learner Lab.
