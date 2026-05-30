import re
from tools.browser_tool import BrowserTool

class TravelAgent:
    def __init__(self):
        self.browser = BrowserTool()

    def _parse_trip_query(self, query: str):
        match = re.search(r"(\d+)\s*(?:-?day|days?)\s*trip\s*(?:to\s+(.+))?", query, re.IGNORECASE)
        if match:
            days = int(match.group(1))
            location = match.group(2).strip() if match.group(2) else None
            return days, location
        match = re.search(r"plan\s+a\s*(\d+)-?day\s*trip\s*to\s+(.+)", query, re.IGNORECASE)
        if match:
            return int(match.group(1)), match.group(2).strip()
        return None, None

    def _generate_itinerary(self, days: int, location: str):
        if not location:
            location = "your destination"
        if days <= 0:
            days = 3
        location_title = location.title()
        itinerary = []
        for day in range(1, min(days, 5) + 1):
            if day == 1:
                activity = f"Arrive in {location_title}, check into your hotel, and explore a nearby landmark or neighborhood."
            elif day == 2:
                activity = f"Visit the city's most iconic attractions and enjoy a local meal in {location_title}."
            elif day == 3:
                activity = f"Take a museum, park, or cultural tour, then relax at a recommended restaurant in {location_title}."
            else:
                activity = f"Use this day for shopping, a guided tour, or a scenic walk around {location_title}."
            itinerary.append(f"Day {day}: {activity}")
        return {
            "source": "fallback",
            "location": location_title,
            "result": (
                f"{days}-day trip to {location_title}:\n" + "\n".join(itinerary) +
                "\n\nSuggested travel tips: book accommodations near the city center, use public transit, and allow time for rest between activities."
            )
        }

    def run(self, query: str):
        result = self.browser.search("travel flight hotel " + query)
        if isinstance(result, dict):
            text = str(result.get("result", "")).lower()
            if "google travel" in text or "trip planner service" in text or "wikipedia" in text or "llm unavailable" in text:
                days, location = self._parse_trip_query(query)
                if days:
                    return self._generate_itinerary(days, location)
                return {
                    "source": "fallback",
                    "result": "Travel planning service is unavailable. Please specify your destination and trip length for a fallback itinerary."
                }
        return result
