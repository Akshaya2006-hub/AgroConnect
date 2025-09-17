import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from pydantic import BaseModel, Field
from typing import List, Optional

# --- Database Connection ---
# The DATABASE_URL is passed from docker-compose.yml
DATABASE_URL = os.getenv("DATABASE_URL", "mongodb://localhost:27017/")
client = MongoClient(DATABASE_URL)
db = client["agrowconnect_db"]
missions_collection = db["missions"]

# --- Pydantic Models (Data Validation) ---
# [cite_start]This defines the structure of a mission based on your plan [cite: 171-178]
class Mission(BaseModel):
    mission_id: str = Field(..., alias="_id")
    status: str
    crop: str
    quantity: int
    price_per_kg: float
    delivery_date: str

class MissionCreate(BaseModel):
    mission_id: str
    status: str = "pending"
    crop: str
    quantity: int
    price_per_kg: float
    delivery_date: str

# --- FastAPI App Initialization ---
app = FastAPI()

# CORS Middleware for allowing frontend access
origins = ["*"] # For development, allow all.
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- API Endpoints ---
@app.get("/")
def read_root():
    return {"message": "Welcome to the AgrowConnect API"}

# GET all missions (for the Farmer's App)
@app.get("/missions", response_model=List[Mission])
def get_all_missions():
    missions = list(missions_collection.find())
    return missions

# POST a new mission (for the Government/Buyer Dashboard)
@app.post("/missions", response_model=Mission)
def create_mission(mission: MissionCreate):
    mission_dict = mission.dict()
    # MongoDB uses _id as the primary key
    mission_dict["_id"] = mission_dict.pop("mission_id")
    
    if missions_collection.find_one({"_id": mission_dict["_id"]}):
        raise HTTPException(status_code=400, detail="Mission with this ID already exists")
    
    missions_collection.insert_one(mission_dict)
    created_mission = missions_collection.find_one({"_id": mission_dict["_id"]})
    return created_mission

# POST to accept a mission (Blockchain Interaction)
@app.post("/accept_mission/{mission_id}")
def accept_mission(mission_id: str):
    # Step 1: Find the mission in our database
    mission = missions_collection.find_one({"_id": mission_id})
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    # Step 2: (PLACEHOLDER) Interact with the blockchain
    # Here you would use web3.py to call your smart contract's `createMission` function
    print(f"Blockchain call for mission {mission_id} would happen here.")
    mock_tx_hash = "0x" + os.urandom(32).hex() # Generate a fake transaction hash

    # Step 3: Update the mission status in our database
    missions_collection.update_one({"_id": mission_id}, {"$set": {"status": "accepted"}})

    return {"status": "success", "transaction_hash": mock_tx_hash}