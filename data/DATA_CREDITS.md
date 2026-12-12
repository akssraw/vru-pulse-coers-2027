# Open Data & Media Attribution Manifest (CoERS Rule 01)

All external assets below were gathered from publicly accessible open APIs and public repositories without bypassing credentials or paywalls.

## 1. OpenStreetMap Infrastructure & OSRM Routing (ODbL)
- **OSM Overpass Corridors Cached:** **3 / 6** seeded Indian corridors audited (`CORR_KA_SILKBOARD` at `600m` radius, `CORR_OD_NH16` and `CORR_TN_TARAMANI` at `500m` radius; external Overpass rate-limits/timeouts fall back cleanly to SQLite cache).
- **Tags Queried:** `highway=crossing`, `highway=traffic_signals`, `highway=street_lamp`, `lit=yes`.
- **Safe-Route Shield Polylines (`data/routes_cache.json`):** 8 route variants (`driving` and `foot`/walking alternatives) across 4 Indian corridor trips (`bhubaneswar_nh16`, `bengaluru_silkboard`, `chennai_taramani`, `odisha_pipili`) queried from public OSRM (`https://router.project-osrm.org`).
- **Attribution:** © OpenStreetMap contributors (ODbL) via Overpass API and OSRM.

## 2. Public Road Accident Tabular Datasets (CSV)
- **tn_road_accidents_2020_2021** — Public GitHub Repository (Tamil Nadu Police 2020-2021 Road Accident Data) ([Source](https://raw.githubusercontent.com/T-Mohamed-Shafeek/Data-Analysis-on-Tamil-Nadu-Road-Accidents/main/updated_dataset.csv))
- **indian_roads_accident_sample** — Public GitHub Repository (Indian Road Accident Dataset) ([Source](https://raw.githubusercontent.com/safwan207/Indian-Car-Accident-Analysis/main/indian_roads_dataset.csv))
- **accidents_classified_according_to_responsibilities_of_driver_during_2014_and_2016** — Public GitHub Repository ([Source](https://raw.githubusercontent.com/ChinmoyRaj123/Analysis-of-Road-Accidents-in-India/main/Dataset/Accidents Classified according to Responsibilities of Driver during 2014 and 2016.csv))
- **accidents_classified_according_to_type_of_weather_condition_during_2017** — Public GitHub Repository ([Source](https://raw.githubusercontent.com/ChinmoyRaj123/Analysis-of-Road-Accidents-in-India/main/Dataset/Accidents Classified according to Type of Weather Condition during 2017.csv))
- **accidents_victims_classified_according_to_non-use_of_safety_device_(non_wearing_of_helmet)_during_2017** — Public GitHub Repository ([Source](https://raw.githubusercontent.com/ChinmoyRaj123/Analysis-of-Road-Accidents-in-India/main/Dataset/Accidents Victims Classified according to Non-Use of Safety Device (Non Wearing of Helmet) during 2017.csv))
- **road_accidents,_persons_killed_and_injured_from_1970_to_2017** — Public GitHub Repository ([Source](https://raw.githubusercontent.com/ChinmoyRaj123/Analysis-of-Road-Accidents-in-India/main/Dataset/Road Accidents, Persons Killed and Injured from 1970 to 2017.csv))
- **road_accidents_2017-type_of_accident** — Public GitHub Repository ([Source](https://raw.githubusercontent.com/ChinmoyRaj123/Analysis-of-Road-Accidents-in-India/main/Dataset/Road_Accidents_2017-Type_of_accident.csv))
- **road_accidents_2017-time** — Public GitHub Repository ([Source](https://raw.githubusercontent.com/ChinmoyRaj123/Analysis-of-Road-Accidents-in-India/main/Dataset/Road_Accidents_2017-time.csv))
- **type_of_road_accidents_in_2017** — Public GitHub Repository ([Source](https://raw.githubusercontent.com/ChinmoyRaj123/Analysis-of-Road-Accidents-in-India/main/Dataset/Type of Road Accidents in 2017.csv))

## 3. Open-License Traffic Videos (`data/videos/`)
- **`intel_person_bicycle_car.mp4`** (5.75 MB) — Author: Intel IoT DevKit | License: Apache-2.0 / Intel IoT DevKit Sample Videos ([Source](https://github.com/intel-iot-devkit/sample-videos))
- **`intel_people_crossing.mp4`** (5.23 MB) — Author: Intel IoT DevKit | License: Apache-2.0 / Intel IoT DevKit Sample Videos ([Source](https://github.com/intel-iot-devkit/sample-videos))
- **`intel_road_vehicles.mp4`** (2.68 MB) — Author: Intel IoT DevKit | License: Apache-2.0 / Intel IoT DevKit Sample Videos ([Source](https://github.com/intel-iot-devkit/sample-videos))
- **`Street_in_Mumbai_01.webm`** (8.73 MB) — Author: Nicolas Vigier | License: CC0 ([Source](https://commons.wikimedia.org/wiki/File:Street_in_Mumbai_(video)_01.webm))
- **`yt_indian_footpath_road.mp4`** (31.51 MB, 720p) — *"Footpath Empty, Road Full"* | Creator: Roam Frame | User-provided evaluation clip ([Source](https://youtu.be/5hC_nBT6gUw))

## 4. Fine-Tuning Dataset (`data/training/`)
- **`shravya11/bike-helmet-dataset`** (curated by Syed Salman Reza) — License: **CC-BY-4.0 / Public Domain** ([Source](https://huggingface.co/datasets/shravya11/bike-helmet-dataset)). Used to fine-tune `models/helmet_yolov8.pt` (`YOLOv8n-cls`) on `helmet` vs. `no_helmet` rider crops with synthetic dusk/blur augmentation.

## 5. Safe-Route Shield Calibration (`data/routing_calibration.json`)
- Empirically derived by `scripts/calibrate_routing_weights.py` from the open-access 2017 MoRTH CSVs in `data/raw/`:
  - **Dark/Low-Visibility Lethality Multiplier:** `1.361x` (`41.10%` fog/low-visibility lethality vs `30.19%` clear weather).
  - **Evening Surge Multiplier (6–9 PM):** `1.237x` (`85,686` crashes vs `69,257` daytime 3-hour average; `29.09%` of total crashes occur between 6 PM and midnight).
  - **Non-Helmet Mortality Total (2017 CSV):** `35,975` two-wheeler deaths without helmets.

## 6. Optional Gated Indian Datasets (Manual Download Only)
These well-known research datasets require portal registration/login and were **not** auto-scraped:
- **Indian Driving Dataset (IDD)** — IIIT Hyderabad (`notebooks/finetune_indian_vru_colab.ipynb` supports manual local drop-in training for native `autorickshaw` weights): `https://idd.insaan.iiit.ac.in/`
- **OGD Platform India (MoRTH Road Accidents)** — Government of India: `https://data.gov.in/`
- **Kaggle Indian Helmet Detection Datasets** — `https://www.kaggle.com/`
