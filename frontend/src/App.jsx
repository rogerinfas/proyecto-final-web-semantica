import React, { useEffect, useState } from "react";

const TABS = [
  { id: "catalog", label: "1. Catálogo RDF" },
  { id: "sparql", label: "2. Consultas SPARQL" },
  { id: "wikidata", label: "3. Integración Wikidata" },
  { id: "ontology", label: "4. Ontología y Alineación" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("catalog");
  const [summary, setSummary] = useState(null);
  const [games, setGames] = useState([]);
  const [queries, setQueries] = useState([]);
  const [genreFilter, setGenreFilter] = useState("ALL");

  // Estado SPARQL
  const [selectedQueryId, setSelectedQueryId] = useState("");
  const [sparqlText, setSparqlText] = useState("");
  const [sparqlResult, setSparqlResult] = useState(null);
  const [sparqlLoading, setSparqlLoading] = useState(false);
  const [sparqlError, setSparqlError] = useState("");

  // Estado Wikidata
  const [selectedGameId, setSelectedGameId] = useState("TheLegendOfZeldaBOTW");
  const [extData, setExtData] = useState(null);
  const [extLoading, setExtLoading] = useState(false);
  const [extError, setExtError] = useState("");

  useEffect(() => {
    Promise.all([
      fetch("/api/summary").then((r) => r.json()),
      fetch("/api/games").then((r) => r.json()),
      fetch("/api/queries").then((r) => r.json()),
    ])
      .then(([sumData, gamesData, qData]) => {
        setSummary(sumData);
        setGames(gamesData.games || []);
        const list = qData.queries || [];
        setQueries(list);
        if (list.length > 0) {
          setSelectedQueryId(list[0].id);
          setSparqlText(list[0].sparql);
          runSparql(list[0].sparql);
        }
      })
      .catch(() => {});
  }, []);

  async function runSparql(queryOverride) {
    const q = typeof queryOverride === "string" ? queryOverride : sparqlText;
    if (!q.trim()) return;
    setSparqlLoading(true);
    setSparqlError("");
    try {
      const res = await fetch("/api/sparql", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Error en SPARQL");
      setSparqlResult(data);
    } catch (err) {
      setSparqlError(err.message);
      setSparqlResult(null);
    } finally {
      setSparqlLoading(false);
    }
  }

  async function loadExternal(gameIdOverride) {
    const id = typeof gameIdOverride === "string" ? gameIdOverride : selectedGameId;
    setExtLoading(true);
    setExtError("");
    try {
      const res = await fetch(`/api/external?id=${encodeURIComponent(id)}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Error consultando Wikidata");
      setExtData(data);
    } catch (err) {
      setExtError(err.message);
      setExtData(null);
    } finally {
      setExtLoading(false);
    }
  }

  function openWikidataFor(gameId) {
    setSelectedGameId(gameId);
    setActiveTab("wikidata");
    loadExternal(gameId);
  }

  const allGenres = Array.from(new Set(games.flatMap((g) => g.genres))).sort();
  const filteredGames =
    genreFilter === "ALL" ? games : games.filter((g) => g.genres.includes(genreFilter));

  const currentQueryMeta = queries.find((q) => q.id === selectedQueryId);

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>Catálogo Semántico de Videojuegos</h1>
          <p className="subtitle">
            Ontología OWL 2 &bull; Grafo RDF/Turtle &bull; SPARQL &bull; Linked Data con Wikidata
          </p>
        </div>
        <div className="authors-badge">
          Universidad La Salle &bull; Web Semántica y Ontologías
        </div>
      </header>

      {summary && (
        <section className="kpi-grid">
          <div className="kpi-card">
            <span className="kpi-label">Triples Totales</span>
            <strong className="kpi-value">{summary.stats.totalTriples}</strong>
            <span className="kpi-sub">{summary.stats.baseTriples} base + alineación</span>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Clases OWL</span>
            <strong className="kpi-value">{summary.stats.classes}</strong>
            <span className="kpi-sub">{summary.stats.individuals} individuos</span>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Propiedades</span>
            <strong className="kpi-value">
              {summary.stats.objectProperties + summary.stats.datatypeProperties}
            </strong>
            <span className="kpi-sub">
              {summary.stats.objectProperties} objeto / {summary.stats.datatypeProperties} datos
            </span>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Alineación &amp; Enlaces</span>
            <strong className="kpi-value">{summary.stats.alignments}</strong>
            <span className="kpi-sub">{summary.stats.sameAsLinks} owl:sameAs (Wikidata)</span>
          </div>
        </section>
      )}

      <nav className="tabs">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={`tab-btn ${activeTab === t.id ? "active" : ""}`}
            onClick={() => {
              setActiveTab(t.id);
              if (t.id === "wikidata" && !extData && !extLoading) {
                loadExternal(selectedGameId);
              }
            }}
          >
            {t.label}
          </button>
        ))}
      </nav>

      {/* TAB 1: CATALOGO RDF */}
      {activeTab === "catalog" && (
        <section className="panel">
          <div className="panel-head">
            <div>
              <h2>Individuos del Grafo RDF (videojuegos.ttl)</h2>
              <p className="muted">
                Recursos identificados por URI en <code>http://ejemplo.org/ontologia/videojuegos#</code>
              </p>
            </div>
            <div className="filter-box">
              <label htmlFor="genreSel">Filtrar por género:</label>
              <select
                id="genreSel"
                value={genreFilter}
                onChange={(e) => setGenreFilter(e.target.value)}
              >
                <option value="ALL">Todos ({games.length})</option>
                {allGenres.map((g) => (
                  <option key={g} value={g}>
                    {g}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="cards-grid">
            {filteredGames.map((g) => (
              <article key={g.id} className="game-card">
                <div className="game-top">
                  <div>
                    <span className="uri-chip">vg:{g.id}</span>
                    <h3>{g.title}</h3>
                  </div>
                  <span className="score-badge">{g.metacritic.toFixed(1)}</span>
                </div>
                <p className="game-desc">{g.description}</p>
                <dl className="meta-list">
                  <div>
                    <dt>Estudio:</dt>
                    <dd>
                      {g.studio} ({g.studioCountry})
                    </dd>
                  </div>
                  <div>
                    <dt>Distribuidora:</dt>
                    <dd>{g.publisher}</dd>
                  </div>
                  <div>
                    <dt>Año / ESRB:</dt>
                    <dd>
                      {g.year} &bull; {g.esrb}
                    </dd>
                  </div>
                  <div>
                    <dt>Plataformas:</dt>
                    <dd>{g.platforms.join(", ")}</dd>
                  </div>
                  <div>
                    <dt>Géneros:</dt>
                    <dd>{g.genres.join(", ")}</dd>
                  </div>
                  {g.franchise && (
                    <div>
                      <dt>Franquicia:</dt>
                      <dd>{g.franchise}</dd>
                    </div>
                  )}
                  {g.sequelOf && (
                    <div>
                      <dt>Secuela de:</dt>
                      <dd>{g.sequelOf}</dd>
                    </div>
                  )}
                </dl>
                <div className="game-footer">
                  {g.wikidataId ? (
                    <span className="sameas-badge">owl:sameAs &rarr; wd:{g.wikidataId}</span>
                  ) : (
                    <span className="muted">Sin enlace externo</span>
                  )}
                  {g.wikidataId && (
                    <button className="btn-primary" onClick={() => openWikidataFor(g.id)}>
                      Integrar Wikidata &rarr;
                    </button>
                  )}
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* TAB 2: CONSULTAS SPARQL */}
      {activeTab === "sparql" && (
        <section className="panel">
          <div className="panel-head">
            <div>
              <h2>Motor de Consultas SPARQL (RDFLib)</h2>
              <p className="muted">
                Seleccione una de las 6 consultas predefinidas o edite el SPARQL libremente.
              </p>
            </div>
          </div>

          <div className="sparql-controls">
            <select
              value={selectedQueryId}
              onChange={(e) => {
                const q = queries.find((x) => x.id === e.target.value);
                setSelectedQueryId(e.target.value);
                if (q) {
                  setSparqlText(q.sparql);
                  runSparql(q.sparql);
                }
              }}
            >
              {queries.map((q) => (
                <option key={q.id} value={q.id}>
                  {q.title}
                </option>
              ))}
            </select>
            <button className="btn-primary" onClick={() => runSparql()} disabled={sparqlLoading}>
              {sparqlLoading ? "Ejecutando..." : "Ejecutar SPARQL"}
            </button>
          </div>

          {currentQueryMeta && (
            <div className="info-box">
              <strong>{currentQueryMeta.kind}:</strong> {currentQueryMeta.purpose}
            </div>
          )}

          <textarea
            className="sparql-editor"
            rows={10}
            value={sparqlText}
            onChange={(e) => setSparqlText(e.target.value)}
            spellCheck={false}
          />

          {sparqlError && <div className="error-box">{sparqlError}</div>}

          {sparqlResult && sparqlResult.type === "SELECT" && (
            <div className="table-wrap">
              <div className="result-meta">
                Resultados obtenidos: <strong>{sparqlResult.rows.length}</strong> filas
              </div>
              <table>
                <thead>
                  <tr>
                    {sparqlResult.columns.map((c) => (
                      <th key={c}>?{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {sparqlResult.rows.map((r, i) => (
                    <tr key={i}>
                      {sparqlResult.columns.map((c) => (
                        <td key={c}>{r[c]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {sparqlResult && sparqlResult.type === "ASK" && (
            <div className="ask-box">
              Resultado booleano (<code>ASK</code>):{" "}
              <strong className={sparqlResult.result ? "ok-text" : "no-text"}>
                {sparqlResult.result ? "TRUE (Verdadero)" : "FALSE (Falso)"}
              </strong>
            </div>
          )}

          {sparqlResult && sparqlResult.type === "CONSTRUCT" && (
            <div>
              <div className="result-meta">
                Grafo RDF generado (<code>CONSTRUCT</code>):{" "}
                <strong>{sparqlResult.tripleCount}</strong> triples en Turtle
              </div>
              <pre className="turtle-out">{sparqlResult.turtle}</pre>
            </div>
          )}
        </section>
      )}

      {/* TAB 3: INTEGRACION EXTERNA WIKIDATA */}
      {activeTab === "wikidata" && (
        <section className="panel">
          <div className="panel-head">
            <div>
              <h2>Integración en Vivo: Grafo RDF Local + Endpoint SPARQL de Wikidata</h2>
              <p className="muted">
                Usa el enlace <code>owl:sameAs</code> del grafo local para consultar{" "}
                <code>https://query.wikidata.org/sparql</code> en tiempo real.
              </p>
            </div>
            <div className="sparql-controls">
              <select
                value={selectedGameId}
                onChange={(e) => {
                  setSelectedGameId(e.target.value);
                  loadExternal(e.target.value);
                }}
              >
                {games
                  .filter((g) => g.wikidataId)
                  .map((g) => (
                    <option key={g.id} value={g.id}>
                      {g.title} (wd:{g.wikidataId})
                    </option>
                  ))}
              </select>
              <button className="btn-primary" onClick={() => loadExternal()} disabled={extLoading}>
                {extLoading ? "Consultando..." : "Consultar Wikidata"}
              </button>
            </div>
          </div>

          {extError && <div className="error-box">{extError}</div>}

          {extData && (
            <>
              <div className="integration-grid">
                <div className="source-card local">
                  <div className="source-badge">Fuente 1: Grafo RDF Local (Turtle)</div>
                  <h3>{extData.local.title}</h3>
                  <p className="uri-line">{extData.local.uri}</p>
                  <dl className="meta-list">
                    <div>
                      <dt>Estudio:</dt>
                      <dd>{extData.local.studio}</dd>
                    </div>
                    <div>
                      <dt>Distribuidora:</dt>
                      <dd>{extData.local.publisher}</dd>
                    </div>
                    <div>
                      <dt>Año / Metacritic:</dt>
                      <dd>
                        {extData.local.year} &bull; {extData.local.metacritic}
                      </dd>
                    </div>
                    <div>
                      <dt>Géneros:</dt>
                      <dd>{extData.local.genres.join(", ")}</dd>
                    </div>
                    <div>
                      <dt>Plataformas:</dt>
                      <dd>{extData.local.platforms.join(", ")}</dd>
                    </div>
                    <div>
                      <dt>Enlace Linked Data:</dt>
                      <dd>
                        <code>owl:sameAs wd:{extData.external.qid}</code>
                      </dd>
                    </div>
                  </dl>
                </div>

                <div className="source-card external">
                  <div className="source-badge ext">
                    Fuente 2: Endpoint SPARQL Wikidata ({extData.cached ? "caché" : "en vivo"})
                  </div>
                  <h3>Entidad {extData.external.qid}</h3>
                  <p className="uri-line">{extData.external.uri}</p>
                  <dl className="meta-list">
                    <div>
                      <dt>Descripción (ES):</dt>
                      <dd>{extData.external.descriptionEs}</dd>
                    </div>
                    <div>
                      <dt>Fecha publicación:</dt>
                      <dd>{extData.external.releaseDate || "No registrada"}</dd>
                    </div>
                    <div>
                      <dt>Director(es):</dt>
                      <dd>{extData.external.directors || "No especificado"}</dd>
                    </div>
                    <div>
                      <dt>Compositor(es):</dt>
                      <dd>{extData.external.composers || "No especificado"}</dd>
                    </div>
                    <div>
                      <dt>Sitio oficial:</dt>
                      <dd>
                        {extData.external.officialSite ? (
                          <a href={extData.external.officialSite} target="_blank" rel="noreferrer">
                            {extData.external.officialSite}
                          </a>
                        ) : (
                          "No registrado"
                        )}
                      </dd>
                    </div>
                    <div>
                      <dt>Premios ({extData.external.totalAwardsFound}):</dt>
                      <dd>
                        {extData.external.awards.length > 0
                          ? extData.external.awards.join(" · ")
                          : "Sin premios listados"}
                      </dd>
                    </div>
                  </dl>
                </div>
              </div>

              <div className="unified-box">
                <h3>Resultado Integrado (Fusión Semántica Local + Wikidata)</h3>
                <p>
                  El recurso local <code>vg:{extData.local.id}</code> se unifica mediante{" "}
                  <code>owl:sameAs</code> con <code>wd:{extData.external.qid}</code>, combinando la
                  clasificación local ({extData.local.genres.join(", ")}, Metacritic{" "}
                  {extData.local.metacritic}) con metadatos externos verificados (director:{" "}
                  <strong>{extData.external.directors || "N/D"}</strong>, fecha exacta:{" "}
                  <strong>{extData.external.releaseDate || "N/D"}</strong>, premios:{" "}
                  <strong>{extData.external.totalAwardsFound}</strong>).
                </p>
                <details>
                  <summary>Ver consulta SPARQL enviada al endpoint de Wikidata</summary>
                  <pre className="turtle-out">{extData.sparqlQuery}</pre>
                </details>
              </div>
            </>
          )}
        </section>
      )}

      {/* TAB 4: ONTOLOGIA Y ALINEACION */}
      {activeTab === "ontology" && summary && (
        <section className="panel">
          <div className="panel-head">
            <div>
              <h2>Estructura de la Ontología OWL 2 y Alineación de Esquemas</h2>
              <p className="muted">
                Clases, propiedades de objeto y correspondencias con Schema.org, DBpedia y Wikidata.
              </p>
            </div>
          </div>

          <div className="ontology-cols">
            <div>
              <h3>Clases OWL ({summary.classes.length})</h3>
              <ul className="onto-list">
                {summary.classes.map((c) => (
                  <li key={c.id}>
                    <strong>vg:{c.id}</strong> ({c.label})
                    <div className="muted">{c.comment}</div>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h3>Propiedades de Objeto ({summary.objectProperties.length})</h3>
              <ul className="onto-list">
                {summary.objectProperties.map((p) => (
                  <li key={p.id}>
                    <strong>vg:{p.id}</strong> ({p.label})
                    <div className="muted">
                      Dominio: <code>vg:{p.domain}</code> &rarr; Rango: <code>vg:{p.range}</code>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <h3>Alineación de Esquemas y Enlaces owl:sameAs ({summary.alignments.length})</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Recurso Local</th>
                  <th>Relación Semántica</th>
                  <th>Recurso / Vocabulario Externo</th>
                </tr>
              </thead>
              <tbody>
                {summary.alignments.map((a, idx) => (
                  <tr key={idx}>
                    <td>
                      <code>vg:{a.local}</code>
                    </td>
                    <td>
                      <span className="rel-pill">{a.relation}</span>
                    </td>
                    <td>
                      <code>{a.external}</code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
