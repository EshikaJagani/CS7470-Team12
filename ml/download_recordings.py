import json
import os
from abc import ABC, abstractmethod
from pathlib import Path

from dotenv import load_dotenv
import pandas as pd
# from pydantic import AwareDatetime, BaseModel
from supabase import Client, create_client


TABLES = ["recordings", "game_sessions", "questionnaires"]

OUTPUT_PATHS = {
    "recordings": Path("data/own/recordings.csv"),
    "game_sessions": Path("data/study/game_sessions.csv"),
    "questionnaires": Path("data/study/questionnaires.csv"),
}

FILES_ROOT = Path("data/own/files")

load_dotenv()

def ensure_data_folders() -> None:
    Path("data/own").mkdir(parents=True, exist_ok=True)
    Path("data/study").mkdir(parents=True, exist_ok=True)

def serialize_nested_values(row: dict) -> dict:
    return {
        key: json.dumps(value) if isinstance(value, (list, dict)) else value
        for key, value in row.items()
    }


"""
Load and read environment variables in python
Reference: https://pypi.org/project/python-dotenv/
"""
def get_environment_variable(variable: str):
    return os.getenv(variable)

# print(get_environment_variable('SUPABASE_URL'))
# print(get_environment_variable('SUPABASE_SECRET_KEY'))


"""
Create a Supabase client using supabase-py to work with data
Reference: https://supabase.com/docs/reference/python/initializing
"""
class SupabaseContext():
    def __init__(self):
        self.url: str = get_environment_variable('SUPABASE_URL')
        self.key: str = get_environment_variable('SUPABASE_SECRET_KEY')
        self.client: Client = create_client(self.url, self.key)


class IDataImportable(ABC):
    @abstractmethod
    def _fetch_table(self, table_name: str) -> pd.DataFrame:
        """Download data for the corresponding table."""

    @abstractmethod
    def download_table(self, table_name: str) -> pd.DataFrame:
        """Fetch a table, save it to CSV, and print its row count."""


"""
Copies the recordings table from Supabase, 
recording files uploaded to the application,
and the two study tables from Supabase locally.
"""
class DataImporter(IDataImportable):
    def __init__(self):
        self.supabase_context = SupabaseContext()

    # one select("*") call without pagination is enough since we have less than the default 1000
    def _fetch_table(self, table_name: str) -> pd.DataFrame:
        response = (
            self.supabase_context.client.table(table_name)
            .select("*")
            .execute()
        )
        rows = [serialize_nested_values(row) for row in (response.data or [])]
        return pd.DataFrame(rows)

    """
    Download the data from the table
    returns: pandas dataframe
    Reference: https://supabase.com/docs/reference/python/select
    """
    def download_table(self, table_name: str) -> pd.DataFrame:
        df = self._fetch_table(table_name)
        out_path = OUTPUT_PATHS[table_name]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out_path, index=False)
        print(f"{table_name}: {len(df)} rows")
        return df

    """
    Download recording files locally.
    Reference: https://supabase.com/docs/reference/python/storage-from-download
    """
    def download_recording_files(
        self,
        recordings_df: pd.DataFrame,
        files_root: Path = FILES_ROOT,
    ) -> int:
        if recordings_df.empty or "file_path" not in recordings_df.columns:
            print("Downloaded 0 new recording files.")
            return 0

        new_files_count = 0

        for raw_path in recordings_df["file_path"]:
            if not raw_path or pd.isna(raw_path):
                continue

            clean_path = str(raw_path).lstrip("/")
            target_file = files_root / clean_path

            if target_file.exists():
                continue

            target_file.parent.mkdir(parents=True, exist_ok=True)
            file_bytes = (
                self.supabase_context.client.storage.from_("recordings").download(
                    clean_path
                )
            )

            with open(target_file, "wb") as file_handle:
                file_handle.write(file_bytes)

            new_files_count += 1

        print(f"Downloaded {new_files_count} new recording files.")
        return new_files_count

"""
Print table with one row per person and one column per table
with the number of recordings in each cell.
Reference: https://pandas.pydata.org/docs/reference/api/pandas.crosstab.html
"""
def print_recordings_crosstab(recordings_df: pd.DataFrame) -> None:
    if recordings_df.empty or not {"participant_code", "label"}.issubset(
        recordings_df.columns
    ):
        print("No recordings available for participant/label crosstab.")
        return

    crosstab = pd.crosstab(
        recordings_df["participant_code"],
        recordings_df["label"],
    )
    print(crosstab)


"""
Program entrypoint
"""
def main() -> None:
    ensure_data_folders()
    importer = DataImporter()

    downloaded_dfs = {
        table_name: importer.download_table(table_name)
        for table_name in TABLES
    }

    importer.download_recording_files(downloaded_dfs["recordings"])
    print_recordings_crosstab(downloaded_dfs["recordings"])


if __name__ == "__main__":
    main()



# """
# recordings table
# """
# class Recording(BaseModel):
#     id: int
#     participant_code: str
#     label: str
#     seconds: int
#     row_count: int
#     file_path: str
#     created_at: AwareDatetime


# """
# game_sessions table
# """
# class GameSession(BaseModel):
#     id: int
#     participant_code: str
#     mode: str
#     controls: str
#     feedback: str
#     device: str
#     total_seconds: float
#     part_seconds: dict
#     false_triggers: int
#     wrong_buttons: int
#     steps: int
#     avg_delay_ms: float
#     events: dict
#     created_at: AwareDatetime


# """
# questionnaires table
# """
# class Questionnaire(BaseModel):
#     id: int
#     participant_code: str
#     feedback: str
#     mode: str
#     sus_answers: dict
#     sus_score: float
#     tlx_answers: dict
#     tlx_score: float
#     comment: str
#     created_at: AwareDatetime
