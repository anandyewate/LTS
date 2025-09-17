from flask import Flask, request, jsonify, send_from_directory, render_template
import os
import json
from datetime import datetime

app = Flask(__name__, static_folder="static", template_folder="templates")

# ------------------ In-Memory Storage ------------------
# (Replace with a database or JSON persistence in production)
teachers = {}             # teacher_id -> {id, name, qr_data}
scans = []                # list of scan events
latest_locations = {}     # teacher_id -> {"location": str, "timestamp": str}


# ------------------ Home ------------------
@app.route("/")
def home():
    return "✅ Teacher Tracker API Running"


# ------------------ HTML Pages ------------------
@app.route("/teacher_qr")
def teacher_qr_page():
    return render_template("teacher_qr.html")

@app.route("/scanner")
def scanner_page():
    return render_template("scanner.html")

@app.route("/students")
def students_page():
    return render_template("students.html")


# ------------------ Teacher API ------------------
@app.route("/api/teachers", methods=["POST"])
def add_teacher():
    """Add a new teacher and generate their QR data"""
    if not request.is_json:
        return jsonify({"error": "Invalid content type. Expected application/json"}), 400

    data = request.get_json()
    teacher_id = data.get("id")
    name = data.get("name")
    qr_data = data.get("qr_data")

    if not teacher_id or not name or not qr_data:
        return jsonify({"error": "Missing id, name, or qr_data"}), 400

    if teacher_id in teachers:
        return jsonify({"error": "Teacher already exists"}), 409

    teachers[teacher_id] = {"id": teacher_id, "name": name, "qr_data": qr_data}
    return jsonify({"message": "Teacher added", "teacher": teachers[teacher_id]}), 201


@app.route("/api/teachers", methods=["GET"])
def list_teachers():
    """List all registered teachers"""
    return jsonify(list(teachers.values()))


@app.route("/api/teachers/locations", methods=["GET"])
def teacher_locations():
    """Get the latest known location of each teacher"""
    result = []
    for teacher_id, teacher in teachers.items():
        location_info = latest_locations.get(
            teacher_id,
            {"location": "Unknown", "timestamp": None}
        )
        result.append({
            "id": teacher_id,
            "name": teacher["name"],
            "location": location_info["location"],
            "timestamp": location_info["timestamp"]
        })
    return jsonify(result)


# ------------------ Scan API ------------------
@app.route("/api/scan", methods=["POST"])
def save_scan():
    """Save a new QR scan event with location"""
    if not request.is_json:
        return jsonify({"error": "Invalid content type. Expected application/json"}), 400

    data = request.get_json()
    qr_text = data.get("qr_text")
    location = data.get("location")

    if not qr_text or not location:
        return jsonify({"error": "Missing QR text or location"}), 400

    try:
        qr_data = json.loads(qr_text)
        teacher_id = qr_data["id"]
        teacher_name = qr_data["name"]
    except Exception:
        return jsonify({"error": "Invalid QR data"}), 400

    scan_event = {
        "teacher_id": teacher_id,
        "teacher_name": teacher_name,
        "location": location,
        "timestamp": datetime.now().isoformat()
    }
    scans.append(scan_event)

    # Update latest location
    latest_locations[teacher_id] = {
        "location": location,
        "timestamp": scan_event["timestamp"]
    }

    return jsonify(scan_event)


@app.route("/api/scans", methods=["GET"])
def list_scans():
    """Get all scan events"""
    return jsonify(scans)


# ------------------ Static Files ------------------
@app.route("/<path:path>")
def static_files(path):
    return send_from_directory("static", path)


# ------------------ Run App ------------------
if __name__ == "__main__":
    app.run( debug=False,host='0.0.0.0')