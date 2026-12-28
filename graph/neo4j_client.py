from typing import LiteralString

from neo4j import GraphDatabase
from neo4j.exceptions import Neo4jError

from config.settings import settings


class Neo4jClient:
    def __init__(self):
        if settings.NEO4J_PASSWORD is None:
            raise ValueError("NEO4J_PASSWORD must be configured")

        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(
                settings.NEO4J_USER,
                settings.NEO4J_PASSWORD,
            )
        )

    def close(self):
        self.driver.close()

    def execute_read(self, query: LiteralString, parameters: dict | None) -> list[dict]:
        with self.driver.session() as session:
            result = session.run(
                query,
                parameters or {}
            )

            return [record.data() for record in result]


    def health_check(self) -> bool:
        try:
            with self.driver.session() as session:
                session.run("RETURN 1")
                return True

        except Neo4jError:
            raise Neo4jError("Neo4j health check failed. Unable to connect to the database.")