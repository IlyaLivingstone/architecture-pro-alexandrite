import os

import requests
from flask import Flask, jsonify
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

CALCULATION_SERVICE_URL = os.getenv("CALCULATION_SERVICE_URL", "http://calculation-service:8080")
OTEL_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://simplest-collector:4317")

resource = Resource.create({"service.name": "order-service"})
provider = TracerProvider(resource=resource)
provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint=OTEL_ENDPOINT, insecure=True))
)
trace.set_tracer_provider(provider)

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()

tracer = trace.get_tracer(__name__)


@app.route("/", methods=["GET"])
def get_order():
    order_id = "ORD-1001"
    with tracer.start_as_current_span("fetch-order-price") as span:
        span.set_attribute("order.id", order_id)
        response = requests.get(f"{CALCULATION_SERVICE_URL}/", timeout=5)
        response.raise_for_status()
        return jsonify(
            {
                "order_id": order_id,
                "status": "PRICE_CALCULATED",
                "calculation": response.json(),
            }
        )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
