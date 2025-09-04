from flask import Flask, render_template, request
import requests
import pandas as pd
import re

app = Flask(__name__)

# === TextBee Config ===
DEVICE_ID = "68b8b616e87af045a6ed524c"
TEXTBEE_API_URL = f"https://api.textbee.dev/api/v1/gateway/devices/{DEVICE_ID}/send-sms"
API_KEY = "e5b111d5-3cda-49dc-8824-53e813256458"
SENDER_ID = "AsherBank"

# === Helper functions ===
def format_number(number):
    number = number.strip()
    if number.startswith("+"):
        number = number[1:]
    return number

def is_valid_number(number):
    # Simple Ghana number validation: 9–12 digits
    number = re.sub(r"\D", "", number)
    return len(number) >= 9 and len(number) <= 12

def send_sms(to_number, message):
    to_number = format_number(to_number)
    payload = {
        "recipients": [to_number],
        "message": f"AsherBank: {message}",
        "from": SENDER_ID
    }
    headers = {
        "x-api-key": API_KEY,
        "Content-Type": "application/json"
    }
    response = requests.post(TEXTBEE_API_URL, json=payload, headers=headers)
    try:
        return response.json()
    except:
        return {"success": False, "error": response.text}

def send_bulk_sms(numbers_list, message):
    results = {}
    for number in numbers_list:
        if is_valid_number(number):
            results[number] = send_sms(number, message)
        else:
            results[number] = {"success": False, "error": "Invalid number"}
    return results

def format_result(api_response):
    try:
        if api_response.get("data", {}).get("success"):
            batch_id = api_response.get("data", {}).get("smsBatchId", "")
            return f"✅ Sent successfully (Batch ID: {batch_id})" if batch_id else "✅ Sent successfully"
        else:
            return f"❌ Failed – {api_response.get('error') or 'Unknown error'}"
    except:
        return "❌ Failed – Invalid response"

# === Routes ===
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        option = request.form.get("option")
        message = request.form.get("message", "").strip()
        
        if not message:
            return render_template("index.html", error="⚠️ Message cannot be empty")

        if option == "single":
            number = request.form.get("number", "").strip()
            if not is_valid_number(number):
                return render_template("index.html", error="⚠️ Invalid phone number")
            preview = f"AsherBank: {message}"
            if "preview" in request.form:
                return render_template("index.html", preview=preview, option="single", number=number, message=message)
            raw_result = send_sms(number, message)
            result = {number: format_result(raw_result)}
            return render_template("results.html", results=result)

        elif option == "bulk":
            numbers_list = []

            # Handle Excel/CSV file
            if 'excel_file' in request.files:
                file = request.files['excel_file']
                if file and (file.filename.endswith('.xlsx') or file.filename.endswith('.csv')):
                    try:
                        if file.filename.endswith('.xlsx'):
                            df = pd.read_excel(file)
                        else:
                            df = pd.read_csv(file)
                        numbers_list += [str(num).strip() for num in df.iloc[:,0] if str(num).strip()]
                    except Exception as e:
                        return render_template("index.html", error=f"⚠️ Failed to read file: {e}")

            # Manual input
            numbers_input = request.form.get("numbers", "").strip()
            if numbers_input:
                numbers_list += [num.strip() for num in numbers_input.split(",") if num.strip()]

            if not numbers_list:
                return render_template("index.html", error="⚠️ No numbers provided")

            # Preview option
            if "preview" in request.form:
                preview = f"AsherBank: {message}"
                return render_template("index.html", preview=preview, option="bulk", numbers_list=numbers_list, message=message)

            raw_results = send_bulk_sms(numbers_list, message)
            results = {num: format_result(res) for num, res in raw_results.items()}
            return render_template("results.html", results=results)

    return render_template("index.html")

# === Main entry point ===
if __name__ == "__main__":
    app.run(debug=True)
