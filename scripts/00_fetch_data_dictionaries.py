"""Save the official NDA data dictionaries for every data structure used in this project.

Public endpoint (no login): https://nda.nih.gov/api/datadictionary/datastructure/<short_name>
Output: data/raw/nda_data_dictionaries/<short_name>.json  (kept for provenance; later scripts read
value ranges and documented missing-value codes from here instead of hard-coding them)
"""
import glob
import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data/raw/nda_data_dictionaries")
API = "https://nda.nih.gov/api/datadictionary/datastructure/{}"


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_*.txt")))
    names.append("image03")
    for name in names:
        with urllib.request.urlopen(API.format(name)) as r:
            d = json.load(r)
        with open(os.path.join(OUT, f"{name}.json"), "w") as f:
            json.dump(d, f, indent=1)
        print(f"{name:24s} {d.get('title', '')!r:60s} elements={len(d.get('dataElements', []))}")


if __name__ == "__main__":
    main()
