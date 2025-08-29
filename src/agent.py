import asyncio
from google.adk.agents import LlmAgent
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types

from dotenv import load_dotenv
from google.adk.tools.google_api_tool import CalendarToolset
from helpers import get_auth_request_function_call, get_auth_config
from callback_server import start_callback_server, stop_callback_server
import webbrowser
import os
import logging


# Color constants for conversation headers
class Colors:
    BLUE = "\033[94m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    END = "\033[0m"


load_dotenv()


logging.basicConfig(
    level=logging.ERROR, format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)


calendar_tool_set = CalendarToolset(
    client_id=os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
)


session_service = InMemorySessionService()
agent = LlmAgent(
    name="assitant_agent",
    model="gemini-2.5-flash",
    description="A simple agent that acts as personal assistant",
    instruction="You are a helpful assistant.",
    tools=[calendar_tool_set],
)

# Create runner with session service
runner = Runner(agent=agent, app_name="demo", session_service=session_service)

auth_request_function_call_id, auth_config = None, None


async def handle_authentication(final_event) -> types.Content:
    """Handle OAuth authentication flow for agent tools"""
    auth_request_function_call = get_auth_request_function_call(final_event)

    if not auth_request_function_call:
        return None

    if not auth_request_function_call.id:
        raise ValueError(
            f"Cannot get function call id from function call: {auth_request_function_call}"
        )

    print("Authentication required...")
    auth_config = get_auth_config(auth_request_function_call)

    if (
        not auth_config
        or not auth_config.exchanged_auth_credential
        or not auth_config.exchanged_auth_credential.oauth2
    ):
        raise ValueError("Authentication configuration error")

    base_auth_uri = auth_config.exchanged_auth_credential.oauth2.auth_uri
    redirect_uri = "http://localhost:8000/oauth_callback"  # adjust according to your registered callback

    callback_server = start_callback_server()
    auth_request_uri = base_auth_uri + f"&redirect_uri={redirect_uri}"

    try:
        print(f"Opening browser: {auth_request_uri}")
        webbrowser.open(auth_request_uri)

        print("⏳ Waiting for OAuth callback...")
        auth_response_uri = callback_server.wait_for_callback(timeout=300)

        if not auth_response_uri:
            raise ValueError("Authentication timed out.")

        print("✅ Authorization received!")

        # Update auth config
        auth_config.exchanged_auth_credential.oauth2.auth_response_uri = (
            auth_response_uri
        )
        auth_config.exchanged_auth_credential.oauth2.redirect_uri = redirect_uri

        # Prepare auth response
        return types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=types.FunctionResponse(
                        id=auth_request_function_call.id,
                        name="adk_request_credential",
                        response=auth_config.model_dump(),
                    )
                )
            ],
        )

    finally:
        stop_callback_server()


async def chat(user_id: str, message: str):
    """Enhanced chat function with OAuth handling"""
    session_id = f"session_{user_id}"

    # Create or get session
    session = await session_service.get_session(
        app_name="demo", user_id=user_id, session_id=session_id
    )
    if not session:
        session = await session_service.create_session(
            app_name="demo",
            user_id=user_id,
            session_id=session_id,
            state={"conversation_history": []},
        )

    # Initial user message
    current_message = types.Content(role="user", parts=[types.Part(text=message)])

    # Keep processing until we get a final response
    while True:
        print("\nRunning agent...")
        events_async = runner.run_async(
            session_id=session_id, user_id=user_id, new_message=current_message
        )

        final_event = None
        async for event in events_async:
            if event.is_final_response():
                final_event = event
                break

        if not final_event:
            return "No response from agent"

        # Handle different types of final responses
        if (
            final_event.content
            and final_event.content.parts
            and final_event.content.parts[0].text
        ):
            # Regular text response - we're done
            return final_event.content.parts[0].text

        elif (
            final_event.actions
            and final_event.actions.skip_summarization
            and final_event.get_function_responses()
        ):
            # Tool result - we're done
            response_data = final_event.get_function_responses()[0].response
            return f"Tool result: {response_data}"

        elif (
            hasattr(final_event, "long_running_tool_ids")
            and final_event.long_running_tool_ids
        ):
            # Authentication required - trigger auth flow and invoke model again
            try:
                auth_response = await handle_authentication(final_event)
                if auth_response is None:
                    continue
                current_message = auth_response
            except ValueError as e:
                return str(e)

        else:
            # Other final response type
            return "Agent completed with non-textual response"


if __name__ == "__main__":

    async def main():
        user_id = "test_user"
        print("Personal Assistant Agent")
        print("Type 'quit' or 'exit' to stop")

        while True:
            try:
                user_input = input(
                    f"\n{Colors.CYAN}{Colors.BOLD}You:{Colors.END} "
                ).strip()

                if user_input.lower() in ["quit", "exit"]:
                    print("Goodbye!")
                    break

                if not user_input:
                    continue

                response = await chat(user_id, user_input)
                print(f"{Colors.GREEN}{Colors.BOLD}Assistant:{Colors.END} {response}")

            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")

    asyncio.run(main())
