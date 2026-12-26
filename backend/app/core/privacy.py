"""Keep personal API responses out of browser and shared HTTP caches."""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class PrivateAPIMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/v1/"):
            return await self.app(scope, receive, send)

        async def private_send(message: Message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Cache-Control"] = "private, no-store"
                if "authorization" not in {
                    item.strip().lower() for item in headers.get("Vary", "").split(",")
                }:
                    headers.add_vary_header("Authorization")
            await send(message)

        await self.app(scope, receive, private_send)
