
from rdflib import Graph, RDF, URIRef, Literal
from collections import defaultdict
from pathlib import Path
import json
import re

# Input and output files
TTL_FILE = Path("/Users/malvika/Documents/mtech/ai/ontology_assignment/travel_kg.ttl")
CYPHER_FILE = Path("/Users/malvika/Documents/mtech/ai/ontology_assignment/travel_kg.cypherl")

TP = "http://example.org/travelplanner#"
SDO = "https://schema.org/"

# Load Turtle graph
g = Graph()
g.parse(str(TTL_FILE), format="turtle")

print(f"Loaded {len(g):,} RDF triples")

def local_name(uri):
    """Extract the local name from an RDF URI."""
    value = str(uri)
    return re.split(r"[/#]", value)[-1]

def safe_label(value):
    """Convert a label to a valid Cypher label."""
    return re.sub(r"[^A-Za-z0-9_]", "_", value)

def cypher_value(value):
    """Convert RDF values into Cypher-compatible values."""
    if isinstance(value, Literal):
        py_value = value.toPython()

        if isinstance(py_value, bool):
            return "true" if py_value else "false"

        if isinstance(py_value, (int, float)):
            return str(py_value)

        return json.dumps(str(value), ensure_ascii=False)

    return json.dumps(str(value), ensure_ascii=False)

def node_id(uri):
    return str(uri)

# RDF type to graph label
TYPE_LABELS = {
    "City": "City",
    "Restaurant": "Restaurant",
    "TouristAttraction": "Attraction",
    "Accommodation": "Accommodation",
    "Flight": "Flight",
    "SelfDrivingRoute": "SelfDrivingRoute",
    "TaxiRoute": "TaxiRoute",
    "Cuisine": "Cuisine",
    "NearLink": "NearLink",
}

# Collect node types
node_types = defaultdict(set)
node_properties = defaultdict(dict)
relationships = []

for subject, predicate, obj in g:
    if predicate == RDF.type:
        label = TYPE_LABELS.get(local_name(obj))
        if label:
            node_types[node_id(subject)].add(label)

    elif isinstance(obj, Literal):
        key = local_name(predicate)
        node_properties[node_id(subject)][key] = obj

    elif isinstance(obj, URIRef):
        key = local_name(predicate)

        # RDF relationships
        if key in {
            "locatedIn",
            "serves",
            "near",
            "source",
            "target",
            "origin",
            "destination",
        }:
            relationships.append(
                (node_id(subject), key, node_id(obj))
            )

# Write Cypher
with CYPHER_FILE.open("w", encoding="utf-8") as out:

    out.write("// Generated from travel_kg.ttl\n")
    out.write("// TravelPlanner RDF knowledge graph\n\n")

    # Create nodes in batches
    for uri, labels in node_types.items():
        label_text = ":".join(safe_label(label) for label in sorted(labels))

        props = {
            "uri": uri,
            **{
                key: value.toPython()
                for key, value in node_properties[uri].items()
            },
        }

        props_text = ", ".join(
            f"{safe_label(key)}: {cypher_value(value)}"
            for key, value in props.items()
        )

        out.write(
            f"MERGE (n:{label_text} {{uri: {json.dumps(uri)}}}) "
            f"SET n += {{{props_text}}};\n"
        )

    out.write("\n// Relationships\n")

    # Create relationships
    for source, predicate, target in relationships:
        rel_type = safe_label(predicate).upper()

        out.write(
            f"MATCH (a {{uri: {json.dumps(source)}}}), "
            f"(b {{uri: {json.dumps(target)}}}) "
            f"MERGE (a)-[:{rel_type}]->(b);\n"
        )

print(f"Created: {CYPHER_FILE}")
print(f"Nodes: {len(node_types):,}")
print(f"Relationships: {len(relationships):,}")
