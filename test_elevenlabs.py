import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    from elevenlabs.client import ElevenLabs
    from elevenlabs import save
except ImportError:
    print("Error: 'elevenlabs' library not installed. Please run: pip install elevenlabs")
    exit(1)

api_key = os.getenv("ELEVENLABS_API_KEY")

if not api_key:
    print("Error: ELEVENLABS_API_KEY not found in environment variables.")
    print("Please add 'ELEVENLABS_API_KEY=your_key_here' to your .env file.")
else:
    try:
        client = ElevenLabs(api_key=api_key)
        
        text = "Hello! This is a test of the Eleven Labs integration."
        print(f"Generating audio for: '{text}'")
        
        # Generate audio
        audio = client.generate(
            text=text,
            voice="Rachel",
            model="eleven_multilingual_v2"
        )
        
        # Save to file
        output_file = "elevenlabs_test.mp3"
        save(audio, output_file)
        print(f"Success! Audio saved to {output_file}")
        
    except Exception as e:
        print(f"An exception occurred: {e}")
