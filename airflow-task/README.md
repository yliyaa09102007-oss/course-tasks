# TikTok Google Play Reviews ETL Pipeline (Apache Airflow + MongoDB)

An automated data engineering pipeline built with **Apache Airflow 3**, **Pandas**, and **MongoDB** to ingest, clean, transform, and analyze user reviews from Google Play.

## Project Structure

```text
airflow-task/
├── analytics/
│   ├── results/
│   │   ├── daily_avg_rating.json
│   │   ├── short_comments_sample.json
│   │   └── top_5_comments.json
│   └── mongodb_analytical_queries.md
├── dags/
│   ├── process_reviews_dag.py
│   └── load_to_mongodb_dag.py
├── screenshots/
│   ├── airflow_dags.png
│   ├── daily_avg_rating_mongodb_compass.png
│   ├── short_comments_mongodb_compass.png
│   └── top_5_comments_mongodb_compass.png
├── docker-compose.yaml
├── .gitignore
└── README.md
```

## Pipeline Architecture

1. **Data Processing DAG (`process_reviews_dag.py`)**:
   - **`FileSensor`**: Waits for `tiktok_google_play_reviews.csv` to arrive in the shared data directory.
   - **Branching (`BranchPythonOperator`)**: Checks whether the input file is empty and routes execution either to a logging task or to the transformation pipeline.
   - **Transformation (`TaskGroup`)**: Cleans missing values, sorts records chronologically by timestamp (`at`), strips emojis and special characters from the review text (`content`), and outputs `temp_final.csv`.
   - **Data-Aware Scheduling**: Updates an Airflow `Asset` (`file:///opt/airflow/data/temp_final.csv`) upon completion.

2. **Database Loading DAG (`load_to_mongodb_dag.py`)**:
   - Triggered automatically when the `temp_final.csv` `Asset` is updated.
   - Reads the processed dataset via Pandas and loads the documents into MongoDB (`reviews_db.tiktok_reviews`).

## How to Run

1. Place `tiktok_google_play_reviews.csv` into the `data/` directory.
2. Start the services:
   ```bash
   docker compose up -d
   ```
3. Configure Airflow connections (`fs_default` and `mongo_default`):
   ```bash
   docker compose exec airflow-apiserver airflow connections add fs_default \
     --conn-type fs \
     --conn-extra '{"path": "/"}'

   docker compose exec airflow-apiserver airflow connections add mongo_default \
     --conn-type mongo \
     --conn-host mongo \
     --conn-login admin \
     --conn-password adminpassword \
     --conn-port 27017 \
     --conn-extra '{"authSource": "admin"}'
   ```
4. Open the Airflow UI at `http://localhost:8080`, unpause both DAGs, and trigger `process_reviews_dag`.

## MongoDB Analytics

Analytical aggregation pipelines and exported results are documented in [analytics/mongodb_analytical_queries.md](analytics/mongodb_analytical_queries.md).