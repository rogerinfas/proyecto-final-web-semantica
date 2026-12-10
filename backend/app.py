"""Backend HTTP + SPARQL + Integracion Externa (Wikidata) para el Catalogo Semantico de Videojuegos."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from rdflib import Graph, Namespace, OWL, RDF, RDFS
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
QUERIES_DIR = BASE_DIR / "queries"
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"

VG = Namespace("http://ejemplo.org/ontologia/videojuegos#")
DC = Namespace("http://purl.org/dc/elements/1.1/")

WIKIDATA_ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "VideojuegosSemanticaBot/1.0 (Universidad La Salle; proyecto academico)"

QUERY_META = {
    "01_juegos_destacados.sparql": {
        "title": "01. Videojuegos destacados (Metacritic >= 90)",
        "kind": "SELECT + FILTER",
        "purpose": "Recupera títulos con puntuación Metacritic mayor o igual a 90 junto con su estudio, distribuidora y género.",
    },
    "02_secuelas_y_franquicias.sparql": {
        "title": "02. Franquicias y secuelas (OPTIONAL)",
        "kind": "SELECT + OPTIONAL",
        "purpose": "Lista todos los videojuegos e incluye de forma opcional su franquicia y el título original del cual son secuela.",
    },
    "03_estadisticas_por_genero.sparql": {
        "title": "03. Estadísticas por género (GROUP BY)",
        "kind": "SELECT + GROUP BY",
        "purpose": "Agrupa los videojuegos por género calculando cuántos títulos pertenecen a cada uno y su promedio Metacritic.",
    },
    "04_alineacion_esquemas.sparql": {
        "title": "04. Alineación de esquemas y owl:sameAs",
        "kind": "SELECT + UNION",
        "purpose": "Muestra todas las correspondencias ontológicas hacia Schema.org, DBpedia y Wikidata declaradas en el grafo.",
    },
    "05_verificar_secuela.sparql": {
        "title": "05. Verificación booleana de secuela (ASK)",
        "kind": "ASK",
        "purpose": "Comprueba si Tears of the Kingdom está modelado como secuela de Breath of the Wild con puntuación >= 95.",
    },
    "06_grafo_enriquecido.sparql": {
        "title": "06. Transformación a Schema.org (CONSTRUCT)",
        "kind": "CONSTRUCT",
        "purpose": "Genera un nuevo grafo RDF en formato Turtle proyectando los recursos locales hacia el vocabulario Schema.org.",
    },
}

_WIKIDATA_CACHE: dict[str, dict] = {}


def load_graph() -> tuple[Graph, int]:
    """Carga el grafo RDF base en Turtle y los enlaces de alineacion."""
    g = Graph()
    g.parse(BASE_DIR / "videojuegos.ttl", format="turtle")
    base_triples = len(g)
    g.parse(BASE_DIR / "enlaces_alineacion.ttl", format="turtle")
    return g, base_triples


GRAPH, BASE_TRIPLES = load_graph()


def short_name(uri: str) -> str:
    if "#" in uri:
        return uri.split("#")[-1]
    return uri.rstrip("/").split("/")[-1]


def build_summary() -> dict:
    classes = [
        {
            "id": short_name(str(s)),
            "uri": str(s),
            "label": str(GRAPH.value(s, RDFS.label) or short_name(str(s))),
            "comment": str(GRAPH.value(s, RDFS.comment) or ""),
        }
        for s in sorted(GRAPH.subjects(RDF.type, OWL.Class), key=str)
    ]
    obj_props = [
        {
            "id": short_name(str(s)),
            "uri": str(s),
            "label": str(GRAPH.value(s, RDFS.label) or short_name(str(s))),
            "domain": short_name(str(GRAPH.value(s, RDFS.domain) or "")),
            "range": short_name(str(GRAPH.value(s, RDFS.range) or "")),
        }
        for s in sorted(GRAPH.subjects(RDF.type, OWL.ObjectProperty), key=str)
    ]
    data_props = [
        {
            "id": short_name(str(s)),
            "uri": str(s),
            "domain": short_name(str(GRAPH.value(s, RDFS.domain) or "")),
            "range": short_name(str(GRAPH.value(s, RDFS.range) or "")),
        }
        for s in sorted(GRAPH.subjects(RDF.type, OWL.DatatypeProperty), key=str)
    ]
    alignments = []
    for pred, rel_name in [
        (OWL.equivalentClass, "owl:equivalentClass"),
        (OWL.equivalentProperty, "owl:equivalentProperty"),
        (RDFS.subClassOf, "rdfs:subClassOf"),
        (OWL.sameAs, "owl:sameAs"),
    ]:
        for s, o in GRAPH.subject_objects(pred):
            alignments.append(
                {
                    "local": short_name(str(s)),
                    "localUri": str(s),
                    "relation": rel_name,
                    "external": str(o),
                }
            )

    individuals_count = len(set(GRAPH.subjects(RDF.type, OWL.NamedIndividual)))
    same_as_count = len(list(GRAPH.subject_objects(OWL.sameAs)))

    return {
        "stats": {
            "baseTriples": BASE_TRIPLES,
            "totalTriples": len(GRAPH),
            "classes": len(classes),
            "objectProperties": len(obj_props),
            "datatypeProperties": len(data_props),
            "individuals": individuals_count,
            "sameAsLinks": same_as_count,
            "alignments": len(alignments),
        },
        "classes": classes,
        "objectProperties": obj_props,
        "datatypeProperties": data_props,
        "alignments": alignments,
    }


def get_games() -> list[dict]:
    games = []
    for s in sorted(GRAPH.subjects(RDF.type, VG.Videojuego), key=str):
        studio = GRAPH.value(s, VG.esDesarrolladoPor)
        pub = GRAPH.value(s, VG.esPublicadoPor)
        franchise = GRAPH.value(s, VG.formaParteDe)
        sequel_of = GRAPH.value(s, VG.esSecuelaDe)
        wikidata_uri = GRAPH.value(s, OWL.sameAs)
        platforms = [str(GRAPH.value(p, RDFS.label) or short_name(str(p))) for p in GRAPH.objects(s, VG.estaDisponibleEn)]
        genres = [str(GRAPH.value(g, RDFS.label) or short_name(str(g))) for g in GRAPH.objects(s, VG.perteneceAGenero)]

        games.append(
            {
                "id": short_name(str(s)),
                "uri": str(s),
                "title": str(GRAPH.value(s, VG.titulo) or ""),
                "year": int(GRAPH.value(s, VG.anioLanzamiento) or 0),
                "esrb": str(GRAPH.value(s, VG.clasificacionESRB) or ""),
                "metacritic": float(GRAPH.value(s, VG.puntuacionMetacritic) or 0.0),
                "description": str(GRAPH.value(s, DC.description) or ""),
                "studio": str(GRAPH.value(studio, RDFS.label) or "") if studio else "",
                "studioCountry": str(GRAPH.value(studio, VG.paisOrigen) or "") if studio else "",
                "publisher": str(GRAPH.value(pub, RDFS.label) or "") if pub else "",
                "platforms": sorted(platforms),
                "genres": sorted(genres),
                "franchise": str(GRAPH.value(franchise, VG.nombreFranquicia) or "") if franchise else None,
                "sequelOf": str(GRAPH.value(sequel_of, VG.titulo) or "") if sequel_of else None,
                "wikidataUri": str(wikidata_uri) if wikidata_uri else None,
                "wikidataId": short_name(str(wikidata_uri)) if wikidata_uri else None,
            }
        )
    games.sort(key=lambda x: (-x["metacritic"], x["title"]))
    return games


def execute_sparql(query_str: str) -> dict:
    res = GRAPH.query(query_str)
    if res.type == "ASK":
        return {"type": "ASK", "result": bool(res.askAnswer)}
    if res.type == "CONSTRUCT":
        ttl = res.graph.serialize(format="turtle")
        return {"type": "CONSTRUCT", "turtle": ttl, "tripleCount": len(res.graph)}
    columns = [str(v) for v in res.vars]
    rows = []
    for row in res:
        rows.append({col: (str(val) if val is not None else "") for col, val in zip(columns, row)})
    return {"type": "SELECT", "columns": columns, "rows": rows}


def fetch_wikidata_enrichment(game_id: str) -> dict:
    games = {g["id"]: g for g in get_games()}
    game = games.get(game_id)
    if not game:
        raise ValueError(f"Videojuego '{game_id}' no encontrado en el grafo RDF.")
    if not game["wikidataId"]:
        raise ValueError(f"'{game_id}' no tiene un enlace owl:sameAs hacia Wikidata.")

    qid = game["wikidataId"]
    sparql_query = f"""SELECT ?itemDescription ?pubDate ?officialSite ?image
       (GROUP_CONCAT(DISTINCT ?directorLabel; separator=", ") AS ?directors)
       (GROUP_CONCAT(DISTINCT ?composerLabel; separator=", ") AS ?composers)
       (GROUP_CONCAT(DISTINCT ?awardLabel; separator=" | ") AS ?awards)
WHERE {{
  BIND(wd:{qid} AS ?item)
  OPTIONAL {{ ?item schema:description ?itemDescription . FILTER(LANG(?itemDescription) = "es") }}
  OPTIONAL {{ ?item wdt:P577 ?pubDate . }}
  OPTIONAL {{ ?item wdt:P856 ?officialSite . }}
  OPTIONAL {{ ?item wdt:P18 ?image . }}
  OPTIONAL {{
    ?item wdt:P57 ?director .
    ?director rdfs:label ?directorLabel .
    FILTER(LANG(?directorLabel) IN ("es", "en"))
  }}
  OPTIONAL {{
    ?item wdt:P86 ?composer .
    ?composer rdfs:label ?composerLabel .
    FILTER(LANG(?composerLabel) IN ("es", "en"))
  }}
  OPTIONAL {{
    ?item wdt:P166 ?award .
    ?award rdfs:label ?awardLabel .
    FILTER(LANG(?awardLabel) = "en")
  }}
}}
GROUP BY ?itemDescription ?pubDate ?officialSite ?image
LIMIT 1"""

    if qid in _WIKIDATA_CACHE:
        ext = _WIKIDATA_CACHE[qid]
        from_cache = True
    else:
        resp = requests.get(
            WIKIDATA_ENDPOINT,
            params={"query": sparql_query, "format": "json"},
            headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"},
            timeout=15,
        )
        resp.raise_for_status()
        bindings = resp.json().get("results", {}).get("bindings", [])
        b = bindings[0] if bindings else {}

        def val(key: str) -> str:
            return b.get(key, {}).get("value", "")

        def dedupe_csv(text: str) -> str:
            seen = []
            for part in [p.strip() for p in text.split(",") if p.strip()]:
                if part not in seen:
                    seen.append(part)
            return ", ".join(seen)

        awards_raw = []
        for a in [x.strip() for x in val("awards").split("|") if x.strip()]:
            if a not in awards_raw:
                awards_raw.append(a)
        ext = {
            "qid": qid,
            "uri": game["wikidataUri"],
            "descriptionEs": val("itemDescription") or "Sin descripción en español en Wikidata.",
            "releaseDate": val("pubDate")[:10] if val("pubDate") else "",
            "officialSite": val("officialSite"),
            "imageUrl": val("image"),
            "directors": dedupe_csv(val("directors")),
            "composers": dedupe_csv(val("composers")),
            "awards": awards_raw[:6],
            "totalAwardsFound": len(awards_raw),
        }
        _WIKIDATA_CACHE[qid] = ext
        from_cache = False

    integrated = {
        "titulo": game["title"],
        "uriLocal": game["uri"],
        "uriExterna": game["wikidataUri"],
        "fuenteLocal": {
            "estudio": f"{game['studio']} ({game['studioCountry']})",
            "distribuidora": game["publisher"],
            "generos": game["genres"],
            "plataformas": game["platforms"],
            "metacritic": game["metacritic"],
            "esrb": game["esrb"],
        },
        "enriquecimientoWikidata": ext,
    }
    return {
        "local": game,
        "external": ext,
        "integrated": integrated,
        "sparqlQuery": sparql_query,
        "cached": from_cache,
    }


class ApiHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/summary":
            self.send_json(build_summary())
            return
        if parsed.path == "/api/games":
            self.send_json({"games": get_games()})
            return
        if parsed.path == "/api/queries":
            items = []
            for path in sorted(QUERIES_DIR.glob("*.sparql")):
                meta = QUERY_META.get(path.name, {"title": path.stem, "kind": "SPARQL", "purpose": ""})
                items.append(
                    {
                        "id": path.name,
                        "title": meta["title"],
                        "kind": meta["kind"],
                        "purpose": meta["purpose"],
                        "sparql": path.read_text(encoding="utf-8").strip(),
                    }
                )
            self.send_json({"queries": items})
            return
        if parsed.path == "/api/external":
            qs = parse_qs(parsed.query)
            game_id = (qs.get("id") or [""])[0]
            try:
                self.send_json(fetch_wikidata_enrichment(game_id))
            except ValueError as err:
                self.send_json({"error": str(err)}, status=404)
            except Exception as err:
                self.send_json({"error": f"Error consultando Wikidata: {err}"}, status=502)
            return

        if FRONTEND_DIST.exists():
            super().do_GET()
        else:
            self.send_json({"status": "API activa", "docs": "Ejecute el frontend React en /frontend"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/sparql":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            try:
                data = json.loads(raw)
                query_str = data.get("query", "").strip()
                if not query_str:
                    self.send_json({"error": "La consulta SPARQL está vacía."}, status=400)
                    return
                self.send_json(execute_sparql(query_str))
            except Exception as err:
                self.send_json({"error": f"Error ejecutando SPARQL: {err}"}, status=400)
            return
        self.send_json({"error": "Ruta no encontrada"}, status=404)


def main() -> None:
    directory = str(FRONTEND_DIST if FRONTEND_DIST.exists() else BASE_DIR)
    handler = partial(ApiHandler, directory=directory)
    server = ThreadingHTTPServer(("0.0.0.0", 8000), handler)
    print("Servidor Web Semantica escuchando en http://localhost:8000")
    server.serve_forever()


if __name__ == "__main__":
    main()
