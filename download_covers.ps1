# 下载 36 张封面，缩放到 400x400 存到前端 public/covers
Add-Type -AssemblyName System.Drawing

$map = [ordered]@{
  'policy'      = @('https://aka.doubaocdn.com/s/oJNyWKkbdO','https://aka.doubaocdn.com/s/lsHEtEPPeV','https://aka.doubaocdn.com/s/zXYOrUjkrO')
  'economy'     = @('https://aka.doubaocdn.com/s/VMY7UHY994','https://aka.doubaocdn.com/s/g5xzaiRRKq','https://aka.doubaocdn.com/s/FobdGSbaH9')
  'tech'        = @('https://aka.doubaocdn.com/s/7YBhwtwlDa','https://aka.doubaocdn.com/s/PiLQ4UgwMN','https://aka.doubaocdn.com/s/er7kdsxk3W')
  'livelihood'  = @('https://aka.doubaocdn.com/s/aCajSVPxz5','https://aka.doubaocdn.com/s/nlrsYXaSFU','https://aka.doubaocdn.com/s/cnW8sH8FRv')
  'world'       = @('https://aka.doubaocdn.com/s/qaeUjmS9cs','https://aka.doubaocdn.com/s/iuQ5Ak6o1U','https://aka.doubaocdn.com/s/TzvoJHr1GC')
  'military'    = @('https://aka.doubaocdn.com/s/hzMZu67C2Q','https://aka.doubaocdn.com/s/vmwebzGKKs','https://aka.doubaocdn.com/s/b8oelrCtxF')
  'education'   = @('https://aka.doubaocdn.com/s/5UddqK8fdd','https://aka.doubaocdn.com/s/yZlLvkc4oL','https://aka.doubaocdn.com/s/SbjcSDuZwX')
  'medical'     = @('https://aka.doubaocdn.com/s/Xn0QndoaPy','https://aka.doubaocdn.com/s/Vqtw7xcTLh','https://aka.doubaocdn.com/s/LNPZ7ETezN')
  'culture'     = @('https://aka.doubaocdn.com/s/CxGPM2fuO1','https://aka.doubaocdn.com/s/4EV3GMwGF0','https://aka.doubaocdn.com/s/G63vf94UbK')
  'sports'      = @('https://aka.doubaocdn.com/s/6cRcdkR2nX','https://aka.doubaocdn.com/s/o8KuPfQK37','https://aka.doubaocdn.com/s/OndzTW8jMI')
  'environment' = @('https://aka.doubaocdn.com/s/bkbDgCclAi','https://aka.doubaocdn.com/s/ABEznq4DtH','https://aka.doubaocdn.com/s/9kYVGYWbZZ')
  'traffic'     = @('https://aka.doubaocdn.com/s/qp4vS6GiF3','https://aka.doubaocdn.com/s/ewCfsqVfOM','https://aka.doubaocdn.com/s/qAXEZR0jo4')
}

$outDir = 'D:\program\ai-news-system\xwzx-news\public\covers'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$tmp = Join-Path $env:TEMP 'cover_raw'
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$encParams = New-Object System.Drawing.Imaging.EncoderParameters(1)
$encParams.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]82)

$ok = 0; $fail = @()
foreach ($slug in $map.Keys) {
  for ($i = 0; $i -lt 3; $i++) {
    $url = $map[$slug][$i]
    $name = "$slug-$($i+1)"
    $raw = Join-Path $tmp "$name.png"
    try {
      Invoke-WebRequest -Uri $url -OutFile $raw -TimeoutSec 90 -UseBasicParsing
      $src = [System.Drawing.Image]::FromFile($raw)
      $bmp = New-Object System.Drawing.Bitmap(400, 400)
      $g = [System.Drawing.Graphics]::FromImage($bmp)
      $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
      $g.SmoothingMode = 'HighQuality'
      $g.PixelOffsetMode = 'HighQuality'
      $g.DrawImage($src, 0, 0, 400, 400)
      $dst = Join-Path $outDir "$name.jpg"
      $bmp.Save($dst, $codec, $encParams)
      $g.Dispose(); $bmp.Dispose(); $src.Dispose()
      $ok++
    } catch {
      $fail += "$name : $($_.Exception.Message)"
    }
  }
}
"成功 $ok 张，失败 $($fail.Count) 张"
$fail | ForEach-Object { "  " + $_ }
$totalKB = [math]::Round((Get-ChildItem $outDir -Filter *.jpg | Measure-Object Length -Sum).Sum / 1KB, 1)
"covers 目录共 $((Get-ChildItem $outDir -Filter *.jpg).Count) 个文件，合计 $totalKB KB"