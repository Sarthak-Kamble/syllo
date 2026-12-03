from fastapi import FastAPI

app = FastAPI(title="Syllo API")


@app.get("/health")
def health():
    return {"status": "ok"}