"""
Moteur RCR - logique classique (version du binome : 22 regles, orientation finale).

Ce fichier ne contient que la logique : parseurs, tables de verite, formes normales,
resolution, chainage avant et regles RCR. Il ne se connecte a aucune base de donnees.
"""
import itertools
import re

SEUIL_MOY = 10.0
SEUIL_OK = 10.0
SEUIL_N = 14.0
FORMAT_MATRICULE = re.compile(r"^[0-9]{12}$")


def matricule_valide(matricule):
    return bool(FORMAT_MATRICULE.fullmatch(str(matricule).strip()))


# ============================================================
# 1. LOGIQUE PROPOSITIONNELLE : PARSEUR ET AST
# ============================================================

TOKEN_RE = re.compile(
    r"\s*(<->|<=>|->|=>|[()!~¬&∧|∨^]|"
    r"\b(?:and|or|not|implies|iff)\b|[A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE
)


def tokenize(expression):
    tokens, pos = [], 0
    while pos < len(expression):
        if not expression[pos:].strip():
            break
        match = TOKEN_RE.match(expression, pos)
        if not match:
            raise ValueError(f"Symbole non reconnu a la position {pos}")
        tokens.append(match.group(1))
        pos = match.end()
    return tokens


def parse(expression):
    tokens = tokenize(expression)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def accept(*values):
        nonlocal pos
        if peek() is not None and peek().lower() in {v.lower() for v in values}:
            pos += 1
            return True
        return False

    def equivalence():
        node = implication()
        while accept("<->", "<=>", "iff"):
            node = ("iff", node, implication())
        return node

    def implication():
        left = disjunction()
        if accept("->", "=>", "implies"):
            return ("imp", left, implication())
        return left

    def disjunction():
        node = conjunction()
        while accept("|", "∨", "or"):
            node = ("or", node, conjunction())
        return node

    def conjunction():
        node = negation()
        while accept("&", "∧", "^", "and"):
            node = ("and", node, negation())
        return node

    def negation():
        nonlocal pos
        if accept("!", "~", "¬", "not"):
            return ("not", negation())
        if accept("("):
            node = equivalence()
            if not accept(")"):
                raise ValueError("Parenthese fermante manquante")
            return node
        token = peek()
        if token is None or token in (
            "->", "=>", "<->", "<=>", "&", "∧", "^", "|", "∨", ")"
        ) or token.lower() in ("and", "or", "implies", "iff"):
            raise ValueError(f"Expression incorrecte pres de {token}")
        pos += 1
        return ("var", token)

    result = equivalence()
    if pos != len(tokens):
        raise ValueError(f"Token inattendu : {tokens[pos]}")
    return result


def show(formule):
    op = formule[0]
    if op == "var":
        return formule[1]
    if op == "not":
        return "¬" + show(formule[1])
    symbols = {"and": "∧", "or": "∨", "imp": "→", "iff": "↔"}
    return f"({show(formule[1])} {symbols[op]} {show(formule[2])})"


def variables(formule):
    """Retourne l'ensemble des variables propositionnelles d'une formule."""
    op = formule[0]
    if op == "var":
        return {formule[1]}
    if op == "not":
        return variables(formule[1])
    if op in ("and", "or", "imp", "iff"):
        return variables(formule[1]) | variables(formule[2])
    return set()


def evaluate(formule, interpretation):
    op = formule[0]
    if op == "var":
        return bool(interpretation.get(formule[1], False))
    if op == "not":
        return not evaluate(formule[1], interpretation)
    a = evaluate(formule[1], interpretation)
    b = evaluate(formule[2], interpretation)
    return {"and": a and b, "or": a or b, "imp": (not a) or b, "iff": a == b}[op]


def truth_table(formule):
    names = sorted(variables(formule))
    print("\nTABLE DE VERITE")
    print(" | ".join(names + ["Resultat"]))
    results = []
    for values in itertools.product([False, True], repeat=len(names)):
        env = dict(zip(names, values))
        result = evaluate(formule, env)
        results.append(result)
        print(" | ".join(["V" if x else "F" for x in values] + ["V" if result else "F"]))
    if all(results):
        print("Tautologie")
    elif not any(results):
        print("Contradiction")
    else:
        print("Formule contingente")
    return results


def satisfiable(formule):
    names = sorted(variables(formule))
    return any(
        evaluate(formule, dict(zip(names, values)))
        for values in itertools.product([False, True], repeat=len(names))
    )


def nnf(formule, neg=False):
    op = formule[0]
    if op == "var":
        return ("not", formule) if neg else formule
    if op == "not":
        return nnf(formule[1], not neg)
    if op == "imp":
        a, b = formule[1:]
        return ("and", nnf(a), nnf(b, True)) if neg else ("or", nnf(a, True), nnf(b))
    if op == "iff":
        a, b = formule[1:]
        if neg:
            return ("or", ("and", nnf(a), nnf(b, True)), ("and", nnf(a, True), nnf(b)))
        return ("or", ("and", nnf(a), nnf(b)), ("and", nnf(a, True), nnf(b, True)))
    new_op = ("or" if op == "and" else "and") if neg else op
    return (new_op, nnf(formule[1], neg), nnf(formule[2], neg))


def is_literal(node):
    return node[0] == "var" or (node[0] == "not" and node[1][0] == "var")


def cnf_clauses(formule):
    node = nnf(formule)

    def convert(n):
        if is_literal(n):
            return [[n]]
        if n[0] == "and":
            return convert(n[1]) + convert(n[2])
        if n[0] == "or":
            left, right = convert(n[1]), convert(n[2])
            return [a + b for a in left for b in right]
        raise ValueError("NNF invalide pour FNC")

    return convert(node)


def format_clause(clause):
    return "(" + " ∨ ".join(show(x) for x in clause) + ")" if clause else "⊥"


def format_cnf(liste):
    return " ∧ ".join(format_clause(c) for c in liste) if liste else "⊤"


def dnf_terms(formule):
    node = nnf(formule)

    def convert(n):
        if is_literal(n):
            return [[n]]
        if n[0] == "or":
            return convert(n[1]) + convert(n[2])
        if n[0] == "and":
            return [a + b for a in convert(n[1]) for b in convert(n[2])]
        raise ValueError("NNF invalide pour FND")

    return convert(node)


def format_dnf(terms):
    return " ∨ ".join(
        "(" + " ∧ ".join(show(x) for x in term) + ")" for term in terms
    ) if terms else "⊥"


def complement(a, b):
    return (a[0] == "not" and a[1] == b) or (b[0] == "not" and b[1] == a)


def refute(premisses):
    all_clauses = []
    for formula in premisses:
        all_clauses.extend(cnf_clauses(formula))

    clauses_set = []
    for clause in all_clauses:
        clause = list(dict.fromkeys(clause))
        if clause not in clauses_set:
            clauses_set.append(clause)

    history = []
    while True:
        new_clauses = []
        for i in range(len(clauses_set)):
            for j in range(i + 1, len(clauses_set)):
                ca, cb = clauses_set[i], clauses_set[j]
                for la in ca:
                    for lb in cb:
                        if complement(la, lb):
                            resolvent = list(dict.fromkeys(
                                [x for x in ca if x != la] + [x for x in cb if x != lb]
                            ))
                            history.append((ca, cb, resolvent))
                            if not resolvent:
                                return True, history
                            if resolvent not in clauses_set and resolvent not in new_clauses:
                                new_clauses.append(resolvent)
        if not new_clauses:
            return False, history
        clauses_set.extend(new_clauses)


def entails(premisses, conclusion):
    result, history = refute(list(premisses) + [("not", conclusion)])
    print("\nPREUVE PAR RESOLUTION")
    for i, (a, b, r) in enumerate(history, 1):
        print(f"{i}. {format_clause(a)} + {format_clause(b)} => {format_clause(r)}")
    print("Conclusion demontree." if result else "Conclusion non demontree.")
    return result


def tableau(formule):
    """Tableau semantique par developpement des branches NNF."""
    node = nnf(formule)

    def expand(n):
        if is_literal(n):
            return [[n]]
        if n[0] == "or":
            return expand(n[1]) + expand(n[2])
        if n[0] == "and":
            return [a + b for a in expand(n[1]) for b in expand(n[2])]
        raise ValueError("Formule NNF invalide")

    branches = expand(node)
    open_count = 0
    print("\nTABLEAU SEMANTIQUE")
    for i, branch in enumerate(branches, 1):
        positive = {x[1] for x in branch if x[0] == "var"}
        negative = {x[1][1] for x in branch if x[0] == "not"}
        closed = bool(positive & negative)
        print(f"Branche {i}: " + ", ".join(show(x) for x in branch))
        print("  Fermee" if closed else "  Ouverte")
        if not closed:
            open_count += 1
    print("Satisfiable" if open_count else "Insatisfiable")
    return bool(open_count)


# ============================================================
# 2. LOGIQUE DU PREMIER ORDRE : PARSEUR ET TRANSFORMATIONS
# ============================================================

FOL_TOKEN_RE = re.compile(
    r"\s*(<->|<=>|->|=>|[()!~,&|∧∨¬∀∃.,=]|"
    r"\b(?:forall|exists|and|or|not|implies|iff)\b|"
    r"[A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE
)


def fol_tokenize(expression):
    tokens, pos = [], 0
    while pos < len(expression):
        if not expression[pos:].strip():
            break
        match = FOL_TOKEN_RE.match(expression, pos)
        if not match:
            raise ValueError(f"Symbole FOL non reconnu a la position {pos}")
        tokens.append(match.group(1))
        pos = match.end()
    return tokens


def parse_fol(expression):
    tokens = fol_tokenize(expression)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def accept(*values):
        nonlocal pos
        if peek() is not None and peek().lower() in {v.lower() for v in values}:
            pos += 1
            return True
        return False

    def read():
        nonlocal pos
        if peek() is None:
            raise ValueError("Expression FOL incomplete")
        value = tokens[pos]
        pos += 1
        return value

    def equivalence():
        n = implication()
        while accept("<->", "<=>", "iff"):
            n = ("iff", n, implication())
        return n

    def implication():
        n = disjunction()
        if accept("->", "=>", "implies"):
            return ("imp", n, implication())
        return n

    def disjunction():
        n = conjunction()
        while accept("|", "∨", "or"):
            n = ("or", n, conjunction())
        return n

    def conjunction():
        n = unary()
        while accept("&", "∧", "and"):
            n = ("and", n, unary())
        return n

    def unary():
        if accept("!", "~", "¬", "not"):
            return ("not", unary())
        if accept("forall", "∀"):
            var = read()
            accept(".", ",")
            return ("forall", var, unary())
        if accept("exists", "∃"):
            var = read()
            accept(".", ",")
            return ("exists", var, unary())
        if accept("("):
            n = equivalence()
            if not accept(")"):
                raise ValueError("Parenthese fermante manquante")
            return n
        return atom()

    def atom():
        name = read()
        if accept("("):
            terms = []
            if not accept(")"):
                while True:
                    terms.append(read())
                    if accept(")"):
                        break
                    if not accept(","):
                        raise ValueError("Virgule attendue dans les termes")
            return ("atom", name, tuple(terms))
        if accept("="):
            return ("atom", "=", (name, read()))
        return ("atom", name, ())

    result = equivalence()
    if pos != len(tokens):
        raise ValueError(f"Token FOL inattendu : {tokens[pos]}")
    return result


def show_fol(node):
    op = node[0]
    if op == "atom":
        if node[1] == "=":
            return f"{node[2][0]} = {node[2][1]}"
        return node[1] + ("(" + ", ".join(node[2]) + ")" if node[2] else "")
    if op == "not":
        return "¬" + show_fol(node[1])
    if op in ("forall", "exists"):
        return ("∀" if op == "forall" else "∃") + node[1] + " " + show_fol(node[2])
    symbol = {"and": "∧", "or": "∨", "imp": "→", "iff": "↔"}[op]
    return f"({show_fol(node[1])} {symbol} {show_fol(node[2])})"


def fol_eliminate_implications(node):
    op = node[0]
    if op == "atom":
        return node
    if op == "not":
        return ("not", fol_eliminate_implications(node[1]))
    if op in ("forall", "exists"):
        return (op, node[1], fol_eliminate_implications(node[2]))
    a = fol_eliminate_implications(node[1])
    b = fol_eliminate_implications(node[2])
    if op == "imp":
        return ("or", ("not", a), b)
    if op == "iff":
        return ("and", ("or", ("not", a), b), ("or", ("not", b), a))
    return (op, a, b)


def fol_nnf(node, neg=False):
    op = node[0]
    if op == "atom":
        return ("not", node) if neg else node
    if op == "not":
        return fol_nnf(node[1], not neg)
    if op in ("forall", "exists"):
        quant = ("exists" if op == "forall" else "forall") if neg else op
        return (quant, node[1], fol_nnf(node[2], neg))
    new_op = ({"and": "or", "or": "and"}[op] if neg else op)
    return (new_op, fol_nnf(node[1], neg), fol_nnf(node[2], neg))


def fol_substitute(node, old, new):
    op = node[0]
    if op == "atom":
        return ("atom", node[1], tuple(new if t == old else t for t in node[2]))
    if op == "not":
        return ("not", fol_substitute(node[1], old, new))
    if op in ("forall", "exists"):
        if node[1] == old:
            return node
        return (op, node[1], fol_substitute(node[2], old, new))
    return (op, fol_substitute(node[1], old, new), fol_substitute(node[2], old, new))


def fol_variables(node):
    free, bound = set(), set()

    def walk(n, env):
        op = n[0]
        if op == "atom":
            for term in n[2]:
                if re.fullmatch(r"[a-z][A-Za-z0-9_]*", term) and term not in env:
                    free.add(term)
        elif op == "not":
            walk(n[1], env)
        elif op in ("forall", "exists"):
            bound.add(n[1])
            walk(n[2], env | {n[1]})
        elif op in ("and", "or", "imp", "iff"):
            walk(n[1], env)
            walk(n[2], env)

    walk(node, set())
    return free, bound


def standardize_variables(node):
    free, bound = fol_variables(node)
    used = set(free) | set(bound)
    counter = [0]

    def fresh():
        while True:
            counter[0] += 1
            name = f"v{counter[0]}"
            if name not in used:
                used.add(name)
                return name

    def walk(n, env):
        op = n[0]
        if op == "atom":
            return ("atom", n[1], tuple(env.get(t, t) for t in n[2]))
        if op == "not":
            return ("not", walk(n[1], env))
        if op in ("forall", "exists"):
            new = fresh()
            e = dict(env)
            e[n[1]] = new
            return (op, new, walk(n[2], e))
        return (op, walk(n[1], env), walk(n[2], env))

    return walk(node, {})


def prenex(node):
    node = standardize_variables(fol_nnf(fol_eliminate_implications(node)))

    def extract(n):
        op = n[0]
        if op in ("forall", "exists"):
            prefix, matrix = extract(n[2])
            return [(op, n[1])] + prefix, matrix
        if op in ("and", "or"):
            p1, m1 = extract(n[1])
            p2, m2 = extract(n[2])
            return p1 + p2, (op, m1, m2)
        return [], n

    prefix, matrix = extract(node)
    for quant, var in reversed(prefix):
        matrix = (quant, var, matrix)
    return matrix


def skolemize(node):
    node = prenex(node)
    prefix, matrix = [], node
    while matrix[0] in ("forall", "exists"):
        prefix.append((matrix[0], matrix[1]))
        matrix = matrix[2]
    universals = []
    skolem_index = 0
    for quant, var in prefix:
        if quant == "forall":
            universals.append(var)
        else:
            skolem_index += 1
            skolem = (
                f"sk{skolem_index}(" + ", ".join(universals) + ")"
                if universals else f"sk{skolem_index}"
            )
            matrix = fol_substitute(matrix, var, skolem)
    for var in reversed(universals):
        matrix = ("forall", var, matrix)
    return matrix


def remove_universal_quantifiers(node):
    op = node[0]
    if op == "atom":
        return node
    if op == "not":
        return ("not", remove_universal_quantifiers(node[1]))
    if op == "forall":
        return remove_universal_quantifiers(node[2])
    if op == "exists":
        raise ValueError("Quantificateur existentiel restant")
    return (op, remove_universal_quantifiers(node[1]), remove_universal_quantifiers(node[2]))


# ============================================================
# 3. MOTEUR RCR : ACCES ACADEMIQUE PUIS ORIENTATION FINALE
# ============================================================

ACCES = ("Acces_IA", "Acces_GL", "Acces_CS")
OBJECTIFS = ("Reco_IA", "Reco_GL", "Reco_CS")
SPEC = {
    "Acces_IA": "Intelligence Artificielle",
    "Acces_GL": "Genie Logiciel",
    "Acces_CS": "Cybersecurite",
    "Reco_IA": "Intelligence Artificielle",
    "Reco_GL": "Genie Logiciel",
    "Reco_CS": "Cybersecurite",
    "NonAcces_IA": "Intelligence Artificielle",
    "NonAcces_GL": "Genie Logiciel",
    "NonAcces_CS": "Cybersecurite",
}

# IA exige les trois matieres. GL et Cybersecurite exigent Algorithmique et Programmation.
SPEC_VARS = {
    "IA": ("Algo", "Prog", "Maths"),
    "GL": ("Prog", "Algo"),
    "CS": ("Algo", "Prog"),
}
NIVEAUX = ("Faible", "Moyen", "Eleve")
VAL = {"Faible": 0, "Moyen": 1, "Eleve": 2}


def niveau_note(x):
    """< 10 : Faible ; [10,14[ : Moyen ; >= 14 : Eleve."""
    if x < SEUIL_OK:
        return "Faible"
    if x < SEUIL_N:
        return "Moyen"
    return "Eleve"


def generer_regles():
    """L'acces depend des notes ; l'interet ne sert qu'a la recommandation."""
    regles = []
    for code, matieres in SPEC_VARS.items():
        for niveaux in itertools.product(NIVEAUX, repeat=len(matieres)):
            if not all(VAL[n] >= VAL["Moyen"] for n in niveaux):
                continue
            conditions = ["Moyenne_OK"]
            conditions.extend(
                f"{matiere}_{niveau}" for matiere, niveau in zip(matieres, niveaux)
            )
            regles.append(" & ".join(conditions) + f" -> Acces_{code}")

    # Une recommandation ne peut exister que si l'acces est deja acquis.
    for code in SPEC_VARS:
        for niveau in ("Moyen", "Eleve"):
            regles.append(f"Acces_{code} & Interet_{code}_{niveau} -> Reco_{code}")
    return regles


REGLES = generer_regles()   # 16 regles d'acces + 6 regles de recommandation = 22


def regle_vers_fol(regle):
    left, right = regle.split("->", 1)
    conditions = [x.strip() for x in left.split("&")]
    body = " & ".join(f"{x}(x)" for x in conditions)
    return f"forall x ({body} -> {right.strip()}(x))"


def normaliser_interet(value):
    if not value:
        return ""
    value = str(value).strip().upper()
    aliases = {
        "IA": "IA", "INTELLIGENCE ARTIFICIELLE": "IA",
        "GL": "GL", "GENIE LOGICIEL": "GL", "GÉNIE LOGICIEL": "GL",
        "CS": "CS", "CYS": "CS", "CYBERSECURITE": "CS", "CYBERSÉCURITÉ": "CS",
    }
    return aliases.get(value, value)


def specialite_choisie(interets):
    """Retourne l'interet prioritaire (IA, GL ou CS), ou None."""
    if isinstance(interets, str):
        interets = [interets]
    choix = {normaliser_interet(x) for x in (interets or []) if x}
    if len(choix) > 1:
        raise ValueError(
            "Un seul interet prioritaire est attendu (recu : " + ", ".join(sorted(choix)) + ")"
        )
    if not choix:
        return None
    code = next(iter(choix))
    if code not in SPEC_VARS:
        raise ValueError(f"Specialite inconnue : {code}")
    return code


def notes_manquantes(profil):
    """Matieres dont la note est absente (None) dans le profil."""
    return [
        nom for nom, cle in (("Algorithmique", "algo"), ("Programmation", "prog"), ("Mathématiques", "maths"))
        if profil.get(cle) is None
    ]


def faits(profil):
    """Faits initiaux : notes discretisees, moyenne, et niveau d'interet par specialite.
    Une note absente ne produit aucun fait : Moyenne_OK ne peut pas etre demontre
    sans les 3 notes, donc aucune regle d'acces ne se declenche (logique classique)."""
    result = set()

    if not notes_manquantes(profil):
        moyenne = sum(float(profil[key]) for key in ("algo", "prog", "maths")) / 3
        if moyenne >= SEUIL_MOY:
            result.add("Moyenne_OK")

    for name, key in (("Algo", "algo"), ("Prog", "prog"), ("Maths", "maths")):
        if profil.get(key) is not None:
            result.add(f"{name}_{niveau_note(float(profil[key]))}")

    interet = specialite_choisie(profil.get("interets", []))
    niveaux = profil.get("niveaux_interet") or {}
    niveau_defaut = str(profil.get("niveau_interet", "Eleve")).strip().capitalize()
    niveau = (
        str(niveaux.get(interet, niveau_defaut)).strip().capitalize()
        if interet else niveau_defaut
    )
    if niveau not in NIVEAUX:
        raise ValueError("Le niveau d'interet doit etre Faible, Moyen ou Eleve.")

    for code in SPEC_VARS:
        if code == interet:
            result.add(f"Interet_{code}_{niveau}")
        else:
            result.add(f"Interet_{code}_Faible")
    return result


def choisir_orientation_finale(profil, accessibles, recommandations):
    """
    Affectation automatique d'une seule specialite :
    - une seule specialite accessible : elle est attribuee directement ;
    - plusieurs : l'interet prioritaire departage si cette specialite est accessible ;
    - sinon, comparaison des notes des matieres fondamentales.
    En egalite GL/CS, GL est retenu par defaut.
    """
    codes = [x.replace("Acces_", "") for x in accessibles]
    if not codes:
        return None
    if len(codes) == 1:
        return codes[0]

    interet = specialite_choisie(profil.get("interets", []))
    if interet in codes:
        return interet

    scores = {
        "IA": (float(profil["algo"]) + float(profil["prog"]) + float(profil["maths"])) / 3,
        "GL": (float(profil["prog"]) + float(profil["algo"])) / 2,
        "CS": (float(profil["algo"]) + float(profil["prog"])) / 2,
    }
    ordre = {"IA": 0, "GL": 1, "CS": 2}
    return max(codes, key=lambda c: (scores[c], -ordre[c]))


def resultat_final(resultat):
    """Resultat expose a l'API : une seule specialite, ou aucune."""
    code = resultat["orientation_finale"]
    if code is None:
        statut = "rasib" if resultat.get("moyenne_insuffisante") else "aucune_recommandation"
        return {"statut": statut, "code": None,
                "specialite": None, "specialites": []}
    recommandee = f"Reco_{code}" in resultat["recommandations"]
    return {
        "statut": "recommandee" if recommandee else "accessible_non_recommandee",
        "code": code,
        "specialite": SPEC[f"Acces_{code}"],
        "specialites": [SPEC[x] for x in resultat["accessibles"]],
    }


def analyse(profil, regles=REGLES):
    initial = faits(profil)
    deduits = set(initial)
    justification = {}
    parsed = []

    for number, rule in enumerate(regles, 1):
        if "->" not in rule:
            continue
        left, right = rule.split("->", 1)
        conditions = [x.strip() for x in left.split("&") if x.strip()]
        parsed.append({
            "numero": number, "texte": rule,
            "conditions": conditions, "conclusion": right.strip(),
        })

    # Chainage avant jusqu'au point fixe
    changed = True
    while changed:
        changed = False
        for rule in parsed:
            conclusion = rule["conclusion"]
            if conclusion not in deduits and all(c in deduits for c in rule["conditions"]):
                deduits.add(conclusion)
                justification[conclusion] = rule["texte"]
                changed = True

    # Audit de chaque regle pour cet etudiant
    details = []
    for rule in parsed:
        satisfied = [c for c in rule["conditions"] if c in deduits]
        missing = [c for c in rule["conditions"] if c not in deduits]
        details.append({
            "numero": rule["numero"],
            "regle": rule["texte"],
            "conditions": rule["conditions"],
            "satisfaites": satisfied,
            "manquantes": missing,
            "conclusion": rule["conclusion"],
            "appliquee": not missing and rule["conclusion"] in deduits,
        })

    accessibles = [x for x in ACCES if x in deduits]
    recommandations = [x for x in OBJECTIFS if x in deduits]
    resultat = {
        "faits_initiaux": sorted(initial),
        "faits_deduits": sorted(deduits),
        "accessibles": accessibles,
        "recommandations": recommandations,
        "orientation_finale": choisir_orientation_finale(profil, accessibles, recommandations),
        "justification": justification,
        "details_regles": details,
    }
    # Moyenne connue et inferieure au seuil : Moyenne_OK ne peut pas etre deduit
    resultat["moyenne_insuffisante"] = not notes_manquantes(profil) and "Moyenne_OK" not in deduits
    resultat["resultat_final"] = resultat_final(resultat)
    return resultat


def verifier_par_resolution(profil, resultat=None):
    if resultat is None:
        resultat = analyse(profil)

    faits_init = set(resultat["faits_initiaux"])
    conclusions = {r.split("->", 1)[1].strip() for r in REGLES}

    def utile(regle):
        """Une regle dont une condition n'est ni un fait ni une conclusion ne peut
        jamais se declencher : l'ecarter ne change pas le resultat."""
        conditions = [c.strip() for c in regle.split("->", 1)[0].split("&")]
        return all(c in faits_init or c in conclusions for c in conditions)

    premises = [parse(rule) for rule in REGLES if utile(rule)]
    premises += [parse(fact) for fact in resultat["faits_initiaux"]]

    verification = {}
    for goal in ACCES + OBJECTIFS:
        proved, _ = refute(premises + [("not", parse(goal))])
        coherent = proved == (goal in resultat["faits_deduits"])
        verification[goal] = (proved, coherent)
    return verification


# ============================================================
# 4. PROFILS DE TEST (fictifs, noms neutres)
# ============================================================

def _p(nom, matricule, algo, prog, maths, interets, niveau_interet="Eleve"):
    return {
        "nom": nom, "matricule": matricule,
        "algo": float(algo), "prog": float(prog), "maths": float(maths),
        "moyenne": (float(algo) + float(prog) + float(maths)) / 3,
        "interets": interets,
        "niveau_interet": niveau_interet,
    }


DEF_PROFILS = [
    _p("Profil test 1", "TEST001", 17, 12, 16, ["IA"], "Moyen"),
    _p("Profil test 2", "TEST002", 15, 17, 11, ["GL"], "Faible"),
    _p("Profil test 3", "TEST003", 10, 15, 12, ["CS"], "Eleve"),
    _p("Profil test 4", "TEST004", 8, 9, 10, ["CS"], "Moyen"),
    _p("Profil test 5", "TEST005", 16, 16, 16, ["IA"], "Eleve"),
    _p("Profil test 6", "TEST006", 18, 18, 18, ["GL"], "Moyen"),
    _p("Profil test 7", "TEST007", 14, 8, 15, ["IA"], "Faible"),
    _p("Profil test 8", "TEST008", 9, 16, 15, ["GL"], "Moyen"),
    _p("Profil test 9", "TEST009", 10, 10, 10, ["IA"], "Eleve"),
    _p("Profil test 10", "TEST010", 14, 14, 14, ["CS"], "Faible"),
]
