Add-Type -AssemblyName System.Speech
$speechAssembly = [System.Speech.Synthesis.SpeechSynthesizer].Assembly.Location
Add-Type -ReferencedAssemblies $speechAssembly -TypeDefinition @'
using System;
using System.Globalization;
using System.Text;
using System.Speech.Synthesis;
using System.IO;
public static class EpisodeVoice {
 public static void Make(string path, string voiceName, string ssml, int rate) {
  var events = new StringBuilder();
  using(var voice = new SpeechSynthesizer()) {
   voice.SelectVoice(voiceName);
   voice.Rate = rate;
   voice.VisemeReached += (s,e) => events.AppendLine(
    e.AudioPosition.TotalSeconds.ToString(CultureInfo.InvariantCulture)+","+
    e.Duration.TotalSeconds.ToString(CultureInfo.InvariantCulture)+","+
    e.Viseme.ToString());
   voice.SetOutputToWaveFile(path);
   voice.SpeakSsml(ssml);
   voice.SetOutputToNull();
  }
  File.WriteAllText(Path.ChangeExtension(path,"visemes.csv"), events.ToString(), Encoding.UTF8);
 }
}
'@
$dir = Join-Path $PSScriptRoot '..\配音'
$lines = @(
 @('对白-主管.wav','Microsoft Huihui Desktop','<prosody rate="-5%" pitch="-1st" volume="88">系统判定的。</prosody>',-1),
 @('对白-周砚.wav','Microsoft Kangkang','<prosody rate="-8%" pitch="-2st" volume="90">我打了六次电话。<break time="180ms"/>退件也交回去了。<break time="220ms"/>到底哪一步违规？</prosody>',-1),
 @('对白-司机.wav','Microsoft Kangkang','<prosody rate="-14%" pitch="-3st" volume="82">前面到了。<break time="180ms"/>兄弟，那片巷子早没人住了。</prosody>',-3)
)
foreach($line in $lines) {
 $path = Join-Path $dir $line[0]
 $ssml = '<speak version="1.0" xml:lang="zh-CN" xmlns="http://www.w3.org/2001/10/synthesis">'+$line[2]+'</speak>'
 [EpisodeVoice]::Make($path,$line[1],$ssml,[int]$line[3])
}
Get-ChildItem -LiteralPath $dir -Filter '对白-*.wav' | Select-Object Name,Length | Format-Table -AutoSize
