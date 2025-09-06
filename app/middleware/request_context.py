from __future__ import annotations

from opentelemetry import trace
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # traceparent
        span = trace.get_current_span()
        sc = span.get_span_context()
        if sc and sc.trace_id != 0:
            trace_id = format(sc.trace_id, '032x')
            span_id = format(sc.span_id, '016x')
            flags = '01' if sc.trace_flags.sampled else '00'
            request.state.traceparent = f"00-{trace_id}-{span_id}-{flags}"
        response = await call_next(request)
        return response

