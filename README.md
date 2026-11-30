# Proyecto Final — Web Semántica y Ontologías (Catálogo Semántico de Videojuegos)

**Integrantes:**
- Marco Gabriel Macedo Torres
- Favio Andre Solorzano Vilca
- Roger Euclides Infa Sanchez

**Docente:** Josue Miguel Flores Parra — Universidad La Salle

## Avance 2: Diseño semántico y generación de enlaces RDF

- `videojuegos.owl`: Ontología OWL 2 (RDF/XML compatible con Protégé).
- `videojuegos.ttl`: Representación RDF en formato Turtle (6 clases, 6 object properties, 16 datatype properties, 21 individuos).
- `enlaces_alineacion.ttl`: Correspondencias de Schema Alignment (`owl:equivalentClass`, `owl:equivalentProperty`, `rdfs:subClassOf`) y enlaces de identidad (`owl:sameAs` hacia Wikidata).
- `prueba_rdflib.py`: Script en Python + RDFLib que carga el grafo y ejecuta 4 consultas SPARQL.
- `AVANCE_2_PROYECTO_FINAL_WSO.pdf`: Informe breve del Avance 2 con capturas reales.

## Ejecución

```bash
python3 prueba_rdflib.py
```
