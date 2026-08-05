# Installation notes

The project was developed for a Jetson Nano and ROS 1. Exact installation steps
vary with the JetPack/Ubuntu/ROS combination.

## Required system components

- ROS 1 with `roscpp`, `rospy`, `geometry_msgs`, and `std_msgs`.
- Python 3, Kivy, PyAudio, SpeechRecognition, OpenAI Python SDK, and `mpg123`.
- Arduino IDE or Arduino CLI with TimerOne and PID_v1.

## Environment variables

```bash
export OPENAI_API_KEY="..."
export INDI_CHAT_MODEL="gpt-4o-mini"
export INDI_TTS_MODEL="tts-1"
export INDI_TTS_VOICE="alloy"
```

Model identifiers reflect the research implementation and may need updating for
your account and software environment.
