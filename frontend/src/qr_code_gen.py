import qrcode
import json

stations = [
    {"station_id": "ST001", "station_name": "DGT Suksawat"},
    {"station_id": "ST002", "station_name": "ALCHEM Cholburi"},
]

for station in stations:
    qr = qrcode.make(json.dumps(station))
    qr.save(f"{station['station_id']}.png")