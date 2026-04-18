import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi import status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from uuid6 import uuid7


class ProfileRequest(BaseModel):
    name: str | None = None


load_dotenv()


DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_URL = os.getenv("DB_URL")
APP_NAME = os.getenv("APP_NAME")

uri = f"mongodb+srv://{DB_USER}:{DB_PASSWORD}@{DB_URL}?appName={APP_NAME}"

client = MongoClient(uri, server_api=ServerApi("1"), tlsAllowInvalidCertificates=True)
db = client["new_database"]
collection = db["new_collection"]


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "status": "error",
            "message": "Invalid request payload",
            "details": exc.errors(),
        },
    )


@app.on_event("startup")
async def startup_db_client():
    global client, db, collection
    client = MongoClient(
        uri, server_api=ServerApi("1"), tlsAllowInvalidCertificates=True
    )
    db = client["new_database"]
    collection = db["new_collection"]

    try:
        client.admin.command("ping")
        print("MongoDB connected successfully")
    except Exception as e:
        print(f"MongoDB connection failed: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_db_client():
    global client
    if client:
        client.close()
        print("MongoDB connection closed")


@app.get("/")
async def heath_check():
    return {"status": "success", "message": "Server is up."}


@app.post("/api/profiles")
async def create_profile(payload: ProfileRequest):
    name = payload.name
    if name is None:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"status": "error", "message": "'name' field is required"},
        )

    if any(char.isdigit() for char in name):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "status": "error",
                "message": "'name' field must not contain digits",
            },
        )

    query = {"name": name}

    res = collection.find_one(query, {"_id": 0})
    if res:
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={
                "status": "success",
                "message": "Profile already exists",
                "data": res,
            },
        )
    # Define tasks: (url, transformation_logic)
    tasks = [
        (
            f"https://api.genderize.io?name={name}",
            lambda d: {
                "gender": d.get("gender"),
                "gender_probability": d.get("probability"),
                "sample_size": d.get("count"),
            },
        ),
        (
            f"https://api.agify.io?name={name}",
            lambda d: {"age": d.get("age"), "age_group": get_age_group(d.get("age"))},
        ),
        (
            f"https://api.nationalize.io?name={name}",
            lambda d: {
                "country_id": (
                    d["country"][0]["country_id"] if d.get("country") else None
                ),
                "country_probability": (
                    d["country"][0]["probability"] if d.get("country") else None
                ),
            },
        ),
    ]

    def get_age_group(age):
        if age is None:
            return None
        if age < 13:
            return "child"
        if age < 20:
            return "teenager"
        if age < 60:
            return "adult"
        return "senior"

    def fetch_and_transform(task):
        url, transform = task
        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json()

            return transform(data)
        except Exception as e:
            return {"error": str(e), "url": url}

    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(executor.map(fetch_and_transform, tasks))

    api_data = {k: v for d in results for k, v in d.items()}
    print(api_data)

    # Requirement: Genderize returns gender: null or count: 0 → return 502, do not store
    # Agify returns age: null → return 502, do not store
    # Nationalize returns no country data → return 502, do not store

    if api_data.get("gender") is None or api_data.get("sample_size", 0) < 1:
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={
                "status": "error",
                "message": "Genderize returned an invalid response",
            },
        )
    if api_data.get("age") is None:
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={
                "status": "error",
                "message": "Agify returned an invalid response",
            },
        )
    if api_data.get("country_id") is None:
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={
                "status": "error",
                "message": "Nationalize returned an invalid response",
            },
        )

    data = {
        "id": f"{uuid7()}",
        "name": name,
        **api_data,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        collection.insert_one(data.copy())
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": "error",
                "message": "Failed to create profile",
                "error": e,
            },
        )
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "status": "success",
            "data": data,
        },
    )


@app.get("/api/profiles/{id}")
async def get_user(id: str | None = None):
    query = {"id": id} if id else {}

    res = collection.find_one(query, {"_id": 0})
    if res:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "success",
                "data": res,
            },
        )
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "status": "error",
            "message": "User not found",
        },
    )


@app.get("/api/profiles")
async def get_users(
    gender: str | None = None,
    country_id: str | None = None,
    age_group: str | None = None,
):
    query = {}

    if gender:
        query["gender"] = gender.lower()

    if country_id:
        query["country_id"] = country_id

    if age_group:
        query["age_group"] = age_group

    res = list(collection.find(query, {"_id": 0}))
    if res:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "success",
                "data": res,
            },
        )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "success",
            "message": [],
        },
    )


@app.delete("/api/profiles/{id}")
async def delete_user(id: str):
    query = {"id": id}

    res = collection.delete_one(query)

    if res.deleted_count > 0:
        return JSONResponse(status_code=status.HTTP_204_NO_CONTENT, content={})
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "status": "error",
            "message": "User not found",
        },
    )
