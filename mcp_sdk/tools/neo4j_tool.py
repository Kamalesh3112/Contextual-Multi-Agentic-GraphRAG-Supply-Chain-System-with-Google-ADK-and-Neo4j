"""
Methods such as:
   - get_query_set()
   - execute_tool_query()
   - search_company()
   - search_supplier()
   - search_country()
   - get_node()
   - get_neighbors()
   - execute_cypher()
   - graph_statistics()
   - company_profile()
"""

import logging

from neo4j import GraphDatabase

from .base_tool import BaseTool

logger: logging.Logger = logging.getLogger(name=__name__)


class Neo4jTool(BaseTool):
    def __init__(self, uri, user, password):
        super().__init__(neo4j_client=None)
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def get_query_set(self, node_label = None, property_filters = None, limit = 50):
        """
        Dynamically generates the Cypher Query text and its parameters and returns a tuple (cypher_query, string, parameters_dictionary)
        """
        label_clause: str = f":{node_label}" if node_label is not None else ""
        cypher_query = f"MATCH (n{label_clause})"

        parameters: dict = {}
        where_clauses: list[str] = []

        if property_filters:
            for key, value in property_filters.items():
                where_clauses.append(f"n.{key} = ${key}")
                parameters[key] = value

        if where_clauses:
            cypher_query += "WHERE" + "AND".join(where_clauses) + " "

        cypher_query += "RETURN n"
        if limit:
            cypher_query += f"LIMIT {limit}"
        return cypher_query, parameters

    def execute_tool_query(self, node_label = None, property_filters = None, limit = 20):
        """
        Uses get_query_set() to generate the payload then stores it into Neo4j DB
        """
        query, params = self.get_query_set(node_label = node_label, property_filters = property_filters, limit = limit)
        records, _, _ = self.driver.execute_query(query, parameters_=params, database_ = "neo4j")
        return [record.data() for record in records]

    def search_company(self, name):
        return self.execute_cypher(query="MATCH (c:Company {name:$name}) RETURN c", params={"name": name})

    def search_supplier(self, name):
        return self.execute_cypher(query="MATCH (s:Supplier {name:$name}) RETURN s", params={"name": name})

    def search_country(self, name):
        return self.execute_cypher(query="MATCH (c:Country {name:$name}) RETURN c", params={"name": name})

    def get_node(self, node_id):
        return self.execute_cypher(query="MATCH (n) WHERE id(n)=$id RETURN n", params={"id": node_id})

    def get_neighbors(self, node_id):
        return self.execute_cypher(query="MATCH (n)-[r]->(m) WHERE id(n)=$id RETURN m,r", params={"id": node_id})

    def execute_cypher(self, query, params=None, validation=True):
        with self.driver.session() as session:
            return session.run(query, parameters=params).data()

    def graph_statistics(self):
        return self.execute_cypher(query="CALL db.stats.retrieve()")

    def company_profile(self, name):
        return self.execute_cypher(query="""
        MATCH (c:Company {name:$name})-[r]->(n)
        RETURN c, collect({rel:type(r), neighbor:n}) AS profile
        """, params={"name": name})

    def register(self, registry):
        registry["neo4j"] = self

    def shutdown(self):
        self.driver.close()