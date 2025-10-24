## API Reference

Base URL: `http://localhost:8000`

### POST /drivers
Create a driver.
Body: `{ "name": string, "base_premium": number }`
Response: `DriverOut`

### GET /drivers/{driver_id}
Fetch driver.
Response: `DriverOut`

### POST /events
Ingest a telematics event.
Body: `EventIn`
Response: `EventOut`

### GET /drivers/{driver_id}/events?limit=100
List recent events.
Response: `EventOut[]`

### GET /drivers/{driver_id}/score?lookback_days=30
Compute and persist risk score from recent events.
Response: `ScoreOut`

### GET /drivers/{driver_id}/premium
Compute and persist current premium using stored risk score.
Response: `PremiumOut`

### GET /drivers/{driver_id}/timeseries?hours=24&bucket_minutes=60
Aggregated telemetry and estimated score/premium per time bucket.
Response: `TimeseriesOut`


