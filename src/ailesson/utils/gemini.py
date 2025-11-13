import dotenv
from google import genai

dotenv.load_dotenv()

gemini_client = genai.Client()
