"""
  Methods:
   - execute_query()
   - lookup_entity()
   - wikidata_search()
   - enrich_node()
   - ontology_lookup()
"""

import json
from typing import Any, cast

from SPARQLWrapper import JSON, SPARQLWrapper

from .base_tool import BaseTool


class SparqlTool(BaseTool):
    def __init__(self, endpoint_url):
        super().__init__()
        self.sparql = SPARQLWrapper(endpoint_url)

    def execute_query(self, query):
        self.sparql.setQuery(query)
        self.sparql.setReturnFormat(format=JSON)
        response = self.sparql.query().convert()
        if isinstance(response, (bytes, str)):
            response: Any = json.loads(s=response)
        if not isinstance(response, dict):
            return []

        results: Any | None = response.get("results")
        if not isinstance(results, dict):
            return []
        bindings: Any = results.get("bindings")
        if not isinstance(bindings, list):
            return []
        return cast(typ=list[dict[str, Any]], val=bindings)

    def lookup_entity(self, entity_uri):
        return self.execute_query(query=f"SELECT ?p ?o WHERE {{ <{entity_uri}> ?p ?o }}")

    def wikidata_search(self, label):
        return self.execute_query(query=f"""
        SELECT ?item WHERE {{
            ?item rdfs:label "{label}"@en
        }}
        """)

    def enrich_node(self, entity_uri):
        return self.execute_query(query=f"""
        SELECT ?property ?value WHERE {{
            <{entity_uri}> ?property ?value
        }}
        """)

    def ontology_lookup(self, class_uri):
        return self.execute_query(query=f"SELECT ?s WHERE {{ ?s a <{class_uri}> }}")

    def register(self, registry):
        registry["sparql"] = self

    def shutdown(self):
        # SPARQLWrapper does not maintain a persistent connection that needs closing.
        pass