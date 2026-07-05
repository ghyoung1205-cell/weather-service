"""위치 검색으로 오늘의 날씨와 기온 그래프를 보여주는 Flask 앱."""

import json
import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import Flask, render_template, request

from open_meteo_hourly import get_hourly_weather, temperature_chart_data_uri


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
NOMINATIM_URL = os.environ.get(
    "NOMINATIM_URL", "https://nominatim.openstreetmap.org/search"
)
app = Flask(__name__)


WEATHER_DESCRIPTIONS = {
    0: "맑음",
    1: "대체로 맑음",
    2: "부분적으로 흐림",
    3: "흐림",
    45: "안개",
    48: "서리 안개",
    51: "약한 이슬비",
    53: "이슬비",
    55: "강한 이슬비",
    56: "약한 어는 이슬비",
    57: "강한 어는 이슬비",
    61: "약한 비",
    63: "비",
    65: "강한 비",
    66: "약한 어는 비",
    67: "강한 어는 비",
    71: "약한 눈",
    73: "눈",
    75: "강한 눈",
    77: "싸락눈",
    80: "약한 소나기",
    81: "소나기",
    82: "강한 소나기",
    85: "약한 눈 소나기",
    86: "강한 눈 소나기",
    95: "뇌우",
    96: "약한 우박을 동반한 뇌우",
    99: "강한 우박을 동반한 뇌우",
}


@lru_cache(maxsize=128)
def search_location(query: str) -> dict:
    """지역명을 좌표와 시간대 정보로 변환한다."""
    params = {"name": query, "count": 1, "language": "ko", "format": "json"}
    url = f"{GEOCODING_URL}?{urlencode(params)}"

    try:
        with urlopen(url, timeout=10) as response:
            payload = json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"위치 검색 요청 실패 (HTTP {error.code})") from error
    except URLError as error:
        raise RuntimeError(f"위치 검색 연결 실패: {error.reason}") from error

    results = payload.get("results", [])
    if results:
        return results[0]

    # Open-Meteo가 한글 지명을 찾지 못하는 경우에만 다국어 검색을 보조로 사용한다.
    fallback_params = {
        "q": query,
        "format": "jsonv2",
        "addressdetails": 1,
        "accept-language": "ko,en",
        "limit": 1,
    }
    fallback_url = f"{NOMINATIM_URL}?{urlencode(fallback_params)}"
    fallback_request = Request(
        fallback_url,
        headers={"User-Agent": "TodayWeatherDemo/1.0 (local educational Flask app)"},
    )
    try:
        with urlopen(fallback_request, timeout=10) as response:
            fallback_results = json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"보조 위치 검색 실패 (HTTP {error.code})") from error
    except URLError as error:
        raise RuntimeError(f"보조 위치 검색 연결 실패: {error.reason}") from error

    if not fallback_results:
        raise ValueError("검색한 위치를 찾지 못했습니다. 도시명이나 우편번호를 확인해 주세요.")

    fallback = fallback_results[0]
    address = fallback.get("address", {})
    return {
        "name": address.get("city")
        or address.get("town")
        or address.get("county")
        or fallback.get("name")
        or query,
        "admin1": address.get("state") or address.get("province"),
        "country": address.get("country"),
        "latitude": float(fallback["lat"]),
        "longitude": float(fallback["lon"]),
        "timezone": "auto",
    }


def get_current_summary(weather: dict) -> dict:
    """현지 현재 시각과 가장 가까운 시간별 예보를 요약한다."""
    hourly = weather["hourly"]
    utc_offset = timedelta(seconds=weather.get("utc_offset_seconds", 0))
    now = (datetime.now(timezone.utc) + utc_offset).replace(tzinfo=None)
    times = [datetime.fromisoformat(value) for value in hourly["time"]]
    index = min(range(len(times)), key=lambda item: abs(times[item] - now))
    code = hourly["weather_code"][index]

    return {
        "time": times[index].strftime("%H:%M"),
        "temperature": hourly["temperature_2m"][index],
        "apparent_temperature": hourly["apparent_temperature"][index],
        "precipitation_probability": hourly["precipitation_probability"][index],
        "wind_speed": hourly["wind_speed_10m"][index],
        "description": WEATHER_DESCRIPTIONS.get(code, "날씨 정보"),
    }


def location_label(location: dict) -> str:
    parts = [location.get("name"), location.get("admin1"), location.get("country")]
    return ", ".join(dict.fromkeys(part for part in parts if part))


@app.route("/", methods=["GET", "POST"])
def index():
    query = request.form.get("location", "서울").strip()
    result = None
    error = None

    if request.method == "POST":
        if len(query) < 2:
            error = "위치를 두 글자 이상 입력해 주세요."
        else:
            try:
                location = search_location(query)
                timezone = location.get("timezone", "auto")
                weather = get_hourly_weather(
                    location["latitude"], location["longitude"], timezone
                )

                result = {
                    "location": location_label(location),
                    "timezone": weather["timezone"],
                    "latitude": location["latitude"],
                    "longitude": location["longitude"],
                    "summary": get_current_summary(weather),
                    "graph_url": temperature_chart_data_uri(weather),
                }
            except (RuntimeError, ValueError, KeyError, TypeError) as exc:
                error = str(exc)

    return render_template("index.html", query=query, result=result, error=error)


if __name__ == "__main__":
    app.run(
        debug=os.environ.get("FLASK_DEBUG") == "1",
        host="127.0.0.1",
        port=5000,
    )
