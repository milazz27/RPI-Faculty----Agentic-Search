import os
from openai import OpenAI
from dotenv import load_dotenv

export 
load_dotenv()  # reads .env into environment variables

api_key = os.environ["OPENAI_API_KEY"]  # raises KeyError if missing
