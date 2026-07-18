# MASTERPLAN — Hackathon OpenAI « Build for Codex »

> **Projet : ARCHON — l'Architecture Copilot que Codex appelle lui-même.**
> Codex sait écrire du code. Il ne sait pas *choisir une architecture d'agent* de façon fiable et vérifiable. Archon lui donne ça : un moteur qui diagnostique le problème, choisit un pattern d'architecture, émet un **contrat machine-lisible**, et **vérifie** que l'implémentation de Codex respecte le contrat.

---

## 1. L'idée en une phrase (pitch jury)

**Archon est un serveur MCP que Codex invoque quand on lui demande de réparer ou construire un agent : il transforme un problème flou (« mon agent hallucine des citations ») en contrat d'architecture exécutable, puis vérifie mécaniquement que le code livré par Codex respecte ce contrat.**

Règle d'or du hackathon respectée : **aucun humain ne lit ni n'écrit ces contrats**. Codex les demande, Codex les consomme, Codex se fait vérifier par eux. La boucle est fermée machine-à-machine.

## 2. Pourquoi ça gagne

- **C'est littéralement « something Codex wants »** : Codex improvise aujourd'hui ses choix d'architecture agentique. Archon lui donne une mémoire de patterns + un juge objectif. C'est un outil *pour* Codex, pas une app avec Codex dedans.
- **Boucle fermée démontrable** : diagnostic → contrat → implémentation par Codex → vérification automatique → vert. Une démo qui se termine par des tests verts générés par la machine elle-même, c'est le money shot.
- **Défendable techniquement** : taxonomie de failure modes + bibliothèque de patterns (loop, router, orchestrator-workers, evaluator-optimizer…) + schéma JSON de contrat. Pas juste un prompt.

## 3. Le produit complet (le prompt actuel = ~25 %)

Le fichier `codex_prompt.md` existant est **un seul contrat rendu en markdown**. Le produit complet — détaillé dans [PRODUCT_SPEC.md](PRODUCT_SPEC.md) — comporte 6 briques :

| # | Brique | Ce que c'est | Statut |
|---|--------|--------------|--------|
| 1 | **Contract format** | Schéma JSON + rendu markdown du contrat (v2 réécrite dans `contracts/`) | ~fait à 25 %, à durcir |
| 2 | **Diagnosis engine** | Problème flou → classification en failure modes | à construire |
| 3 | **Pattern library** | 8–10 patterns d'architecture agentique avec règles de sélection déterministes | à construire |
| 4 | **Repo analyzer** | Scan du dépôt cible pour ancrer le contrat dans les vrais fichiers | à construire |
| 5 | **Serveur MCP** | 4 tools exposés à Codex : `diagnose`, `recommend`, `contract`, `verify` | à construire |
| 6 | **Verification harness** | Critères d'acceptation → checks exécutables (tests générés + score de couverture) | à construire |

Plus le **demo repo** : un faux agent de recherche cassé (hallucinations) que Codex répare en live via Archon.

## 4. Organisation — 4 rôles

### Rôle 1 — Core Engine (« le cerveau »)
**Périmètre :** briques 2 + 3 + génération du contrat.
- Taxonomie des failure modes (hallucination, boucle infinie, mauvais routing d'outils, contexte perdu, coût/latence, absence d'escalade humaine…).
- Bibliothèque de patterns : evidence-validation loop, router, prompt-chaining, parallelization, orchestrator-workers, evaluator-optimizer, guardrail gate, human-escalation. Chaque pattern = fiche machine-lisible (quand l'utiliser, workflow mermaid, critères d'acceptation types, stop conditions par défaut).
- Règles de sélection **déterministes** (matching failure mode → pattern), pas un appel LLM opaque — c'est ça qui rend Archon fiable et démontrable.
- **Livrable J1 :** `patterns/*.yaml` + `archon diagnose` et `archon recommend` fonctionnels en CLI.

### Rôle 2 — Codex Integration (« la prise »)
**Périmètre :** briques 4 + 5. C'est le rôle qui matérialise « built for Codex ».
- Serveur MCP (stdio) exposant les 4 tools ; installable en une ligne dans Codex CLI.
- Repo analyzer : détection du framework (raw API, LangChain, etc.), des points d'entrée, des fichiers probables — pour que le contrat cite de **vrais** chemins, pas des suppositions.
- `AGENTS.md` type fourni aux utilisateurs : instruit Codex d'appeler Archon dès qu'une tâche touche à l'architecture d'un agent.
- **Fallback assumé si MCP accroche :** CLI pur + instructions AGENTS.md (Codex sait très bien appeler un CLI). Décision de bascule au milestone M1, pas plus tard.
- **Livrable J1 :** Codex CLI appelle `archon.contract` et reçoit un contrat JSON valide.

### Rôle 3 — Verification & Demo (« le juge »)
**Périmètre :** brique 6 + le demo repo.
- Harness `archon verify` : lit le contrat, génère/exécute les checks (tests pytest ciblés, score de couverture des claims, contrôle que les fichiers hors périmètre n'ont pas bougé), rend un verdict JSON pass/fail par critère.
- Demo repo `demo/research-agent/` : agent de recherche volontairement cassé (claims non sourcés), avec tests de base verts — le terrain de jeu de la démo live.
- Scénario de démo scripté et **répété 3 fois minimum** avant enregistrement.
- **Livrable J1 :** `archon verify` rend un verdict rouge sur le repo cassé, vert après fix manuel de référence.

### Rôle 4 — Product & Pitch (« la voix »)
**Périmètre :** narratif, soumission, et intégration continue des 3 autres rôles.
- README de niveau jury : problème → boucle Archon → GIF de la démo → install en 1 ligne.
- Vidéo de démo (enregistrée **dès que la boucle passe une première fois**, re-enregistrée si le temps le permet — jamais l'inverse).
- Formulaire de soumission, nom/tagline, éventuelle landing minimaliste.
- **Rôle transverse :** QA de la boucle e2e toutes les ~4 h ; c'est lui qui crie si les briques ne s'emboîtent pas.
- **Livrable J1 :** script de démo écrit + structure du README.

## 5. Timeline (base 48 h — recaler si le format diffère)

| Phase | Heures | Objectif | Gate de sortie |
|-------|--------|----------|----------------|
| **M0 — Kickoff** | 0–2 h | **Geler le schéma JSON du contrat** (c'est l'interface dont dépendent les 4 rôles) + scaffold du repo | Schéma commité, 4 rôles OK dessus |
| **M1 — Walking skeleton** | 2–12 h | Boucle e2e avec 1 seul pattern codé en dur : Codex → contrat → fix → verify vert | La boucle passe une fois, même moche. Décision MCP vs CLI-fallback |
| **M2 — Vrai produit** | 12–30 h | Pattern library complète, repo analyzer, verify avec score de couverture | 3 problèmes différents → 3 patterns différents → 3 verify verts |
| **M3 — Polish & démo** | 30–42 h | Demo repo peaufiné, vidéo enregistrée, README final | Vidéo dans la boîte |
| **M4 — Soumission** | 42–48 h | Soumettre, buffer d'imprévus | Soumis. On ne code plus après 44 h |

**Règle anti-naufrage :** à chaque milestone, la version courante doit être *démontrable telle quelle*. On n'entame jamais une brique qui casse la démo sans plan de retour < 1 h.

## 6. Cutlines (à trancher froidement)

**Minimum soumissible (non négociable) :**
- 3 patterns dans la bibliothèque, sélection déterministe.
- 1 demo repo, boucle complète Codex → contrat → verify vert.
- Intégration Codex réelle (MCP **ou** CLI + AGENTS.md).
- Vidéo + README.

**Stretch (dans cet ordre) :**
1. Score de couverture de claims chiffré dans le verdict (très visuel en démo).
2. 8–10 patterns au lieu de 3.
3. Deuxième demo repo (problème de routing → pattern router) pour prouver la généralité.
4. Mode `archon watch` : re-vérification automatique à chaque commit de Codex.

**On coupe sans état d'âme :** UI web, multi-langages (Python only), persistance, auth, tout ce qui est « pour les humains ».

## 7. Risques

| Risque | Parade |
|--------|--------|
| Friction MCP ↔ Codex CLI | Fallback CLI + AGENTS.md, décision forcée à M1 |
| Verify harness qui devient un projet en soi | Périmètre strict : tests pytest générés + diff de fichiers hors périmètre, rien d'autre |
| Démo flaky en live | Vidéo enregistrée tôt ; la démo live est un bonus, pas le plan A |
| Sélection de pattern perçue comme « juste un prompt » | Règles déterministes en YAML, montrées à l'écran dans la vidéo |
| Les 4 briques ne s'emboîtent pas à la fin | Schéma de contrat gelé à M0 + QA e2e toutes les 4 h (Rôle 4) |

## 8. Fichiers de ce plan

- [MASTERPLAN.md](MASTERPLAN.md) — ce fichier (organisation, équipe).
- [PRODUCT_SPEC.md](PRODUCT_SPEC.md) — le produit complet réécrit (les 100 %).
- [contracts/ARCHITECTURE_CONTRACT_V2.md](contracts/ARCHITECTURE_CONTRACT_V2.md) — la réécriture du `codex_prompt.md` initial, format v2.
- [contracts/contract.schema.json](contracts/contract.schema.json) — le schéma JSON à geler à M0.
