#!/usr/bin/env bash
# Render runs this for every deploy. It stops at the first error, so a broken version never goes live.
set -o errexit

# 1. Build the React pages
cd frontend
npm ci --include=dev
npm run build

# 2. Install the Python packages
cd ../backend
pip install -r requirements.txt

# 3. Collect the built pages in one folder, so WhiteNoise can serve them
python manage.py collectstatic --no-input

# 4. Update the tables of the live database, then close them for the Data API of Supabase
python manage.py migrate --no-input
python manage.py protect_tables
