"""Prueba de carga, exploración y consultas SPARQL con Python y RDFLib.

Avance 2 - Proyecto Final de Web Semántica y Ontologías (Catálogo de Videojuegos).
"""

from pathlib import Path
from rdflib import Graph, Namespace, RDF, OWL

BASE = Path(__file__).resolve().parent
VG = Namespace("http://ejemplo.org/ontologia/videojuegos#")


def main() -> None:
    # 1. Cargar ontología + individuos en Turtle y exportar/validar OWL (RDF/XML)
    g = Graph()
    g.parse(BASE / "videojuegos.ttl", format="turtle")
    triples_base = len(g)

    # Exportar a formato OWL (RDF/XML) compatible con Protégé
    owl_path = BASE / "videojuegos.owl"
    g.serialize(destination=owl_path, format="pretty-xml")

    # Validar que el archivo OWL generado se vuelve a cargar sin errores
    g_owl_check = Graph()
    g_owl_check.parse(owl_path, format="xml")

    # 2. Incorporar el grafo de alineación de esquemas y enlaces owl:sameAs
    g.parse(BASE / "enlaces_alineacion.ttl", format="turtle")

    print("=== RESUMEN DEL GRAFO RDF ===")
    print(f"Triples en videojuegos.ttl        : {triples_base}")
    print(f"Triples validados en .owl (XML)   : {len(g_owl_check)}")
    print(f"Triples totales (con alineación)  : {len(g)}")

    clases = sorted(s.split("#")[-1] for s in g.subjects(RDF.type, OWL.Class))
    obj_props = sorted(s.split("#")[-1] for s in g.subjects(RDF.type, OWL.ObjectProperty))
    data_props = sorted(s.split("#")[-1] for s in g.subjects(RDF.type, OWL.DatatypeProperty))
    individuos = sorted(s.split("#")[-1] for s in g.subjects(RDF.type, OWL.NamedIndividual))

    print(f"Clases OWL ({len(clases)})                 : {', '.join(clases)}")
    print(f"Object Properties ({len(obj_props)})          : {', '.join(obj_props)}")
    print(f"Datatype Properties ({len(data_props)})       : {', '.join(data_props[:6])} ... (+{len(data_props)-6})")
    print(f"Individuos nombrados ({len(individuos)})        : {len(individuos)} recursos")

    # 3. Consulta SPARQL 1: Búsqueda semántica multicriterio
    print("\n=== SPARQL 1: Videojuegos con Metacritic >= 90 (Estudio, Género, Año) ===")
    q1 = """
    PREFIX vg: <http://ejemplo.org/ontologia/videojuegos#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?titulo ?anio ?score ?estudio ?genero
    WHERE {
        ?j a vg:Videojuego ;
           vg:titulo ?titulo ;
           vg:anioLanzamiento ?anio ;
           vg:puntuacionMetacritic ?score ;
           vg:esDesarrolladoPor/rdfs:label ?estudio ;
           vg:perteneceAGenero/rdfs:label ?genero .
        FILTER(?score >= 90.0)
    }
    ORDER BY DESC(?score) ?titulo
    """
    for row in g.query(q1):
        print(f"  - {row.titulo} ({row.anio}) | Metacritic: {float(row.score):.1f} | Estudio: {row.estudio} | Género: {row.genero}")

    # 4. Consulta SPARQL 2: Relaciones ontológicas (secuelas y misma franquicia)
    print("\n=== SPARQL 2: Secuelas y títulos de la misma franquicia ===")
    q2 = """
    PREFIX vg: <http://ejemplo.org/ontologia/videojuegos#>
    SELECT ?secuela ?original ?franquicia
    WHERE {
        ?j1 vg:esSecuelaDe ?j2 ;
            vg:titulo ?secuela ;
            vg:formaParteDe/vg:nombreFranquicia ?franquicia .
        ?j2 vg:titulo ?original .
    }
    """
    for row in g.query(q2):
        print(f"  - '{row.secuela}' es secuela de '{row.original}' (Franquicia: {row.franquicia})")

    # 5. Consulta SPARQL 3: Alineación de esquemas (Schema Alignment)
    print("\n=== SPARQL 3: Correspondencias de Schema Alignment ===")
    q3 = """
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?local ?relacion ?externo
    WHERE {
        { ?local owl:equivalentClass ?externo . BIND("owl:equivalentClass" AS ?relacion) }
        UNION
        { ?local owl:equivalentProperty ?externo . BIND("owl:equivalentProperty" AS ?relacion) }
        UNION
        { ?local rdfs:subClassOf ?externo . BIND("rdfs:subClassOf" AS ?relacion) }
    }
    ORDER BY ?relacion ?local
    """
    for row in g.query(q3):
        print(f"  - {row.local.split('#')[-1]}  --[{row.relacion}]-->  {row.externo}")

    # 6. Consulta SPARQL 4: Enlaces de identidad owl:sameAs hacia Wikidata
    print("\n=== SPARQL 4: Enlaces RDF de identidad (owl:sameAs -> Wikidata) ===")
    q4 = """
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?label ?wikidataUri
    WHERE {
        ?recurso owl:sameAs ?wikidataUri ;
                 rdfs:label ?label .
    }
    ORDER BY ?label
    """
    for row in g.query(q4):
        print(f"  - {row.label}  ==[owl:sameAs]==>  {row.wikidataUri}")


if __name__ == "__main__":
    main()
