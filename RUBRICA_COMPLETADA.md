# Rúbrica de Evaluación — Examen Final (Autoevaluación del Equipo)

**Curso:** Web Semántica y Ontologías  
**Equipo:**
- Marco Gabriel Macedo Torres
- Favio Andre Solorzano Vilca
- Roger Euclides Infa Sanchez

**Repositorio GitHub:** `https://github.com/rogerinfas/proyecto-final-web-semantica`  
**Video Demostrativo:** `https://drive.google.com/drive/folders/1vNUES4uhvvPYVlSLKSFvWu_RmJdHyQaG?usp=sharing`

| Criterio | Nivel | Puntaje | Evidencia en el Proyecto |
| :--- | :---: | :---: | :--- |
| **Diseño de la ontología y representación RDF** | Bueno | **5 / 5** | `videojuegos.owl` y `videojuegos.ttl`: 6 clases OWL, 6 object properties (con `domain`/`range` y propiedades `Irreflexive`/`Asymmetric` en `esSecuelaDe`), 16 datatype properties tipadas (`xsd:`), 21 individuos y 254 triples base. |
| **Consultas SPARQL y análisis de correspondencias** | Bueno | **5 / 5** | 6 consultas funcionales en `queries/*.sparql` (`SELECT+FILTER`, `OPTIONAL`, `GROUP BY`, `UNION`, `ASK`, `CONSTRUCT`) y alineación justificada en `enlaces_alineacion.ttl` (`owl:equivalentClass`, `owl:equivalentProperty`, `rdfs:subClassOf`, `owl:sameAs`). |
| **Consumo e integración de información externa** | Bueno | **5 / 5** | `backend/app.py` consulta en vivo el endpoint SPARQL de Wikidata (`https://query.wikidata.org/sparql`) usando las URIs `owl:sameAs` del grafo local y fusiona ambos orígenes en `/api/external`. |
| **Aplicación funcional y documentación** | Bueno | **5 / 5** | Web App en React (`frontend/`) + Backend Python (`backend/app.py`) con 4 pestañas interactivas, `INFORME_FINAL_WSO.pdf` (15 secciones completas con capturas reales) y video demostrativo de 5–8 min con los 3 integrantes. |
| **TOTAL** | | **20 / 20** | Proyecto completo, funcional y reproducible. |
