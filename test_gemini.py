import requests

def list_gemini_models(api_key):
    url = f"https://generativelanguage.googleapis.com/v1/models?key={api_key}"
    response = requests.get(url)

    if response.status_code == 200:
        models = response.json().get("models", [])
        print("\n✅ Available Gemini Models:\n")
        for model in models:
            print(f"Model ID: {model.get('name')}")
            print(f"Supported Methods: {model.get('supportedGenerationMethods', [])}")
            print("-" * 50)
    else:
        print(f"\n❌ Error: {response.status_code}")
        print(f"Message: {response.text}")

if __name__ == "__main__":
    api_key = input("🔑 Enter your Gemini API key: ").strip()
    list_gemini_models(api_key)
