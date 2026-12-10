"""Observe API responses without collecting sensitive request content."""
from time import perf_counter

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.services.performance_service import PerformanceStore


class PerformanceMiddleware:
    def __init__(self, app: ASGIApp, monitor: PerformanceStore):
        self.app = app
        self.monitor = monitor

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if (scope['type'] != 'http' or not scope['path'].startswith('/api/v1/')
                or scope['path'].rstrip('/') == '/api/v1/analytics/system-performance'):
            return await self.app(scope, receive, send)
        start = perf_counter()
        status = 500

        async def observe_send(message: Message):
            nonlocal status
            if message['type'] == 'http.response.start':
                status = message['status']
            await send(message)

        try:
            await self.app(scope, receive, observe_send)
        finally:
            route = getattr(scope.get('route'), 'path_format', None)
            # Included routers keep their original path in newer FastAPI versions.
            # All application API routers are mounted under this static prefix.
            if isinstance(route, str) and route.startswith('/') and not route.startswith('/api/v1/'):
                route = '/api/v1' + route
            if not isinstance(route, str) or not route.startswith('/api/v1/'):
                route = '/api/v1/[unmatched]'
            method = scope.get('method', 'OTHER')
            if method not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'):
                method = 'OTHER'
            self.monitor.record(method, route, status, (perf_counter() - start) * 1000)
