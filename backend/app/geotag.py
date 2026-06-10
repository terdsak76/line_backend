from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS

def get_exif_data(image_path):
    image = Image.open(image_path)
    exif_data = image._getexif()

    if exif_data is None:
        print("No EXIF data found")
        return None
    else:
        for tag_id, value in exif_data.items():
            tag = TAGS.get(tag_id, tag_id)
            print(f"{tag}: {value}")


    exif = {}

    for tag_id, value in exif_data.items():
        tag = TAGS.get(tag_id, tag_id)
        exif[tag] = value

    return exif


def get_gps_data(exif_data):
    if "GPSInfo" not in exif_data:
        return None

    gps_info = {}

    for key in exif_data["GPSInfo"]:
        decoded = GPSTAGS.get(key, key)
        gps_info[decoded] = exif_data["GPSInfo"][key]

    return gps_info


def convert_to_degrees(value):
    d = float(value[0])
    m = float(value[1])
    s = float(value[2])

    return d + (m / 60.0) + (s / 3600.0)


def get_coordinates(gps_info):
    lat = convert_to_degrees(gps_info["GPSLatitude"])
    if gps_info["GPSLatitudeRef"] == "S":
        lat = -lat

    lon = convert_to_degrees(gps_info["GPSLongitude"])
    if gps_info["GPSLongitudeRef"] == "W":
        lon = -lon

    return lat, lon


# ===== MAIN =====

image_path = "geo.jpg"   # Replace with your image file


exif_data = get_exif_data(image_path)

if exif_data is None:
    print("No EXIF metadata found.")

else:
    gps_info = get_gps_data(exif_data)

    if gps_info is None:
        print("No GPS data found.")

    else:
        latitude, longitude = get_coordinates(gps_info)

        print("Latitude :", latitude)
        print("Longitude:", longitude)

        print(f"Google Maps Link: https://maps.google.com/?q={latitude},{longitude}")