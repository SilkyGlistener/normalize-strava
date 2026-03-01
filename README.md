# NORMALIZE STRAVA

#### Video Demo: <https://youtu.be/QBD7y7h52cU?si=07kSALCAotHHdE6C>

# Normalize Strava

Python tool that calculates key cycling metrics and updates the description of your latest Strava activity.

## Metrics
- Average Power
- Normalized Power (30s rolling, 4th power method)
- Average Heart Rate
- Max Heart Rate

## Usage

Local FIT file:
```bash
python normalizestrava.py ride.fit
```

Auto-update latest Strava activity:
```bash
python normalizestrava.py
```

## Requirements
Python 3, fitparse, pandas, requests

Environment variables:
STRAVA_CLIENT_ID  
STRAVA_CLIENT_SECRET  
STRAVA_REFRESH_TOKEN

