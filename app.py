from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# Hardcoded customer credit balances (in KES)
CUSTOMER_BALANCES = {
    "john kamau": {"name": "John Kamau", "balance_kes": 14500},
    "mary chepkoech": {"name": "Mary Chepkoech", "balance_kes": 6200},
    "peter kiprop": {"name": "Peter Kiprop", "balance_kes": 28750},
    "grace wanjiku": {"name": "Grace Wanjiku", "balance_kes": 0},
    "david rotich": {"name": "David Rotich", "balance_kes": 9400},
}

HOME_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Eldoret Builders Hardware - Credit Lookup</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 480px; margin: 60px auto; padding: 0 20px; background: #f4f6f9; color: #1f2937; }
    .card { background: white; padding: 28px; border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.08); }
    h1 { color: #1e3a8a; font-size: 22px; margin-top: 0; }
    p.sub { color: #6b7280; font-size: 14px; margin-bottom: 20px; }
    .search-box { display: flex; gap: 10px; }
    input { flex: 1; padding: 10px; font-size: 16px; border: 1px solid #cbd5e1; border-radius: 6px; }
    button { background: #1e3a8a; color: white; border: none; padding: 10px 18px; border-radius: 6px; font-size: 16px; cursor: pointer; }
    button:hover { background: #1d4ed8; }
    #result { margin-top: 20px; padding: 14px; border-radius: 6px; display: none; font-size: 15px; }
    .found { background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; }
    .not-found { background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Eldoret Builders Hardware</h1>
    <p class="sub">Customer Credit Balance Lookup</p>
    <form class="search-box" onsubmit="checkBalance(event)">
      <input type="text" id="customerName" placeholder="e.g. John Kamau" required>
      <button type="submit">Search</button>
    </form>
    <div id="result"></div>
  </div>

  <script>
    async function checkBalance(event) {
      event.preventDefault();
      const name = document.getElementById("customerName").value.trim();
      const resultDiv = document.getElementById("result");

      const response = await fetch(`/api/balance?name=${encodeURIComponent(name)}`);
      const data = await response.json();

      resultDiv.style.display = "block";
      if (response.ok) {
        resultDiv.className = "found";
        resultDiv.innerHTML = `<strong>Customer:</strong> ${data.customer}<br><strong>Amount Owed:</strong> KES ${data.balance_kes.toLocaleString()}`;
      } else {
        resultDiv.className = "not-found";
        resultDiv.innerHTML = data.error;
      }
    }
  </script>
</body>
</html>
"""

# Route 1: Home page with shop name and search form
@app.route("/")
def home():
    return render_template_string(HOME_HTML)

# Route 2: JSON API accepting ?name=... as a query parameter
@app.route("/api/balance")
def get_balance():
    raw_name = request.args.get("name", "").strip()
    if not raw_name:
        return jsonify({"error": "Please provide a 'name' query parameter."}), 400

    record = CUSTOMER_BALANCES.get(raw_name.lower())
    if not record:
        return jsonify({"error": f"Customer '{raw_name}' not found in credit records."}), 404

    return jsonify({
        "customer": record["name"],
        "balance_kes": record["balance_kes"],
        "currency": "KES"
    })

if __name__ == "__main__":
    app.run(debug=True)
