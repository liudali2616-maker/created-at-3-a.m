Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.SelectVoice('Microsoft Kangkang')
$synth.Rate = 1
$rows = Get-Content -Raw -Encoding UTF8 -LiteralPath 'G:\创作\凌晨三点\漫剧\EP01\EP01-失业夜的高价订单/剧本数据.json' | ConvertFrom-Json
$i=0
foreach ($row in $rows) {
 $i++
 $voicePath = 'G:\创作\凌晨三点\漫剧\EP01\EP01-失业夜的高价订单/配音/' + ('{0:D2}.wav' -f $i)
 $synth.SetOutputToWaveFile($voicePath)
 $synth.Speak([string]$row[1])
 $synth.SetOutputToNull()
}
$synth.Dispose()
