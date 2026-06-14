import uvicorn
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"status": "OK", "message": "Server is reachable from outside"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=54321)
