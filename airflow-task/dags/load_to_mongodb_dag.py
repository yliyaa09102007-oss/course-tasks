from datetime import datetime
import pandas as pd
from airflow.sdk import dag, task, Asset
from airflow.providers.mongo.hooks.mongo import MongoHook

processed_reviews_asset = Asset("file:///opt/airflow/data/temp_final.csv")

@dag(
    dag_id="load_to_mongodb_dag",
    start_date=datetime(2026, 1, 1),
    schedule=[processed_reviews_asset],
    catchup=False
)
def load_to_mongodb_dag():

    @task
    def load_data():
        file_path = "/opt/airflow/data/temp_final.csv"
        df = pd.read_csv(file_path)

        records = df.to_dict(orient="records")

        if not records:
            print("Нет записей для загрузки в MongoDB.")
            return
        
        hook = MongoHook(mongo_conn_id="mongo_default")
        client = hook.get_conn()
        db = client["reviews_db"]
        collection = db["tiktok_reviews"]

        collection.delete_many({})
        collection.insert_many(records)

        print(f"Успешно загружено {len(records)} документов в reviews_db.tiktok_reviews")
    
    load_data()

load_to_mongodb_dag()