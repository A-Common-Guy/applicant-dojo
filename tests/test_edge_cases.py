import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_processing import ingest_data, detect_anomalies, summarize_metrics

class TestEdgeCases:
    """
    Comprehensive tests for data processing pipeline.
    Demonstrates anomaly detection, data quality handling, and metric summarization.
    """

    def _generate_sine_wave(self, n_points=100, period=20):
        x = np.linspace(0, n_points, n_points)
        return np.sin(x * 2 * np.pi / period)

    def test_anomaly_detection_zscore_spike(self):
        """Test that Z-score method detects clear spikes."""
        # Generate stable data
        n_points = 100
        values = np.random.normal(100, 1, n_points)
        
        # Inject anomalies
        values[50] = 150  # Massive spike (+50 sigma)
        values[75] = 50   # Massive drop (-50 sigma)
        
        df = pd.DataFrame({
            "timestamp": [datetime.now() + timedelta(minutes=i) for i in range(n_points)],
            "sensor": ["pressure"] * n_points,
            "value": values,
            "unit": ["kPa"] * n_points,
            "quality": ["GOOD"] * n_points,
        })
        
        # Process
        clean_data = ingest_data([df], validate=True)
        # Use a high threshold to ensure only our massive spikes are caught
        anomalies = detect_anomalies(clean_data, "pressure", method="zscore", threshold=5.0)
        
        assert anomalies.loc[50, "is_anomaly"] == True
        assert anomalies.loc[75, "is_anomaly"] == True
        assert anomalies["is_anomaly"].sum() == 2

    def test_anomaly_detection_iqr_outlier(self):
        """Test that IQR method detects outliers in non-normal data."""
        # Generate bimodal data or just uniform data where z-score might struggle, 
        # but simple outliers are clear.
        values = np.concatenate([np.random.normal(0, 1, 50), np.random.normal(10, 1, 50)])
        # Inject outlier
        values[25] = 100 # Far out
        
        df = pd.DataFrame({
            "timestamp": [datetime.now() + timedelta(minutes=i) for i in range(100)],
            "sensor": ["vibration"] * 100,
            "value": values,
            "unit": ["mm/s"] * 100,
            "quality": ["GOOD"] * 100,
        })
        
        clean_data = ingest_data([df], validate=True)
        anomalies = detect_anomalies(clean_data, "vibration", method="iqr", threshold=1.5)
        
        assert anomalies.loc[25, "is_anomaly"] == True

    def test_summarize_metrics_time_window(self):
        """Test summarization with time grouping."""
        # Create 2 hours of data
        start_time = datetime(2024, 1, 1, 12, 0, 0)
        n_points = 120 # 1 per minute = 2 hours
        
        timestamps = [start_time + timedelta(minutes=i) for i in range(n_points)]
        values = [10.0] * 60 + [20.0] * 60 # First hour 10, second hour 20
        
        df = pd.DataFrame({
            "timestamp": timestamps,
            "sensor": ["flow_rate"] * n_points,
            "value": values,
            "unit": ["L/min"] * n_points,
            "quality": ["GOOD"] * n_points,
        })
        
        clean_data = ingest_data([df], validate=True)
        
        # Summarize by 1 hour
        metrics = summarize_metrics(clean_data, group_by="sensor", time_window="1h")
        
        # Keys should be like "flow_rate_2024-01-01 12:00:00" and "flow_rate_2024-01-01 13:00:00"
        keys = sorted(list(metrics.keys()))
        assert len(keys) == 2
        
        # First hour
        assert metrics[keys[0]]["mean"] == 10.0
        assert metrics[keys[0]]["count"] == 60
        
        # Second hour
        assert metrics[keys[1]]["mean"] == 20.0
        assert metrics[keys[1]]["count"] == 60

    def test_ingest_drops_nulls(self):
        """
        Test that ingestion drops rows with null values when validate=True.
        """
        df = pd.DataFrame({
            "timestamp": [datetime.now()],
            "sensor": ["temperature"],
            "value": [np.nan],
            "unit": ["°C"],
            "quality": ["BAD"],
        })
        
        # ingest_data calls validate_data which drops NaNs in 'value'
        # If the dataframe becomes empty, it raises a ValueError "data is empty after validation"
        # We expect this ValueError here because we only passed one bad row.
        with pytest.raises(ValueError, match="data is empty after validation"):
            ingest_data([df], validate=True)

    def test_ingest_removes_negative_vibration(self):
        """
        Test that negative vibration readings are filtered out (physically impossible in this model).
        """
        df = pd.DataFrame({
            "timestamp": [datetime.now()],
            "sensor": ["vibration"],
            "value": [-0.5],
            "unit": ["mm/s"],
            "quality": ["GOOD"],
        })
        
        # Similar to above, if we filter the only row, we get an empty dataframe error
        with pytest.raises(ValueError, match="data is empty after validation"):
            ingest_data([df], validate=True)

    def test_summarize_metrics_anomaly_rate(self):
        """Test that anomalies are correctly counted in summary metrics."""
        df = pd.DataFrame({
            "timestamp": [datetime.now() + timedelta(seconds=i) for i in range(10)],
            "sensor": ["temperature"] * 10,
            "value": [10.0] * 9 + [100.0], # 1 anomaly in 10
            "unit": ["°C"] * 10,
            "quality": ["GOOD"] * 10,
        })
        
        clean_data = ingest_data([df], validate=True)
        anomalies = detect_anomalies(clean_data, "temperature", method="zscore", threshold=2.0)
        
        metrics = summarize_metrics(anomalies, group_by="sensor")
        
        assert metrics["temperature"]["anomaly_rate"] == 10.0 # 1/10 * 100
        assert metrics["temperature"]["count"] == 10
