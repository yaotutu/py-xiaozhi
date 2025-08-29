* pactl list short sources //获取麦克风
* pactl list short sinks  //获取喇叭

pactl get-default-source //获取默认麦克风
pactl get-default-sink //获取默认的扬声器

pactl set-default-source xxx
pactl set-default-sink xxx



paplay /usr/share/sounds/alsa/Front_Center.wav  //播放测试音频



arecord -D plughw:4,0 -f cd -d 5 test_recording.wav // 录制音频
arecord -D hw:4,0 -f S16_LE -r 48000 -c 1 -d 10 test_clean.wav // 录制音频



  # 录音测试（使用 PulseAudio 默认设备）
  arecord -D default -f cd -d 5 test_recording.wav

  # 或者更明确地指定使用 pulse 设备
  arecord -D pulse -f cd -d 5 test_recording.wav