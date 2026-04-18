# Profile Intelligence Service

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![MongoDB](https://img.shields.io/badge/MongoDB-%234ea94b.svg?style=for-the-badge&logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![Vercel](https://img.shields.io/badge/vercel-%23000000.svg?style=for-the-badge&logo=vercel&logoColor=white)](https://vercel.com/)

A premium Profile Intelligence Service built for the HNG Stage 1 Backend Task. This service aggregates data from multiple external APIs to create enriched user profiles, persists them in a MongoDB database, and provides a clean RESTful interface for management.

## 🚀 Live Demo
The API is live and accessible at: **[https://hng-stage-one-api.vercel.app](https://hng-stage-one-api.vercel.app)**

---

## ✨ Features
- **Multi-API Integration**: Aggregates data from Genderize, Agify, and Nationalize APIs.
- **Data Enrichment**: Automatically classifies age groups and determines origin probability.
- **Idempotency**: Intelligently handles duplicate submissions by returning existing records.
- **Structured Retrieval**: Supports advanced filtering by gender, country, and age group.
- **UUID v7**: Uses the latest UUID v7 standard for time-sortable unique identifiers.
- **UTC Compliance**: All timestamps are stored and returned in UTC ISO 8601 format.

---

## 🛠️ Tech Stack
- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Python)
- **Database**: [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
- **Deployment**: [Vercel](https://vercel.com/)
- **Concurrency**: `ThreadPoolExecutor` for parallelizing external API calls.

---

## 📖 API Documentation

### 1. Create Enriched Profile
Enriches a name with external data and persists it.

- **Endpoint**: `POST /api/profiles`
- **Request Body**:
  ```json
  { "name": "ella" }
  ```
- **Success Response (201)**:
  ```json
  {
    "status": "success",
    "data": {
      "id": "018e69d3-7d4a-7191-9c2a-1f0a8e5b6d12",
      "name": "ella",
      "gender": "female",
      "gender_probability": 0.99,
      "sample_size": 1234,
      "age": 46,
      "age_group": "adult",
      "country_id": "CD",
      "country_probability": 0.85,
      "created_at": "2026-04-18T09:15:00Z"
    }
  }
  ```
- **Idempotency**: If the name already exists, returns the existing profile with a `201 Created` status (as per task requirement) and a descriptive message.

### 2. Get Profile by ID
- **Endpoint**: `GET /api/profiles/{id}`
- **Success Response (200)**: Returns the profile object.

### 3. List & Filter Profiles
- **Endpoint**: `GET /api/profiles`
- **Query Parameters (Optional)**: `gender`, `country_id`, `age_group`
- **Example**: `/api/profiles?gender=male&country_id=NG`
- **Success Response (200)**:
  ```json
  {
    "status": "success",
    "count": 2,
    "data": [ ... ]
  }
  ```

### 4. Delete Profile
- **Endpoint**: `DELETE /api/profiles/{id}`
- **Success Response**: `204 No Content`

---

## 🧯 Error Handling
The service follows a strict error reporting format:
```json
{ "status": "error", "message": "<detailed error message>" }
```

| Status Code | Description |
| :--- | :--- |
| `400` | Bad Request (Missing or empty name) |
| `404` | Not Found (Profile does not exist) |
| `422` | Unprocessable Entity (Invalid input types) |
| `502` | Bad Gateway (Upstream API failure or invalid data) |

---

## ⚙️ Local Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/basii199/odunna.git
   cd odunna
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment**:
   Create a `.env` file with the following:
   ```env
   DB_USER=your_user
   DB_PASSWORD=your_password
   DB_URL=your_cluster_url
   APP_NAME=your_app_name
   ```

4. **Run the server**:
   ```bash
   uvicorn api.main:app --reload
   ```

---

## 🔗 External APIs
- [Genderize.io](https://genderize.io/) - Gender prediction from names.
- [Agify.io](https://agify.io/) - Age prediction from names.
- [Nationalize.io](https://nationalize.io/) - Nationality prediction from names.

---
Developed for **HNG Stage 1 (Backend)**.
