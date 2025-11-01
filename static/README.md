# Illegal Parking Zone Mapping — Flask scaffold

## Setup (Linux/macOS/Windows WSL)

1. Create virtualenv
   python -m venv venv
2. Activate
   - macOS/Linux: source venv/bin/activate
   - Windows: venv\Scripts\activate
3. Install
   pip install -r requirements.txt
4. Initialize DB
   python init_db.py
5. Run app
   python app.py
6. Open browser to http://127.0.0.1:5000

Workflow:
- Upload an image. If you don't provide coordinates, the app asks you to click on the image or the map to set the location.
- After you set the location the record is saved and a marker appears on the map.
