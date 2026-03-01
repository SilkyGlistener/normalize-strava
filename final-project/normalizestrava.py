from fitparse import FitFile
import os
import sys
import pandas as pd
import requests

CLIENT_ID = os.getenv("STRAVA_CLIENT_ID")
CLIENT_SECRET = os.getenv("STRAVA_CLIENT_SECRET")

# === Load refresh token from file, fallback to initial one ===
try:
    with open("refresh_token.txt", "r") as f:
        REFRESH_TOKEN = f.read().strip()
except FileNotFoundError:
    REFRESH_TOKEN = os.getenv("STRAVA_REFRESH_TOKEN")

def main():

    if len(sys.argv) == 2:
        # Local mode

        file_path = sys.argv[1]

        watts_data, hr_data, time_data = fit_to_streams(file_path)

        print(f"Average Watts: {calc_avg_watts(watts_data)}")
        print(f"Normalized Power: {calc_norm_watts(watts_data)}")
        print(f"Average Heart Rate: {calc_avg_hr(hr_data)}bpm")
        print(f"Max Heart Rate: {calc_max_hr(hr_data)}bpm")

    else:
        # Strava auto-update mode
        access_token = get_access_token()
        latest_activity = get_latest_activity(access_token)
        activity_id = latest_activity["id"]

        # Get watts + HR streams from Strava
        watts_data, hr_data = get_strava_streams(activity_id, access_token)

        # Calculate metrics
        avg_watts = calc_avg_watts(watts_data)
        norm_watts = calc_norm_watts(watts_data)
        avg_hr = calc_avg_hr(hr_data)
        max_hr = calc_max_hr(hr_data)

        # Build description
        description = (
            f"{avg_watts}W | {norm_watts}NP | {avg_hr}/{max_hr}bpm"
        )

        # Update activity description
        update_strava_description(activity_id, description, access_token)
        print(f"Updated Strava ride {activity_id} with description:\n{description}")

def get_access_token():

    global REFRESH_TOKEN

    url = "https://www.strava.com/oauth/token"
    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN,
        "grant_type": "refresh_token"
    }
    res = requests.post(url, data=payload)
    res.raise_for_status()
    data = res.json()

    # Save the new refresh token for next run

    REFRESH_TOKEN = data["refresh_token"]

    # Optionally write to a file so next run uses updated token
    with open("refresh_token.txt", "w") as f:
        f.write(REFRESH_TOKEN)

    return data["access_token"]

def get_latest_activity(access_token):
    url = "https://www.strava.com/api/v3/athlete/activities"
    headers = {"Authorization": f"Bearer {access_token}"}
    res = requests.get(url, headers=headers, params={"per_page": 1})
    res.raise_for_status()
    return res.json()[0]

def get_strava_streams(activity_id, access_token):
    url = f"https://www.strava.com/api/v3/activities/{activity_id}/streams"
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {"keys": "watts,heartrate", "key_by_type": "true"}
    res = requests.get(url, headers=headers, params=params)
    res.raise_for_status()
    data = res.json()

    watts_data = data.get("watts", {}).get("data", [])
    hr_data = data.get("heartrate", {}).get("data", [])

    return watts_data, hr_data

def update_strava_description(activity_id, description, access_token):
    url = f"https://www.strava.com/api/v3/activities/{activity_id}"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {"description": description}
    res = requests.put(url, headers=headers, data=payload)
    res.raise_for_status()
    return res.json()

def fit_to_streams(file_path):

    fitfile = FitFile(file_path)

    time_data = []
    watts_data = []
    hr_data = []

    for record in fitfile.get_messages("record"):
        for data in record:
            if data.name == "power":
                watts_data.append(data.value)
            elif data.name == "heart_rate":
                hr_data.append(data.value)
            elif data.name == "timestamp":
                time_data.append(data.value)

    return watts_data, hr_data, time_data

def calc_avg_hr(hr_data):

    total = 0
    count = 0

    for hr in hr_data:
        if hr is not None:
            try:
                total += int(hr)
                count += 1
            except ValueError:
                continue

    if count > 0:
        avg_hr = total / count
        return int(round(avg_hr))

def calc_max_hr(hr_data):

    max_hr = 0

    for hr in hr_data:
        if hr is not None:
            if hr > max_hr:
                max_hr = hr

    return max_hr

def calc_avg_watts(watts_data):

    total = 0
    count = 0

    for watts in watts_data:
        if watts is not None:
            try:
                total += int(watts)
                count += 1
            except ValueError:
                continue

    if count > 0:
        avg_watts = total / count
        return int(round(avg_watts))

def calc_norm_watts(watts_data):

    if not watts_data:
        return 0

    # Convert to pandas Series
    watts_series = pd.Series(watts_data)

    # Step 1: 30-second rolling average
    rolling_avg = watts_series.rolling(window=30, min_periods=30).mean()

    # Step 2: raise to 4th power
    power4 = rolling_avg ** 4

    # Step 3: mean of 4th powers (ignores NaNs at start)
    mean_power4 = power4.mean()

    # Step 4: 4th root
    norm_watts = mean_power4 ** 0.25

    return int(round(norm_watts))

if __name__ == "__main__":
    main()
