import os
import asyncio

from dotenv import load_dotenv
from agents import Agent, Runner



load_dotenv()  # reads .env into environment variables


# Check that the API key was loaded
try:
    api_key = os.environ["OPENAI_API_KEY"]
    print("Key Properly Loaded!")
except KeyError as e:
    print("ERROR: OPENAI_API_KEY is not set")
    raise


# Two specialist agents
spanish_agent = Agent(
    name="Spanish agent",
    instructions="You only speak Spanish."
)

english_agent = Agent(
    name="English agent",
    instructions="You only speak English."
)


# Triage agent routes the request to the correct specialist
triage_agent = Agent(
    name="Triage agent",
    instructions="Handoff to the appropriate agent based on the language of the request.",
    handoffs=[spanish_agent, english_agent],
)


async def main():

    # Spanish input -> Spanish agent
    result = await Runner.run(
        triage_agent,
        input="Hola, ¿cómo estás?"
    )
    print(result.final_output)

    # English input -> English agent
    result = await Runner.run(
        triage_agent,
        input="Hello, how are you?"
    )
    print(result.final_output)

    # Directly calling Spanish agent with English input
    result = await Runner.run(
        spanish_agent,
        input="Hello, how are you?"
    )
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())