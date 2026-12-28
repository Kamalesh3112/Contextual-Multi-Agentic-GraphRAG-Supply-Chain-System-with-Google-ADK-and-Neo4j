from neo4j import GraphDatabase

from config.settings import settings

if settings.NEO4J_PASSWORD is None:
    raise ValueError("NEO4J_PASSWORD must be set")


driver = GraphDatabase.driver(
    settings.NEO4J_URI,
    auth=(
        settings.NEO4J_USER,
        settings.NEO4J_PASSWORD
    )
)