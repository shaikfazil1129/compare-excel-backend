from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.compare import router as compare_router

app = FastAPI(title="Document Comparison Backend")

# CORS for frontend (React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*","http://localhost:5173", "https://excelcomparison.netlify.app/"],  # Later restrict to your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register router
app.include_router(compare_router)


@app.get("/")
def root():
    return {"message": "Backend is running"}
