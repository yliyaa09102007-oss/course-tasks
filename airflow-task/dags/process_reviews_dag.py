from datetime import datetime
import os
import pandas as pd
from airflow.sdk import dag, task, Asset, task_group
from airflow.providers.standard.sensors.filesystem import FileSensor
from airflow.providers.standard.operators.bash import BashOperator

processed_reviews_asset = Asset("file:///opt/airflow/data/temp_final.csv")

@dag(
    dag_id="process_review_dag",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False
)
def process_review_dag():

    file_path = "/opt/airflow/data/tiktok_google_play_reviews.csv"

    wait_for_file = FileSensor(
        task_id="wait_for_data_file",
        fs_conn_id="fs_default",
        filepath=file_path,
        poke_interval=30,
        timeout=600,
        mode="reschedule"
    )

    @task.branch
    def check_empty_file(path: str) -> str:
        if os.path.getsize(path) == 0:
            return "log_empty_file"
        try:
            df = pd.read_csv(path)
            if df.empty:
                return "log_empty_file"
        except pd.errors.EmptyDataError:
            return "log_empty_file"
        return "process_data_group"
    
    @task_group(group_id = "process_data_group")
    def process_data_group(path: str):
        @task
        def replace_nulls(input_path: str) -> str:
            df = pd.read_csv(input_path)
            df_clean = df.fillna("-")
            temp_path = "/opt/airflow/data/temp_csv.csv"
            df_clean.to_csv(temp_path, index=False)
            return temp_path

        @task
        def sort_by_date(temp_path: str) -> str:
            df = pd.read_csv(temp_path)
            df_sorted = df.sort_values(by="at")
            sorted_path = "/opt/airflow/data/temp_sorted.csv"
            df_sorted.to_csv(sorted_path, index=False)
            return sorted_path

        @task(outlets=[processed_reviews_asset])
        def clean_content(sorted_path: str) -> str:
            df = pd.read_csv(sorted_path)
            df["content"] = df["content"].astype(str).str.replace(
                r"[^\w\s.,!?;:\-()\"']", "", regex=True
            )
            final_path = "/opt/airflow/data/temp_final.csv"
            df.to_csv(final_path, index=False)
            return final_path

        t1 = replace_nulls(path)
        t2 = sort_by_date(t1)
        clean_content(t2)

    log_empty = BashOperator(
        task_id = "log_empty_file",
        bash_command='echo "Файл пустой! Обработка остановлена."'
    )
    
    branch_task = check_empty_file(file_path)
    group_task = process_data_group(file_path)
    wait_for_file >> branch_task >> [log_empty, group_task]

process_review_dag()
