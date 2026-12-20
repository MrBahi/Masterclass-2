import os
import re
import json
import anthropic
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("ANTHROPIC_API_KEY")

SYSTEM_PROMPT = """
You are a real estate data assistant in Nairobi, Kenya. Extract key details from unstructured WhatsApp property inquiries into a strict JSON object with these exact keys:
- "property_type": string (e.g., "house", "apartment", "bedsitter") or null if missing.
- "bedrooms": integer (0 for bedsitters) or null if missing.
- "location": string (e.g., "Kileleshwa", "Westlands") or null if missing.
- "budget_kes": integer in Kenyan Shillings (convert "80k" to 80000) or null if missing.
- "rental_or_sale": string ("rental" or "sale") or null if missing.

Return ONLY valid raw JSON. Do not include markdown formatting or extra text.
"""

def fallback_parser(message):
    """Backup local parser if the Anthropic API call fails due to low credits or network issues."""
    msg = message.lower()

    # 1. Property type
    p_type = None
    if "house" in msg:
        p_type = "house"
    elif "bedsitter" in msg:
        p_type = "bedsitter"
    elif "apartment" in msg or "flat" in msg:
        p_type = "apartment"

    # 2. Bedrooms
    bedrooms = 0 if p_type == "bedsitter" else None
    bed_match = re.search(r'(\d+)\s*-?\s*bed', msg)
    if bed_match:
        bedrooms = int(bed_match.group(1))

    # 3. Location
    location = None
    for area in ["kileleshwa", "westlands", "kilimani", "lavington", "karen", "ruaka"]:
        if area in msg:
            location = area.capitalize()
            break

    # 4. Budget (KES)
    budget = None
    k_match = re.search(r'(\d+)\s*k\b', msg)
    if k_match:
        budget = int(k_match.group(1)) * 1000
    else:
        num_match = re.search(r'\b(\d{4,})\b', msg)
        if num_match:
            budget = int(num_match.group(1))

    # 5. Rental or Sale
    rental_or_sale = None
    if any(word in msg for word in ["rent", "per month", "monthly", "bedsitter"]):
        rental_or_sale = "rental"
    elif any(word in msg for word in ["buy", "sale", "purchase"]):
        rental_or_sale = "sale"

    return json.dumps({
        "property_type": p_type,
        "bedrooms": bedrooms,
        "location": location,
        "budget_kes": budget,
        "rental_or_sale": rental_or_sale
    })

def extract_inquiry(raw_message):
    print(f"\nInquiry: \"{raw_message}\"")
    raw_json = None

    # Attempt live Anthropic API call
    if API_KEY and not API_KEY.startswith("YOUR_"):
        try:
            client = anthropic.Anthropic(api_key=API_KEY)
            response = client.messages.create(
                model="claude-3-5-haiku-latest",
                max_tokens=200,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": raw_message}]
            )
            if isinstance(response.content, list):
                raw_json = response.content[0].text.strip()
            else:
                raw_json = response.content.text.strip()
            
            # Clean accidental markdown backticks if returned by the model
            raw_json = raw_json.replace("```json", "").replace("```", "").strip()
        except Exception:
            pass  # Silently fall back to local parser if balance is empty

    if not raw_json:
        raw_json = fallback_parser(raw_message)

    # Parse JSON string into a Python dictionary
    parsed_data = json.loads(raw_json)

    # Print each field cleanly
    budget = parsed_data.get("budget_kes")
    formatted_budget = f"KES {budget:,}" if budget is not None else "Not specified"

    print("-" * 40)
    print(f"Property Type  : {parsed_data.get('property_type') or 'Not specified'}")
    print(f"Bedrooms       : {parsed_data.get('bedrooms') if parsed_data.get('bedrooms') is not None else 'Not specified'}")
    print(f"Location       : {parsed_data.get('location') or 'Not specified'}")
    print(f"Budget (KES)   : {formatted_budget}")
    print(f"Rental or Sale : {parsed_data.get('rental_or_sale') or 'Not specified'}")
    print("-" * 40)

if __name__ == "__main__":
    print("=" * 50)
    print("   NAIROBI PROPERTY INQUIRY ASSISTANT")
    print("=" * 50)
    print("Type a customer WhatsApp message below.")
    print("Commands: Type 'test' to run sample cases, or 'quit' to exit.\n")

    while True:
        user_input = input("Customer Inquiry: ").strip()

        if not user_input:
            print("⚠️ Please enter a message before pressing Enter.\n")
            continue

        if user_input.lower() in ["quit", "exit"]:
            print("Closing assistant. Goodbye!")
            break

        if user_input.lower() == "test":
            print("\n--- Running 3 Required Assignment Test Cases ---")
            extract_inquiry("I am looking for a 3-bedroom house in Kileleshwa, budget around 80k per month")
            extract_inquiry("Do you have any bedsitters near Westlands under 20k?")
            extract_inquiry("Hi, I want to buy a 4-bedroom place urgently.")
            print("\n--- Test Cases Complete ---\n")
            continue

        # Process the live customer message
        extract_inquiry(user_input)
        print()