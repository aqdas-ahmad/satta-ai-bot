from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from dotenv import load_dotenv
from database import SessionLocal, Plan, init_db
from paypal_manager import create_payment, execute_payment

load_dotenv()

app = Flask(__name__)

CORS(
    app,
    resources={r"/*": {"origins": "*"}},
    supports_credentials=True,
    methods=["GET", "POST", "OPTIONS"]
)

# Initialize DB tables + seed default plans if empty
init_db()


# ---------------- GET PLANS ----------------
@app.route('/plans', methods=['GET'])
def get_plans():
    try:
        db = SessionLocal()
        plans = db.query(Plan).all()
        db.close()
        return jsonify([{"_id": str(p.id), "name": p.name, "price": p.price} for p in plans]), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ---------------- UPDATE PLAN ----------------
@app.route('/update-plan', methods=['POST', 'OPTIONS'])
def update_plan():
    if request.method == "OPTIONS":
        return jsonify({"status": "CORS_OK"}), 200

    try:
        data = request.get_json()
        if not data or "name" not in data or "new_price" not in data:
            return jsonify({"success": False, "message": "Invalid payload"}), 400

        name = data["name"]
        price = float(data["new_price"])

        db = SessionLocal()
        plan = db.query(Plan).filter(Plan.name == name).first()

        if not plan:
            db.close()
            return jsonify({"success": False, "message": f"Plan '{name}' not found"}), 404

        plan.price = price
        db.commit()
        result = {"_id": str(plan.id), "name": plan.name, "price": plan.price}
        db.close()

        return jsonify({
            "success": True,
            "message": f"Plan '{name}' updated successfully!",
            "plan": result
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ---------------- PayPal Routes ----------------
@app.route('/paypal/create', methods=['POST'])
def paypal_create():
    try:
        data = request.get_json()
        if not data or "amount" not in data:
            return jsonify({"success": False, "message": "Invalid payload, 'amount' is required"}), 400

        result = create_payment(data["amount"])
        if result["success"]:
            return jsonify({"success": True, "approval_url": result["approval_url"], "payment_id": result["payment_id"]}), 200
        else:
            return jsonify({"success": False, "message": result["message"]}), 500
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/paypal/execute', methods=['POST'])
def paypal_execute():
    try:
        data = request.get_json()
        if not data or "paymentId" not in data or "PayerID" not in data:
            return jsonify({"success": False, "message": "Invalid payload"}), 400

        result = execute_payment(data["paymentId"], data["PayerID"])
        if result["success"]:
            return jsonify({"success": True, "message": result["message"], "transaction": result["transaction"], "status": result["status"]}), 200
        else:
            return jsonify({"success": False, "message": result["message"], "transaction": result["transaction"], "status": result["status"]}), 500
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ---------------- RUN SERVER ----------------
if __name__ == '__main__':
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
