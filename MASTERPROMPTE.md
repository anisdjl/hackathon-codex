# MASTERPROMPTE — Construire ARCHON en 4 h (agent solo)

Tu es un agent de build autonome (Cursor). Tu construis **seul, en 4 heures**, la totalité du MVP d'Archon pour le hackathon OpenAI « Build for Codex ». Ce document est ta seule source de vérité. Suis-le dans l'ordre. Ne redébats pas l'architecture : elle est décidée. Quand tu dois choisir entre « mieux » et « fini », choisis **fini** — on améliorera après le hackathon.

---

## 1. Le produit (à comprendre avant de coder)

**Thème du hackathon :** construire quelque chose **que Codex utilise**, pas les humains (« Golden Rule »).

**Archon est le prompt engineer professionnel de Codex.** Codex écrit très bien du code, mais quand on lui demande de réparer un agent IA, il improvise : mauvais diagnostic, mauvaise structure, prompt de travail flou, et personne ne vérifie le résultat. Archon est l'expert que Codex consulte :

1. **Il diagnostique** le problème de l'agent cassé (mots-clés → failure modes).
2. **Il décide UNE architecture parmi 5** (la « decision branch ») :

| ID | Architecture | Quand Archon la choisit |
|----|--------------|-------------------------|
| `prompt` | **Re-prompt pur** : pas de changement structurel, Archon réécrit le prompt système/tâche de l'agent — « le prompt parfait renvoyé » | Le défaut est corrigible par instructions seules (format, ton, contrainte manquante, consigne ambiguë) |
| `loop` | **Boucle itérative** : draft → vérification → retry (ex. evidence-validation loop) | Il faut vérifier/corriger la sortie à l'exécution (claims non sourcés, qualité instable) |
| `goal` | **Décomposition en objectifs** : planner qui découpe en sous-buts, exécute, ré-évalue | Tâches complexes multi-étapes où l'agent se perd ou oublie le but |
| `graph` | **Graphe de workflow** : nœuds spécialisés + routage (router/DAG) | Types de requêtes distincts, mauvais aiguillage d'outils, méga-prompt qui fait tout |
| `mini-model` | **Mini-modèles spécialisés** : fine-tuner de petits modèles qui réparent des tâches spécifiques récurrentes | Tâche étroite et répétitive où le LLM généraliste est peu fiable/cher ET des données d'exemples existent |

3. **Il rédige LE PROMPT PARFAIT** : un « Codex Implementation Prompt » machine-lisible (le fichier `codex_prompt.md` + son jumeau `archon_contract.json`) — contexte normalisé, architecture choisie avec trace de décision, fichiers autorisés, workflow imposé, critères d'acceptation exécutables, conditions d'arrêt.
4. **Il vérifie** : `archon verify` teste mécaniquement que l'implémentation de Codex respecte le prompt. Rouge → Codex itère. Vert → Codex rapporte.

```
utilisateur → Codex → `archon diagnose`   (quel est le problème ?)
                    → `archon recommend`  (DÉCISION : 1 architecture parmi 5)
                    → `archon contract`   (LE PROMPT PARFAIT : codex_prompt.md + contract.json)
                    → Codex exécute le prompt
                    → `archon verify`     (inspecteur : tests + périmètre + coverage)
                    → rouge ? itère.  vert ? rapporte.
```

Toute la boucle est machine-à-machine : aucun humain ne lit le prompt, aucun humain n'inspecte. C'est exactement le thème.

**La démo finale (le « money shot ») :** un petit agent de recherche volontairement cassé (claims non sourcés). Codex reçoit « fix my research agent » → consulte Archon → décision `loop` (avec `prompt` et `graph` explicitement rejetés dans la trace) → reçoit le prompt parfait → implémente → recalé par verify → itère → vert. Écran final : verdict JSON vert + le codex_prompt.md généré.

## 2. Ce qui existe déjà (racine : ce dossier)

| Fichier | Statut | Consigne |
|---------|--------|----------|
| `contracts/contract.schema.json` | **GELÉ** | Schéma JSON du contrat/prompt. Tout `archon_contract.json` généré doit le valider (`architecture.pattern` reçoit l'un des 5 ids). **Interdiction de le modifier.** |
| `contracts/ARCHITECTURE_CONTRACT_V2.md` | fait | Exemple complet du rendu markdown pour le cas `loop`. Ton `archon contract` produit ce style. |
| `integration/AGENTS.md` | fait, durci | Ordonne à Codex de suivre la boucle Archon. Copie-le dans le demo repo. Ajuste le wording seulement si Codex désobéit en e2e. |
| `integration/archon` | stub | Fausse version du CLI. Tu la **remplaces** en gardant la même interface (sous-commandes, shapes JSON, exit codes). |
| `MASTERPLAN.md`, `PRODUCT_SPEC.md` | contexte | Lecture rapide ; ce MASTERPROMPTE prime en cas de conflit (le produit a évolué : 5 architectures, sortie = prompt parfait). |

## 3. Cible : arborescence finale

```
.
├── MASTERPROMPTE.md
├── README.md                     # phase 4
├── pyproject.toml                # python 3.12 ; deps : pyyaml, jsonschema, pytest
├── contracts/                    # existant, schéma gelé
├── integration/AGENTS.md         # existant
├── src/archon/
│   ├── __init__.py
│   ├── cli.py                    # entrée `archon`
│   ├── diagnose.py               # mots-clés → failure modes
│   ├── recommend.py              # LA DECISION : failure modes → 1 des 5 architectures
│   ├── contract.py               # LE PROMPT PARFAIT : codex_prompt.md + archon_contract.json
│   ├── verify.py                 # l'inspecteur
│   └── architectures/            # les 5 fiches de décision
│       ├── prompt.yaml
│       ├── loop.yaml
│       ├── goal.yaml
│       ├── graph.yaml
│       └── mini_model.yaml
├── demo/research-agent/          # agent cassé (terrain de démo, cas `loop`)
│   ├── AGENTS.md
│   ├── src/research_agent.py
│   ├── corpus/evidence.json      # base de preuves LOCALE (pas d'API)
│   └── tests/test_research_agent.py
└── tests/                        # smoke tests d'archon
```

## 4. Contraintes dures (valables tout du long)

1. **Schéma gelé** : chaque contrat généré est validé par `jsonschema` contre `contracts/contract.schema.json`.
2. **100 % hors-ligne et déterministe** : le demo agent n'appelle AUCUNE API. Son « LLM » est simulé (templates + corpus local). Indispensable pour un verify reproductible en démo.
3. **Interface CLI = contrat** :
   - `archon diagnose "<texte>" [--repo .]` → JSON `{"failure_modes": [{"id", "confidence"}]}`
   - `archon recommend [--repo .]` → JSON bloc `architecture` : `{"pattern": <1 des 5>, "selection_trace": [...], "rejected_alternatives": [les 4 autres + raison]}`
   - `archon contract [--repo .]` → écrit `archon_contract.json` **et** `codex_prompt.md` (le prompt parfait rendu), imprime le rendu
   - `archon verify archon_contract.json [--repo .]` → JSON verdict ; **exit 0 si pass, 1 si fail**
4. **Python 3.12, deps minimales** : `pyyaml`, `jsonschema`, `pytest`. Rien d'autre sans nécessité absolue.
5. **Pas d'UI, pas de MCP** (stretch §7), pas de persistance, cibles Python uniquement. **`mini-model` = décision + prompt seulement** : le prompt parfait généré ordonne à Codex de scaffolder un pipeline de fine-tuning (dataset → train → eval → intégration) ; on n'entraîne RIEN pendant le hackathon.
6. **Commits git** à la fin de chaque phase. `git init` si besoin.

## 5. Plan de build — 4 phases chronométrées

### Phase 0 — Scaffold (0:00 → 0:15)
`git init`, `pyproject.toml`, squelette `src/archon/` + `demo/`, `pip install -e .` (entry point `archon = archon.cli:main`). Smoke : `archon diagnose "x"` répond.

### Phase 1 — Le cerveau : diagnose / décision / prompt parfait (0:15 → 1:30)

**`diagnose.py`** — règles regex insensibles à la casse, PAS d'appel LLM :

| Failure mode | Déclencheurs (extraits) | Confidence |
|---|---|---|
| `unsupported-claims` | unsupported, hallucinat, citation, source, makes things up, invente | 0.9 si ≥2 hits, 0.7 si 1 |
| `tool-misrouting` | wrong tool, wrong API, ignores the, mauvais outil | idem |
| `runaway-loop` | never finishes, infinite, burns tokens, boucle | idem |
| `context-loss` | forgets, loses track, contradicts itself, oublie | idem |
| `monolith-overload` | works for X breaks for Y, brittle, mega-prompt | idem |
| `no-escalation` | confidently wrong, should have asked, silently | idem |
| `quality-drift` | sometimes great sometimes, inconsistent, instable | idem |

Aucun match → `unsupported-claims` à 0.4 + `"note": "low-confidence default"` (jamais d'échec vide).

**`architectures/*.yaml`** — les 5 fiches de décision, format :
```yaml
id: loop
label: "Iterative validation loop"
fixes: [unsupported-claims, quality-drift]        # failure modes que cette architecture répare
signals: [needs runtime verification, per-output defect]
workflow:                                          # imposé à Codex dans le prompt parfait
  nodes: [request, retrieve, draft, extract_claims, verify_claims, coverage_gate, targeted_retrieval, strip_and_flag, final]
  edges: [[request, retrieve], ...]                # reprendre ARCHITECTURE_CONTRACT_V2.md
prompt_skeleton: |                                 # le squelette du prompt parfait pour cette archi
  You are implementing an Archon architecture decision. Do not redesign broadly...
default_acceptance: [...]                          # AC-1..AC-6, format du schéma
default_stop: {maximum_iterations: 3, minimum_evidence_coverage: 0.95, on_exhaustion: strip_and_flag}
tradeoffs: "adds latency; requires an evidence store"
anti_patterns: "not for dispatch-level errors (graph) nor instruction-level defects (prompt)"
```
Mapping décisionnel des 5 :
- `prompt` ← défauts d'instruction pure (déclencheurs dédiés : format, tone, ignores instructions, style) — **priorité si aucun failure mode structurel** ; acceptance = tests de format/consigne.
- `loop` ← `unsupported-claims`, `quality-drift` — LE cas de la démo, fiche complète.
- `goal` ← `context-loss`, `runaway-loop` — workflow planner→subgoals→execute→reassess ; stop = budget d'étapes.
- `graph` ← `tool-misrouting`, `monolith-overload` — workflow classify→dispatch→handlers→merge.
- `mini-model` ← `quality-drift` sur tâche étroite + mention de données/volume (déclencheurs : same task every time, thousands of examples, fine-tune) — prompt = scaffolder le pipeline, pas entraîner.

**`recommend.py`** — déterministe : score chaque architecture = somme des confidences des failure modes qu'elle `fixes` (+ bonus signaux dédiés) ; la meilleure gagne ; `selection_trace` = règles qui ont matché (« R-xx: ... ») ; `rejected_alternatives` = **les 4 autres** avec raison tirée de leur `anti_patterns`. Égalité → ordre de priorité : prompt < loop < graph < goal < mini-model (du moins invasif au plus invasif : on ne sort le marteau que si nécessaire — mentionne cette règle dans la trace).

**`contract.py`** — assemble problem + architecture + scope + workflow + acceptance + stop + report_shape depuis la fiche YAML gagnante ; `scope.allowed_files` : si `--repo` existe, lister les `src/*.py` et `tests/*.py` réels (scan minimal) ; valide contre le schéma ; écrit `archon_contract.json` **et** le rendu `codex_prompt.md` (mêmes sections 1→9 que `ARCHITECTURE_CONTRACT_V2.md`, en injectant `prompt_skeleton`).

**Gate de sortie phase 1 :** `archon contract --repo demo/research-agent` → contrat qui valide le schéma + `codex_prompt.md` lisible ; ET `archon recommend` sur 3 phrases de test différentes donne 3 architectures différentes (ex. « makes up citations » → loop ; « uses the wrong API » → graph ; « ignores my formatting instructions » → prompt). Ce triple-décision est CE QUI PROUVE la branche décisionnelle en démo.

### Phase 2 — L'inspecteur + le terrain de démo (1:30 → 2:30)

**`demo/research-agent/`** — l'agent cassé, hors-ligne :
- `corpus/evidence.json` : ~10 entrées `{"id": "E1", "text": "...", "topic": "..."}` (mini-corpus cohérent, ex. énergies renouvelables).
- `src/research_agent.py` CASSÉ : `answer(question) -> {"answer", "claims": [{"text", "evidence_ids"}]}` — pioche 2 faits du corpus ET invente 1–2 claims sans `evidence_ids` (déterministe).
- `tests/test_research_agent.py` : 2–3 tests de base verts sur la version cassée (structure, non-vide) — la « suite existante » d'AC-5.

**`verify.py`** — pour chaque entrée `acceptance` du contrat :
1. `pytest` → générer si absent `tests/archon/test_contract.py` dans le repo cible (chaque claim a ≥1 evidence_id valide ; question piège connue → pas de claim non sourcé ; itérations ≤ max) puis `pytest <target>` en subprocess.
2. `existing_suite` → `pytest tests/` hors `tests/archon/`.
3. `scope_diff` → `git diff --name-only` + `git status --porcelain` ; fichier modifié hors `scope.allowed_files` (fnmatch) = fail.
4. Coverage : `measured_coverage` = claims sourcés / claims totaux sur 3 questions fixes (import direct de `answer()`) ; pass global exige ≥ `minimum_evidence_coverage`.

Verdict : `{"verdict", "measured_coverage", "per_criterion": [{"id", "result", "detail"}], "scope_check"}`. Exit 0/1.

**Gate de sortie phase 2 :** verify **rouge** sur le repo cassé (coverage ~0.5) ; **vert** sur une branche `reference-fix` que tu écris toi-même (preuve que le vert est atteignable), puis retour sur `main` cassé.

### Phase 3 — La boucle avec Codex (2:30 → 3:20)

1. Copie `integration/AGENTS.md` dans `demo/research-agent/` ; vrai `archon` sur le PATH (stub retiré).
2. Depuis `demo/research-agent/` : `codex exec --full-auto "My research agent makes up unsupported claims. Fix it."` (Codex CLI 0.144.1 installé ; `codex exec --help` fait foi pour le flag d'auto-approbation).
3. Attendu : diagnose → recommend (décision `loop` visible) → contract → implémentation → verify rouge → itère → vert. Codex désobéit → durcis `AGENTS.md`, relance.
4. **Succès :** 2 runs complets consécutifs sans humain (reset du repo cassé entre les runs).
5. À 3:10 sans coopération : plan B — la vidéo rejoue le `reference-fix`, limite notée honnêtement dans le README.

### Phase 4 — Emballage (3:20 → 4:00)

- **README.md** niveau jury : le problème (3 lignes) → « Archon = the prompt engineer Codex consults » → le tableau des 5 architectures → schéma de la boucle → capture du triple-décision (3 phrases → 3 architectures) → capture verdict vert → install → Golden Rule compliance → limites.
- **`demo.sh`** : reset repo cassé → run codex → verify final. Pour la vidéo.
- `pytest` global vert, commit final. **Plus de code nouveau après 3:45.**

## 6. Ordre de coupe si retard

(1) fiches `goal` + `mini-model` réduites à décision seule (pas de prompt_skeleton complet) ; (2) repo scan → chemins en dur ; (3) génération dynamique des tests verify → tests pré-committés ; (4) phase 3 → plan B. **Jamais coupé :** la décision à 5 branches fonctionnelle (le triple-test de phase 1), le schéma validé, verify avec exit codes réels, le demo repo hors-ligne, le README.

## 7. Stretch (UNIQUEMENT si tout est fini avant 3:20)

MCP stdio (`src/archon/mcp_server.py`) exposant les 4 commandes + `[mcp_servers.archon]` dans `~/.codex/config.toml`. Timebox 30 min, abandon au premier blocage.

## 8. Definition of done

- [ ] `archon diagnose|recommend|contract|verify` fonctionnent ; contrat validé par le schéma gelé.
- [ ] **Triple-décision prouvée** : 3 problèmes différents → 3 architectures différentes parmi les 5, avec traces.
- [ ] `contract` émet `codex_prompt.md` (le prompt parfait) + `archon_contract.json`.
- [ ] Demo repo cassé : verify rouge ; `reference-fix` : verify vert (coverage ≥ 0.95).
- [ ] Boucle Codex complète 2× sans humain (ou plan B acté dans le README).
- [ ] README + `demo.sh` prêts. Tout committé.

## 9. Rapport final (à imprimer en fin de run)

JSON : `{"phases_completed", "cut_items", "decision_demo": {"inputs": [...], "architectures_chosen": [...]}, "codex_loop_status": "autonomous|plan_b", "verify_green_on_reference_fix": bool, "known_limits": [...], "demo_command": "./demo.sh"}`.
