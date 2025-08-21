from fastapi import FastAPI
from core.security import setup_cors
from api import routes_uploads, routes_documents
from models.dto import HealthResponse

app = FastAPI(title="SaaS Backend API", version="1.0.0")

# Setup CORS
setup_cors(app)

# Health check
@app.get("/ping", response_model=HealthResponse)
async def health_check():
    return HealthResponse(status="ok")

@app.post("/test")
async def test_route():
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    logger.info("DEBUG: Test route called")
    return {"message": "test works"}

# Include routers
app.include_router(routes_uploads.router, prefix="/uploads", tags=["uploads"])
app.include_router(routes_documents.router, prefix="/documents", tags=["documents"])

@app.get("/")
def read_root():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    from core.config import settings
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.backend_port,
        reload=True
    )