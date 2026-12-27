"""EEIP API (constitution §5/§6). CORS open for the Vite dev server."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.company import router as company_router

app = FastAPI(title="EEIP", description="Explainable Equity Intelligence Platform")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["GET"], allow_headers=["*"])
app.include_router(company_router)


@app.get("/health")
def health():
    return {"status": "ok", "universe": "NIFTY500"}
