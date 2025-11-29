# Implementation Notes

**Candidate Name:** Giuseppe Festa
**Date:** 2025-11-29
**Time Spent:** 2 hours

---

## 📝 Summary

Implemented a robust data processing pipeline for industrial sensor data. The solution handles ingestion with strict validation, detects anomalies using configurable statistical methods (Z-score, IQR, Rolling), and generates comprehensive summary metrics. The architecture separates "structural" cleaning (deduplication, sorting) from "analytical" cleaning (ignoring bad quality data), ensuring raw data is preserved where appropriate while metrics remain accurate.

---

## ✅ Completed

- [x] `ingest_data()` - basic functionality
- [x] `ingest_data()` - deduplication
- [x] `ingest_data()` - sorting
- [x] `ingest_data()` - validation (type checks, physical constraints)
- [x] `detect_anomalies()` - zscore method
- [x] `detect_anomalies()` - additional methods (iqr/rolling)
- [x] `detect_anomalies()` - filtering of BAD quality data
- [x] `summarize_metrics()` - basic statistics
- [x] `summarize_metrics()` - quality metrics and anomaly rates
- [x] `summarize_metrics()` - time windowing support
- [x] Additional tests (edge cases, empty batches, full pipeline)

---

## 🤔 Assumptions & Design Decisions

### Data Ingestion
- **Physical Constraints:** Assumed negative readings for `pressure`, `flow_rate`, and `vibration` are physical impossibilities indicating sensor failure. These are strictly dropped during validation.
- **Quality Flags:** Decided to **keep** rows with `quality="BAD"` during ingestion to maintain a complete record of sensor activity (including failures). However, these are explicitly filtered out inside `detect_anomalies` to prevent skewing statistical baselines.
- **Duplicates:** Defined strictly as exact matches on `(timestamp, sensor, value)`.


### Anomaly Detection
- **Data Scope:** Logic explicitly excludes data with `quality="BAD"`. 'UNCERTAIN' data is included as it represents valid candidates for anomaly detection.
- **Edge Cases:**
  - **Constant Values:** If standard deviation is 0 (constant signal), Z-scores are forced to 0 to avoid division by zero.
  - **Small Datasets:** For the rolling method, if data points < window size (5), the window adapts to the available data length to ensure a result is produced.
- **Update Strategy:** Used `df.update()` to merge anomaly results back into the original dataset, followed by explicit type casting to ensure boolean columns (`is_anomaly`) retain their correct type.

### Metrics Summarization
- **Architecture:** Extracted `calculate_group_metrics` as a standalone helper function. This reduces code duplication between the standard grouping and time-windowed grouping logic.
- **Time Window Output:** Since the required return signature is `Dict[str, Dict]`, time-windowed results are flattened into keys formatted as `"{sensor_name}_{timestamp_string}"`.
- **Metric Calculation:** 'count' reflects the total rows (including BAD quality), while statistical metrics (mean, std) are calculated on valid numeric values only.

---

## ⚠️ Known Limitations

### Edge Cases Not Fully Handled
1. **Mixed Timezones:** The code assumes consistent or naive datetimes. Mixing timezones in batches might lead to incorrect sorting or windowing.
2. **Extreme Jitter:** If timestamp jitter is larger than the sampling interval, `sort_values` handles order, but rolling windows might capture points that are temporally close but logically distant if data is sparse.
3. **Sensor insulation:** Currently the detect anomalies catch one sensor so the row or the others are marked as good by default

### Performance Considerations
- **Memory Footprint:** `pd.concat` creates a full copy of the data. `detect_anomalies` creates a copy of the sensor subset. For datasets >10GB, this in-memory approach would need to migrate to Dask or Spark.



---

## 🚀 Next Steps

### Priority 1: Configuration Management
- **What:** Move hardcoded validation rules (e.g., negative value checks) and anomaly parameters (window sizes, thresholds) to a `config.yaml` file.
- **Why:** Allows operators to adjust sensitivity or add new sensor types without redeploying code.

### Priority 2: Streaming Ingestion
- **What:** Refactor `ingest_data` to accept a generator/iterator of DataFrames rather than a list.
- **Why:** Enables processing of infinite streams or files larger than memory in micro-batches.

### Priority 3: Enhanced Logic
- **Rate of Change:** Add a metric/anomaly check for `value_delta / time_delta`. A physical quantity might be valid in range but impossible in *speed* of change (e.g., temperature jumping 50 degrees in 1 second).
- **Sensor Correlation:** Implement multivariate detection (e.g., if `pressure` drops, `flow` *should* drop; if not, flag as anomaly).

---

## ❓ Questions for the Team

- **Validation Flag Scope:** The specific responsibilities of the `validate` flag in `ingest_data` felt slightly ambiguous. I interpreted it as triggering "structural" validation (types, physical limits) while leaving "analytical" validation (quality flags) for the anomaly detection stage. Is this the intended separation of concerns?
---

## 💡 Interesting Challenges

- **Most challenging:** Managing the `pandas` index integrity during the `ingest` -> `detect` -> `merge` cycle. The duplicate index error required a specific fix in `pd.concat`. Not an inherently hard part but it stole 25 minutes of my time


---

## 🔧 Development Environment

- **Python version:** 3.12
- **OS:** Linux
- **Editor/IDE:** VS Code
- **Additional tools:** My cat

---

## 📚 References

- Pandas Documentation: `groupby`, `rolling`, `concat`
- Pytest Documentation: `fixtures`, `raises`

---

## 💭 Final Thoughts

Any additional context you want reviewers to know.

**Thank you for the opportunity!** I look forward to discussing this implementation.
