# Nairobi Property Inquiry Parser

A Python script that takes raw WhatsApp property inquiries, extracts structured details as JSON using a system prompt, and parses them into a clean Python dictionary.

## Extracted Fields & Why They Matter
* **`property_type`**: Identifies whether the client wants a house, apartment, or bedsitter so the agent filters the right listings.
* **`bedrooms`**: Specifies room count (0 for bedsitters) to avoid matching families with studios or single rooms.
* **`location`**: Pinpoints the target Nairobi neighborhood (e.g., Kileleshwa, Westlands) for accurate area-based searches.
* **`budget_kes`**: Converts text figures (like "80k") into integer numbers in Kenyan Shillings to quickly filter affordable properties.
* **`rental_or_sale`**: Distinguishes monthly tenants from property buyers, which determines the sales pipeline and commission structure.

## How to Run
1. Install dependencies: `pip install anthropic python-dotenv`
2. Run the script: `python property_parser.py`
3. Type a live customer inquiry, type `test` to run sample cases, or type `quit` to exit.
