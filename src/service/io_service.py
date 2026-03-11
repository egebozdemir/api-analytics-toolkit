import array
import os
from typing import List, Dict
import csv
from dotenv import load_dotenv


class IOService:
    """A helper service to read/write operations."""

    @staticmethod
    def write_data_to_csv(file_name: str, data: List[Dict[str, str]]):
        """
        Appends data to an existing CSV file.

        :param file_name: Name of the CSV file to append data to.
        :param data: List of dictionaries containing data to write.
        """
        if not data:
            return

        with open(file_name, mode='a', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=data[0].keys())

            if file.tell() == 0:
                writer.writeheader()

            writer.writerows(data)

    @staticmethod
    def load_env(env_file='.env'):
        """
        Loads environment variables from a .env file.

        @param env_file: The path to the .env file. Defaults to '.env'.
        @raises FileNotFoundError: If neither '.env' file nor the default '.env' file exists.
        """
        if os.path.exists(env_file):
            load_dotenv(env_file)
        else:
            raise FileNotFoundError(f"Environment file {env_file} or default '.env' not found.")

    @staticmethod
    def create_csv_file_header(csv_file_name: str, data: array):
        """
        Creates a CSV file with a header row.

        @param csv_file_name: The name of the CSV file.
        @param data: An array containing the header row.
        """
        with open(csv_file_name, mode="w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(data)
