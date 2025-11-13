from .summarize import summarize
from .embed_summaries import embed_summaries
from ...utils.types import Speciality


def preprocess_data(specialities: list[Speciality]):
    print("Generating summaries...")
    summarize(specialities)
    embed_summaries(specialities)
