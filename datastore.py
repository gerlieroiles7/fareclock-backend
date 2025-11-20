# datastore.py
from google.cloud import datastore

# Initialize the Datastore client with your GCP project ID
client = datastore.Client(project="fc-itw-gerlie")
