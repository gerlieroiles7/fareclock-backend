# FareClock Backend

This is the backend service for the **FareClock** web application.  
It provides APIs for managing **workers**, **shifts**, and a **preferred timezone setting**.  

The backend is built with **FastAPI** and deployed on **Google Cloud Run**. It uses **Google Cloud Datastore** as the database.

## Live Demo

You can access the live backend APIs here:  
[https://backend-236649015416.us-central1.run.app](https://backend-236649015416.us-central1.run.app)  

Swagger UI for API documentation:  
[https://backend-236649015416.us-central1.run.app/docs](https://backend-236649015416.us-central1.run.app/docs)

## Features

- CRUD operations for **Workers**
- CRUD operations for **Shifts**
  - Shift duration is automatically calculated
  - Validation: shifts cannot overlap and cannot exceed 12 hours
- Get/Set **preferred timezone**
- Ready for large datasets

## Local Setup

Clone the repository:

```bash
git clone <YOUR_REPO_URL>
cd fareclock-backend


Create a virtual environment and activate it:

python -m venv .venv
# Linux/Mac
source .venv/bin/activate
# Windows
.venv\Scripts\activate


Install dependencies:

pip install -r requirements.txt


Run the server locally:

uvicorn main:app --reload


The API will be available at:
http://127.0.0.1:8000

Swagger docs:
http://127.0.0.1:8000/docs

Deployment to Google Cloud Run

Make sure you have the Google Cloud SDK installed and logged in:

gcloud auth login
gcloud config set project <YOUR_PROJECT_ID>
gcloud config set run/region us-central1


Deploy the backend:

gcloud run deploy backend \
  --source . \
  --region us-central1 \
  --allow-unauthenticated


After deployment, you’ll get a service URL. Use it in your frontend config.js as API_URL.

Environment

Python 3.11+

FastAPI

Google Cloud Datastore

Google Cloud Run

Notes

Ensure CORS is enabled in main.py for your frontend URL:

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://fc-itw-gerlie.web.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


Use the live service URL in your frontend:

export const API_URL = "https://backend-236649015416.us-central1.run.app";

License

This project is for test purposes.