import subprocess
import sys
import os
import webbrowser
import time

def deploy():
    print("🚀 Starting Seismic Insight Deployment...")
    
    # 1. Check for dependencies
    print("📦 Checking requirements...")
    try:
        import flask
        import pandas
        import joblib
        import sklearn
    except ImportError as e:
        print(f"❌ Missing dependency: {e.name}. Installing requirements...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

    # 2. Check for model files
    model_file = os.path.join("backend", "best_random_forest_model.pkl")
    if not os.path.exists(model_file):
        # Check parent dir
        if os.path.exists("best_random_forest_model.pkl"):
            print("🚚 Moving model to backend folder...")
            os.rename("best_random_forest_model.pkl", model_file)
        else:
             print("⚠️ Warning: best_random_forest_model.pkl not found in backend/. Ensure it is trained.")

    # 3. Start the Flask server
    print("🌐 Launching Dashboard...")
    # Open browser after a short delay
    url = "http://127.0.0.1:5000"
    
    try:
        # Start server in a separate process
        server_path = os.path.join("backend", "app.py")
        process = subprocess.Popen([sys.executable, server_path])
        
        print(f"✅ Dashboard is running at {url}")
        print("💡 Press Ctrl+C to stop the server.")
        
        # Wait for server to start then open browser
        time.sleep(2)
        webbrowser.open(url)
        
        process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped.")
        process.terminate()

if __name__ == "__main__":
    deploy()
