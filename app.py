import os
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify
import time  # добавьте этот импорт в самый верх app.py
# Библиотеки для метеосводок
from metar import Metar
from pymetdecoder import synop as pymet_synop

# Загружаем переменные окружения из .env
load_dotenv()

app = Flask(__name__)

API_KEYS = {
    "TWC": os.getenv("TWC_API_KEY", "YOUR_TWC_API_KEY"),
    "ACCUWEATHER": os.getenv("ACCUWEATHER_API_KEY", ""),
    "OPENWEATHER": os.getenv("OPENWEATHER_API_KEY", "YOUR_OPENWEATHER_API_KEY"),
    "VISUAL_CROSSING": os.getenv("VC_API_KEY", "YOUR_VC_API_KEY"),
    "FORECA_USER": os.getenv("FORECA_USER", "YOUR_FORECA_USER"),
    "FORECA_PASSWORD": os.getenv("FORECA_PASSWORD", "YOUR_FORECA_PASSWORD"),
    "WEATHERBIT": os.getenv("WEATHERBIT_API_KEY", "YOUR_WEATHERBIT_API_KEY"),
    "WEATHERAPI": os.getenv("WEATHERAPI_KEY", "YOUR_WEATHERAPI_KEY"),
    "APPLE_JWT": os.getenv("APPLE_WEATHER_JWT", "YOUR_APPLE_JWT_TOKEN"),
    "XWEATHER_ID": os.getenv("XWEATHER_CLIENT_ID", "YOUR_XWEATHER_CLIENT_ID"),
    "XWEATHER_SECRET": os.getenv("XWEATHER_CLIENT_SECRET", "YOUR_XWEATHER_CLIENT_SECRET"),
    "TOMORROW": os.getenv("TOMORROW_API_KEY", "YOUR_TOMORROW_API_KEY"),
}

HEADERS = {"User-Agent": "WeatherAggregatorFlask/1.0"}

# Полный словарь кодов погоды WMO (00-99)
WMO_WEATHER_CODES = {
    0: "Ясно (развитие облачности не наблюдалось)",
    1: "Переменная облачность (облака рассеиваются)",
    2: "Состояние неба в целом не изменилось",
    3: "Облачность усиливается",
    4: "Видимость ухудшена дымом (лесные пожары, промышленный дым)",
    5: "Мгла",
    6: "Пыль в воздухе, не поднятая ветром",
    7: "Пыль или песок, поднятые ветром (без пыльной бури)",
    8: "Развитые пыльные или песчаные вихри",
    9: "Пыльная или песчаная буря в поле зрения или в последний час",
    10: "Дымка",
    11: "Клочья приземного тумана или ледяного тумана",
    12: "Сплошной приземный туман или ледяной туман",
    13: "Зарница (видна молния, гром не слышен)",
    14: "Осадки в поле зрения, не достигающие поверхности земли (вирга)",
    15: "Осадки в поле зрения, достигающие земли на расстоянии > 5 км",
    16: "Осадки в поле зрения, достигающие земли вблизи (< 5 км), но не на станции",
    17: "Гроза, но без осадков в срок наблюдения",
    18: "Шквалы на станции или в поле зрения",
    19: "Смерч (воронкообразное облако) на станции или в поле зрения",
    20: "В последний час: морось или снежные зерна (не замерзающие)",
    21: "В последний час: дождь (не замерзающий)",
    22: "В последний час: снег",
    23: "В последний час: дождь со снегом или ледяной дождь",
    24: "В последний час: замерзающая морось или замерзающий дождь (гололед)",
    25: "В последний час: ливневый дождь",
    26: "В последний час: ливневый снег или ливневый дождь со снегом",
    27: "В последний час: град или снежная крупа",
    28: "В последний час: туман или ледяной туман",
    29: "В последний час: гроза (с осадками или без них)",
    30: "Слабая или умеренная пыльная/песчаная буря (ослабевающая)",
    31: "Слабая или умеренная пыльная/песчаная буря (без изменений)",
    32: "Слабая или умеренная пыльная/песчаная буря (усиливающаяся)",
    33: "Сильная пыльная или песчаная буря (ослабевающая)",
    34: "Сильная пыльная или песчаная буря (без изменений)",
    35: "Сильная пыльная или песчаная буря (усиливающаяся)",
    36: "Слабый или умеренный поземок (ниже уровня глаз)",
    37: "Сильный поземок (ниже уровня глаз)",
    38: "Слабая или умеренная низовая метель (выше уровня глаз)",
    39: "Сильная низовая метель (выше уровня глаз)",
    40: "Туман или ледяной туман на расстоянии в срок наблюдения",
    41: "Туман или ледяной туман клочьями",
    42: "Туман или ледяной туман, небо видно (ослабевающий)",
    43: "Туман или ледяной туман, небо не видно (ослабевающий)",
    44: "Туман или ледяной туман, небо видно (без изменений)",
    45: "Туман или ледяной туман, небо не видно (без изменений)",
    46: "Туман или ледяной туман, небо видно (усиливающийся)",
    47: "Туман или ледяной туман, небо не видно (усиливающийся)",
    48: "Туман, отлагающий изморозь, небо видно",
    49: "Туман, отлагающий изморозь, небо не видно",
    50: "Слабая морось с перерывами",
    51: "Слабая непрерывная морось",
    52: "Умеренная морось с перерывами",
    53: "Умеренная непрерывная морось",
    54: "Сильная морось с перерывами",
    55: "Сильная непрерывная морось",
    56: "Слабая замерзающая морось (гололед)",
    57: "Умеренная или сильная замерзающая морось (гололед)",
    58: "Слабая морось с дождем",
    59: "Умеренная или сильная морось с дождем",
    60: "Слабый дождь с перерывами",
    61: "Слабый непрерывный дождь",
    62: "Умеренный дождь с перерывами",
    63: "Умеренный непрерывный дождь",
    64: "Сильный дождь с перерывами",
    65: "Сильный непрерывный дождь",
    66: "Слабый замерзающий дождь (гололед)",
    67: "Умеренный или сильный замерзающий дождь (гололед)",
    68: "Слабый дождь со снегом",
    69: "Умеренный или сильный дождь со снегом",
    70: "Слабый снег с перерывами",
    71: "Слабый непрерывный снег",
    72: "Умеренный снег с перерывами",
    73: "Умеренный непрерывный снег",
    74: "Сильный снег с перерывами",
    75: "Сильный непрерывный снег",
    76: "Алмазная пыль (ледяные иглы)",
    77: "Снежные зерна",
    78: "Отдельные снежные кристаллы (звездочки)",
    79: "Ледяной дождь (ледяная крупа)",
    80: "Слабый ливневый дождь",
    81: "Умеренный или сильный ливневый дождь",
    82: "Очень сильный (тропический) ливневый дождь",
    83: "Слабый ливневый дождь со снегом",
    84: "Умеренный или сильный ливневый дождь со снегом",
    85: "Слабый ливневый снег",
    86: "Умеренный или сильный ливневый снег",
    87: "Слабая снежная или ледяная крупа (с дождем или без)",
    88: "Умеренная или сильная снежная или ледяная крупа",
    89: "Слабый град (с дождем или без, без грома)",
    90: "Умеренный или сильный град (без грома)",
    91: "Слабый дождь в срок наблюдения, гроза была в последний час",
    92: "Умеренный или сильный дождь, гроза была в последний час",
    93: "Слабый снег, дождь со снегом или град, гроза в последний час",
    94: "Умеренный или сильный снег, дождь со снегом или град, гроза в последний час",
    95: "Слабая или умеренная гроза без града, но с дождем/снегом",
    96: "Слабая или умеренная гроза с градом",
    97: "Сильная гроза без града, но с дождем/снегом",
    98: "Гроза с пыльной или песчаной бурей",
    99: "Сильная гроза с градом",
}
# Словарь кодов погоды Open-Meteo
OPENMETEO_WEATHER_CODES = {
    0: "Чистое небо",
    1: "Преимущественно ясно",
    2: "Переменная облачность",
    3: "Пасмурно",
    45: "Туман",
    48: "Туман с изморозью",
    51: "Слабая морось",
    53: "Умеренная морось",
    55: "Сильная морось",
    56: "Слабая замерзающая морось",
    57: "Сильная замерзающая морось",
    61: "Небольшой дождь",
    63: "Умеренный дождь",
    65: "Сильный дождь",
    66: "Слабый ледяной дождь",
    67: "Сильный ледяной дождь",
    71: "Небольшой снегопад",
    73: "Умеренный снегопад",
    75: "Сильный снегопад",
    77: "Снежные зерна",
    80: "Небольшой ливневый дождь",
    81: "Умеренный ливневый дождь",
    82: "Сильный ливневый дождь",
    85: "Небольшой ливневый снег",
    86: "Сильный ливневый снег",
    95: "Гроза",
    96: "Гроза с небольшим градом",
    97: "Сильная гроза",
    99: "Гроза с сильным градом",
}
# Словарь кодов состояний Apple WeatherKit
APPLE_CONDITION_CODES = {
    "Clear": "Ясно",
    "MostlyClear": "Преимущественно ясно",
    "PartlyCloudy": "Переменная облачность",
    "MostlyCloudy": "Преимущественно облачно",
    "Cloudy": "Пасмурно",
    "Fog": "Туман",
    "Haze": "Мгла / дымка",
    "Dust": "Пыль",
    "Smoke": "Дым",
    "Breezy": "Свежий ветер",
    "Windy": "Ветрено",
    "Drizzle": "Морось",
    "Rain": "Дождь",
    "HeavyRain": "Сильный дождь",
    "Showers": "Ливневый дождь",
    "ScatteredShowers": "Местами ливни",
    "Flurries": "Слабый снег",
    "Snow": "Снег",
    "HeavySnow": "Сильный снег",
    "SnowShowers": "Ливневый снег",
    "ScatteredSnowShowers": "Местами снежные заряды",
    "Blizzard": "Метель",
    "BlowingSnow": "Низовая метель",
    "Sleet": "Мокрый снег / ледяная крупа",
    "MixedRainAndSleet": "Дождь с ледяной крупой",
    "MixedRainAndSnow": "Дождь со снегом",
    "MixedRainfall": "Смешанные осадки",
    "MixedSnowAndSleet": "Снег с ледяной крупой",
    "FreezingDrizzle": "Замерзающая морось",
    "FreezingRain": "Ледяной дождь",
    "Hail": "Град",
    "Thunderstorm": "Гроза",
    "Thunderstorms": "Грозы",
    "IsolatedThunderstorms": "Местами грозы",
    "ScatteredThunderstorms": "Отдельные грозы",
    "SevereThunderstorm": "Сильная гроза",
    "Hot": "Жарко",
    "Frigid": "Сильный мороз",
    "Hurricane": "Ураган",
    "TropicalStorm": "Тропический шторм",
    "Tornado": "Смерч",
}

# Словарь кодов погоды Tomorrow.io
TOMORROW_WEATHER_CODES = {
    0: "Неизвестно",
    1000: "Ясно",
    1100: "Преимущественно ясно",
    1101: "Переменная облачность",
    1102: "Преимущественно облачно",
    1001: "Пасмурно",
    2000: "Туман",
    2100: "Легкий туман / дымка",
    4000: "Морось",
    4001: "Дождь",
    4200: "Небольшой дождь",
    4201: "Сильный дождь",
    5000: "Снег",
    5001: "Слабый снег",
    5100: "Небольшой снег",
    5101: "Сильный снег",
    6000: "Замерзающая морось",
    6001: "Ледяной дождь",
    6200: "Небольшой ледяной дождь",
    6201: "Сильный ледяной дождь",
    7000: "Ледяная крупа / град",
    7101: "Сильная ледяная крупа",
    7102: "Небольшая ледяная крупа",
    8000: "Гроза",
}


# --- ГЕОКОДИНГ (Поиск координат по названию) ---
@app.route("/api/geocode")
def geocode():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])
    url = "https://geocoding-api.open-meteo.com/v1/search"
    resp = requests.get(url, params={"name": q, "count": 5, "language": "ru", "format": "json"}, timeout=5)
    data = resp.json()
    results = []
    for item in data.get("results", []):
        name = item.get("name")
        country = item.get("country", "")
        admin = item.get("admin1", "")
        label = ", ".join(filter(None, [name, admin, country]))
        results.append({
            "name": label,
            "lat": item["latitude"],
            "lon": item["longitude"]
        })
    return jsonify(results)


# --- 1. TWC (The Weather Company) ---
def fetch_twc(lat, lon):
    api_key = API_KEYS["TWC"]
    if not api_key or "YOUR_" in api_key:
        return {"source": "1. TWC", "error": "Не указан API ключ"}
    try:
        url = "https://api.weather.com/v3/wx/observations/current"
        params = {
            "geocode": f"{lat},{lon}",
            "units": "m",
            "language": "ru-RU",
            "format": "json",
            "apiKey": api_key
        }
        r = requests.get(url, params=params, timeout=6).json()
        return {
            "source": "1. TWC",
            "temp": f"{r.get('temperature')} °C",
            "condition": r.get("wxPhraseLong", "—"),
            "updated": r.get("validTimeLocal", "—"),
            "station": f"PWS/TWC ({lat:.2f}, {lon:.2f})"
        }
    except Exception as e:
        return {"source": "1. TWC", "error": str(e)}


# --- 2. AccuWeather ---
def fetch_accuweather(lat, lon):
    api_key = API_KEYS["ACCUWEATHER"]
    if not api_key or "YOUR_" in api_key:
        return {"source": "2. AccuWeather", "error": "Не указан API ключ"}
    try:
        loc_url = "https://api.accuweather.com/locations/v1/cities/geoposition/search.json"
        loc_resp = requests.get(
            loc_url,
            params={"q": f"{lat},{lon}", "apikey": api_key, "language": "ru"},
            timeout=6
        )
        loc_r = loc_resp.json()
        if not loc_resp.ok or not loc_r or "Key" not in loc_r:
            err_msg = loc_r.get("Message", loc_resp.text) if isinstance(loc_r, dict) else "Локация не найдена"
            return {"source": "2. AccuWeather", "error": err_msg}

        loc_key = loc_r["Key"]
        station_name = loc_r.get("LocalizedName", "")

        curr_url = f"https://api.accuweather.com/currentconditions/v1/{loc_key}.json"
        curr_resp = requests.get(
            curr_url,
            params={"details": "true", "apikey": api_key, "language": "ru"},
            timeout=6
        )
        curr_data = curr_resp.json()
        if not curr_resp.ok or not isinstance(curr_data, list) or not curr_data:
            err_msg = curr_data.get("Message", curr_resp.text) if isinstance(curr_data, dict) else "Нет данных о погоде"
            return {"source": "2. AccuWeather", "error": err_msg}

        curr_r = curr_data[0]
        temp = curr_r["Temperature"]["Metric"]["Value"]

        return {
            "source": "2. AccuWeather",
            "temp": f"{temp} °C",
            "condition": curr_r.get("WeatherText", "—"),
            "updated": curr_r.get("LocalObservationDateTime", "—"),
            "station": f"{station_name} (Key: {loc_key})"
        }
    except Exception as e:
        return {"source": "2. AccuWeather", "error": str(e)}


# --- 3. Open-Meteo ---
def fetch_open_meteo(lat, lon):
    try:
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,weather_code",
            "timezone": "auto"
        }
        r = requests.get(url, params=params, timeout=6).json()
        curr = r["current"]
        code = curr.get("weather_code")
        desc = OPENMETEO_WEATHER_CODES.get(code, f"Код WMO: {code}") if code is not None else "—"
        return {
            "source": "3. Open-Meteo",
            "temp": f"{curr.get('temperature_2m')} °C",
            "condition": desc,
            "updated": curr.get("time", "—"),
            "station": f"Grid ({r.get('latitude')}, {r.get('longitude')})"
        }
    except Exception as e:
        return {"source": "3. Open-Meteo", "error": str(e)}

# --- 4. OpenWeatherMap ---
def fetch_openweather(lat, lon):
    api_key = API_KEYS["OPENWEATHER"]
    if not api_key or "YOUR_" in api_key:
        return {"source": "4. OpenWeather", "error": "Не указан API ключ"}
    try:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {"lat": lat, "lon": lon, "appid": api_key, "units": "metric", "lang": "ru"}
        r = requests.get(url, params=params, timeout=6).json()
        dt = datetime.fromtimestamp(r["dt"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        return {
            "source": "4. OpenWeather",
            "temp": f"{r['main']['temp']} °C",
            "condition": r["weather"][0]["description"].capitalize(),
            "updated": dt,
            "station": r.get("name", "—")
        }
    except Exception as e:
        return {"source": "4. OpenWeather", "error": str(e)}


# --- 5. Visual Crossing ---
def fetch_visual_crossing(lat, lon):
    api_key = API_KEYS["VISUAL_CROSSING"]
    if not api_key or "YOUR_" in api_key:
        return {"source": "5. Visual Crossing", "error": "Не указан API ключ"}
    try:
        url = f"https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline/{lat},{lon}/today"
        params = {"unitGroup": "metric", "include": "current", "key": api_key, "lang": "ru"}
        r = requests.get(url, params=params, timeout=6).json()
        curr = r["currentConditions"]
        stations = ", ".join(curr.get("stations") or [])
        return {
            "source": "5. Visual Crossing",
            "temp": f"{curr.get('temp')} °C",
            "condition": curr.get("conditions", "—"),
            "updated": curr.get("datetime", "—"),
            "station": stations or "—"
        }
    except Exception as e:
        return {"source": "5. Visual Crossing", "error": str(e)}


# --- 6. Foreca ---
def fetch_foreca(lat, lon):
    user = API_KEYS["FORECA_USER"]
    password = API_KEYS["FORECA_PASSWORD"]
    if not user or "YOUR_" in user:
        return {"source": "6. Foreca", "error": "Не указаны логин/пароль API"}
    try:
        auth_r = requests.post(
            "https://pfa.foreca.com/authorize/token",
            json={"user": user, "password": password},
            timeout=6
        ).json()
        token = auth_r["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        w_r = requests.get(
            f"https://pfa.foreca.com/api/v1/current/{lon},{lat}",
            headers=headers,
            params={"lang": "ru"},
            timeout=6
        ).json()
        curr = w_r["current"]
        return {
            "source": "6. Foreca",
            "temp": f"{curr.get('temperature')} °C",
            "condition": curr.get("symbolPhrase", "—"),
            "updated": curr.get("time", "—"),
            "station": f"Foreca ({lat:.2f}, {lon:.2f})"
        }
    except Exception as e:
        return {"source": "6. Foreca", "error": str(e)}


# --- ПОИСК БЛИЖАЙШИХ СТАНЦИЙ ICAO И WMO ЧЕРЕЗ TWC NEAR API ---
def get_nearest_stations(lat, lon):
    api_key = API_KEYS["TWC"]
    if not api_key or "YOUR_" in api_key:
        return None, [], "Не указан TWC API ключ для поиска станций"
    try:
        url = "https://api.weather.com/v3/location/near"
        params = {
            "geocode": f"{lat},{lon}",
            "product": "observation",
            "format": "json",
            "apiKey": api_key
        }
        data = requests.get(url, params=params, timeout=6).json()
        loc = data.get("location", {})
        obs_types = loc.get("obsType", [])
        station_ids = loc.get("stationId", [])
        station_names = loc.get("stationName", [])
        distances = loc.get("distanceKm", [])

        icao_station = None
        wmo_stations = []

        for i, obs_type in enumerate(obs_types):
            st_info = {
                "id": station_ids[i],
                "name": station_names[i],
                "distance": distances[i]
            }
            if obs_type == "METAR" and not icao_station:
                icao_station = st_info
            elif obs_type == "SYNOPTIC":
                wmo_stations.append(st_info)

        return icao_station, wmo_stations, None
    except Exception as e:
        return None, [], str(e)


# --- 7. ICAO станция (библиотека metar) ---
def fetch_icao_metar(icao_station, err=None):
    if err or not icao_station:
        return {"source": "7. ICAO (METAR)", "error": err or "Станция METAR не найдена"}
    icao_code = icao_station["id"]
    try:
        url = f"https://aviationweather.gov/api/data/metar?ids={icao_code}&format=raw"
        raw_metar = requests.get(url, headers=HEADERS, timeout=6).text.strip()
        if not raw_metar:
            return {"source": "7. ICAO (METAR)", "error": f"Нет сводки для {icao_code}"}

        obs = Metar.Metar(raw_metar)
        temp_str = f"{obs.temp.value('C'):.1f} °C" if obs.temp else "—"
        weather_desc = obs.present_weather() or (obs.sky_conditions() if obs.sky else "Без явлений")
        obs_time = obs.time.strftime("%Y-%m-%d %H:%M UTC") if obs.time else "—"

        return {
            "source": "7. ICAO (METAR)",
            "temp": temp_str,
            "condition": f"{weather_desc} | Raw: {raw_metar}",
            "updated": obs_time,
            "station": f"{icao_code} — {icao_station['name']} ({icao_station['distance']} км)"
        }
    except Exception as e:
        return {"source": "7. ICAO (METAR)", "error": f"{icao_code}: {e}"}


# --- 8. WMO станция (библиотека pymetdecoder, перебор станций при отсутствии данных/температуры) ---
def fetch_wmo_synop(wmo_stations, err=None):
    if err or not wmo_stations:
        return {"source": "8. WMO (SYNOP)", "error": err or "Станции SYNOP не найдены"}

    now_utc = datetime.now(timezone.utc)
    begin_str = now_utc.strftime("%Y%m%d0000")
    checked_ids = []

    for wmo_station in wmo_stations:
        wmo_id = wmo_station["id"]
        checked_ids.append(wmo_id)
        try:
            url = f"https://www.ogimet.com/cgi-bin/getsynop?block={wmo_id}&begin={begin_str}"
            resp_text = requests.get(url, headers=HEADERS, timeout=4).text.strip()
            lines = [line for line in resp_text.splitlines() if line.strip() and not line.startswith("#")]
            if not lines:
                continue

            # Проверяем строки начиная с самой свежей
            for line in reversed(lines):
                parts = line.split(",")
                raw_synop = parts[-1].strip()
                if raw_synop.endswith("="):
                    raw_synop = raw_synop[:-1]

                try:
                    decoded = pymet_synop.SYNOP().decode(raw_synop)
                except Exception:
                    continue

                temp_val = decoded.get("air_temperature", {}).get("value")
                # Если температуры нет — пробуем более раннюю сводку или следующую станцию
                if temp_val is None:
                    continue

                temp_str = f"{temp_val} °C"
                ww_data = decoded.get("present_weather", {})
                ww_code = ww_data.get("value")
                cloud_cover = decoded.get("cloud_cover", {}).get("value")

                cond_parts = []
                if ww_code is not None:
                    try:
                        ww_int = int(ww_code)
                        cond_parts.append(WMO_WEATHER_CODES.get(ww_int, f"Код WMO: {ww_int}"))
                    except ValueError:
                        cond_parts.append(str(ww_code))

                if cloud_cover is not None:
                    cond_parts.append(f"Облачность: {cloud_cover}/8")

                condition_str = ", ".join(cond_parts) if cond_parts else "Без явлений"
                obs_time = f"{parts[1]}-{parts[2]}-{parts[3]} {parts[4]}:{parts[5]} UTC" if len(parts) >= 6 else "—"

                return {
                    "source": "8. WMO (SYNOP)",
                    "temp": temp_str,
                    "condition": condition_str,
                    "updated": obs_time,
                    "station": f"{wmo_id} — {wmo_station['name']} ({wmo_station['distance']} км)"
                }
        except Exception:
            continue

    return {
        "source": "8. WMO (SYNOP)",
        "error": f"Нет актуальных данных о температуре (проверены станции: {', '.join(checked_ids)})"
    }


# --- 9. Weatherbit ---
def fetch_weatherbit(lat, lon):
    api_key = API_KEYS["WEATHERBIT"]
    if not api_key or "YOUR_" in api_key:
        return {"source": "9. Weatherbit", "error": "Не указан API ключ"}
    try:
        url = "https://api.weatherbit.io/v2.0/current"
        params = {"lat": lat, "lon": lon, "key": api_key, "lang": "ru", "units": "M"}
        resp = requests.get(url, params=params, timeout=6)
        data = resp.json()
        if not resp.ok or "data" not in data or not data["data"]:
            err_msg = data.get("error", resp.text) if isinstance(data, dict) else "Нет данных"
            return {"source": "9. Weatherbit", "error": err_msg}

        curr = data["data"][0]
        city = curr.get("city_name", "")
        station_id = curr.get("station", "")
        station_str = f"{city} (Станция: {station_id})" if station_id else city

        return {
            "source": "9. Weatherbit",
            "temp": f"{curr.get('temp')} °C",
            "condition": curr.get("weather", {}).get("description", "—"),
            "updated": curr.get("ob_time", "—"),
            "station": station_str or "—"
        }
    except Exception as e:
        return {"source": "9. Weatherbit", "error": str(e)}


# --- 10. WeatherAPI.com ---
def fetch_weatherapi(lat, lon):
    api_key = API_KEYS["WEATHERAPI"]
    if not api_key or "YOUR_" in api_key:
        return {"source": "10. WeatherAPI.com", "error": "Не указан API ключ"}
    try:
        url = "https://api.weatherapi.com/v1/current.json"
        params = {"key": api_key, "q": f"{lat},{lon}", "lang": "ru"}
        resp = requests.get(url, params=params, timeout=6)
        data = resp.json()
        if not resp.ok or "current" not in data:
            err_msg = data.get("error", {}).get("message", resp.text) if isinstance(data, dict) else "Нет данных"
            return {"source": "10. WeatherAPI.com", "error": err_msg}

        curr = data["current"]
        loc = data.get("location", {})
        loc_name = ", ".join(filter(None, [loc.get("name"), loc.get("country")]))

        return {
            "source": "10. WeatherAPI.com",
            "temp": f"{curr.get('temp_c')} °C",
            "condition": curr.get("condition", {}).get("text", "—"),
            "updated": curr.get("last_updated", "—"),
            "station": loc_name or f"({lat:.2f}, {lon:.2f})"
        }
    except Exception as e:
        return {"source": "10. WeatherAPI.com", "error": str(e)}


# --- 11. Apple Weather (WeatherKit REST API) ---
def fetch_apple_weather(lat, lon):
    jwt_token = API_KEYS["APPLE_JWT"]
    if not jwt_token or "YOUR_" in jwt_token:
        return {"source": "11. Apple Weather", "error": "Не указан JWT Token"}
    try:
        url = f"https://weatherkit.apple.com/api/v1/weather/ru/{lat}/{lon}"
        headers = {
            "Authorization": f"Bearer {jwt_token}",
            "User-Agent": HEADERS["User-Agent"]
        }
        resp = requests.get(url, headers=headers, params={"dataSets": "currentWeather"}, timeout=6)
        if not resp.ok:
            return {"source": "11. Apple Weather", "error": f"HTTP {resp.status_code}: {resp.text}"}

        data = resp.json()
        curr = data.get("currentWeather")
        if not curr:
            return {"source": "11. Apple Weather", "error": "Нет данных currentWeather"}

        raw_code = curr.get("conditionCode", "")
        condition_text = APPLE_CONDITION_CODES.get(raw_code, raw_code or "—")
        meta = curr.get("metadata", {})
        provider = meta.get("providerName", "Apple WeatherKit")

        return {
            "source": "11. Apple Weather",
            "temp": f"{curr.get('temperature')} °C",
            "condition": condition_text,
            "updated": curr.get("asOf", "—"),
            "station": f"{provider} ({lat:.2f}, {lon:.2f})"
        }
    except Exception as e:
        return {"source": "11. Apple Weather", "error": str(e)}


# --- 12. Xweather ---
def fetch_xweather(lat, lon):
    client_id = API_KEYS["XWEATHER_ID"]
    client_secret = API_KEYS["XWEATHER_SECRET"]
    if not client_id or "YOUR_" in client_id or not client_secret or "YOUR_" in client_secret:
        return {"source": "12. Xweather", "error": "Не указаны Client ID / Client Secret"}
    try:
        url = f"https://data.api.xweather.com/observations/{lat},{lon}"
        params = {
            "client_id": client_id,
            "client_secret": client_secret,
            "lang": "ru"
        }
        resp = requests.get(url, params=params, timeout=6)
        data = resp.json()
        if not resp.ok or not data.get("success"):
            err_msg = data.get("error", {}).get("description", resp.text) if isinstance(data, dict) else "Ошибка запроса"
            return {"source": "12. Xweather", "error": err_msg}

        resp_obj = data.get("response")
        if isinstance(resp_obj, list):
            resp_obj = resp_obj[0] if resp_obj else {}
        if not resp_obj:
            return {"source": "12. Xweather", "error": "Станция наблюдения не найдена"}

        ob = resp_obj.get("ob", {})
        place = resp_obj.get("place", {})
        st_id = resp_obj.get("id", "")
        place_name = place.get("name", "").title()

        station_parts = [p for p in [st_id, place_name] if p]
        station_str = " — ".join(station_parts) if station_parts else f"({lat:.2f}, {lon:.2f})"

        return {
            "source": "12. Xweather",
            "temp": f"{ob.get('tempC')} °C",
            "condition": ob.get("weather", "—"),
            "updated": ob.get("dateTimeISO", "—"),
            "station": station_str
        }
    except Exception as e:
        return {"source": "12. Xweather", "error": str(e)}


# --- 13. Tomorrow.io ---
def fetch_tomorrow_io(lat, lon):
    api_key = API_KEYS["TOMORROW"]
    if not api_key or "YOUR_" in api_key:
        return {"source": "13. Tomorrow.io", "error": "Не указан API ключ"}

    url = "https://api.tomorrow.io/v4/weather/realtime"
    params = {
        "location": f"{lat},{lon}",
        "units": "metric",
        "apikey": api_key
    }
    headers = {
        "Accept": "application/json",
        "User-Agent": HEADERS["User-Agent"]
    }

    # Делаем до 2 попыток на случай пустого ответа или кратковременного 429/5xx
    for attempt in range(2):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=5)

            if not resp.text or not resp.text.strip():
                if attempt == 0:
                    time.sleep(0.5)
                    continue
                return {"source": "13. Tomorrow.io", "error": f"Пустой ответ сервера (HTTP {resp.status_code})"}

            try:
                data = resp.json()
            except ValueError:
                return {"source": "13. Tomorrow.io", "error": f"Некорректный ответ HTTP {resp.status_code}: {resp.text[:100]}"}

            if not resp.ok or "data" not in data:
                if resp.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                    time.sleep(0.5)
                    continue
                err_msg = data.get("message") or data.get("type") or f"HTTP {resp.status_code}"
                return {"source": "13. Tomorrow.io", "error": err_msg}

            d = data["data"]
            values = d.get("values", {})
            temp = values.get("temperature")
            code = values.get("weatherCode")
            condition_text = TOMORROW_WEATHER_CODES.get(code, f"Код: {code}") if code is not None else "—"

            return {
                "source": "13. Tomorrow.io",
                "temp": f"{temp} °C" if temp is not None else "—",
                "condition": condition_text,
                "updated": d.get("time", "—"),
                "station": f"Tomorrow.io ({lat:.2f}, {lon:.2f})"
            }
        except requests.RequestException as e:
            if attempt == 0:
                time.sleep(0.5)
                continue
            return {"source": "13. Tomorrow.io", "error": f"Ошибка сети: {e}"}
        except Exception as e:
            return {"source": "13. Tomorrow.io", "error": str(e)}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/weather")
def get_weather():
    try:
        lat = float(request.args.get("lat"))
        lon = float(request.args.get("lon"))
    except (TypeError, ValueError):
        return jsonify({"error": "Некорректные координаты"}), 400

    icao_st, wmo_sts, near_err = get_nearest_stations(lat, lon)

    with ThreadPoolExecutor(max_workers=13) as executor:
        futures = [
            executor.submit(fetch_twc, lat, lon),
            executor.submit(fetch_accuweather, lat, lon),
            executor.submit(fetch_open_meteo, lat, lon),
            executor.submit(fetch_openweather, lat, lon),
            executor.submit(fetch_visual_crossing, lat, lon),
            executor.submit(fetch_foreca, lat, lon),
            executor.submit(fetch_icao_metar, icao_st, near_err),
            executor.submit(fetch_wmo_synop, wmo_sts, near_err),
            executor.submit(fetch_weatherbit, lat, lon),
            executor.submit(fetch_weatherapi, lat, lon),
            executor.submit(fetch_apple_weather, lat, lon),
            executor.submit(fetch_xweather, lat, lon),
            executor.submit(fetch_tomorrow_io, lat, lon),
        ]
        results = [f.result() for f in futures]

    return jsonify(results)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)