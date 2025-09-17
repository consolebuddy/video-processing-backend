from app.main import app
import json, os

with open("openapi.json", "w") as f:
    json.dump(app.openapi(), f, indent=2)
print("openapi.json written")