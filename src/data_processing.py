"""
Core Data Processing Functions for FDSE Challenge

CANDIDATE TASK: Implement the three functions below according to their specifications.

These functions form the core of an industrial data processing pipeline.
You will work with real-world challenges like missing data, connection failures,
and noisy sensor readings.

IMPORTANT NOTES:
- Function signatures (names, parameters, return types) must not be changed
- You may add helper functions in this file or create new modules
- Focus on robustness, error handling, and data quality
- Document your assumptions and trade-offs in NOTES.md
- Aim for production-quality code, not just passing tests
"""

from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np

def ingest_data(
    data_batches: List[pd.DataFrame],
    validate: bool = True,
) -> pd.DataFrame:

    #every exception should be handled and a message should be returned


    #check for empty data_batches
    if not data_batches:
        #return an empty dataframe or raise an exception
        raise ValueError("data_batches is empty")
    
    #check for invalid data structures
    for batch in data_batches:
        if not isinstance(batch, pd.DataFrame):
            raise ValueError("data_batches contains invalid data structures")

    # Check for required columns in each batch
    required_columns = {'timestamp', 'sensor', 'value', 'unit', 'quality'}
    for batch in data_batches:
        if not required_columns.issubset(batch.columns):
            raise ValueError(f"data_batches contains missing columns. Required: {required_columns}")
    #consolidate the data_batches into a single dataframe
    consolidated_data = pd.concat(data_batches, ignore_index=True)
    #sort the data by timestamp
    consolidated_data = consolidated_data.sort_values(by='timestamp')
    #remove duplicates
    #we consider a duplicate if the timestamp, sensor, and value are the same
    consolidated_data = consolidated_data.drop_duplicates(subset=['timestamp', 'sensor', 'value'])

    if validate:
        consolidated_data = validate_data(consolidated_data)


    return consolidated_data


def validate_data(data: pd.DataFrame) -> pd.DataFrame:
    """
    Validates and cleans the data.
    """
    # 1. Type Checks: Ensure 'value' is numeric
    # Coerce non-numeric values to NaN so they can be dropped
    data = data.copy()
    data['value'] = pd.to_numeric(data['value'], errors='coerce')

    # 2. Remove rows with missing essential values
    data = data.dropna(subset=['timestamp', 'sensor', 'value'])

    # 3. Handle quality flags: flag BAD data instead of dropping
    if 'quality' in data.columns:
        # We don't drop anymore, but we ensure we don't rely on BAD data for downstream analysis
        # This filtering will happen in specific functions (like anomaly detection)
        pass

    # 4. Range Checks: Remove physically impossible values
    # Pressure cannot be negative
    data = data[~((data['sensor'] == 'pressure') & (data['value'] < 0))]
    # Flow rate cannot be negative
    data = data[~((data['sensor'] == 'flow_rate') & (data['value'] < 0))]
    # Vibration cannot be negative
    data = data[~((data['sensor'] == 'vibration') & (data['value'] < 0))]
    #check if now data is empty
    if data.empty:
        raise ValueError("data is empty after validation")
    return data


"""
Ingest and consolidate multiple batches of industrial sensor data.

This function must handle real-world data quality issues:
- Missing or null values
- Duplicate readings
- Out-of-order timestamps
- Data from different sensors with different units
- Potentially empty batches

Args:
    data_batches: List of DataFrames, each with columns:
        - timestamp (datetime): When the reading was taken
        - sensor (str): Sensor identifier (e.g., "temperature", "pressure")
        - value (float): Sensor reading (may be NaN)
        - unit (str): Unit of measurement
        - quality (str): Data quality flag ("GOOD", "BAD", "UNCERTAIN")
    validate: If True, perform data validation and cleanup

Returns:
    Consolidated DataFrame with cleaned, deduplicated, and sorted data.
    Should maintain all original columns plus any derived quality metrics.

Raises:
    ValueError: If data_batches is empty or contains invalid data structures

Example:
    >>> batches = simulator.get_batch_readings(num_batches=5)
    >>> clean_data = ingest_data(batches, validate=True)
    >>> print(f"Ingested {len(clean_data)} readings from {len(batches)} batches")

CANDIDATE TODO:
- Implement robust data ingestion
- Handle edge cases (empty batches, all bad quality, etc.)
- Remove duplicates intelligently
- Sort by timestamp
- Consider filtering by quality flags
- Document your data cleaning strategy in NOTES.md
"""
    

def detect_anomalies(
    data: pd.DataFrame,
    sensor_name: str,
    method: str = "zscore",
    threshold: float = 3.0,
) -> pd.DataFrame:
    """
    Detect anomalies in sensor data using statistical methods.
    
    Industrial sensors can produce anomalous readings due to:
    - Equipment malfunctions
    - Environmental changes
    - Sensor calibration drift
    - Communication errors
    
    Args:
        data: DataFrame from ingest_data() containing sensor readings
        sensor_name: Name of the sensor to analyze (e.g., "temperature")
        method: Detection method - "zscore", "iqr", or "rolling"
            - "zscore": Flag values beyond threshold standard deviations from mean
            - "iqr": Flag values beyond threshold * IQR from quartiles
            - "rolling": Flag based on rolling window statistics
        threshold: Sensitivity parameter (interpretation depends on method)
    
    Returns:
        DataFrame with original data plus new columns:
            - is_anomaly (bool): True if reading is anomalous
            - anomaly_score (float): Numeric score indicating severity
            - detection_method (str): Method used for detection
    
    Raises:
        ValueError: If sensor_name not found or method not supported
        ValueError: If insufficient data for the chosen method
    
    Example:
        >>> anomalies = detect_anomalies(clean_data, "temperature", method="zscore", threshold=3.0)
        >>> num_anomalies = anomalies['is_anomaly'].sum()
        >>> print(f"Found {num_anomalies} anomalies in temperature data")
    
    CANDIDATE TODO:
    - Implement at least the "zscore" method (others are optional but valued)
    - Handle missing values appropriately
    - Consider data quality flags in anomaly detection
    - Return meaningful anomaly scores for ranking/prioritization
    - Think about edge cases: what if all data is anomalous? None is?
    - Document your approach and limitations in NOTES.md
    """
    if method not in ["zscore", "iqr", "rolling"]:
        raise ValueError(f"Method {method} not supported. Use 'zscore', 'iqr', or 'rolling'.")

    if sensor_name not in data["sensor"].unique():
        raise ValueError(f"Sensor {sensor_name} not found in data.")

    # Filter data for the specific sensor and ignore BAD quality data
    if "quality" in data.columns:
        sensor_data = data[
            (data["sensor"] == sensor_name) & 
            (data["quality"] != "BAD")
        ].copy()
    else:
        sensor_data = data[data["sensor"] == sensor_name].copy()
    
    if sensor_data.empty:
        # If all data was BAD quality, we might end up here. 
        # It's safer to return data as is (no anomalies detected) or raise error?
        # Let's return early with no anomalies marked
        # We need to return the full dataframe structure though
        result = data.copy()
        if "is_anomaly" not in result.columns:
            result["is_anomaly"] = False
            result["anomaly_score"] = 0.0
            result["detection_method"] = None
        return result

    # Initialize columns
    sensor_data["is_anomaly"] = False
    sensor_data["anomaly_score"] = 0.0
    sensor_data["detection_method"] = method

    values = sensor_data["value"]

    if method == "zscore":
        mean = values.mean()
        std = values.std()
        if std == 0:
            # If std is 0, all values are the same, so no anomalies based on z-score
            z_scores = np.zeros_like(values)
        else:
            z_scores = (values - mean) / std
        
        sensor_data["anomaly_score"] = np.abs(z_scores)
        # Check for edge case where all data is anomalous (e.g. threshold is too low)
        # or none is. The logic holds: if score > threshold, it's an anomaly.
        sensor_data["is_anomaly"] = sensor_data["anomaly_score"] > threshold

    elif method == "iqr":
        Q1 = values.quantile(0.25)
        Q3 = values.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - threshold * IQR
        upper_bound = Q3 + threshold * IQR
        
        # Use distance from bounds as score 
        # For simplicity, we can define score as distance from median normalized by IQR
        # or just binary. Let's stick to a normalized deviation metric.
        # Here, we'll use absolute deviation from median scaled by IQR/1.35 (proxy for std)
        median = values.median()
        if IQR == 0:
             sensor_data["anomaly_score"] = 0.0
        else:
             sensor_data["anomaly_score"] = np.abs(values - median) / (IQR / 1.349)

        sensor_data["is_anomaly"] = (values < lower_bound) | (values > upper_bound)

    elif method == "rolling":
        # Simple rolling mean/std deviation
        # Handle edge case of small dataset vs window size
        window_size = 5  
        if len(values) < window_size:
             # If data is smaller than window, use expanding window or just global stats
             # For robustness, let's fall back to expanding window (min_periods=1 covers this)
            window_size = len(values)-1
            if window_size < 1:
                window_size = 1

        rolling_mean = values.rolling(window=window_size, min_periods=1).mean()
        rolling_std = values.rolling(window=window_size, min_periods=1).std().fillna(0)
        
        # Calculate deviation from rolling mean
        # Avoid division by zero
        deviation = np.abs(values - rolling_mean)
        
        sensor_data["anomaly_score"] = np.where(
            rolling_std > 0,
            deviation / rolling_std,
            0.0
        )
        sensor_data["is_anomaly"] = sensor_data["anomaly_score"] > threshold

    # Merge back with original data
    # We want to return the full dataframe with new columns populated for the selected sensor
    # For other sensors, we'll leave these columns as NaN or False/0
    
    # Create result dataframe from original
    result = data.copy()
    if "is_anomaly" not in result.columns:
        result["is_anomaly"] = False
        result["anomaly_score"] = 0.0
        result["detection_method"] = None

    result.update(sensor_data)
    # Ensure types are correct after update
    result["is_anomaly"] = result["is_anomaly"].astype(bool)
    
    return result


def summarize_metrics(
    data: pd.DataFrame,
    group_by: Optional[str] = "sensor",
    time_window: Optional[str] = None,
) -> Dict[str, Dict[str, float]]:
    """
    Generate summary statistics for industrial sensor data.
    
    Summaries help operators and engineers understand system behavior:
    - Overall sensor performance
    - Data quality metrics
    - Temporal patterns
    - Anomaly rates
    
    Args:
        data: DataFrame from ingest_data() or detect_anomalies()
        group_by: Column to group by (typically "sensor")
        time_window: Optional pandas frequency string for time-based aggregation
            Examples: "1h" (hourly), "15min" (15 minutes), "1d" (daily)
            If None, compute overall statistics without time grouping
    
    Returns:
        Nested dictionary structure:
        {
            "sensor_name": {
                "mean": float,
                "std": float,
                "min": float,
                "max": float,
                "count": int,
                "null_count": int,
                "good_quality_pct": float,
                "anomaly_rate": float,  # if anomaly data available
                # ... additional metrics as appropriate
            },
            ...
        }
        
        If time_window is specified, returns time-indexed groups.
    
    Raises:
        ValueError: If group_by column doesn't exist
        ValueError: If data is empty or invalid
    
    Example:
        >>> metrics = summarize_metrics(anomaly_data, group_by="sensor")
        >>> temp_metrics = metrics["temperature"]
        >>> print(f"Temperature: {temp_metrics['mean']:.1f}°C ± {temp_metrics['std']:.1f}")
        >>> print(f"Data quality: {temp_metrics['good_quality_pct']:.1f}% good readings")
    
    CANDIDATE TODO:
    - Compute essential statistics (mean, std, min, max, count)
    - Calculate data quality metrics (null rate, quality flag distribution)
    - If anomaly detection was run, include anomaly statistics
    - Handle time-based grouping if time_window is provided
    - Consider what metrics are most valuable for industrial monitoring
    - Ensure robust handling of edge cases (all nulls, single value, etc.)
    - Document your metric choices in NOTES.md
    """
    if data.empty:
        raise ValueError("Data is empty")
    
    if group_by not in data.columns:
        raise ValueError(f"Column {group_by} not found in data")

    results = {}

    if time_window:
        # Resample logic
        # We need to group by both the group_by column AND time
        # Typically: data.set_index('timestamp').groupby([group_by, pd.Grouper(freq=time_window)])
        
        if 'timestamp' not in data.columns:
                raise ValueError("Timestamp column required for time window grouping")

        # Ensure timestamp is datetime
        data = data.copy()
        data['timestamp'] = pd.to_datetime(data['timestamp'])
        
        grouped = data.set_index('timestamp').groupby([group_by, pd.Grouper(freq=time_window)])
       
        
        for (group_name, time_idx), group_df in grouped:
            time_str = time_idx.strftime("%Y-%m-%d %H:%M:%S")
            key = f"{group_name}_{time_str}"
            results[key] = calculate_group_metrics(group_df)

    else:
        # Standard grouping
        grouped = data.groupby(group_by)
        for group_name, group_df in grouped:
            results[str(group_name)] = calculate_group_metrics(group_df)

    return results


# Helper to calculate metrics for a given group dataframe
def calculate_group_metrics(df_group: pd.DataFrame) -> Dict[str, float]:
    total_count = len(df_group)
    if total_count == 0:
            return {}

    values = pd.to_numeric(df_group['value'], errors='coerce')
    
    metrics = {
        "mean": float(values.mean()) if not values.isnull().all() else 0.0,
        "std": float(values.std()) if not values.isnull().all() else 0.0,
        "min": float(values.min()) if not values.isnull().all() else 0.0,
        "max": float(values.max()) if not values.isnull().all() else 0.0,
        "count": int(total_count),
        "null_count": int(values.isnull().sum()),
    }

    # Quality metrics
    if "quality" in df_group.columns:
        good_count = (df_group["quality"] == "GOOD").sum()
        metrics["good_quality_pct"] = (good_count / total_count) * 100.0
    else:
        metrics["good_quality_pct"] = 0.0

    # Anomaly metrics
    if "is_anomaly" in df_group.columns:
        anomaly_count = df_group["is_anomaly"].sum()
        metrics["anomaly_rate"] = (anomaly_count / total_count) * 100.0
    else:
        metrics["anomaly_rate"] = 0.0
        
    return metrics

