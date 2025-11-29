from src.data_simulator import IndustrialDataSimulator
from src.data_processing import ingest_data, detect_anomalies, summarize_metrics

# Create simulator with fixed seed for reproducibility
sim = IndustrialDataSimulator(seed=50)

# Get data batches (some may fail with ConnectionError)
batches = sim.get_batch_readings(num_batches=5, batch_duration=30)

print(batches)
# Your implementations handle the flaky data
clean_data = ingest_data(batches, validate=True)

print(clean_data)
anomaly_data = detect_anomalies(clean_data, "vibration", method="rolling", threshold=0.2)
metrics = summarize_metrics(anomaly_data, group_by="sensor")
print(metrics)