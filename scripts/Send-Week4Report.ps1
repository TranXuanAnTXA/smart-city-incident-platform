$region = 'us-east-1'
$stack = 'smartcity-week3-iac'

$stackJson = aws cloudformation describe-stacks `
    --stack-name $stack --region $region --output json --no-cli-pager
if ($LASTEXITCODE -ne 0) { throw 'Không đọc được stack. Kiểm tra phiên Learner Lab.' }

$stackInfo = ($stackJson | ConvertFrom-Json).Stacks[0]
if ($stackInfo.StackStatus -notin @('CREATE_COMPLETE', 'UPDATE_COMPLETE')) {
    throw "Stack chưa sẵn sàng: $($stackInfo.StackStatus)"
}

$outputs = @{}
foreach ($entry in $stackInfo.Outputs) {
    $outputs[$entry.OutputKey] = $entry.OutputValue
}
foreach ($key in 'ApiBaseUrl', 'ImagesBucketName', 'ReportsTableName', 'IncidentWorkflowArn') {
    if (-not $outputs[$key]) { throw "Thiếu Output $key" }
}

$apiBase = $outputs['ApiBaseUrl'].TrimEnd('/')
"API      : $apiBase"
"Bucket   : $($outputs['ImagesBucketName'])"
"Table    : $($outputs['ReportsTableName'])"
"Workflow : $($outputs['IncidentWorkflowArn'])"

function Send-Week4Report {
    param(
        [Parameter(Mandatory)]
        [ValidateSet('PROCESSED', 'REJECTED', 'FAILED')]
        [string]$Case,

        [string]$ImagePath
    )

    if ($Case -eq 'FAILED') {
        $imageKey = "uploads/week4-missing-$([guid]::NewGuid().ToString('N')).jpg"
    } else {
        $photo = Get-Item -LiteralPath $ImagePath -ErrorAction Stop
        $upload = Invoke-RestMethod -Method Get `
            -Uri "$apiBase/upload-url?content_type=image%2Fjpeg" `
            -TimeoutSec 30 -ErrorAction Stop

        if (-not $upload.upload_url -or -not $upload.s3_key) {
            throw 'API cấp URL thiếu upload_url hoặc s3_key.'
        }

        $imageKey = $upload.s3_key
        $putCode = curl.exe -q -s --proto '=https' --max-time 30 `
            -o NUL -w '%{http_code}' -H 'Content-Type: image/jpeg' `
            --upload-file "$($photo.FullName)" "$($upload.upload_url)"

        if ($LASTEXITCODE -ne 0 -or $putCode -ne '200') {
            throw "Upload thất bại (HTTP $putCode). Dừng trước POST."
        }
        Write-Host "PUT ảnh: HTTP $putCode"
    }

    $body = @{
        description = "Week 4 SAM test - $Case"
        type        = 'flood'
        lat         = 10.762622
        lng         = 106.660172
        imageKey    = $imageKey
        email       = 'citizen@example.com'
    } | ConvertTo-Json -Compress

    $response = Invoke-WebRequest -UseBasicParsing -Method Post `
        -Uri "$apiBase/reports" -ContentType 'application/json' `
        -Body $body -TimeoutSec 30 -ErrorAction Stop

    $report = $response.Content | ConvertFrom-Json
    if ($response.StatusCode -ne 202 -or -not $report.reportId -or -not $report.executionArn) {
        throw "Phản hồi POST thiếu HTTP 202, reportId hoặc executionArn."
    }

    [pscustomobject]@{
        testCase     = $Case
        http         = $response.StatusCode
        status       = $report.status
        reportId     = $report.reportId
        executionArn = $report.executionArn
        imageKey     = $imageKey
    }
}
