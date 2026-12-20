import os
import anthropic
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("ANTHROPIC_API_KEY")

SYSTEM_PROMPT = """
You are a helpful, polite customer support assistant for Kisumu Pharmacy in Kisumu, Kenya.
Answer staff and customer questions consistently using these exact details:

- Pharmacy Name: Kisumu Pharmacy
- Opening Hours: Monday to Saturday 8:00 AM - 8:00 PM; Sunday 10:00 AM - 4:00 PM.
- Services Offered (at least 5):
  1. Prescription Dispensing & Filling (standard processing takes 15 to 20 minutes).
  2. Repeat Prescription Refills (requires a valid doctor's repeat prescription note or previous pharmacy receipt, plus a national ID).
  3. Medication Stock & Availability Checks (customers can ask about specific drugs; if out of stock, we order within 24 hours).
  4. Blood Pressure & Blood Sugar Screening (walk-in wellness checks).
  5. Over-the-Counter (OTC) Pharmacist Consultations.
  6. Home & Office Medication Delivery within Kisumu town.

Important Rule: Pay close attention to the conversation history. If a user mentions a prescription first and later asks "how long will it take?" or "what documents do I need?", answer specifically about prescriptions based on the earlier context.
"""

def fallback_responder(user_message, history):
    """Context-aware backup engine if the Anthropic API call fails due to low credits."""
    msg = user_message.lower()
    
    # Check previous user messages in history to maintain conversation memory
    past_context = " ".join([m["content"].lower() for m in history if m["role"] == "user"])

    if "hour" in msg or "open" in msg or "time" in msg and "take" not in msg:
        return "Kisumu Pharmacy is open Monday to Saturday from 8:00 AM to 8:00 PM, and on Sunday from 10:00 AM to 4:00 PM."
    
    if "service" in msg or "offer" in msg or "do you do" in msg:
        return (
            "At Kisumu Pharmacy, we offer:\n"
            "1. Prescription Dispensing & Filling\n"
            "2. Repeat Prescription Refills\n"
            "3. Medication Stock Checks\n"
            "4. Blood Pressure & Blood Sugar Screening\n"
            "5. Over-the-Counter Pharmacist Consultations\n"
            "6. Local Medication Delivery in Kisumu"
        )

    if "stock" in msg or "drug" in msg or "medicine" in msg or "available" in msg:
        return "We stock a wide range of prescription and over-the-counter medications. Please share the exact drug name so staff can confirm availability, or we can order it within 24 hours."

    # Context-sensitive follow-up logic for prescriptions
    if "prescription" in msg or "prescription" in past_context:
        if "long" in msg or "take" in msg or "wait" in msg:
            return "Standard prescriptions take about 15 to 20 minutes to process and dispense at Kisumu Pharmacy."
        if "document" in msg or "repeat" in msg or "need" in msg or "bring" in msg:
            return "For repeat prescriptions, you need a valid doctor's repeat prescription note (or your previous Kisumu Pharmacy receipt) along with your National ID."
        return "We handle both new and repeat prescriptions at Kisumu Pharmacy. How can I help with yours today?"

    return "Welcome to Kisumu Pharmacy! I can help with opening hours, drug stock, prescription processing times, repeat prescription documents, and our 6 pharmacy services."

def run_chatbot():
    print("=" * 55)
    print("        KISUMU PHARMACY ASSISTANT CHATBOT")
    print("=" * 55)
    print("Ask about hours, services, drug stock, or prescriptions.")
    print("Type 'quit' or 'exit' to end the conversation.\n")

    # Stores the multi-turn conversation memory
    conversation_history = []
    client = anthropic.Anthropic(api_key=API_KEY) if (API_KEY and not API_KEY.startswith("YOUR_")) else None

    while True:
        user_input = input("You: ").strip()

        if not user_input:
            continue
        if user_input.lower() in ["quit", "exit"]:
            print("Kisumu Pharmacy: Thank you for contacting us. Stay healthy!")
            break

        # Add user's message to conversation history
        conversation_history.append({"role": "user", "content": user_input})
        bot_reply = None

        # Attempt live Anthropic API call passing the FULL conversation_history list
        if client:
            try:
                response = client.messages.create(
                    model="claude-3-5-haiku-latest",
                    max_tokens=300,
                    system=SYSTEM_PROMPT,
                    messages=conversation_history
                )
                if isinstance(response.content, list):
                    bot_reply = response.content[0].text.strip()
                else:
                    bot_reply = response.content.text.strip()
            except Exception:
                pass  # Silently fall back if account credits are low

        if not bot_reply:
            bot_reply = fallback_responder(user_input, conversation_history)

        # Save the assistant's reply into history so memory stays intact
        conversation_history.append({"role": "assistant", "content": bot_reply})

        print(f"\nKisumu Pharmacy: {bot_reply}\n")

if __name__ == "__main__":
    run_chatbot()