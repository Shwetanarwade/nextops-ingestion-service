"""Sends made-up readings for the 12 plant machines. For practice only, not real data."""

import json
import os
import random
import time
import urllib.request
from datetime import datetime, timezone

URL = os.getenv("INGEST_URL", "http://localhost:8000/api/v1/telemetry/batch")
INTERVAL_SECONDS = 15

# device id: (type, temperature, pressure, flow rate, extra readings)
DEVICES = {
    "COAL-FEEDER-01": ("COAL_FEEDER", 48, 1.0, 245, {"bunker_level_pct": 78, "moisture_pct": 9.5}),
    "FURNACE-01": ("FURNACE", 1180, 0.98, 820, {"flame_temp_c": 1180, "o2_flue_pct": 3.4, "co_emissions_ppm": 42}),
    "BOILER-01": ("BOILER", 542, 175.4, 2050, {"steam_temp_c": 542, "steam_pressure_bar": 175.4, "feedwater_temp_c": 278}),
    "CHIMNEY-01": ("CHIMNEY", 132, 1.0, 145, {"flue_temp_c": 132, "particulate_opacity_pct": 8.2}),
    "STEAM-LINE-01": ("STEAM_LINE", 538, 172, 2040, {}),
    "TURBINE-01": ("TURBINE", 112, 18.2, 3000, {"rotation_speed_rpm": 3000, "casing_vibration_mms": 1.25}),
    "GENERATOR-01": ("GENERATOR", 68, 4.1, 655, {"active_power_mw": 655, "grid_frequency_hz": 50.0}),
    "TRANSFORMER-01": ("TRANSFORMER", 71, 400, 650, {}),
    "CONDENSER-01": ("CONDENSER", 39, 0.08, 1850, {"condensate_temp_c": 39, "vacuum_pressure_kpa": -93.3}),
    "FEEDWATER-01": ("FEEDWATER", 278, 192, 2060, {"feedwater_temp_c": 278}),
    "COOLING-WATER-01": ("COOLING_SYSTEM", 24, 3.2, 4200, {"river_inlet_temp_c": 24, "delta_t_c": 9.5}),
    "TRANSMISSION-01": ("TRANSMISSION", 46, 400, 648, {"system_frequency_hz": 50.0}),
}


def reading(device_id, now):
    device_type, temperature, pressure, flow_rate, extra = DEVICES[device_id]
    # One small random change per machine, so its readings move together
    change = random.uniform(-0.01, 0.01)

    def vary(name, value):
        limit = 0.001 if name.endswith(("_hz", "_rpm")) else 1  # these barely move in a real plant
        return round(value * (1 + change * limit), 3)

    return {
        "deviceId": device_id,
        "deviceType": device_type,
        "refineryRegion": "STATION_1",
        "timestamp": now,
        "metrics": {
            "temperature": vary("temperature", temperature),
            "pressure": vary("pressure", pressure),
            "flowRate": vary("_rpm" if device_type == "TURBINE" else "flow_rate", flow_rate),
        },
        "componentMetrics": {name: vary(name, value) for name, value in extra.items()},
    }


def send():
    now = datetime.now(timezone.utc).isoformat()
    body = json.dumps({"readings": [reading(d, now) for d in DEVICES]}).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)["ingested_count"]


if __name__ == "__main__":
    while True:
        try:
            print("Sent", send(), "readings")
        except (OSError, ValueError, KeyError) as error:  # e.g. the service is restarting
            print("Failed, will try again:", error)
        time.sleep(INTERVAL_SECONDS)
