[CmdletBinding()]
param(
    [string]$ConfigPath = ""
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

if (-not $ConfigPath) {
    $ConfigPath = Join-Path $PSScriptRoot "config.json"
}

if (-not (Test-Path -LiteralPath $ConfigPath)) {
    throw "Config file not found: $ConfigPath"
}

$cfgText = [System.IO.File]::ReadAllText($ConfigPath, [System.Text.Encoding]::UTF8)
$cfg = $cfgText | ConvertFrom-Json

$RootDir = Split-Path -Parent $PSScriptRoot
$ClassTeamName = if ($cfg.folder_name) { $cfg.folder_name } else { "{0}.{1}" -f $cfg.class_name, $cfg.team_name }
$TargetDir = Join-Path $RootDir $ClassTeamName

$PdfName = if ($cfg.output_pdf_filename) { $cfg.output_pdf_filename } else { "HoTenSV.pdf" }
$ZipName = if ($cfg.output_zip_filename) { $cfg.output_zip_filename } else { "$ClassTeamName.zip" }
$ZipPath = Join-Path $RootDir $ZipName

# Locate source submission folder if user renamed class_name / team_name in config.json
if (-not (Test-Path -LiteralPath $TargetDir)) {
    $candidates = Get-ChildItem -LiteralPath $RootDir -Directory | Where-Object {
        (Test-Path (Join-Path $_.FullName "run.do")) -and
        (Test-Path (Join-Path $_.FullName "project")) -and
        (Test-Path (Join-Path $_.FullName "testbench"))
    }
    if ($candidates.Count -eq 1) {
        Write-Host "[rebuild] Renaming submission folder '$($candidates[0].Name)' -> '$ClassTeamName'..."
        Rename-Item -LiteralPath $candidates[0].FullName -NewName $ClassTeamName
    } elseif (Test-Path -LiteralPath (Join-Path $RootDir "CLASS.TEAM")) {
        Write-Host "[rebuild] Renaming 'CLASS.TEAM' -> '$ClassTeamName'..."
        Rename-Item -LiteralPath (Join-Path $RootDir "CLASS.TEAM") -NewName $ClassTeamName
    } else {
        throw "Submission directory '$TargetDir' not found and no unique existing submission folder located."
    }
}

# Remove stale root-level PDF files with different names if user changed output_pdf_filename
Get-ChildItem -LiteralPath $TargetDir -Filter "*.pdf" -File | ForEach-Object {
    if ($_.Name -ne $PdfName) {
        Write-Host "[rebuild] Removing stale PDF: $($_.Name)"
        Remove-Item -LiteralPath $_.FullName -Force
    }
}

# Generate PDF report using the UET report generator
$GenScript = Join-Path $PSScriptRoot "generate_uet_report.py"
if (-not (Test-Path -LiteralPath $GenScript)) {
    throw "Report generator not found: $GenScript"
}

$PdfPath = Join-Path $TargetDir $PdfName
$RootPdfPath = Join-Path $RootDir $PdfName
Write-Host "[rebuild] Generating PDF report '$PdfName' in '$TargetDir'..."
& python $GenScript --config $ConfigPath --project-dir $TargetDir --out $PdfPath
if ($LASTEXITCODE -ne 0) {
    throw "generate_uet_report.py failed with exit code $LASTEXITCODE"
}
Copy-Item -LiteralPath $PdfPath -Destination $RootPdfPath -Force
$RequiredItems = @(
    (Join-Path $TargetDir "project"),
    (Join-Path $TargetDir "testbench"),
    (Join-Path $TargetDir "run.do"),
    $PdfPath
)
foreach ($item in $RequiredItems) {
    if (-not (Test-Path -LiteralPath $item)) {
        throw "Required submission item missing: $item"
    }
}

# Package ZIP with ONLY the 4 required top-level items (project/, testbench/, run.do, <PdfName>)
# and exclude temporary work/ folders, __pycache__, or stray root transcripts.
Write-Host "[rebuild] Packaging '$ZipPath'..."
$PyPackScript = @'
import os, sys, zipfile

target_dir = sys.argv[1]
zip_path = sys.argv[2]
pdf_name = sys.argv[3]

if os.path.exists(zip_path):
    os.remove(zip_path)

allowed_dirs = ["project", "testbench"]
allowed_files = ["run.do", pdf_name]
excluded_dir_names = {"work", "__pycache__", ".git"}
excluded_project_files = {"transcript", "vsim.wlf", "modelsim.ini"}

count = 0
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for fname in allowed_files:
        fpath = os.path.join(target_dir, fname)
        if not os.path.isfile(fpath):
            raise FileNotFoundError(f"Missing required file: {fpath}")
        zf.write(fpath, arcname=fname)
        count += 1

    for dname in allowed_dirs:
        dpath = os.path.join(target_dir, dname)
        if not os.path.isdir(dpath):
            raise FileNotFoundError(f"Missing required directory: {dpath}")
        for root, dirs, files in os.walk(dpath):
            dirs[:] = sorted([d for d in dirs if d.lower() not in excluded_dir_names])
            for f in sorted(files):
                if dname == "project" and f.lower() in excluded_project_files:
                    continue
                if f.lower().startswith("wlft"):
                    continue
                full = os.path.join(root, f)
                rel = os.path.relpath(full, target_dir).replace("\\", "/")
                zf.write(full, arcname=rel)
                count += 1

with zipfile.ZipFile(zip_path, "r") as zf:
    names = zf.namelist()
    top_levels = sorted({n.split("/")[0] + ("/" if "/" in n else "") for n in names})
    has_work = [n for n in names if "/work/" in ("/" + n)]
    if has_work:
        raise RuntimeError(f"Forbidden work/ entries found in zip: {has_work[:5]}")
    print(f"[rebuild] ZIP created: {zip_path} ({count} files, {os.path.getsize(zip_path):,} bytes)")
    print(f"[rebuild] Top-level entries: {top_levels}")
'@

$PyPackScript | & python - $TargetDir $ZipPath $PdfName
if ($LASTEXITCODE -ne 0) {
    throw "ZIP packaging failed with exit code $LASTEXITCODE"
}

Write-Host "[rebuild] Done."
