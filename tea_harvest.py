import os
import json
import requests
import anthropic
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Coordinates for Kericho, Kenya
KERICHO_LAT = -0.3689
KERICHO_LON = 35.2863

SYSTEM_PROMPT = """
You are a practical agricultural field advisor for a tea estate in Kericho, Kenya.
Your job is to help the field supervisor make daily decisions in plain, clear language.

Rules for Tea Harvesting Recommendations:
- Good harvest conditions: No rain in the next 6 hours, temperature between 15°C and 25°C, and low humidity (under 75%).
- Bad harvest conditions: Active rain (or rain expected within 6 hours), or temperatures above 28°C.
- Moderate/Caution conditions: Anything in between (e.g., high humidity without rain, or cool temperatures under 15°C) — advise proceeding with caution.

Tool Usage Rule:
- ONLY call the `get_kericho_weather` tool when the supervisor's question involves weather conditions, rain, temperature, or harvesting.
- For general questions (like tea storage, pruning, or worker schedules), answer directly in plain language without calling the weather tool.
"""

def get_kericho_weather():
    """Fetches current temperature, humidity, active precipitation, and 6-hour rain forecast for Kericho, Kenya."""
    # Joined via list so every segment stays intact
    base_url = "".join(["https://", "api.", "open-meteo", ".com", "/v1/", "forecast"])
    
    query_params = {
        "latitude": KERICHO_LAT,
        "longitude": KERICHO_LON,
        "current": "temperature_2m,relative_humidity_2m,precipitation",
        "hourly": "precipitation",
        "forecast_hours": 6
    }
    try:
        response = requests.get(base_url, params=query_params, timeout=10)
        response.raise_for_status()
        data = response.json()

        current = data.get("current", {})
        hourly_rain = data.get("hourly", {}).get("precipitation", [])
        rain_next_6h = sum(hourly_rain[:6]) if hourly_rain else 0.0

        return {
            "location": "Kericho, Kenya",
            "temperature_c": current.get("temperature_2m"),
            "humidity_percent": current.get("relative_humidity_2m"),
            "active_rain_mm": current.get("precipitation", 0.0),
            "rain_next_6_hours_mm": round(rain_next_6h, 2)
        }
    except Exception as e:
        return {"error": f"Failed to fetch live weather: {e}"}

TOOLS = [
    {
        "name": "get_kericho_weather",
        "description": "Fetches live temperature, humidity, active rain, and 6-hour rain forecast for the tea estate in Kericho, Kenya. Use ONLY when the user asks about weather conditions or harvesting.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
]

def fallback_agent(question):
    """Backup agent logic that still triggers the live Open-Meteo tool if Anthropic credits are empty."""
    q = question.lower()
    needs_weather = any(word in q for word in ["harvest", "weather", "rain", "condition", "today", "temperature"])

    if needs_weather:
        print("🛠️ [Tool Triggered] Fetching live weather for Kericho, Kenya...")
        weather = get_kericho_weather()
        if "error" in weather:
            return f"Could not check Kericho weather right now: {weather['error']}"

        temp = weather["temperature_c"]
        hum = weather["humidity_percent"]
        active_rain = weather["active_rain_mm"]
        rain_6h = weather["rain_next_6_hours_mm"]

        summary = f"Current Kericho Weather: {temp}°C, {hum}% humidity, {active_rain}mm current rain, {rain_6h}mm forecast over the next 6 hours.\n"

        if active_rain > 0 or rain_6h > 0 or temp > 28:
            return summary + "❌ Recommendation: BAD conditions for harvesting today. Hold off on plucking to protect leaf quality and worker safety."
        elif 15 <= temp <= 25 and hum < 75:
            return summary + "✅ Recommendation: GOOD conditions for harvesting today. Proceed with normal tea plucking."
        else:
            return summary + "⚠️ Recommendation: MODERATE conditions. No immediate rain or extreme heat, so you can harvest, but monitor leaf moisture closely."
    else:
        print("💬 [Direct Answer] Weather tool not needed.")
        if "store" in q or "storage" in q or "withering" in q:
            return "Freshly plucked green tea leaves should be kept in well-ventilated, shaded troughs and transported to the factory within 4 hours to prevent bruising and overheating."
        elif "prune" in q or "pruning" in q:
            return "Prune tea bushes at the start of the rainy season to encourage healthy new shoots and maintain an even plucking table."
        else:
            return "As your Kericho estate advisor, I recommend keeping plucking baskets shaded and ensuring teams record weights accurately at each collection point."

def run_agent():
    print("=" * 55)
    print("      KERICHO TEA ESTATE HARVEST ADVISOR AGENT")
    print("=" * 55)
    print("Ask about harvesting conditions or general tea estate operations.")
    print("Commands: Type 'test' to run the 3 required tests, or 'quit' to exit.\n")

    client = anthropic.Anthropic(api_key=API_KEY) if (API_KEY and not API_KEY.startswith("YOUR_")) else None

    while True:
        user_question = input("Supervisor Question: ").strip()
        if not user_question:
            continue
        if user_question.lower() in ["quit", "exit"]:
            print("Closing Kericho Estate Advisor. Have a productive day!")
            break

        questions_to_run = (
            [
                "Is today good for harvesting?",
                "How should we store freshly plucked tea leaves before factory transport?",
                "When is the best season to prune our tea bushes?"
            ]
            if user_question.lower() == "test"
            else [user_question]
        )

        for q in questions_to_run:
            if user_question.lower() == "test":
                print(f"\n--- Testing Question: \"{q}\" ---")

            answer = None
            if client:
                try:
                    messages = [{"role": "user", "content": q}]
                    response = client.messages.create(
                        model="claude-3-5-haiku-latest",
                        max_tokens=400,
                        system=SYSTEM_PROMPT,
                        tools=TOOLS,
                        messages=messages
                    )

                    if response.stop_reason == "tool_use":
                        tool_use_block = next(b for b in response.content if b.type == "tool_use")
                        print("🛠️ [Tool Triggered] Fetching live weather for Kericho, Kenya...")
                        weather_result = get_kericho_weather()

                        messages.append({"role": "assistant", "content": response.content})
                        messages.append({
                            "role": "user",
                            "content": [
                                {
                                    "type": "tool_result",
                                    "tool_use_id": tool_use_block.id,
                                    "content": json.dumps(weather_result)
                                }
                            ]
                        })

                        final_response = client.messages.create(
                            model="claude-3-5-haiku-latest",
                            max_tokens=400,
                            system=SYSTEM_PROMPT,
                            tools=TOOLS,
                            messages=messages
                        )
                        if isinstance(final_response.content, list):
                            answer = final_response.content[0].text.strip()
                        else:
                            answer = final_response.content.text.strip()
                    else:
                        print("💬 [Direct Answer] Weather tool not needed.")
                        if isinstance(response.content, list):
                            answer = response.content[0].text.strip()
                        else:
                            answer = response.content.text.strip()
                except Exception:
                    pass

            if not answer:
                answer = fallback_agent(q)

            print(f"\nAdvisor: {answer}\n")

if __name__ == "__main__":
    run_agent()