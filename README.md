# ai-stups

Small automation scripts run by Claude Code cloud routines.

## airquality.py

Fetches PM10 / PM2.5 for Suwon (인계동) and Yongin (김량장동) from the AirKorea
open API and sends a Korean report to Telegram.

Secrets are read from environment variables — **never commit them**:

| Variable | Meaning |
| --- | --- |
| `AIRKOREA_SERVICE_KEY` | AirKorea open API service key |
| `TG_BOT_TOKEN` | Telegram bot token |
| `TG_CHAT_ID` | Telegram chat id to receive the report |

Run locally:

```bash
AIRKOREA_SERVICE_KEY=... TG_BOT_TOKEN=... TG_CHAT_ID=... python airquality.py
```

In a Claude Code routine, set the three variables in the routine prompt, then
run `python airquality.py`. Scheduled daily at 16:30 (Asia/Seoul).
