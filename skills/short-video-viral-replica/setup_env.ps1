# 短视频爆款分析+文案仿制 流水线 —— 隔离环境一键安装 (Windows PowerShell)
# 用法: pwsh -File setup_env.ps1   (或 powershell -File setup_env.ps1)
$SkillDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $SkillDir

$py = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "py" }
$Venv = Join-Path $SkillDir ".venv"
if (-not (Test-Path $Venv)) {
    Write-Host ">> 创建隔离 venv: $Venv"
    & $py -m venv $Venv
}
$VenvPy = Join-Path $Venv "Scripts/python.exe"

Write-Host ">> 安装依赖 (requirements.txt)"
& $VenvPy -m pip install --upgrade pip
& $VenvPy -m pip install -r (Join-Path $SkillDir "requirements.txt")

Write-Host ""
Write-Host "✅ 安装完成。运行脚本时请用该环境的 python："
Write-Host "   $VenvPy scripts/analyze_local_video.py <视频> --out <输出>"
Write-Host "   $VenvPy scripts/gen_report.py --batch <输出> --out <输出> --force-reportlab"
Write-Host "   $VenvPy scripts/build_qianchuan_docx.py --json <脚本.json> --out <输出>"
Write-Host ""
Write-Host "⚠️ ASR 模型：首次运行 faster-whisper 会自动从 HuggingFace 下载 small 模型(约460MB)。"
Write-Host "   若环境无法访问 HuggingFace，请先在可联网机器跑一次缓存，再设 HF_HUB_OFFLINE=1 离线运行。"
