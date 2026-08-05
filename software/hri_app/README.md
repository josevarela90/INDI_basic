# INDI HRI application

`indi_hri_app.py` is the supported application. It combines Kivy, Spanish speech
recognition, LLM dialogue, text-to-speech, and a restricted ROS publisher.

Required environment variable: `OPENAI_API_KEY`.

Run from this directory after sourcing the ROS workspace:

```bash
python3 indi_hri_app.py
```

The visual assets are resolved relative to the script, so the program does not
depend on the current working directory for images or the prompt.
