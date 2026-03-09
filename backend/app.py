from flask import Flask, request, jsonify, send_from_directory
import pandas as pd
import joblib
import os
import numpy as np

app = Flask(__name__, static_folder='../frontend')

# Configuration - Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Try to find the model in current dir, parent dir, or notebook dir
POSSIBLE_MODEL_PATHS = [
    os.path.join(BASE_DIR, 'best_random_forest_model.pkl'),
    os.path.join(BASE_DIR, '..', 'best_random_forest_model.pkl'),
    os.path.join(BASE_DIR, '..', 'notebook', 'best_random_forest_model.pkl')
]
DATA_PATH = os.path.join(BASE_DIR, '..', 'cleaned_earthquake_tsunami.csv')

# Load Models
tsunami_model = None
earthquake_model = None

# Load Tsunami Model
for path in POSSIBLE_MODEL_PATHS:
    if os.path.exists(path):
        tsunami_model = joblib.load(path)
        print(f"✅ Tsunami Model loaded from: {path}")
        break

# Load Earthquake Model
eq_model_path = os.path.join(BASE_DIR, 'earthquake_magnitude_model.pkl')
if os.path.exists(eq_model_path):
    earthquake_model = joblib.load(eq_model_path)
    print(f"✅ Earthquake Model loaded from: {eq_model_path}")

if tsunami_model is None:
    print("❌ WARNING: Tsunami Model not found.")

# Serve Frontend
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory(app.static_folder, path)

# API Endpoints
@app.route('/api/stats', methods=['GET'])
def get_stats():
    if not os.path.exists(DATA_PATH):
        return jsonify({"error": "Data file not found"}), 404
    
    df = pd.read_csv(DATA_PATH)
    stats = {
        "total_earthquakes": len(df),
        "tsunami_events": int(df['Is_Tsunami'].sum()),
        "avg_magnitude": float(df['Magnitude'].mean()),
        "max_magnitude": float(df['Magnitude'].max())
    }
    return jsonify(stats)

@app.route('/api/predict', methods=['POST'])
def predict():
    if tsunami_model is None:
        return jsonify({"error": "Tsunami model not loaded"}), 500
    
    data = request.json
    try:
        features = [
            float(data.get('latitude', 0)),
            float(data.get('longitude', 0)),
            float(data.get('depth', 0)),
            float(data.get('magnitude', 0)),
            0, 0, 0 
        ]
        
        prediction = tsunami_model.predict([features])[0]
        probability = tsunami_model.predict_proba([features])[0][1] if hasattr(tsunami_model, 'predict_proba') else None
        
        return jsonify({
            "is_tsunami": bool(prediction),
            "probability": float(probability) if probability is not None else None
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

# Load Dataset for lookup
if os.path.exists(DATA_PATH):
    df_lookup = pd.read_csv(DATA_PATH)
    # Ensure coordinates are numeric
    df_lookup['LATITUDE'] = pd.to_numeric(df_lookup['LATITUDE'], errors='coerce')
    df_lookup['LONGITUDE'] = pd.to_numeric(df_lookup['LONGITUDE'], errors='coerce')
    df_lookup = df_lookup.dropna(subset=['LATITUDE', 'LONGITUDE'])
else:
    df_lookup = None

@app.route('/api/predict_earthquake', methods=['POST'])
def predict_earthquake():
    if earthquake_model is None:
        return jsonify({"error": "Earthquake model not loaded"}), 500
    
    data = request.json
    try:
        lat = float(data.get('latitude', 0))
        lon = float(data.get('longitude', 0))
        depth = float(data.get('depth', 0))
        
        # Features: ['LATITUDE', 'LONGITUDE', 'Depth']
        features = [[lat, lon, depth]]
        magnitude = earthquake_model.predict(features)[0]
        
        # Determine risk level
        risk_level = "Low"
        if magnitude >= 7.0: risk_level = "Great"
        elif magnitude >= 6.0: risk_level = "Strong"
        elif magnitude >= 5.0: risk_level = "Moderate"

        # Find nearest location name
        location_name = "Unknown Region"
        if df_lookup is not None:
            dist = np.sqrt((df_lookup['LATITUDE'] - lat)**2 + (df_lookup['LONGITUDE'] - lon)**2)
            idx = dist.idxmin()
            location_name = str(df_lookup.loc[idx, 'LOCATION_NAME'])
            if location_name == "nan" or location_name == "None" or location_name == "":
                location_name = "Seismic Zone"

        return jsonify({
            "predicted_magnitude": round(float(magnitude), 2),
            "risk_level": risk_level,
            "nearest_location": location_name
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/charts/trends', methods=['GET'])
def get_trends():
    if df_lookup is None:
        return jsonify({"error": "Data not available"}), 404
    
    # Extract year from Date
    df_lookup['Year'] = pd.to_datetime(df_lookup['Date'], errors='coerce').dt.year
    trends = df_lookup.groupby('Year').size().tail(20).to_dict() # Last 20 years
    
    return jsonify({
        "labels": [str(int(k)) for k in trends.keys() if not np.isnan(k)],
        "data": [int(v) for k, v in trends.items() if not np.isnan(k)]
    })

if __name__ == '__main__':
    print("Starting Flask server at http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
