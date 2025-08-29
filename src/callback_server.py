import asyncio
import threading
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
import queue
import logging

# Suppress uvicorn logs to keep console clean
logging.getLogger("uvicorn").setLevel(logging.WARNING)


class CallbackServer:
    def __init__(self, host="localhost", port=8000):
        self.host = host
        self.port = port
        self.app = FastAPI()
        self.server = None
        self.server_thread = None
        self.callback_queue = queue.Queue()
        self.setup_routes()

    def setup_routes(self):
        @self.app.get("/oauth_callback")
        async def oauth_callback(request: Request):
            # Get the full callback URL with query parameters
            callback_url = str(request.url)

            # Store the callback URL for the agent to retrieve
            self.callback_queue.put(callback_url)

            # Return a simple success page
            return HTMLResponse(
                """
            <html>
                <head><title>Authorization Successful</title></head>
                <body>
                    <h1>✅ Authorization Successful!</h1>
                    <p>You can now close this window and return to your terminal.</p>
                </body>
            </html>
            """
            )

    def start_server(self):
        """Start the callback server in a background thread"""
        if self.server_thread and self.server_thread.is_alive():
            return  # Server already running

        def run_server():
            config = uvicorn.Config(
                self.app, host=self.host, port=self.port, log_level="warning"
            )
            self.server = uvicorn.Server(config)

            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            try:
                loop.run_until_complete(self.server.serve())
            except Exception as e:
                print(f"Server error: {e}")
            finally:
                loop.close()

        self.server_thread = threading.Thread(target=run_server, daemon=True)
        self.server_thread.start()

        # Give server a moment to start
        import time

        time.sleep(1)
        print(f"📡 Callback server started at http://{self.host}:{self.port}")

    def stop_server(self):
        """Stop the callback server"""
        if self.server:
            self.server.should_exit = True

        if self.server_thread and self.server_thread.is_alive():
            self.server_thread.join(timeout=2)

        print("📡 Callback server stopped")

    def wait_for_callback(self, timeout=300):
        """Wait for OAuth callback with timeout (default 5 minutes)"""
        try:
            callback_url = self.callback_queue.get(timeout=timeout)
            return callback_url
        except queue.Empty:
            return None

    def get_callback_url(self):
        """Get callback URL immediately if available"""
        try:
            return self.callback_queue.get_nowait()
        except queue.Empty:
            return None


# Global server instance
_callback_server = None


def get_callback_server():
    """Get or create the global callback server instance"""
    global _callback_server
    if _callback_server is None:
        _callback_server = CallbackServer()
    return _callback_server


def start_callback_server():
    """Start the global callback server"""
    server = get_callback_server()
    server.start_server()
    return server


def stop_callback_server():
    """Stop the global callback server"""
    global _callback_server
    if _callback_server:
        _callback_server.stop_server()
        _callback_server = None
