# Đọc văn bản bằng giọng tiếng Việt có sẵn trong Windows, ghi ra file .wav
# Mã thoát 3 = máy chưa có giọng tiếng Việt cho System.Speech.
param([string]$FileChu, [string]$Ra, [int]$TocDo = 1)
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$v = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'vi-VN' } | Select-Object -First 1
if (-not $v) { exit 3 }
$s.SelectVoice($v.VoiceInfo.Name)
$s.Rate = $TocDo
$chu = [System.IO.File]::ReadAllText($FileChu, [System.Text.Encoding]::UTF8)
$s.SetOutputToWaveFile($Ra)
$s.Speak($chu)
$s.Dispose()
exit 0
