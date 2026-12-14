#!/usr/bin/env bash
# Step 9: load the export into BigQuery and create the views, with the bq command-line tool.
#
#   python -m pipeline.run                         # writes data/output/bigquery/
#   bash sql/load_bigquery.sh <your-project-id>    # optional 2nd argument: location
#
# Needs the Google Cloud CLI, logged in (gcloud auth login). Without it, use the console
# upload described in docs/how_to_run_th.md (Step 9). Re-running replaces the tables.
set -euo pipefail

PROJECT="${1:?usage: bash sql/load_bigquery.sh <project-id> [location]}"
LOCATION="${2:-asia-southeast1}"
DATA="data/output/bigquery"
DATASET="customer360"

for table in customer_master customer_xref; do
  [[ -f "$DATA/$table.csv" ]] || { echo "Missing $DATA/$table.csv: run python -m pipeline.run first" >&2; exit 1; }
done

if ! bq --project_id="$PROJECT" show "$DATASET" > /dev/null 2>&1; then
  bq --project_id="$PROJECT" mk --dataset --location="$LOCATION" \
    --description "Customer 360: one row and one ID per customer across ERP, POS and LINE OA" "$DATASET"
fi

for table in customer_master customer_xref; do
  bq --project_id="$PROJECT" load --replace --source_format=CSV --skip_leading_rows=1 \
    "$DATASET.$table" "$DATA/$table.csv" "$DATA/$table.schema.json"
done

bq --project_id="$PROJECT" query --use_legacy_sql=false "$(cat sql/02_views.sql)"

echo "Loaded $DATASET.customer_master and $DATASET.customer_xref, and created the views, in project $PROJECT"
