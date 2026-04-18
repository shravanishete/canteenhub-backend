
import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from app.core.firebase import init_firebase
from app.routes.auth import router as auth_router
from app.routes.user import router as user_router
from app.routes.meals import router as meals_router

app = FastAPI(
    title="CanteenHub API",
    description="Backend API for CanteenHub app",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# @app.on_event("startup")
# def startup_event():
#     init_firebase()

app.include_router(auth_router,  prefix="/api/auth",  tags=["Auth"])
app.include_router(user_router,  prefix="/api/users", tags=["Users"])
app.include_router(meals_router, prefix="/api/meals", tags=["Meals"])

@app.get("/")
def root():
    return {"message": "CanteenHub API is running"}
