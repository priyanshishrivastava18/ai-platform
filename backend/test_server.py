import uvicorn
from app.main import app

if __name__ == "__main__":
    print("Starting server on http://127.0.0.1:5000")
    uvicorn.run(app, host="127.0.0.1", port=5000, log_level="info")
