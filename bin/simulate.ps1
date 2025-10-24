param(
    [string]$BaseUrl = "http://localhost:8000",
    [int]$DriverId = 1,
    [int]$Events = 100
)

function Invoke-JsonPost($Url, $Body) {
    $json = $Body | ConvertTo-Json -Depth 5 -Compress
    Invoke-RestMethod -Method Post -Uri $Url -ContentType 'application/json' -Body $json
}

$driver = Invoke-JsonPost "$BaseUrl/drivers" @{ name = "Test Driver"; base_premium = 120 }
Write-Host "Created driver: $($driver.id)"

# Distribute timestamps across last 6 hours, mirror dashboard logic
$now = Get-Date
for ($i = 0; $i -lt $Events; $i++) {
    $minutesAgo = Get-Random -Minimum 0 -Maximum 360
    $ts = $now.AddMinutes(-$minutesAgo)
    $speed = Get-Random -Minimum 0 -Maximum 150
    $accel = [math]::Round((Get-Random -Minimum -4 -Maximum 4), 2)
    $night = ($ts.Hour -lt 6 -or $ts.Hour -ge 22)
    $evt = @{ 
        driver_id = $driver.id
        timestamp = $ts.ToUniversalTime().ToString("o")
        speed_kph = [double]$speed
        acceleration_mps2 = [double]$accel
        harsh_brake = ($accel -lt -3)
        harsh_accel = ($accel -gt 3)
        speeding = ($speed -gt 120)
        nighttime = $night
    }
    Invoke-JsonPost "$BaseUrl/events" $evt | Out-Null
}

# Recompute score and premium like the dashboard flow
Invoke-RestMethod -Method Post -Uri "$BaseUrl/drivers/$($driver.id)/recompute" | Out-Null
$premium = Invoke-RestMethod "$BaseUrl/drivers/$($driver.id)/premium"
Write-Host "Premium: $($premium.current_premium) (factor $($premium.premium_factor))"


