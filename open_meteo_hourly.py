"""Open-Meteo에서 오늘의 시간별 날씨 예보를 조회한다."""

import argparse
import base64
import json
import os
from io import BytesIO
from datetime import datetime
from pathlib import Path
from tempfile import gettempdir
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

os.environ.setdefault("MPLCONFIGDIR", str(Path(gettempdir()) / "matplotlib-cache"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt


API_URL = "https://api.open-meteo.com/v1/forecast"


def get_hourly_weather(latitude: float, longitude: float, timezone: str) -> dict:
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "temperature_2m,apparent_temperature,"
            "precipitation_probability,weather_code,wind_speed_10m"
        ),
        "forecast_days": 1,
        "timezone": timezone,
    }
    request_url = f"{API_URL}?{urlencode(params)}"

    try:
        with urlopen(request_url, timeout=10) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"API 요청 실패 (HTTP {error.code})") from error
    except URLError as error:
        raise RuntimeError(f"네트워크 연결 실패: {error.reason}") from error


def print_hourly_weather(data: dict) -> None:
    hourly = data["hourly"]
    units = data["hourly_units"]

    print(f"위치: {data['latitude']}, {data['longitude']}")
    print(f"시간대: {data['timezone']}\n")
    print("시간              기온    체감    강수확률  날씨코드  풍속")
    print("-" * 66)

    rows = zip(
        hourly["time"],
        hourly["temperature_2m"],
        hourly["apparent_temperature"],
        hourly["precipitation_probability"],
        hourly["weather_code"],
        hourly["wind_speed_10m"],
    )
    for time, temperature, feels_like, rain_probability, code, wind_speed in rows:
        print(
            f"{time.replace('T', ' ')}  "
            f"{temperature:>5}{units['temperature_2m']}  "
            f"{feels_like:>5}{units['apparent_temperature']}  "
            f"{rain_probability:>3}{units['precipitation_probability']: <3}  "
            f"{code:>5}     "
            f"{wind_speed:>5}{units['wind_speed_10m']}"
        )


def create_temperature_figure(data: dict):
    """시간별 기온 Matplotlib Figure를 생성한다."""
    hourly = data["hourly"]
    times = [datetime.fromisoformat(value) for value in hourly["time"]]
    temperatures = hourly["temperature_2m"]
    unit = data["hourly_units"]["temperature_2m"]

    figure, axis = plt.subplots(figsize=(12, 6))
    axis.plot(
        times,
        temperatures,
        color="#e4572e",
        marker="o",
        markersize=4,
        linewidth=2,
        label="Temperature",
    )
    axis.fill_between(times, temperatures, alpha=0.15, color="#e4572e")
    axis.set_title(f"Today's Hourly Temperature ({data['timezone']})", fontsize=15)
    axis.set_xlabel("Time")
    axis.set_ylabel(f"Temperature ({unit})")
    axis.set_xlim(times[0], times[-1])
    axis.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, 2)))
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    axis.grid(True, linestyle="--", alpha=0.4)
    axis.legend()
    figure.autofmt_xdate(rotation=45)
    figure.tight_layout()

    return figure


def save_temperature_chart(data: dict, output_path: str) -> Path:
    """시간별 기온을 선 그래프로 그려 PNG 파일로 저장한다."""
    figure = create_temperature_figure(data)
    destination = Path(output_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return destination


def temperature_chart_data_uri(data: dict) -> str:
    """서버리스 환경을 위해 그래프를 파일 없이 Base64 data URI로 반환한다."""
    figure = create_temperature_figure(data)
    image = BytesIO()
    figure.savefig(image, format="png", dpi=130, bbox_inches="tight")
    plt.close(figure)
    encoded = base64.b64encode(image.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def main() -> None:
    parser = argparse.ArgumentParser(description="오늘의 시간별 날씨 예보 조회")
    parser.add_argument("--latitude", type=float, default=37.5665, help="위도 (기본값: 서울)")
    parser.add_argument("--longitude", type=float, default=126.9780, help="경도 (기본값: 서울)")
    parser.add_argument("--timezone", default="Asia/Seoul", help="IANA 시간대")
    parser.add_argument(
        "--output",
        default="today_temperature.png",
        help="그래프를 저장할 PNG 경로",
    )
    args = parser.parse_args()

    try:
        weather = get_hourly_weather(args.latitude, args.longitude, args.timezone)
        print_hourly_weather(weather)
        saved_path = save_temperature_chart(weather, args.output)
        print(f"\n그래프 저장 완료: {saved_path}")
    except (RuntimeError, KeyError, TypeError, ValueError) as error:
        raise SystemExit(f"오류: {error}") from error


if __name__ == "__main__":
    main()
