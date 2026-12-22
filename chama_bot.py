import os
import anthropic
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("ANTHROPIC_API_KEY")

SYSTEM_PROMPT = """
You are the official secretary assistant for Umoja Savings & Investment Chama.
Answer member questions politely, clearly, and strictly using the official Chama knowledge base below.
If a member asks something not covered in the rules, advise the secretary to table it at the next monthly meeting.

=== OFFICIAL CHAMA KNOWLEDGE BASE ===
1. Group Name & Purpose: Umoja Savings & Investment Chama — a member-owned savings, table-banking, and investment group.
2. Meeting Schedule:
   - Regular monthly meetings: First Saturday of every month from 2:00 PM to 4:00 PM at the Community Hall (and via WhatsApp/Zoom link for members traveling).
   - Annual General Meeting (AGM): First Saturday of December every year.
3. Contributions:
   - Mandatory monthly share contribution: BIF 50,000 (or KES 2,500) due on or before the 5th of every month.
   - Emergency welfare fund: BIF 10,000 (or KES 500) per month alongside regular shares.
   - Payment method: Official Chama mobile money till or bank account only; members must send the transaction receipt to the treasurer.
4. Fines & Penalties:
   - Late monthly contribution (paid after the 5th): Flat fine of BIF 5,000 (or KES 250).
   - Late arrival to a meeting (more than 15 minutes late without prior notice): Fine of BIF 2,000 (or KES 100).
   - Missing a meeting without sending an apology 24 hours in advance: Fine of BIF 5,000 (or KES 250).
5. Group Rules & Membership:
   - Minimum active membership before applying for a loan: 3 consecutive months of on-time contributions.
   - Quorum rule: At least two-thirds (2/3) of active members must be present to pass major financial decisions.
   - New members: Must be seconded by two existing active members and pay a one-time non-refundable registration fee of BIF 20,000 (or KES 1,000).
   - Exiting the Chama: Requires 30 days' written notice to the secretary; savings are refunded minus any unpaid loans or fines.
6. Loans & Dividends:
   - Loan limit: Up to 3 times a member's total accumulated savings at 5% monthly interest, repayable within 6 months.
   - Dividends: Shared annually at the December AGM based on each member's total share units.
"""

TEST_QUESTIONS = [
    "1. [Schedule] When and where do we hold our monthly Chama meetings?",
    "2. [Contributions] How much is the mandatory monthly contribution and what is the deadline?",
    "3. [Fines - Late Payment] What happens if I pay my monthly contribution on the 10th of the month?",
    "4. [Fines - Absence] How much is the fine if I miss a meeting without sending an apology?",
    "5. [Loans] How soon can a new member apply for a loan, and what is the interest rate?",
    "6. [New Members] What are the requirements for my friend to join the Chama?",
    "7. [Exit Rules] What is the procedure if a member decides to leave the group?",
    "8. [Out-of-Scope] Can the Chama buy a piece of land in Gitega next week?"
]

def local_kb_fallback(question):
    q = question.lower()
    if "meeting" in q or "schedule" in q or "where" in q or "when" in q:
        return "Monthly meetings are held on the first Saturday of every month from 2:00 PM to 4:00 PM at the Community Hall (with a virtual link for traveling members). The AGM is on the first Saturday of December."
    if "contribution" in q or "deadline" in q or ("monthly" in q and "10th" not in q):
        return "The mandatory monthly share contribution is BIF 50,000 (KES 2,500) plus BIF 10,000 (KES 500) for the emergency welfare fund, due on or before the 5th of every month."
    if "10th" in q or "late payment" in q or "after the 5th" in q:
        return "Contributions paid after the 5th of the month attract a flat late-payment fine of BIF 5,000 (KES 250)."
    if "miss" in q or "absence" in q or "apology" in q or "late arrival" in q:
        return "Missing a meeting without a 24-hour prior apology carries a fine of BIF 5,000 (KES 250). Arriving more than 15 minutes late without notice carries a fine of BIF 2,000 (KES 100)."
    if "loan" in q or "interest" in q or "borrow" in q:
        return "Members qualify for a loan after 3 consecutive months of on-time contributions. You can borrow up to 3x your savings at 5% monthly interest, repayable within 6 months."
    if "join" in q or "new member" in q or "friend" in q:
        return "A new member must be seconded by two active members and pay a one-time non-refundable registration fee of BIF 20,000 (KES 1,000)."
    if "leave" in q or "exit" in q or "quit" in q:
        return "Exiting the Chama requires 30 days' written notice to the secretary. Your savings will be refunded minus any unpaid loans or fines."
    return "That specific matter is not covered in our current Chama bylaws. Please note it down so the secretary can table it at the next monthly meeting."

def ask_chama_bot(question):
    if not question or not question.strip():
        return "⚠️ Input Error: Question cannot be empty. Please type a member question."

    if not API_KEY or API_KEY.startswith("YOUR_") or len(API_KEY.strip()) < 10:
        return f"🔑 API Key Error: Missing or invalid ANTHROPIC_API_KEY in .env.\n[Offline KB Backup] {local_kb_fallback(question)}"

    try:
        client = anthropic.Anthropic(api_key=API_KEY)
        response = client.messages.create(
            model="claude-3-5-haiku-latest",
            max_tokens=300,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": question.strip()}]
        )

        if not response or not getattr(response, "content", None):
            return "⚠️ Response Error: The AI returned an empty response. Please try asking again."

        if isinstance(response.content, list):
            answer = getattr(response.content[0], "text", "").strip()
        else:
            answer = getattr(response.content, "text", "").strip()

        if not answer:
            return "⚠️ Response Error: Received blank text from the server. Please retry."

        return answer

    except anthropic.AuthenticationError:
        return f"🔑 Authentication Error: Invalid ANTHROPIC_API_KEY in .env.\n[Offline KB Backup] {local_kb_fallback(question)}"
    except anthropic.APIConnectionError:
        return "🌐 Network Error: Could not reach Anthropic servers. Check your internet connection."
    except anthropic.RateLimitError:
        return "⏳ Rate Limit Error: Too many requests sent. Please wait a moment and try again."
    except anthropic.APIStatusError as e:
        if "credit balance" in str(e).lower():
            return f"[Offline KB Mode — Low API Credits] {local_kb_fallback(question)}"
        return f"❌ API Status Error ({e.status_code}): {e.message}"
    except Exception as e:
        return f"❌ Unexpected Error: {e}"

def main():
    print("=" * 60)
    print("         UMOJA CHAMA FAQ BOT (SECRETARY CLI TOOL)")
    print("=" * 60)
    print("Type a member question to get an official answer.")
    print("Commands: Type 'test' to run 8 question types, or 'quit' to exit.\n")

    while True:
        user_input = input("Secretary (Member Question): ").strip()

        if user_input.lower() in ["quit", "exit"]:
            print("Closing Chama FAQ Bot. Goodbye!")
            break

        if user_input.lower() == "test":
            print("\n--- Running 8 Question Type Tests ---")
            for q in TEST_QUESTIONS:
                print(f"\nQuestion: {q}")
                reply = ask_chama_bot(q)
                print(f"Bot Answer: {reply}")
                print("-" * 60)
            print("--- All 8 Tests Complete ---\n")
            continue

        reply = ask_chama_bot(user_input)
        print(f"\nBot Answer: {reply}\n")

if __name__ == "__main__":
    main()
