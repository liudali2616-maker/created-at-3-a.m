Add-Type -AssemblyName System.Speech
$speechAssembly = [System.Speech.Synthesis.SpeechSynthesizer].Assembly.Location
Add-Type -ReferencedAssemblies $speechAssembly -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Speech.Synthesis;
using System.Text;
using System.IO;
public class AnimationVoice {
 public static void Make(string path, string text, string ssml) {
  var events = new StringBuilder();
  using(var voice=new SpeechSynthesizer()) {
   voice.SelectVoice("Microsoft Kangkang");
   voice.VisemeReached += (s,e) => events.AppendLine(e.AudioPosition.TotalSeconds.ToString(CultureInfo.InvariantCulture)+","+e.Duration.TotalSeconds.ToString(CultureInfo.InvariantCulture)+","+e.Viseme.ToString());
   voice.SetOutputToWaveFile(path);
   voice.SpeakSsml(ssml);
   voice.SetOutputToNull();
  }
  File.WriteAllText(Path.ChangeExtension(path,"visemes.csv"),events.ToString(),Encoding.UTF8);
 }
}
'@
$dir=Join-Path $PSScriptRoot '..\EP01-重制开头\配音'
$lines=@(
 @('01-内心','两百八十七块三。','<prosody rate="-12%" pitch="-2st" volume="75">两百八十七块三。</prosody>'),
 @('02-低声','房租等不了三个工作日。','<prosody rate="-5%" pitch="-1st" volume="85">房租<break time="130ms"/>等不了三个工作日。</prosody>'),
 @('03-疑问','我没下载过这个软件。','<prosody rate="-3%" pitch="+1st" volume="85">我没下载过<break time="90ms"/>这个软件。</prosody>'),
 @('04-内心','三千八，够交房租了。','<prosody rate="-8%" pitch="-1st" volume="75">三千八<break time="260ms"/>够交房租了。</prosody>')
)
foreach($line in $lines) {
 $path=Join-Path $dir ($line[0]+'.wav')
 $ssml='<speak version="1.0" xml:lang="zh-CN" xmlns="http://www.w3.org/2001/10/synthesis">'+$line[2]+'</speak>'
 [AnimationVoice]::Make($path,$line[1],$ssml)
}
