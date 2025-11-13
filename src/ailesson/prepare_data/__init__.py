from .download_data import download_data
from .preprocess_data import preprocess_data


def main():
    print("Downloading data...")
    specialities = download_data()
    print("Preprocessing data...")
    preprocess_data(specialities)
