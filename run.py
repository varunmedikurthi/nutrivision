"""Start NutriVision:  python run.py   then open http://127.0.0.1:8000"""
import uvicorn

if __name__ == "__main__":
    print("NutriVision is starting. Open http://127.0.0.1:8000 in your browser. Press Ctrl+C to stop.")
    uvicorn.run("app.main:create_app", factory=True, host="127.0.0.1", port=8000)
