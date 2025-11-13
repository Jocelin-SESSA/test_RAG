from .summarize import summarize
from ...utils.types import Speciality


def preprocess_data(specialities: list[Speciality]):
    print("Generating summaries...")
    summarize(specialities)
