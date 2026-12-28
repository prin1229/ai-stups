# -*- coding: utf-8 -*-
"""Fetch PM10/PM2.5 for Suwon and Yongin from the AirKorea API and send the
report to Telegram.

Secrets are taken from environment variables (never hardcoded in the repo):
  AIRKOREA_SERVICE_KEY  - AirKorea open API service key
  TG_BOT_TOKEN          - Telegram bot token
  TG_CHAT_ID            - Telegram chat id to send the report to

Run: AIRKOREA_SERVICE_KEY=... TG_BOT_TOKEN=... TG_CHAT_ID=... python airquality_requests.py
"""
import os
import sys
import requests

ENDPOINT = ("https://apis.data.go.kr/B552584/ArpltnInforInqireSvc/"
            "getMsrstnAcctoRltmMesureDnsty")
SERVICE_KEY = os.environ["AIRKOREA_SERVICE_KEY"]
TG_TOKEN = os.environ["TG_BOT_TOKEN"]
TG_CHAT = os.environ["TG_CHAT_ID"]

# (city label, actual AirKorea station name).
# "수원"/"용인" are city names, not station names -> they return 0 rows.
STATIONS = [("수원", "인계동"), ("용인", "김량장동")]

# Session with proxy and CA bundle support
session = requests.Session()
if 'HTTPS_PROXY' in os.environ:
    session.proxies['https'] = os.environ['HTTPS_PROXY']
if 'SSL_CERT_FILE' in os.environ:
    session.verify = os.environ['SSL_CERT_FILE']


def grade_pm10(v):
    if v <= 30:
        return "좋음"
    if v <= 80:
        return "보통"
    if v <= 150:
        return "나쁨"
    return "매우나쁨"


def grade_pm25(v):
    if v <= 15:
        return "좋음"
    if v <= 35:
        return "보통"
    if v <= 75:
        return "나쁨"
    return "매우나쁨"


def fetch(station):
    params = {
        "serviceKey": SERVICE_KEY,
        "returnType": "json",
        "dataTerm": "DAILY",
        "numOfRows": "1",
        "ver": "1.0",
        "stationName": station,
    }
    resp = session.get(ENDPOINT, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def parse_value(raw):
    """Return (int_value, display_str). '-' or missing -> (None, '측정값 없음')."""
    if raw in (None, "-", ""):
        return None, "측정값 없음"
    try:
        return int(round(float(raw))), f"{raw} ㎍/㎥"
    except (TypeError, ValueError):
        return None, "측정값 없음"


def build_message():
    order = {"좋음": 0, "보통": 1, "나쁨": 2, "매우나쁨": 3, "-": -1}
    comments = {
        "좋음": "공기가 맑아요. 야외활동 하기 좋습니다.",
        "보통": "무난한 수준입니다. 평소처럼 활동하셔도 됩니다.",
        "나쁨": "민감군은 외출 자제, 외출 시 마스크 착용을 권합니다.",
        "매우나쁨": "외출을 삼가고 마스크 착용 및 실내 환기를 자제하세요.",
        "-": "측정값이 없어 종합 판단이 어렵습니다.",
    }
    blocks = []
    for label, station in STATIONS:
        title = f"{label} ({station})"
        try:
            item = fetch(station)["response"]["body"]["items"][0]
        except (KeyError, IndexError, TypeError) as e:
            blocks.append(f"📍 {title} 미세먼지 현황\n- 데이터 없음: {e}")
            continue
        data_time = item.get("dataTime", "시각 미상")
        v10, d10 = parse_value(item.get("pm10Value"))
        v25, d25 = parse_value(item.get("pm25Value"))
        a10 = grade_pm10(v10) if v10 is not None else "-"
        a25 = grade_pm25(v25) if v25 is not None else "-"
        worst = max([a10, a25], key=lambda g: order.get(g, -1))
        blocks.append(
            f"📍 {title} 미세먼지 현황 ({data_time})\n"
            f"- PM10 (미세먼지): {d10} → {a10}\n"
            f"- PM2.5 (초미세먼지): {d25} → {a25}\n"
            f"- 종합 의견: {comments[worst]}")
    return "\n\n".join(blocks)


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    data = {"chat_id": TG_CHAT, "text": message}
    resp = session.post(url, data=data, timeout=30)
    resp.raise_for_status()
    return resp.json().get("ok", False)


def main():
    message = build_message()
    print(message)
    ok = send_telegram(message)
    print(f"\n[telegram] ok={ok}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
