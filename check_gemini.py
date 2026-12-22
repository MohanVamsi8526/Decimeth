import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=20000)
)

models = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash"
]

for model in models:

    print(f"\nTesting: {model}", flush=True)

    try:
        response = client.models.generate_content(
            model=model,
            contents="Reply with OK."
        )

        print("SUCCESS:", response.text)
        print("WORKING MODEL:", model)
        break

    except Exception as error:
        print("FAILED:", error)

else:
    print("\nNo tested model is currently working.")