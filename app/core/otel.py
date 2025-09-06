from __future__ import annotations

import logging
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from .config import get_settings


def setup_otel(app) -> None:
    settings = get_settings()
    if not settings.OTLP_ENDPOINT:
        logging.getLogger(__name__).info("OTel disabled: OTLP_ENDPOINT not set")
        return
    resource = Resource.create({"service.name": "api-gateway"})
    tp = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=settings.OTLP_ENDPOINT)
    tp.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(tp)
    FastAPIInstrumentor.instrument_app(app)

