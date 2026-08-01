# PowerShell helper to resolve an approval ticket as staff.
# Usage:
#   .\scripts\resolve_ticket.ps1 -TicketId <uuid> -Decision approved
#   .\scripts\resolve_ticket.ps1 -TicketId <uuid> -Decision rejected -Reason "not safe"

param(
    [Parameter(Mandatory = $true)][string]$TicketId,
    [ValidateSet("approved", "rejected")][string]$Decision = "approved",
    [string]$Reason = "",
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [string]$Username = "admin",
    [string]$Password = "admin"
)

$body = @{ decision = $Decision }
if ($Decision -eq "rejected") {
    $body.reason = $Reason
}

$pair = "${Username}:${Password}"
$bytes = [System.Text.Encoding]::ASCII.GetBytes($pair)
$basic = [Convert]::ToBase64String($bytes)

Invoke-RestMethod `
    -Method Patch `
    -Uri "$BackendUrl/api/external-services/approvals/$TicketId/resolve/" `
    -Headers @{ Authorization = "Basic $basic" } `
    -ContentType "application/json" `
    -Body ($body | ConvertTo-Json)
