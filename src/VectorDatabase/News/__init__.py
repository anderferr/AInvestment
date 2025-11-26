"""
VectorDatabase.News - Pipeline ETL para coleta de notícias.
"""

from .etl_pipeline import NewsETLPipeline
from .Extract import GoogleNewsScraper
from .Transform import NewsTransformer
from .Load import DatabaseLoader

__all__ = [
    'NewsETLPipeline',
    'GoogleNewsScraper',
    'NewsTransformer',
    'DatabaseLoader'
]
