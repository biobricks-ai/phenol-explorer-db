import os
import requests
import zipfile
import io

base_url = "http://phenol-explorer.eu/system/downloads/current/"
files = [
    "compounds.csv.zip",
    "compounds-structures.csv.zip",
    "foods.csv.zip",
    "composition-data.xlsx.zip", 
    "metabolites.csv.zip",
    "metabolites-structures.csv.zip"
]

download_dir = "download"
os.makedirs(download_dir, exist_ok=True)

for f in files:
    url = base_url + f
    print(f"Downloading {url}...")
    try:
        r = requests.get(url, stream=True)
        if r.status_code == 200:
            try:
                z = zipfile.ZipFile(io.BytesIO(r.content))
                z.extractall(download_dir)
                print(f"Extracted {f}")
            except zipfile.BadZipFile:
                print(f"Bad zip file: {f}")
        else:
            print(f"Failed to download {f}: {r.status_code}")
    except Exception as e:
        print(f"Error downloading {f}: {e}")
