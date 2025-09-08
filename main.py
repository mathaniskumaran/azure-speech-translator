import os
import requests
import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
import ffmpeg

# Load keys from .env file
load_dotenv()
SPEECH_KEY = os.getenv("SPEECH_KEY")
SPEECH_REGION = os.getenv("SPEECH_REGION")
TRANSLATOR_KEY = os.getenv("TRANSLATOR_KEY")
TRANSLATOR_REGION = os.getenv("TRANSLATOR_REGION")
TRANSLATOR_ENDPOINT = os.getenv("TRANSLATOR_ENDPOINT")


# ---------------------------
# Step 1: Speech to Text (Japanese)
# ---------------------------
def speech_to_text_from_file(file_path, language="ja-JP"):
    speech_config = speechsdk.SpeechConfig(subscription=SPEECH_KEY, region=SPEECH_REGION)
    speech_config.speech_recognition_language = language
    audio_config = speechsdk.audio.AudioConfig(filename=file_path)
    recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)

    print(f"🎥 Transcribing audio from {file_path} ...")
    results = []

    done = False

    def handle_final_result(evt):
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            print("📝", evt.result.text)
            results.append(evt.result.text)

    def stop_cb(evt):
        nonlocal done
        done = True

    recognizer.recognized.connect(handle_final_result)
    recognizer.session_stopped.connect(stop_cb)
    recognizer.canceled.connect(stop_cb)

    recognizer.start_continuous_recognition()
    while not done:
        pass
    recognizer.stop_continuous_recognition()

    return " ".join(results)


# ---------------------------
# Step 2: Translate Japanese → English
# ---------------------------
def translate_text(text, target_language="en"):
    if not text.strip():
        return ""

    url = TRANSLATOR_ENDPOINT + "/translate"
    params = {"api-version": "3.0", "to": target_language}
    headers = {
        "Ocp-Apim-Subscription-Key": TRANSLATOR_KEY,
        "Ocp-Apim-Subscription-Region": TRANSLATOR_REGION,
        "Content-Type": "application/json"
    }
    body = [{"text": text}]
    response = requests.post(url, params=params, headers=headers, json=body)
    response.raise_for_status()
    result = response.json()
    translated = result[0]["translations"][0]["text"]
    return translated


# ---------------------------
# Main Program
# ---------------------------
if __name__ == "__main__":
    # Ask user for video file name
    video_file = input("🎬 Enter your video file name (e.g., myvideo.mp4): ").strip()
    audio_file = "audio.wav"
    source_lang = "ja-JP"   # Japanese
    target_lang = "en"      # English

    # Make result filename based on video
    base_name, _ = os.path.splitext(video_file)
    result_file = f"{base_name}_result.txt"

    # Extract audio from video
    if os.path.exists(video_file):
        print(f"🎬 Extracting audio from {video_file} ...")
        ffmpeg.input(video_file).output(audio_file, ac=1, ar=16000).run(overwrite_output=True)
    else:
        print(f"❌ Video file '{video_file}' not found in folder.")
        exit(1)

    # Transcribe
    original_text = speech_to_text_from_file(audio_file, language=source_lang)

    if original_text:
        print("\n=== Japanese Transcript ===")
        print(original_text)

        # Translate
        translated_text = translate_text(original_text, target_language=target_lang)
        print("\n=== English Translation ===")
        print(translated_text)

        # Save to file
        with open(result_file, "w", encoding="utf-8") as f:
            f.write("=== Japanese Transcript ===\n")
            f.write(original_text + "\n\n")
            f.write("=== English Translation ===\n")
            f.write(translated_text + "\n")

        print(f"\n📄 Results saved to {result_file}")
    else:
        print("⚠️ Nothing transcribed from audio.")
