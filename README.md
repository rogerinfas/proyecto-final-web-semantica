# Proyecto Final — Web Semántica y Ontologías (Catálogo Semántico de Videojuegos)

**Integrantes:**
- Marco Gabriel Macedo Torres
- Favio Andre Solorzano Vilca
- Roger Euclides Infa Sanchez

**Docente:** Josue Miguel Flores Parra — Universidad La Salle (Arequipa, Perú)

## Estructura del Proyecto

- `videojuegos.owl`: Ontología OWL 2 (RDF/XML compatible con Protégé).
- `videojuegos.ttl`: Grafo RDF en formato Turtle (`6` clases, `6` object properties, `16` datatype properties, `21` individuos, `254` triples base).
- `enlaces_alineacion.ttl`: Correspondencias de *Schema Alignment* (`owl:equivalentClass`, `owl:equivalentProperty`, `rdfs:subClassOf`) hacia Schema.org/DBpedia y enlaces `owl:sameAs` hacia Wikidata (`270` triples totales).
- `queries/`: `6` consultas SPARQL (`.sparql`) que cubren `SELECT+FILTER`, `OPTIONAL`, `GROUP BY`, `UNION`, `ASK` y `CONSTRUCT`.
- `backend/app.py`: Servidor HTTP en Python (`RDFLib` + `Requests`) con endpoints REST para consultar el grafo local, ejecutar SPARQL y consumir en vivo el *endpoint* SPARQL de Wikidata.
- `frontend/`: Aplicación web en **React + Vite** con 4 pestañas (`Catálogo RDF`, `Consultas SPARQL`, `Integración Wikidata`, `Ontología y Alineación`).
- `prueba_rdflib.py`: Script de validación rápida por consola.
- `INFORME_FINAL_WSO.pdf` / `INFORME_FINAL_WSO.tex`: Informe técnico final completo.
- `RUBRICA_COMPLETADA.md`: Rúbrica de evaluación del equipo.

## Instalación y Ejecución

### 1. Instalar dependencias de Python
```bash
pip install -r requirements.txt
```

### 2. Iniciar la aplicación completa (Backend + React compilado)
```bash
cd frontend && npm install && npm run build && cd ..
python3 backend/app.py
```
Abrir en el navegador: **`http://localhost:8000`**

*(Opcional en modo desarrollo con recarga en vivo de React en el puerto `5173`:)*
```bash
# Terminal 1
python3 backend/app.py
# Terminal 2
cd frontend && npm run dev
```

### 3. Validación por consola (RDFLib)
```bash
python3 prueba_rdflib.py
```
