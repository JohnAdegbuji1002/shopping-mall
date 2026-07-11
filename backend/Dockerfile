FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App code + catalog data
COPY . .

# Build the product database (shop.db) into the image from the bundled CSVs.
# Accounts live in a separate auth.db on a mounted volume, so this is safe.
RUN python ingest.py

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
