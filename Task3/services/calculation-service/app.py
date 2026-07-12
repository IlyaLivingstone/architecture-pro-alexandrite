import os
import random
import time

from flask import Flask, jsonify
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

OTEL_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://simplest-collector:4317")

resource = Resource.create({"service.name": "calculation-service"})
provider = TracerProvider(resource=resource)
provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint=OTEL_ENDPOINT, insecure=True))
)
trace.set_tracer_provider(provider)

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)

tracer = trace.get_tracer(__name__)


@app.route("/", methods=["GET"])
def calculate_price():
    with tracer.start_as_current_span("calculate-3d-price") as span:
        polygons = random.randint(10000, 500000)
        span.set_attribute("model.polygons", polygons)
        # Имитация CPU-bound расчёта стоимости по 3D-модели
        time.sleep(min(polygons / 200000, 2))
        price = round(polygons * 0.015, 2)
        span.set_attribute("order.price", price)
        return jsonify({"polygons": polygons, "price_rub": price})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
