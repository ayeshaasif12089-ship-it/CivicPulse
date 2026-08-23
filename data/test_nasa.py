import os
import requests
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("NASA_TOKEN")

if not token:
    raise RuntimeError("NASA_TOKEN was not found in .env")

url = "https://appeears.earthdatacloud.nasa.gov/api/login"

response = requests.post(
    url,
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    },
    timeout=30,
)

print("HTTP status:", response.status_code)

if response.ok:
    print("NASA authentication: OK")
else:
    print("NASA authentication failed")
    print(response.text[:500])