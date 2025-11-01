import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory, url_for
from werkzeug.utils import secure_filename

from detection import detect_vehicles

# Config
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
DB_PATH = os.path.join(BASE_DIR, "data", "violations.db")
ALLOWED_EXT = {"png", "jpg", "jpeg", "bmp", "gif"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)  # in case init_db hasn't run

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT

def get_db_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    # Serve uploaded images
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

@app.route("/api/upload", methods=["POST"])
def api_upload():
    """
    Accepts multipart/form-data:
     - image: file
     - note: optional
    This endpoint saves the image, runs detection and returns detected info.
    Location selection is deferred (client will send coords via /api/confirm_location).
    """
    if "image" not in request.files:
        return jsonify({"error": "No image part"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp_str = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
        name, ext = os.path.splitext(filename)
        filename = f"{name}_{timestamp_str}{ext}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(save_path)

        note = request.form.get("note", "")

        # Run detection (this may take a few seconds on first run)
        try:
            annotated_path, detections = detect_vehicles(save_path, conf=0.35)
            # convert annotated_path to a URL so frontend can preview
            # annotated_path is like /full/path/.../static/detected/detected_filename.jpg
            # we need to compute path relative to static folder
            annotated_rel = os.path.relpath(annotated_path, os.path.join(BASE_DIR, "static"))
            annotated_url = url_for("static", filename=annotated_rel.replace("\\", "/"))
        except Exception as e:
            print("Detection error:", e)
            annotated_url = None
            detections = []

        # Return response demanding location selection
        return jsonify({
            "status": "needs_location",
            "message": "Image uploaded and detection performed. Please set location.",
            "filename": filename,
            "image_url": url_for("uploaded_file", filename=filename),
            "annotated_url": annotated_url,
            "detections": detections,
            "note": note
        })
    else:
        return jsonify({"error": "File type not allowed"}), 400

@app.route("/api/confirm_location", methods=["POST"])
def api_confirm_location():
    """
    After client selects a location on the image/map, client posts:
      - filename: previously uploaded filename
      - lat, lon: floats
      - note: optional
    """
    data = request.get_json()
    filename = data.get("filename")
    lat = data.get("lat")
    lon = data.get("lon")
    note = data.get("note", "")

    if not filename or lat is None or lon is None:
        return jsonify({"error": "filename, lat and lon required"}), 400

    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO violations (filename, lat, lon, note, timestamp) VALUES (?, ?, ?, ?, ?)",
        (filename, lat, lon, note, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Violation recorded with location"})

@app.route("/api/violations", methods=["GET"])
def api_violations():
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, filename, lat, lon, note, timestamp FROM violations ORDER BY timestamp DESC")
    rows = cur.fetchall()
    conn.close()
    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "filename": r["filename"],
            "lat": r["lat"],
            "lon": r["lon"],
            "note": r["note"],
            "timestamp": r["timestamp"],
            "image_url": url_for("uploaded_file", filename=r["filename"])
        })
    return jsonify(results)

if __name__ == "__main__":
    app.run(debug=True)
