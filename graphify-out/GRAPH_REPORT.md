# Graph Report - FYP  (2026-11-28)

## Corpus Check
- Corpus is ~16,942 words - fits in a single context window. You may not need a graph.

## Summary
- 255 nodes · 464 edges · 17 communities (10 shown, 7 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 21 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Edge Gateway & Ingestion Server
- ML Classifier & Feature Engineering
- Computer Vision & Pretrained Inference
- Deforestation & Remote Sensing
- Fusion Engine & Risk Rules
- Project Documentation & Specifications
- Subsystem 6
- Subsystem 7
- Subsystem 8
- Subsystem 9
- Subsystem 10
- Subsystem 11

## God Nodes (most connected - your core abstractions)
1. `VisionFireClassifier` - 16 edges
2. `WeatherRiskService` - 12 edges
3. `MultiModalFusionEngine` - 11 edges
4. `SensorFireClassifier` - 11 edges
5. `fetchDashboardData()` - 10 edges
6. `GatewayVisionService` - 9 edges
7. `TestWeatherAndFusionEngine` - 9 edges
8. `useDemoFallback()` - 8 edges
9. `ingest_sensor_telemetry()` - 8 edges
10. `classify_image()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `get_sensor_classifier()` --uses--> `SensorFireClassifier`  [INFERRED]
  apps/edge-gateway/ingest/server.py → packages/ml-classifier/predict.py
- `GatewayFusionManager` --uses--> `MultiModalFusionEngine`  [INFERRED]
  apps/edge-gateway/fusion/fusion_manager.py → packages/fusion-engine/fusion.py
- `TestWeatherAndFusionEngine` --uses--> `WeatherRiskService`  [INFERRED]
  packages/fusion-engine/tests/test_fusion.py → apps/edge-gateway/fusion/weather_service.py
- `GatewayVisionService` --uses--> `VisionFireClassifier`  [INFERRED]
  apps/edge-gateway/inference/vision_service.py → packages/cv-inference/infer.py
- `TestVisionInference` --uses--> `GatewayVisionService`  [INFERRED]
  packages/cv-inference/tests/test_vision.py → apps/edge-gateway/inference/vision_service.py

## Import Cycles
- None detected.

## Communities (17 total, 7 thin omitted)

### Community 0 - "Edge Gateway & Ingestion Server"
Cohesion: 0.08
Nodes (38): Edge Gateway Fusion Manager. Orchestrates live telemetry from IoT Sensor Nodes,…, Meteorological Threat & Weather API Service. Fetches ambient meteorological…, Edge Gateway Vision Service. Consumes camera frames (JPEG bytes or numpy frames…, Unit and Integration tests for Edge Gateway Ingest Service (Phase 4)., argparse, dotenv, fastapi_testclient, io (+30 more)

### Community 1 - "ML Classifier & Feature Engineering"
Cohesion: 0.07
Nodes (42): get_gateway_fusion_manager(), IngestCameraResponse, IngestSensorResponse, PowerData, Pydantic data schemas for Edge Gateway Ingest API., SensorTelemetryPayload, TelemetryData, append_sensor_log() (+34 more)

### Community 2 - "Computer Vision & Pretrained Inference"
Cohesion: 0.11
Nodes (26): joblib, numpy, os, main(), Inference module for Sensor Risk Classifier. Provides an easy-to-use prediction…, Wrapper for loading the trained sensor classification model and performing…, SensorFireClassifier, engineer_sensor_features() (+18 more)

### Community 3 - "Deforestation & Remote Sensing"
Cohesion: 0.10
Nodes (19): GatewayVisionService, Any, Image, Path, Manages vision inference on the edge gateway with frame throttling, caching,…, Processes an incoming frame from ESP32-CAM or gateway storage. If called more…, Returns the latest vision risk score [0.0, 1.0] for the fusion engine., classify_image() (+11 more)

### Community 4 - "Fusion Engine & Risk Rules"
Cohesion: 0.09
Nodes (17): GatewayFusionManager, Coordinates multi-modal inputs on the edge gateway for real-time risk…, get_weather_risk(), Any, Convenience functional access., Service for querying ambient weather and calculating meteorological wildfire…, Calculates a continuous normalized meteorological risk score [0.0, 1.0] based…, Fetches current weather for the specified or default coordinates. Uses cached… (+9 more)

### Community 5 - "Project Documentation & Specifications"
Cohesion: 0.35
Nodes (12): demoHistory, fetchDashboardData(), generateDemoData(), getApiUrl(), setConnectionStatus(), setupSettingsModal(), simulateTelemetry(), updateChart() (+4 more)

### Community 6 - "Subsystem 6"
Cohesion: 0.19
Nodes (8): Any, Gathers live weather and satellite deforestation risk, combines them with…, DeforestationLookupService, get_deforestation_risk(), Any, Convenience function to get deforestation risk score for a GPS coordinate., Service for querying deforestation risk and NDVI for given GPS coordinates., Finds the closest grid cell in the cached risk layer to the specified GPS…

### Community 7 - "Subsystem 7"
Cohesion: 0.25
Nodes (7): graphify_analyze, graphify_build, graphify_cluster, graphify_detect, graphify_export, graphify_extract, graphify_report

### Community 9 - "Subsystem 9"
Cohesion: 0.40
Nodes (4): Any, DataFrame, Predicts risk tier for a DataFrame of readings., Predicts the risk tier for a single sensor telemetry reading. Returns: Dict…

### Community 10 - "Subsystem 10"
Cohesion: 0.40
Nodes (4): builds, name, routes, version

## Knowledge Gaps
- **7 isolated node(s):** `demoHistory`, `version`, `cleanUrls`, `version`, `name` (+2 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 113 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `VisionFireClassifier` connect `Deforestation & Remote Sensing` to `Edge Gateway & Ingestion Server`?**
  _High betweenness centrality (0.088) - this node is a cross-community bridge._
- **Why does `GatewayVisionService` connect `Deforestation & Remote Sensing` to `Edge Gateway & Ingestion Server`, `ML Classifier & Feature Engineering`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Why does `SensorFireClassifier` connect `Computer Vision & Pretrained Inference` to `ML Classifier & Feature Engineering`, `Subsystem 9`?**
  _High betweenness centrality (0.066) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `VisionFireClassifier` (e.g. with `GatewayVisionService` and `.__init__()`) actually correct?**
  _`VisionFireClassifier` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 4 inferred relationships involving `WeatherRiskService` (e.g. with `GatewayFusionManager` and `TestWeatherAndFusionEngine`) actually correct?**
  _`WeatherRiskService` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Are the 3 inferred relationships involving `MultiModalFusionEngine` (e.g. with `GatewayFusionManager` and `.__init__()`) actually correct?**
  _`MultiModalFusionEngine` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 2 inferred relationships involving `SensorFireClassifier` (e.g. with `get_sensor_classifier()` and `TestSensorFireClassifier`) actually correct?**
  _`SensorFireClassifier` has 2 INFERRED edges - model-reasoned connections that need verification._