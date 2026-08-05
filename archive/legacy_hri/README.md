# Legacy HRI scripts

This directory preserves the original development variants for traceability.
They are **not** the recommended entry point. Some original versions expected an
`apikey.txt` file; that credential file has been deliberately excluded. Use the
sanitized application in `software/hri_app/indi_hri_app.py`, which reads
`OPENAI_API_KEY` from the environment.
