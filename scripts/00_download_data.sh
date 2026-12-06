#!/usr/bin/env bash
# Phase-1 inputs: geometry and population ONLY (no election results).
# Re-downloads every raw input into data/raw/ and verifies SHA-256 hashes
# recorded in data/raw_manifest.sha256 when the analysis was run.
# Note: raw.githubusercontent.com was extremely slow during development, so
# GitHub-hosted files are fetched via the jsDelivr CDN mirror of the same commit.
set -euo pipefail
cd "$(dirname "$0")/.."
R=data/raw
mkdir -p $R/datameet_ac $R/garudadev_ac $R/indiageodata $R/assam_ac_2023 $R/worldpop $R/census2011_districts

JS=https://cdn.jsdelivr.net/gh
for f in India_AC.dbf India_AC.prj India_AC.shp India_AC.shx README.md; do
  curl -sL -o $R/datameet_ac/$f "$JS/datameet/maps@master/assembly-constituencies/$f"; done
for f in 2011_Dist.dbf 2011_Dist.prj 2011_Dist.shp 2011_Dist.shx; do
  curl -sL -o $R/census2011_districts/$f "$JS/datameet/maps@master/Districts/Census_2011/$f"; done
curl -sL -o $R/garudadev_ac/india_asm.geojson "$JS/garudadevdataservices/indian_mlas@main/raw_data/india_asm.geojson"
curl -sL -o $R/assam_ac_2023/assam.geojson "$JS/saisantoshv3/assemnbly_gis_files@main/2026_assembly_election/assam_S03/assam.geojson"
gh release download electoral-boundaries-2026-11 -R yashveeeeeeer/india-geodata -D $R/indiageodata --clobber \
  --pattern 'india-pc-2024.geojson' --pattern 'assam-pc-2023.geojson' --pattern 'jk-ac-2022.geojson' \
  --pattern 'jk-pc-2022.geojson' --pattern 'ladakh-pc-2024.geojson' --pattern 'sikkim-ac-2024.geojson' \
  --pattern 'SHA256SUMS.txt' --pattern 'editions.json'
curl -sL -o $R/worldpop/ind_ppp_2011_1km_Aggregated.tif \
  "https://data.worldpop.org/GIS/Population/Global_2000_2020_1km/2011/IND/ind_ppp_2011_1km_Aggregated.tif"

shasum -a 256 -c data/raw_manifest.sha256
