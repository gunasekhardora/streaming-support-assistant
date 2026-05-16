"""Optional OpenTelemetry bootstrap (no-op if env unset or extras missing)."""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager

LOG = logging.getLogger("streaming_support.telemetry")


def setup_otel() -> None:
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
    if not endpoint:
        return
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
    except ImportError:
        LOG.warning("OTEL_EXPORTER_OTLP_ENDPOINT set but opentelemetry extras not installed")
        return

    resource = Resource.create({"service.name": os.environ.get("OTEL_SERVICE_NAME", "streaming-support-api")})
    provider = TracerProvider(resource=resource)
    insecure = os.environ.get("OTEL_EXPORTER_OTLP_INSECURE", "true").lower() in ("1", "true", "yes")
    processor = BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint, insecure=insecure))
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
    LOG.info("OpenTelemetry tracer provider configured for OTLP gRPC endpoint")


@contextmanager
def otel_span(name: str, **attrs: str | int) -> Iterator[None]:
    try:
        from opentelemetry import trace
    except ImportError:
        yield
        return
    try:
        tracer = trace.get_tracer("streaming_support")
        with tracer.start_as_current_span(name) as span:
            for k, v in attrs.items():
                span.set_attribute(str(k), v)
            yield
    except Exception:
        # OpenTelemetry is optional; tracing errors must not break the request.
        yield
