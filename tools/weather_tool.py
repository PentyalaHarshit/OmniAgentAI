import re
import requests

class WeatherTool:
    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
    WTTR_URL = "https://wttr.in"

    def _clean_location(self, query: str) -> str:
        match = re.search(r"\bin\s+([A-Za-z ]+?)[\?\.!]?$", query.strip(), re.IGNORECASE)
        if match:
            return match.group(1).strip()
        parts = re.split(r"\b(in|at|for)\b", query, flags=re.IGNORECASE)
        if len(parts) > 2:
            location = parts[-1].strip()
            return location
        return "Plano"

    def _geocode(self, location: str):
        params = {"name": location, "count": 1, "language": "en", "format": "json"}
        res = requests.get(self.GEOCODING_URL, params=params, timeout=10)
        res.raise_for_status()
        data = res.json()
        if data.get("results"):
            loc = data["results"][0]
            return loc["latitude"], loc["longitude"], loc.get("name", location), loc.get("country", "")
        return None

    def _weather_code_description(self, code: int) -> str:
        mapping = {
            0: "clear sky",
            1: "mainly clear",
            2: "partly cloudy",
            3: "overcast",
            45: "fog",
            48: "depositing rime fog",
            51: "light drizzle",
            53: "moderate drizzle",
            55: "dense drizzle",
            56: "light freezing drizzle",
            57: "dense freezing drizzle",
            61: "slight rain",
            63: "moderate rain",
            65: "heavy rain",
            66: "light freezing rain",
            67: "heavy freezing rain",
            71: "slight snow",
            73: "moderate snow",
            75: "heavy snow",
            80: "rain showers",
            81: "moderate rain showers",
            82: "violent rain showers",
            95: "thunderstorm",
            96: "thunderstorm with slight hail",
            99: "thunderstorm with heavy hail",
        }
        return mapping.get(code, f"weather code {code}")

    def _open_meteo_weather(self, lat: float, lon: float, location_label: str):
        params = {
            "latitude": lat,
            "longitude": lon,
            "current_weather": True,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
            "temperature_unit": "fahrenheit",
        }
        res = requests.get(self.OPEN_METEO_URL, params=params, timeout=10)
        res.raise_for_status()
        data = res.json()
        current = data.get("current_weather", {})
        daily = data.get("daily", {})
        day_labels = daily.get("time", [])
        if day_labels:
            tomorrow_idx = 1 if len(day_labels) > 1 else 0
            tomorrow_code = daily.get("weathercode", [None])[tomorrow_idx]
            tomorrow_precip = daily.get("precipitation_probability_max", [None])[tomorrow_idx]
            tomorrow_high = daily.get("temperature_2m_max", [None])[tomorrow_idx]
            tomorrow_low = daily.get("temperature_2m_min", [None])[tomorrow_idx]
        else:
            tomorrow_code = tomorrow_precip = tomorrow_high = tomorrow_low = None

        conditions = []
        if current:
            temp = current.get("temperature")
            wind = current.get("windspeed")
            weather = current.get("weathercode")
            if temp is not None:
                conditions.append(f"Current temperature {temp} F")
            if wind is not None:
                conditions.append(f"wind {wind} mph")
            if weather is not None:
                conditions.append(self._weather_code_description(weather))
        if tomorrow_high is not None and tomorrow_low is not None:
            conditions.append(f"Tomorrow's high {tomorrow_high} F and low {tomorrow_low} F")
        if tomorrow_precip is not None:
            rain_text = "rain likely" if tomorrow_precip >= 50 else "rain unlikely" if tomorrow_precip < 20 else "chance of rain"
            conditions.append(f"Tomorrow precipitation chance {tomorrow_precip}% ({rain_text})")

        answer = f"Weather for {location_label}: " + "; ".join(conditions) if conditions else "Weather data unavailable."
        return {
            "source": "open-meteo",
            "location": location_label,
            "current_weather": current,
            "daily": daily,
            "answer": answer,
        }

    def _wttr_fallback(self, location: str):
        try:
            res = requests.get(f"{self.WTTR_URL}/{location}?format=3", timeout=10)
            res.raise_for_status()
            return {
                "source": "wttr.in",
                "location": location,
                "answer": res.text.strip(),
            }
        except Exception as ex:
            return {"error": str(ex), "fallback": "Weather tool unavailable"}

    def run(self, query: str):
        location = self._clean_location(query)
        try:
            geo = self._geocode(location)
            if geo:
                lat, lon, name, country = geo
                label = f"{name}, {country}" if country else name
                return self._open_meteo_weather(lat, lon, label)
        except Exception as e:
            fallback_result = self._wttr_fallback(location)
            if fallback_result.get("answer"):
                return fallback_result
            return {"error": str(e), "fallback": "Weather tool unavailable"}

        # If geocoding failed, fall back to wttr.in with plain location text
        return self._wttr_fallback(location)
