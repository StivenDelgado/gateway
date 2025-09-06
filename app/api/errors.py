from __future__ import annotations

import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from ..utils.error_mapper import map_exception


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(Exception)
    async def generic_exc_handler(request: Request, exc: Exception):
        status, body = map_exception(exc)
        body["error"]["requestId"] = getattr(request.state, "request_id", "")
        logging.getLogger(__name__).error("request failed", extra={
            "method": request.method,
            "path": request.url.path,
            "status": status,
            "request_id": getattr(request.state, "request_id", ""),
        })
        return JSONResponse(status_code=status, content=body)

