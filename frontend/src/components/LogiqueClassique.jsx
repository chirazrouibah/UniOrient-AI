import { useEffect, useState } from "react";
import "./LogiqueClassique.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const ONGLETS = [
  { id: "regles", label: "Règles" },
  { id: "analyse", label: "Analyser un profil" },
  { id: "profils", label: "10 profils test" },
  { id: "formules", label: "Formules" },
];

const SPECIALITES = [
  { code: "IA", label: "Intelligence Artificielle" },
  { code: "GL", label: "Génie Logiciel" },
  { code: "CYS", label: "Cybersécurité" },
];

const EXEMPLES = {
  prop: ["(P & Q) -> R", "!(A | B) <-> (!A & !B)", "P & !P"],
  fol: [
    "forall x (Etudiant(x) -> Intelligent(x))",
    "forall x exists y Aime(x, y)",
    "exists x (Etudiant(x) & forall y Aime(x, y))",
  ],
};

async function appel(chemin, token, options = {}) {
  const reponse = await fetch(API_URL + chemin, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
  });
  const donnees = await reponse.json().catch(() => null);
  if (!reponse.ok) {
    const detail = typeof donnees?.detail === "string" ? donnees.detail : `Erreur ${reponse.status}`;
    throw new Error(detail);
  }
  return donnees;
}

/* ============================================================
   Composants d'affichage
   ============================================================ */

function Alerte({ message }) {
  if (!message) return null;
  return <div className="lc-alert">{message}</div>;
}

function Chips({ items, variant }) {
  if (!items.length) return <span className="lc-empty">Aucun</span>;
  return (
    <div className="lc-chips">
      {items.map((item) => (
        <span key={item} className={`lc-chip ${variant ?? ""}`}>
          {item}
        </span>
      ))}
    </div>
  );
}

function ListeConclusions({ items, vide }) {
  if (!items.length) return <p className="lc-empty">{vide}</p>;
  return (
    <ul className="lc-list">
      {items.map((c) => (
        <li key={c.code}>
          <strong>{c.specialite}</strong>
          <span className="lc-why lc-mono">{c.regle}</span>
        </li>
      ))}
    </ul>
  );
}

function Resultat({ data }) {
  const { profil } = data;
  return (
    <>
      {data.notes_manquantes?.length > 0 && (
        <div className="lc-card">
          <h2>Notes manquantes</h2>
          <p className="lc-sub">
            Note absente : {data.notes_manquantes.join(", ")}. En logique classique, Moyenne_OK ne peut pas être démontré sans les 3 notes, donc aucune règle d'accès ne se déclenche. (Le raisonnement par défaut, lui, peut conclure.)
          </p>
        </div>
      )}
      {data.resultat_final && (
        <div className="lc-card lc-reco">
          <h2>Résultat final</h2>
          <p className="lc-sub">Spécialité attribuée selon la règle des moyennes (deux matières, moyenne strictement supérieure à 10). Ce n'est pas une décision officielle d'admission.</p>
          {data.resultat_final.statut === "ok" && (
            <>
              <p><strong style={{ color: "#22c55e" }}>{data.resultat_final.specialite}</strong></p>
              <p className="lc-empty">{data.resultat_final.message}</p>
              <p className="lc-empty">
                Moyennes : IA {formaterMoyenne(data.resultat_final.moyennes.IA)} · GL {formaterMoyenne(data.resultat_final.moyennes.GL)} · Cybersécurité {formaterMoyenne(data.resultat_final.moyennes.CYS)}
              </p>
            </>
          )}
          {data.resultat_final.statut === "en_attente" && (
            <p className="lc-empty">
              {data.resultat_final.message}
              {data.resultat_final.manquantes?.length > 0 && ` Notes manquantes : ${data.resultat_final.manquantes.join(", ")}.`}
            </p>
          )}
        </div>
      )}

      <div className="lc-card">
        {profil.nom && <h2>{profil.nom}</h2>}
        <div className="lc-profile-line">
          {profil.matricule && (
            <span>
              Matricule : <strong>{profil.matricule}</strong>
            </span>
          )}
          <span>
            Algo : <strong>{profil.algo ?? "absente"}</strong>
          </span>
          <span>
            Prog : <strong>{profil.prog ?? "absente"}</strong>
          </span>
          <span>
            Maths : <strong>{profil.maths ?? "absente"}</strong>
          </span>
          <span>
            Moyenne : <strong>{profil.moyenne ?? "—"}</strong>
          </span>
          <span>
            Intérêts : <strong>{profil.interets.join(", ") || "aucun"}</strong>
          </span>
        </div>
        <h3>Faits initiaux</h3>
        <Chips items={data.faits_initiaux} />
      </div>

      <div className="lc-card">
        <h3>Spécialités accessibles</h3>
        <ListeConclusions items={data.accessibles} vide="Aucune spécialité accessible." />
      </div>

      <div className="lc-card">
        <h3>Faits déduits (chaînage avant)</h3>
        {data.faits_deduits.length ? (
          <ul className="lc-list">
            {data.faits_deduits.map((d) => (
              <li key={d.fait}>
                <span className="lc-chip is-ok">{d.fait}</span>
                <span className="lc-why lc-mono">{d.regle}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="lc-empty">Aucun fait déduit.</p>
        )}
      </div>

      <div className="lc-card">
        <h3>Audit des règles</h3>
        <p className="lc-sub">Pour chaque règle : conditions satisfaites et conditions manquantes.</p>
        <div className="lc-table-wrap">
          <table>
            <thead>
              <tr>
                <th>Règle</th>
                <th>Satisfaites</th>
                <th>Manquantes</th>
                <th>Appliquée</th>
              </tr>
            </thead>
            <tbody>
              {data.details_regles.map((r) => (
                <tr key={r.numero}>
                  <td>R{r.numero}</td>
                  <td>{r.satisfaites.join(", ") || "—"}</td>
                  <td className={r.manquantes.length ? "is-false" : ""}>
                    {r.manquantes.join(", ") || "—"}
                  </td>
                  <td className={r.appliquee ? "is-true" : "is-false"}>{r.appliquee ? "Oui" : "Non"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="lc-card">
        <h3>Vérification par résolution</h3>
        <p className="lc-sub">Règles ∧ faits ∧ ¬but est-il insatisfiable ? (Γ ⊨ but)</p>
        <div className="lc-chips">
          {data.verification.map((v) => (
            <span
              key={v.but}
              className={`lc-chip ${!v.coherent ? "is-warn" : v.demontre ? "is-ok" : ""}`}
              title={v.coherent ? "Cohérent avec le chaînage avant" : "Incohérence détectée"}
            >
              {v.demontre ? "✔" : "✘"} {v.but}
            </span>
          ))}
        </div>
      </div>
    </>
  );
}

/* ============================================================
   Onglet 1 : Règles
   ============================================================ */

function OngletRegles({ token }) {
  const [data, setData] = useState(null);
  const [erreur, setErreur] = useState("");

  useEffect(() => {
    let actif = true;
    appel("/logique/regles", token)
      .then((d) => actif && setData(d))
      .catch((e) => actif && setErreur(e.message));
    return () => {
      actif = false;
    };
  }, [token]);

  if (erreur) return <Alerte message={erreur} />;
  if (!data) return <p className="lc-empty">Chargement…</p>;

  return (
    <>
      <div className="lc-card">
        <h2>Seuils</h2>
        <div className="lc-chips">
          <span className="lc-chip">Moyenne ≥ {data.seuils.moyenne}</span>
          <span className="lc-chip">Module « OK » ≥ {data.seuils.acces}</span>
        </div>
      </div>
      <div className="lc-card">
        <h2>Base de règles</h2>
        <p className="lc-sub">Chaque règle est écrite en logique propositionnelle et en logique du premier ordre.</p>
        {data.regles.map((r) => (
          <div className="lc-rule" key={r.numero}>
            <span className="lc-rule-id">R{r.numero}</span>
            <code className="lc-formula lc-mono">
              <small>Texte</small>
              {r.texte}
            </code>
            <code className="lc-formula lc-mono">
              <small>Propositionnelle</small>
              {r.propositionnelle}
            </code>
            <code className="lc-formula lc-mono">
              <small>Premier ordre</small>
              {r.premier_ordre}
            </code>
          </div>
        ))}
      </div>
    </>
  );
}

/* ============================================================
   Onglet 2 : Analyser un profil
   ============================================================ */

function formaterMoyenne(valeur) {
  if (valeur === null || valeur === undefined) return "—"
  return valeur.toFixed(2).replace(".", ",")
}

function ChampNote({ label, valeur, absent = false, onChange, onAbsent }) {
  return (
    <div className="lc-field">
      <label>
        <span>{label}</span>
        <strong>{absent ? "absente" : `${valeur} / 20`}</strong>
      </label>
      <input
        type="range"
        min="0"
        max="20"
        step="0.5"
        value={valeur}
        disabled={absent}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      {onAbsent && (
        <label style={{ display: "flex", gap: 6, alignItems: "center", marginTop: 6 }}>
          <input type="checkbox" checked={absent} onChange={(e) => onAbsent(e.target.checked)} />
          <span>Note absente (inconnue)</span>
        </label>
      )}
    </div>
  );
}

function OngletAnalyse({ token, monProfil }) {
  const [algo, setAlgo] = useState(14);
  const [prog, setProg] = useState(14);
  const [maths, setMaths] = useState(14);
  const [absent, setAbsent] = useState({ algo: false, prog: false, maths: false });
  const [interet, setInteret] = useState("IA");
  const [data, setData] = useState(null);
  const [erreur, setErreur] = useState("");
  const [charge, setCharge] = useState(false);

  const lancer = async (chemin, options) => {
    setCharge(true);
    setErreur("");
    try {
      setData(await appel(chemin, token, options));
    } catch (e) {
      setData(null);
      setErreur(e.message);
    } finally {
      setCharge(false);
    }
  };

  const analyser = () =>
    lancer("/logique/analyse", {
      method: "POST",
      body: JSON.stringify({
        algo: absent.algo ? null : algo,
        prog: absent.prog ? null : prog,
        maths: absent.maths ? null : maths,
        interets: [interet],
      }),
    });

  return (
    <>
      <div className="lc-card">
        <h2>Profil à analyser</h2>
        <p className="lc-sub">Simule un profil, ou analyse directement ton propre profil (notes + intérêts).</p>
        <div className="lc-grid">
          <div>
            <ChampNote
              label="Algorithmique"
              valeur={algo}
              absent={absent.algo}
              onChange={setAlgo}
              onAbsent={(v) => setAbsent((a) => ({ ...a, algo: v }))}
            />
            <ChampNote
              label="Programmation"
              valeur={prog}
              absent={absent.prog}
              onChange={setProg}
              onAbsent={(v) => setAbsent((a) => ({ ...a, prog: v }))}
            />
            <ChampNote
              label="Mathématiques"
              valeur={maths}
              absent={absent.maths}
              onChange={setMaths}
              onAbsent={(v) => setAbsent((a) => ({ ...a, maths: v }))}
            />
          </div>
          <div>
            <div className="lc-field">
              <label>
                <span>Intérêt (une seule spécialité)</span>
              </label>
              <div className="lc-chips">
                {SPECIALITES.map((s) => (
                  <button
                    type="button"
                    key={s.code}
                    className={`lc-chip lc-toggle ${interet === s.code ? "is-on" : ""}`}
                    onClick={() => setInteret(s.code)}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            </div>
            <div className="lc-row">
              <button type="button" className="lc-btn" onClick={analyser} disabled={charge}>
                {charge ? "Analyse…" : "Analyser"}
              </button>
              {monProfil && (
                <button
                  type="button"
                  className="lc-btn is-ghost"
                  onClick={() => lancer("/logique/mon-profil")}
                  disabled={charge}
                >
                  Utiliser mon profil
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
      <Alerte message={erreur} />
      {data && <Resultat data={data} />}
    </>
  );
}

/* ============================================================
   Onglet 3 : 10 profils test
   ============================================================ */

function OngletProfils({ token }) {
  const [liste, setListe] = useState(null);
  const [choisi, setChoisi] = useState(0);
  const [erreur, setErreur] = useState("");

  useEffect(() => {
    let actif = true;
    appel("/logique/profils-test", token)
      .then((d) => actif && setListe(d))
      .catch((e) => actif && setErreur(e.message));
    return () => {
      actif = false;
    };
  }, [token]);

  if (erreur) return <Alerte message={erreur} />;
  if (!liste) return <p className="lc-empty">Chargement…</p>;

  const abreger = (items, prefixe) => items.map((c) => c.code.replace(prefixe, "")).join(", ") || "—";

  return (
    <>
      <div className="lc-card">
        <h2>Tableau récapitulatif</h2>
        <p className="lc-sub">Clique sur une ligne pour voir le détail du raisonnement.</p>
        <div className="lc-table-wrap">
          <table>
            <thead>
              <tr>
                <th>Étudiante</th>
                <th>Algo</th>
                <th>Prog</th>
                <th>Maths</th>
                <th>Moy.</th>
                <th>Intérêts</th>
                <th>Accessibles</th>
                <th>Recommandées</th>
                <th>Résultat final</th>
              </tr>
            </thead>
            <tbody>
              {liste.map((d, i) => (
                <tr
                  key={d.profil.matricule ?? i}
                  className={`is-click ${i === choisi ? "is-selected" : ""}`}
                  onClick={() => setChoisi(i)}
                >
                  <td>{d.profil.nom}</td>
                  <td>{d.profil.algo}</td>
                  <td>{d.profil.prog}</td>
                  <td>{d.profil.maths}</td>
                  <td>{d.profil.moyenne}</td>
                  <td>{d.profil.interets.join(", ") || "—"}</td>
                  <td>{abreger(d.accessibles, "Acces_")}</td>
                  <td className={d.recommandees.length ? "is-true" : ""}>{abreger(d.recommandees, "Reco_")}</td>
                  <td className={d.resultat_final?.statut === "ok" ? "is-true" : ""}>
                    {d.resultat_final?.statut === "en_attente"
                      ? <span className="lc-empty">En attente</span>
                      : (d.resultat_final?.specialite ?? "—")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <Resultat data={liste[choisi]} />
    </>
  );
}

/* ============================================================
   Onglet 4 : Formules (propositionnel et premier ordre)
   ============================================================ */

function Bloc({ titre, children }) {
  return (
    <div className="lc-card">
      <h3>{titre}</h3>
      {children}
    </div>
  );
}

function ResultatProp({ d }) {
  const fermees = d.tableau.filter((b) => b.fermee).length;
  return (
    <>
      <div className="lc-grid">
        <Bloc titre="Formule">
          <code className="lc-formula lc-mono">{d.initiale}</code>
          <span className="lc-sub">Variables : {d.variables.join(", ")}</span>
        </Bloc>
        <Bloc titre="Forme normale négative (NNF)">
          <code className="lc-formula lc-mono">{d.nnf}</code>
        </Bloc>
        <Bloc titre="Forme normale conjonctive (FNC)">
          <code className="lc-formula lc-mono">{d.fnc}</code>
        </Bloc>
        <Bloc titre="Forme normale disjonctive (FND)">
          <code className="lc-formula lc-mono">{d.fnd}</code>
        </Bloc>
      </div>

      <Bloc titre="Table de vérité">
        <div className="lc-table-wrap">
          <table>
            <thead>
              <tr>
                {d.table.variables.map((v) => (
                  <th key={v}>{v}</th>
                ))}
                <th>Résultat</th>
              </tr>
            </thead>
            <tbody>
              {d.table.lignes.map((l, i) => (
                <tr key={i}>
                  {l.valeurs.map((v, j) => (
                    <td key={j} className={v ? "is-true" : "is-false"}>
                      {v ? "V" : "F"}
                    </td>
                  ))}
                  <td className={l.resultat ? "is-true" : "is-false"}>
                    <strong>{l.resultat ? "V" : "F"}</strong>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Nature : <span className="lc-nature">{d.nature}</span>
          <span className="lc-nature">{d.satisfiable ? "satisfiable" : "insatisfiable"}</span>
        </p>
      </Bloc>

      <Bloc titre="Tableau sémantique">
        <p className="lc-sub">
          {fermees} branche(s) fermée(s), {d.tableau.length - fermees} ouverte(s).
        </p>
        {d.tableau.map((b, i) => (
          <div key={i} className={`lc-branch lc-mono ${b.fermee ? "is-closed" : "is-open"}`}>
            Branche {i + 1} : {b.litteraux.join(", ")} — {b.fermee ? "fermée ✘" : "ouverte ✔"}
          </div>
        ))}
      </Bloc>
    </>
  );
}

function ResultatFol({ d }) {
  const etapes = [
    ["1. Formule initiale", d.initiale],
    ["2. Forme NNF", d.nnf],
    ["3. Forme prénexe", d.prenexe],
    ["4. Forme de Skolem", d.skolem],
    ["5. Sans quantificateurs universels", d.sans_universels],
  ];
  return (
    <>
      <Bloc titre="Transformations">
        {etapes.map(([titre, valeur]) => (
          <code key={titre} className="lc-formula lc-mono">
            <small>{titre}</small>
            {valeur}
          </code>
        ))}
      </Bloc>
      <div className="lc-grid">
        <Bloc titre="Variables libres">
          <Chips items={d.libres} />
        </Bloc>
        <Bloc titre="Variables liées">
          <Chips items={d.liees} />
        </Bloc>
      </div>
    </>
  );
}

function OngletFormules({ token }) {
  const [mode, setMode] = useState("prop");
  const [expression, setExpression] = useState(EXEMPLES.prop[0]);
  const [data, setData] = useState(null);
  const [erreur, setErreur] = useState("");
  const [charge, setCharge] = useState(false);

  const changerMode = (nouveau) => {
    setMode(nouveau);
    setExpression(EXEMPLES[nouveau][0]);
    setData(null);
    setErreur("");
  };

  const evaluer = async () => {
    setCharge(true);
    setErreur("");
    try {
      setData(await appel("/logique/formule", token, { method: "POST", body: JSON.stringify({ mode, expression }) }));
    } catch (e) {
      setData(null);
      setErreur(e.message);
    } finally {
      setCharge(false);
    }
  };

  return (
    <>
      <div className="lc-card">
        <h2>Tester une formule</h2>
        <div className="lc-row" style={{ marginBottom: 14 }}>
          <button
            type="button"
            className={`lc-chip lc-toggle ${mode === "prop" ? "is-on" : ""}`}
            onClick={() => changerMode("prop")}
          >
            Logique propositionnelle
          </button>
          <button
            type="button"
            className={`lc-chip lc-toggle ${mode === "fol" ? "is-on" : ""}`}
            onClick={() => changerMode("fol")}
          >
            Premier ordre
          </button>
        </div>
        <div className="lc-field">
          <input
            type="text"
            className="lc-mono"
            value={expression}
            readOnly
            onKeyDown={(e) => e.key === "Enter" && expression.trim() && evaluer()}
            placeholder="Choisis un exemple ci-dessous"
          />
        </div>
        <div className="lc-row">
          <button type="button" className="lc-btn" onClick={evaluer} disabled={charge || !expression.trim()}>
            {charge ? "Calcul…" : "Analyser la formule"}
          </button>
          {EXEMPLES[mode].map((ex) => (
            <button type="button" key={ex} className="lc-chip lc-toggle lc-mono" onClick={() => setExpression(ex)}>
              {ex}
            </button>
          ))}
        </div>
        <p className="lc-sub" style={{ marginTop: 14 }}>
          Opérateurs : <span className="lc-mono">! ~ ¬ &amp; ∧ | ∨ -&gt; &lt;-&gt;</span>
          {mode === "fol" && (
            <>
              {" "}
              — quantificateurs : <span className="lc-mono">forall</span>, <span className="lc-mono">exists</span>
            </>
          )}
        </p>
      </div>
      <Alerte message={erreur} />
      {data?.mode === "prop" && <ResultatProp d={data} />}
      {data?.mode === "fol" && <ResultatFol d={data} />}
    </>
  );
}

/* ============================================================
   Page principale
   ============================================================ */

// avecFond : affiche le fond "aurora" du site (a utiliser seulement si la page n'est pas deja dans .aurora)
// monProfil : affiche le bouton "Utiliser mon profil" (reserve aux etudiants, pas a l'admin)
export default function LogiqueClassique({ token, avecFond = false, monProfil = false }) {
  const jeton = token ?? localStorage.getItem("token") ?? "";
  const [onglet, setOnglet] = useState("regles");

  const page = (
    <div className="lc">
      <div className="lc-wrap">
        <header className="lc-head">
          <h1>Raisonnement en logique classique</h1>
          <p>Faits, règles, chaînage avant, résolution propositionnelle et logique du premier ordre.</p>
        </header>

        <nav className="lc-tabs">
          {ONGLETS.map((o) => (
            <button
              type="button"
              key={o.id}
              className={`lc-tab ${onglet === o.id ? "is-active" : ""}`}
              onClick={() => setOnglet(o.id)}
            >
              {o.label}
            </button>
          ))}
        </nav>

        {onglet === "regles" && <OngletRegles token={jeton} />}
        {onglet === "analyse" && <OngletAnalyse token={jeton} monProfil={monProfil} />}
        {onglet === "profils" && <OngletProfils token={jeton} />}
        {onglet === "formules" && <OngletFormules token={jeton} />}
      </div>
    </div>
  );

  if (!avecFond) return page;

  return (
    <div className="aurora">
      <div className="aurora-blob blob-1" />
      <div className="aurora-blob blob-2" />
      <div className="aurora-blob blob-3" />
      <div className="app-shell">{page}</div>
    </div>
  );
}
