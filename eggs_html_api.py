import os
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# In-memory list storing daily egg production records
egg_records = []

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Kiambu Poultry Farm - Egg Production Tracker</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 650px; margin: 40px auto; padding: 0 20px; background: #f8fafc; color: #1e293b; }
    .card { background: white; padding: 24px; border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.06); margin-bottom: 20px; border: 1px solid #e2e8f0; }
    h1 { color: #166534; margin-top: 0; font-size: 22px; }
    .total-banner { background: #f0fdf4; border: 1px solid #bbf7d0; padding: 16px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
    .total-label { font-weight: 600; color: #166534; font-size: 15px; }
    .total-number { font-size: 26px; font-weight: bold; color: #15803d; }
    .form-grid { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; margin-bottom: 14px; }
    label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 4px; color: #475569; }
    input { width: 100%; padding: 10px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 15px; box-sizing: border-box; }
    button { width: 100%; background: #166534; color: white; border: none; padding: 12px; border-radius: 6px; font-size: 16px; font-weight: 600; cursor: pointer; }
    button:hover { background: #15803d; }
    .status-msg { margin-top: 12px; padding: 10px; border-radius: 6px; font-size: 14px; display: none; }
    .success { background: #dcfce7; color: #166534; }
    .error { background: #fee2e2; color: #991b1b; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; }
    th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 14px; }
    th { background: #f1f5f9; color: #334155; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Kiambu Poultry Farm — Egg Production Tracker</h1>

    <div class="total-banner">
      <span class="total-label">Running Total Collected</span>
      <span class="total-number" id="runningTotal">0 Eggs</span>
    </div>

    <form onsubmit="submitEggRecord(event)">
      <div class="form-grid">
        <div>
          <label for="shed">Shed Name</label>
          <input type="text" id="shed" placeholder="e.g. Shed A" required>
        </div>
        <div>
          <label for="date">Date</label>
          <input type="date" id="date" required>
        </div>
        <div>
          <label for="count">Egg Count</label>
          <input type="number" id="count" min="0" placeholder="e.g. 310" required>
        </div>
      </div>
      <button type="submit">Submit</button>
    </form>

    <div id="statusMsg" class="status-msg"></div>
  </div>

  <div class="card">
    <h2 style="margin-top:0; font-size:18px; color:#334155;">All Logged Records</h2>
    <table>
      <thead>
        <tr>
          <th>#</th>
          <th>Shed</th>
          <th>Date</th>
          <th>Egg Count</th>
        </tr>
      </thead>
      <tbody id="recordsBody">
        <tr><td colspan="4" style="color:#64748b;">No records logged yet.</td></tr>
      </tbody>
    </table>
  </div>

  <script>
    document.getElementById("date").valueAsDate = new Date();

    // Calls GET /api/eggs and updates the total + table without page reload
    async function loadRecords() {
      const response = await fetch("/api/eggs");
      const data = await response.json();

      document.getElementById("runningTotal").textContent = `${data.running_total_eggs.toLocaleString()} Eggs`;

      const tbody = document.getElementById("recordsBody");
      if (data.records.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" style="color:#64748b;">No records logged yet.</td></tr>';
        return;
      }

      tbody.innerHTML = data.records.map(r => `
        <tr>
          <td>${r.id}</td>
          <td>${r.shed}</td>
          <td>${r.date}</td>
          <td><strong>${r.count.toLocaleString()}</strong></td>
        </tr>
      `).join("");
    }

    // Calls POST /api/eggs on form Submit
    async function submitEggRecord(event) {
      event.preventDefault();
      const shed = document.getElementById("shed").value.trim();
      const date = document.getElementById("date").value;
      const count = parseInt(document.getElementById("count").value, 10);
      const statusDiv = document.getElementById("statusMsg");

      const response = await fetch("/api/eggs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ shed, date, count })
      });

      const result = await response.json();
      statusDiv.style.display = "block";

      if (response.ok) {
        statusDiv.className = "status-msg success";
        statusDiv.textContent = result.message;
        document.getElementById("shed").value = "";
        document.getElementById("count").value = "";
        await loadRecords();
      } else {
        statusDiv.className = "status-msg error";
        statusDiv.textContent = result.error;
      }
    }

    loadRecords();
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(DASHBOARD_HTML)

@app.route("/api/eggs", methods=["POST"])
def add_egg_record():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid or missing JSON body."}), 400

    shed = str(data.get("shed", "")).strip()
    date = str(data.get("date", "")).strip()
    count = data.get("count")

    if not shed or not date or count is None:
        return jsonify({"error": "Fields 'shed', 'date', and 'count' are required."}), 400

    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        return jsonify({"error": "'count' must be a non-negative integer."}), 400

    record = {
        "id": len(egg_records) + 1,
        "shed": shed,
        "date": date,
        "count": count
    }
    egg_records.append(record)

    return jsonify({
        "message": "Egg record logged successfully.",
        "record": record
    }), 201

@app.route("/api/eggs", methods=["GET"])
def get_egg_records():
    running_total = sum(item["count"] for item in egg_records)
    return jsonify({
        "total_records": len(egg_records),
        "running_total_eggs": running_total,
        "records": egg_records
    }), 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5005))
    app.run(host="0.0.0.0", port=port, debug=False)
