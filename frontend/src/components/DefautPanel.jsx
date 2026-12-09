import { useEffect, useState } from "react";
import "./LogiqueClassique.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const ONGLETS = [
  { id: "regles", label: "Règles" },
  { id: "simulateur", label: "Analyser un profil" },
  { id: "profils", label: "Profils test" },
];

const SPECIALITES = [
  { code: "IA", label: "Intelligence Artificielle" },
  { code: "GL", label: "Génie Logiciel" },
  { code: "CS", label: "Cybersécurité" },
];

const REGLES_CHOIX = [
  {
    id: "RD7",
    texte: "Parmi les recommandations finales : intérêt coché, puis score le plus élevé, puis ordre IA > GL > CS.",
  },
  {
    id: "RD8",
    texte: "Sinon, parmi les spécialités accessibles, avec les mêmes priorités.",
  },
  {
    id: "RD9",
    texte: "Une spécialité retirée par une exception n'est jamais choisie ; si rien ne reste, aucun choix.",
  },
];

function formatCode(code) {
  return code.replace("Acces_", "Accès ").replace("Reco_", "Reco ");
}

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
          {formatCode(item)}
        </span>
      ))}
    </div>
  );
}

async function appel(chemin, token, apiUrl, options = {}) {
  const reponse = await fetch(apiUrl + chemin, {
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
   Onglet 1 : Règles
   ============================================================ */

function OngletRegles({ data }) {
  return (
    <>
      <div className="lc-card">
        <h2>Seuils</h2>
        <div className="lc-chips">
          <span className="lc-chip">Moyenne ≥ {data.seuils.moyenne}</span>
          <span className="lc-chip">Module « Accès » ≥ {data.seuils.acces}</span>
          <span className="lc-chip">Module « Élevé » ≥ {data.seuils.eleve}</span>
        </div>
      </div>

      <div className="lc-card">
        <h2>Règles par défaut</h2>
        <p className="lc-sub">
          Règle A : B / B. On conclut B provisoirement si la précondition A est établie ;
          une exception connue retire la conclusion (révision).
        </p>
        {data.regles.map((r) => (
          <div className="lc-rule" key={r.id}>
            <span className="lc-rule-id">{r.id}</span>
            <code className="lc-formula lc-mono">
              <small>Précondition</small>
              {r.precondition}
            </code>
            <code className="lc-formula lc-mono">
              <small>Conclusion par défaut</small>
              {r.conclusion}
            </code>
            <code className="lc-formula lc-mono">
              <small>Exceptions (révisent la conclusion)</small>
              {r.exceptions.length
                ? r.exceptions.map((e) => `${e.id} : ${e.condition}`).join("   ·   ")
                : "Aucune"}
            </code>
          </div>
        ))}
      </div>

      <div className="lc-card">
        <h2>Choix unique</h2>
        <p className="lc-sub">Le système retourne une seule spécialité.</p>
        {REGLES_CHOIX.map((r) => (
          <div className="lc-rule" key={r.id}>
            <span className="lc-rule-id">{r.id}</span>
            <code className="lc-formula lc-mono">
              <small>Texte</small>
              {r.texte}
            </code>
          </div>
        ))}
      </div>
    </>
  );
}

/* ============================================================
   Onglet 2 : Profils test
   ============================================================ */

function formaterMoyenne(valeur) {
  if (valeur === null || valeur === undefined) return "—";
  return valeur.toFixed(2).replace(".", ",");
}

function DetailDefaut({ item }) {
  const { profil, defaut, classique, resultat_final: rf } = item;
  return (
    <>
      <div className="lc-card">
        {profil.nom && <h2>{profil.nom}</h2>}
        <div className="lc-profile-line">
          {profil.matricule && (
            <span>
              Matricule : <strong>{profil.matricule}</strong>
            </span>
          )}
          <span>
            Algo : <strong>{profil.algo ?? "—"}</strong>
          </span>
          <span>
            Prog : <strong>{profil.prog ?? "—"}</strong>
          </span>
          <span>
            Maths : <strong>{profil.maths ?? "—"}</strong>
          </span>
          <span>
            Intérêts : <strong>{profil.interets?.join(", ") || "aucun"}</strong>
          </span>
        </div>
        <h3>Phase 1 : conclusions provisoires</h3>
        <Chips items={defaut.provisoire} />
        <h3>Phase 2 : conclusions finales</h3>
        <Chips items={defaut.finale} />
      </div>

      {defaut.revisions.length > 0 && (
        <div className="lc-alert">
          Révision effective : {defaut.revisions.map(formatCode).join(", ")}
        </div>
      )}

      {rf && (
        <div className="lc-card lc-reco">
          <h2>Résultat final</h2>
          <p className="lc-sub">Spécialité attribuée selon la règle des moyennes (deux matières, moyenne strictement supérieure à 10). Ce n'est pas une décision officielle d'admission.</p>
          {rf.statut === "ok" && (
            <>
              <p><strong style={{ color: "#22c55e" }}>{rf.specialite}</strong></p>
              <p className="lc-empty">{rf.message}</p>
              <p className="lc-empty">
                Moyennes : IA {formaterMoyenne(rf.moyennes.IA)} · GL {formaterMoyenne(rf.moyennes.GL)} · Cybersécurité {formaterMoyenne(rf.moyennes.CYS)}
              </p>
            </>
          )}
          {rf.statut === "en_attente" && (
            <p className="lc-empty">
              {rf.message}
              {rf.manquantes?.length > 0 && ` Notes manquantes : ${rf.manquantes.join(", ")}.`}
            </p>
          )}
        </div>
      )}

      <div className="lc-card">
        <h2>Justification des règles</h2>
        <ul className="lc-list">
          {defaut.details.map((d) => (
            <li key={d.regle}>
              <strong>{d.regle}</strong>
              <span className="lc-why lc-mono">{d.justification}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="lc-card">
        <h2>Comparaison avec le classique</h2>
        {classique ? (
          <>
            <p className="lc-sub">Accès :</p>
            <Chips items={classique.accessibles} />
            <p className="lc-sub">Recommandations :</p>
            <Chips items={classique.recommandations} />
          </>
        ) : (
          <p className="lc-empty">Non applicable : une note manque.</p>
        )}
      </div>
    </>
  );
}

function OngletProfils({ liste, choisi, setChoisi }) {
  const abreger = (codes) => codes.map((c) => c.replace(/^(Acces_|Reco_)/, "")).join(", ") || "—";
  const item = liste[choisi] ?? liste[0];

  return (
    <>
      <div className="lc-card">
        <h2>Tableau récapitulatif</h2>
        <p className="lc-sub">Clique sur une ligne pour voir le détail du raisonnement.</p>
        <div className="lc-table-wrap">
          <table>
            <thead>
              <tr>
                <th>Étudiant</th>
                <th>Algo</th>
                <th>Prog</th>
                <th>Maths</th>
                <th>Intérêts</th>
                <th>Révision</th>
                <th>Résultat final</th>
                <th>Classique</th>
              </tr>
            </thead>
            <tbody>
              {liste.map((x, i) => (
                <tr
                  key={i}
                  className={`is-click ${i === choisi ? "is-selected" : ""}`}
                  onClick={() => setChoisi(i)}
                >
                  <td>{x.profil.nom}</td>
                  <td>{x.profil.algo ?? "—"}</td>
                  <td>{x.profil.prog ?? "—"}</td>
                  <td>{x.profil.maths ?? "—"}</td>
                  <td>{x.profil.interets?.join(", ") || "—"}</td>
                  <td className={x.defaut.revisions.length ? "is-true" : ""}>
                    {x.defaut.revisions.length ? "Oui" : "—"}
                  </td>
                  <td className={x.resultat_final?.statut === "ok" ? "is-true" : ""}>
                    {x.resultat_final?.statut === "en_attente"
                      ? <span className="lc-empty">En attente</span>
                      : (x.resultat_final?.specialite ?? "—")}
                  </td>
                  <td>{x.classique ? abreger(x.classique.accessibles) : "n/a"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {item && <DetailDefaut item={item} />}
    </>
  );
}

/* ============================================================
   Onglet 2 : Analyser un profil (simulateur)
   ============================================================ */

function ChampNoteDefaut({ label, valeur, absent, onChange, onAbsent }) {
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
      <label style={{ display: "flex", gap: 6, alignItems: "center", marginTop: 6 }}>
        <input type="checkbox" checked={absent} onChange={(e) => onAbsent(e.target.checked)} />
        <span>Note absente (inconnue)</span>
      </label>
    </div>
  );
}

function OngletSimulateur({ token, apiUrl }) {
  const [notes, setNotes] = useState({ algo: 14, prog: 14, maths: 14 });
  const [absent, setAbsent] = useState({ algo: false, prog: false, maths: false });
  const [interet, setInteret] = useState("IA");
  const [data, setData] = useState(null);
  const [erreur, setErreur] = useState("");
  const [charge, setCharge] = useState(false);

  const majNote = (champ, valeur) => setNotes((n) => ({ ...n, [champ]: valeur }));
  const majAbsent = (champ, valeur) => setAbsent((a) => ({ ...a, [champ]: valeur }));

  const analyser = async () => {
    setCharge(true);
    setErreur("");
    try {
      const corps = {
        algo: absent.algo ? null : notes.algo,
        prog: absent.prog ? null : notes.prog,
        maths: absent.maths ? null : notes.maths,
        interets: interet ? [interet] : [],
      };
      setData(
        await appel("/defaut/analyse", token, apiUrl, {
          method: "POST",
          body: JSON.stringify(corps),
        })
      );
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
        <h2>Profil à analyser</h2>
        <p className="lc-sub">
          Simule un profil. Coche « Note absente » pour voir comment le raisonnement par défaut
          conclut avec les informations disponibles.
        </p>
        <div className="lc-grid">
          <div>
            <ChampNoteDefaut
              label="Algorithmique"
              valeur={notes.algo}
              absent={absent.algo}
              onChange={(v) => majNote("algo", v)}
              onAbsent={(v) => majAbsent("algo", v)}
            />
            <ChampNoteDefaut
              label="Programmation"
              valeur={notes.prog}
              absent={absent.prog}
              onChange={(v) => majNote("prog", v)}
              onAbsent={(v) => majAbsent("prog", v)}
            />
            <ChampNoteDefaut
              label="Mathématiques"
              valeur={notes.maths}
              absent={absent.maths}
              onChange={(v) => majNote("maths", v)}
              onAbsent={(v) => majAbsent("maths", v)}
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
            </div>
          </div>
        </div>
      </div>
      <Alerte message={erreur} />
      {data && <DetailDefaut item={data} />}
    </>
  );
}

/* ============================================================
   Page
   ============================================================ */

export default function DefautPanel({ token, apiUrl = API_URL }) {
  const [onglet, setOnglet] = useState("regles");
  const [regles, setRegles] = useState(null);
  const [profils, setProfils] = useState(null);
  const [choisi, setChoisi] = useState(0);
  const [erreur, setErreur] = useState("");

  useEffect(() => {
    let actif = true;
    Promise.all([
      appel("/defaut/regles", token, apiUrl),
      appel("/defaut/profils-test", token, apiUrl),
    ])
      .then(([r, p]) => {
        if (!actif) return;
        setRegles(r);
        setProfils(p);
      })
      .catch((e) => {
        if (actif) setErreur(e.message);
      });
    return () => {
      actif = false;
    };
  }, [token, apiUrl]);

  return (
    <div className="lc">
      <div className="lc-wrap">
        <header className="lc-head">
          <h1>Raisonnement par défaut</h1>
          <p>Logique non monotone : une conclusion provisoire peut être révisée par une exception connue.</p>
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

        <Alerte message={erreur} />
        {!erreur && (!regles || !profils) && <p className="lc-empty">Chargement…</p>}

        {regles && profils && onglet === "regles" && <OngletRegles data={regles} />}
        {onglet === "simulateur" && <OngletSimulateur token={token} apiUrl={apiUrl} />}
        {regles && profils && onglet === "profils" && (
          <OngletProfils liste={profils} choisi={choisi} setChoisi={setChoisi} />
        )}
      </div>
    </div>
  );
}
