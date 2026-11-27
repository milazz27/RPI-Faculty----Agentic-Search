import os
import asyncio

from dotenv import load_dotenv
from agents import Agent, Runner

print("STARTING SCRIPT")

load_dotenv()  # reads .env into environment variables


# Check that the API key was loaded
try:
    api_key = os.environ["PERSONAL_KEY"]
    print("Key Properly Loaded!")
except KeyError as e:
    print("ERROR: PERSONAL_KEY is not set")
    raise


# Two specialist agents
serbian_agent = Agent(
    name="Serbian agent",
    instructions="You only speak Serbian."
)

english_agent = Agent(
    name="English agent",
    instructions="You only speak English."
)


# Triage agent routes the request to the correct specialist
triage_agent = Agent(
    name="Triage agent",
    instructions="Handoff to the appropriate agent based on the language of the request.",
    handoffs=[serbian_agent, english_agent],
)


async def main():

    # English input -> English agent
    result = await Runner.run(
        triage_agent,
        input="Hello, how are you?"
    )
    print(result.final_output)

    # Directly calling Spanish agent with English input
    result = await Runner.run(
        serbian_agent,
        input="Hello, how are you?"
    )
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
