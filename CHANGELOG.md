# Changelog — Menara Préfa Global (Cockpit Exécutif DAF)

Toutes les modifications notables du projet sont documentées ici, par ordre chronologique décroissant (format inspiré de *Keep a Changelog*).

## [3.4.0] — 2026-12-31 (PR #13 — Phase 3 Jour 1 & Packs Direction/Banques)
### Ajouté
- **Assistant Guidé « Jour 1 Prise de Poste » (`POST /api/onboarding/quick-init`)** (`backend/main.py`, `frontend/api.js`, `frontend/app.js`) :
  - Initialise le cockpit en 2 minutes à partir de **10 agrégats clés** (CA annuel, marge matières %, masse salariale mensuelle, soldes AWB & BCP, lignes autorisées, DSO/DIO/DPO, dette financière initiale), avec **snapshot SQLite automatique** avant application et recalcul complet du modèle 60 mois + 13S.
  - Accessible directement dans `Données & Réglages → Jour 1 Prise de Poste`.
- **Packs Direction & Banques (`GET /api/export/dossier-banque.pptx`)** (`backend/exporters.py`, `backend/main.py`, `frontend/app.js`) :
  - **Pack DG / Menara Holding** (`.pptx` 8 slides + `.xlsx` exécutif 7 onglets).
  - **Dossier Banques AWB / BCP** (`.pptx` 6 slides : Position Cash, Courbe 13S + Stress Test, Lignes autorisées/utilisées, Portefeuille LCN & Impayés, Tableau 4 Covenants).
- **Briefing IA Comité Mensuel 1-clic** (`Scénarios & Conseil → Packs Direction & Banques`) :
  - Génère une note structurée (Faits marquants, Risques cash/DSO, 3 arbitrages recommandés) éditable et injectable directement dans la Slide 8 du Pack DG `.pptx`.
- **Tests unitaires** : ajout de `test_phase3_onboarding_quick_init_dossier_banque_pptx_and_briefing_slide8` (`27/27`).
- **Cache-busting frontend** : passage à `?v=21` et `/api/health` → `3.4.0`.

## [3.3.0] — 2026-12-31 (PR #12 — Phase 2 Scénarios & Covenants)
### Ajouté
- **Comparateur Multi-Scénarios côte à côte (`GET /api/scenarios/compare` & `POST /api/scenarios/preset`)** (`backend/main.py`, `frontend/api.js`, `frontend/app.js`) :
  - Comparaison jusqu'à 3 scénarios persistés côte à côte : CA HT, EBE MDH & %, Résultat Net, Trésorerie S13, Point Bas 13S, BFR en jours, Levier Dette Nette/EBE, franchissement Seuil IS 100 MDH et conformité Covenants.
  - Boutons 1-clic de création de scénarios de stress prédéfinis : *Choc Ciment/Acier +10 %*, *Retard Clients +20 j*, *Croissance +12 %*.
- **Simulateur Industriel Complet (`POST /api/scenarios/save-simulation`)** (`Scénarios & Conseil → Simulateur Industriel`) :
  - 6 curseurs temps réel : **Ciment/Granulats**, **Acier**, **Gasoil**, **Volumes/Prix %**, **DSO Clients**, **DPO Fournisseurs**.
  - Impact immédiat sur les **4 familles béton**, l'**EBE annuel**, le **BFR** et le **Cash 13S**, avec bouton **« Enregistrer comme scénario »**.
- **Suivi Visuel des 4 Covenants Bancaires & Lignes AWB/BCP** (`Scénarios & Conseil → Covenants & Financement` + bandeau résumé dans `Performance & Marges`) :
  - Jauges visuelles pour **Levier ≤ 3,0×**, **Gearing ≤ 100 %**, **Couverture Intérêts ≥ 4,0×**, **Liquidité Générale ≥ 1,2×** et marge de sécurité par banque AWB/BCP.
- **Tests unitaires** : ajout de `test_phase2_scenarios_compare_stress_presets_and_save_simulation` (`26/26`).
- **Cache-busting frontend** : passage à `?v=20` et `/api/health` → `3.3.0`.

## [3.2.0] — 2026-12-31 (PR #11 — Phase 1 Pure DAF)
### Refondu & Épuré
- **Navigation « Pure DAF » en 4 piliers exécutifs** (`frontend/index.html`, `frontend/app.js`) :
  - **Briefing Jour** : position matinale AWB/BCP, point bas 13S, top alertes cash/DSO/LCN/marge, échéancier S1, cadence DAF et nouveau **Voyant Supervision Fiscale & Cash (lecture seule DAF)** (CNSS le 10, TVA le 20, Acompte IS trimestriel, exposition Loi 69-21 et jauge visuelle Seuil IS 100 MDH).
  - **Performance & Marges** : 5 sous-onglets épurés (`Ratios & Covenants`, `Synthèse CPC & Bilan`, `Budget & 4 Familles Béton`, `Synthèse FR / BFG / TN`, `Clôture (X/12)`).
  - **Trésorerie & Banques** : 3 sous-onglets propres (`Plan Direct 13S`, `Banques & LCN (AWB/BCP)` fusionné, `Balance Âgée AR / AP`).
  - **Scénarios & Conseil** : nouveau pilier prêt pour le comparateur multi-scénarios, le simulateur industriel, le suivi covenants et les packs Direction/Banques.
- **Accès discret Données & Réglages** : déplacé en pied de barre latérale (hors barre principale), regroupant `Imports & Connecteur ERP`, `Coffre Documentaire`, `Contrôles & Sauvegardes` et `Journal d'Audit`.
- **Retrait de l'interface principale du hors-périmètre DAF** : Marchés BTP (3423), ancien pilier Postes à Suivre, ETIC (16) et Réconciliation (endpoints backend conservés rétro-compatibles).
- **Cache-busting frontend** : passage à `?v=19` et `/api/health` → `3.2.0`.

## [3.1.0] — 2026-12-28 (PR #10 — Sprint C)
### Ajouté
- **Modules Métier BTP / Béton Préfabriqué Menara Préfa** (`backend/btp.py`, `backend/db.py`, `backend/main.py`, `frontend/api.js`, `frontend/app.js`) :
  - **Marchés BTP, Retenues de Garantie (`3423`) & Cautions (`ETIC B9`)** : table `btp_contracts`, suivi avancement, retenues en cours, bouton 1-clic **Mainlevée** (`POST /api/btp/contracts/{id}/release-retention`), création & suppression dans **Trésorerie 13S → Marchés BTP (3423)**.
  - **Portefeuille LCN / Effets de Commerce & Impayés** : table `lcn_portfolio`, calculateur d'agios (`montant × taux × jours / 360`), transitions de statut (`EN_PORTEFEUILLE`, `ESCOMPTE`, `ENCAISSE`, `IMPAYE`) dans **Trésorerie 13S → Portefeuille LCN**.
  - **Registre Immobilisations & Amortissements (`ETIC B2 / B2 bis`)** : table `fixed_assets` (Centrale BPE, Bancs Poutrelles, Moules, Flotte Toupies, Ponts Roulants) avec calcul DEA annuelle, VNA et taux d'usure.
  - **Vrais Tableaux ETIC Dynamiques** (`B2 / B2 bis`, `B5`, `B6`, `B9`, `B14`, `C5`) remplaçant le texte statique dans **États & Ratios → ETIC (16)**.
  - **Simulateur Coût de Revient Industriel (Ciment / Acier / Gasoil)** : 3 curseurs temps réel (`-15 %` à `+25 %`) mesurant l'impact immédiat en MDH et points de marge sur les 4 familles béton préfabriqué dans **États & Ratios → Budget vs Réel**.
  - **Exports XML DGI Maroc** : `GET /api/export/simpl-tva.xml` et `GET /api/export/loi6921.xml` accessibles depuis **Postes à Suivre → TVA** et le **Studio Pack Conseil**.
- **Cache-busting frontend** : passage à `?v=18`.
- **Tests unitaires** : ajout de `test_sprint_c_btp_contracts_lcn_fixed_assets_etic_and_xml` (`25/25`).

## [3.0.0] — 2026-12-28 (PR #9 — Sprint B)
### Amélioré & Ajouté
- **Conformité Fiscale Maroc & CGNC v3** (`backend/engine.py`) :
  - **Cotisation Minimale (CM) sur CA HT (art. 144 CGI)** : `0,25 % × CA HT` (suppression de l'assiette TTC).
  - **Paie Maroc LF 2025/2026** : plafond CNSS Prestations Court/Long Terme à `6 000 DH/mois` (`8,98 %` patronal / `4,48 %` salarial), AF `6,40 %` + AMO `4,11 % / 2,26 %` + TFP `1,60 %` non plafonnés, et barème progressif **IR 2026** réel (frais pro `35 % / 25 %` plafonnés à `35 000 DH/an`) calculé distinctement sur les populations Production et Administratif.
  - **Régime TVA réel (`Encaissement` vs `Débit`) & Crédit de TVA (`3456`)** reportable automatiquement d'un mois sur l'autre.
  - **Calendrier 13S glissant** calculé dynamiquement depuis `daily_cash.position_date`, séparation de l'échéance **CNSS Damancom (le 10, S2/S6/S10)** et **SIMPL-TVA (le 20, S3/S7/S11)**, et intégration du **reliquat IS N-1** au 31/03.
  - **Contrôles d'intégrité CGNC réels** : suppression du compteur fictif `88/88`, remplacé par le décompte exact des contrôles exécutés (`passed / total`).
- **Zones dynamiques & Copilot IA enrichi** (`backend/db.py`, `backend/main.py`, `backend/copilot.py`, `frontend/api.js`, `frontend/app.js`) :
  - **Lignes bancaires dynamiques (`bank_facilities`)** : table SQLite + CRUD `POST/PATCH/DELETE /api/banks/facilities` (AWB, BCP, BOA, CIH, SGMB…) remplaçant les cartes bancaires figées dans **Trésorerie 13S → Banques**.
  - **Contrôle RAS TVA Art. 117 CGI** : taux corrigés (`0 %` personne morale attestation valide, `75 %` personne physique, `100 %` attestation expirée/manquante) + CRUD `POST/DELETE /api/ras-vendors`.
  - **Copilot IA enrichi (zéro fuite)** : agrégats Balance Âgée ERP (DSO/DPO réel vs modèle, AR > 60j), 4 familles béton préfabriqué et synthèse lignes bancaires ajoutés au contexte anonymisé.
- **Cache-busting frontend** : passage à `?v=17`.
- **Tests unitaires** : ajout de `test_sprint_b_morocco_tax_rules_bank_facilities_ras_and_copilot_erp` (`24/24`).

## [2.9.0] — 2026-12-28 (PR #8 — Sprint A)
### Corrigé & Sécurisé
- **Correction des bugs P0 IA & Exports** (`backend/main.py`, `backend/exporters.py`, `backend/db.py`) :
  - Correction des signatures d'appel IA dans `POST /api/export/conseil/draft-summary` et `POST /api/vault/upload` (arguments nommés exacts, dépaquetage du tuple `(gemini_key, _)`, lecture de `res.get("reply")` et appels réseau déplacés hors du contexte `with get_conn()`).
  - Correction des formules Excel CGNC (`export_cgnc_xlsx`) : ajout de la ligne `616 · Impôts et taxes` au CPC (`EBE = VA - 616 - Personnel`), séparation des `Provisions Durables (Cl. 15)` du Passif Circulant au Bilan pour des agrégats `FR / BFG / TN` exacts, et cellules TVA reçues vides si non saisies (`=IF(C4="","",C4-B4)`).
  - Correction Slide 7 du Pack Conseil `.pptx` (`ctrls.get("passed", 0)` au lieu de `ok`) et ponctuation de la synthèse par défaut (`build_default_executive_summary`).
  - Optimisation SQLite (`PRAGMA journal_mode = WAL` exécuté une seule fois dans `init_db()`) et suppression physique des fichiers `data/vault/` lors de `reset_to_demo_state()`.
- **Durcissement Sécurité, RBAC, XSS & SSRF** (`backend/copilot.py`, `backend/main.py`, `frontend/api.js`, `frontend/charts.js`, `frontend/app.js`) :
  - Blocage des redirections HTTP `3xx` (`_NoRedirectHandler`) sur tous les appels LLM locaux pour éliminer tout contournement SSRF.
  - En-têtes HTTP de sécurité (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`), cookie de session `Secure` automatique sur HTTPS/reverse-proxy, limitation de débit sur `/api/auth/login` (`429`), et révocation des autres sessions sur changement de mot de passe.
  - Suppression du stockage du jeton de session dans `localStorage` (cookie `HttpOnly` uniquement).
  - Contrôle RBAC renforcé : `POST /api/backups/snapshot` réservé au `DAF`, annuaire `users` masqué aux non-DAF, `audit_logs` masqué au rôle `LECTURE`, et blocage HTTP `409 Conflict` sur `POST /api/vault/{id}/apply-recu` pour un mois clôturé.
  - Échappement XSS complet dans `window.chartTip.show`, `showToast` (`textContent`), `escAttr` et les libellés dynamiques ; `Content-Disposition` et `media_type` sécurisés sur `/api/vault/{id}/download`.
- **UI/UX, Responsive Tablette & Palette WCAG AA/AAA « Pierre Minérale & Bleu Atlas Menara »** (`frontend/styles.css`, `frontend/index.html`, `frontend/ratios.js`, `frontend/charts.js`, `frontend/app.js`) :
  - Nouvelle palette institutionnelle Light & Dark conforme WCAG AA/AAA (`--warning-foreground`, `--error-foreground`, `--subtle-foreground` renforcés, teintes `.tint-*` calibrées).
  - Correction de la navigation tablette (`768–1023px` : barre basse affichée jusqu'à `lg:hidden`), accès direct au Studio **Pack Conseil** sur mobile & dans `⌘K`, avatar profil conservé en barre latérale réduite, confirmation modale avant les actions destructives, correction de `handleAlertAction` (`plan13s`), garde anti-course `wsReqSeq` et arrêt propre du timer `copilotPullTimer`.
- **Cache-busting frontend** : passage à `?v=16`.
- **Tests** : mise à jour des assertions Excel/PPTX + ajout de `test_sprint_a_security_ai_draft_and_closed_month_guard` (`23/23`).

## [2.8.0] — 2026-12-27 (PR #7)
### Ajouté
- **Connecteur ERP (`X-ERP-Key`), Balance Âgée Réelle & Analytique Familles Béton** (`backend/erp.py`, `backend/db.py`, `backend/main.py`, `frontend/api.js`, `frontend/app.js`) :
  - **Gestion sécurisée des clés API ERP (`X-ERP-Key`)** (`GET/POST /api/erp/keys`, `DELETE /api/erp/keys/{id}`, exclusif `DAF`) : génération aléatoire (`mp_erp_...`), stockage haché SHA-256 uniquement, révocation immédiate et suivi `last_used_at`.
  - **Webhook d'ingestion ERP** (`POST /api/erp/ingest` authentifié par `X-ERP-Key`) + **Import CSV / Kits de test ERP** (`POST /api/erp/import-file`).
  - **Balance Âgée Réelle AR / AP & DSO / DPO calculés** (`Trésorerie 13S → Balance Âgée AR / AP`) : comparaison DSO/DPO réel ERP vs modèle 2026P, ventilation `0–30 j` / `31–60 j` / `61–90 j` / `> 90 j`, filtres AR/AP et top retards BTP.
  - **Analytique 4 Familles Béton Préfabriqué** (`États & Ratios → Budget vs Réel`) : `Poutrelles / Hourdis`, `Bordures / Pavés`, `Agglos`, `BPE` avec CA, Marge Brute et écarts Budget vs Réel.
  - Nouvel onglet **Connecteur ERP** dans **Données & Audit** avec générateur de clé, commande `curl` prête à l'emploi et kits de test 1-clic.
- **Cache-busting frontend** : passage à `?v=15`.
- **Tests unitaires** : ajout de `test_erp_webhook_x_erp_key_aged_dso_dpo_and_precast_analytics` (`22/22`).

## [2.7.0] — 2026-12-27 (PR #6)
### Ajouté
- **Coffre Documentaire & OCR IA PDF (quota strict 150 Mo VPS)** (`backend/vault.py`, `backend/db.py`, `backend/main.py`, `.dockerignore`, `frontend/api.js`, `frontend/app.js`) :
  - **Table SQLite `vault_documents`** (migration idempotente + nettoyage sur reset démo) et stockage physique isolé dans `data/vault/` (exclu du build Docker).
  - **Quota strict 150 Mo** (`VAULT_QUOTA_BYTES`) avec jauge visuelle, alerte ambre dès `80 %`, blocage HTTP `413` si dépassé, export global `.zip` structuré (`{exercice}/{pôle}/{fichier}`) et suppression sélective `DAF`.
  - **Extraction hybride OCR PDF** : parseur déterministe (Montant MAD, ICE 15 chiffres, exercice, mois/trimestre, échéance, pôle `TVA` / `CNSS` / `IS` / `BANQUE` / `LIASSE` / `FACTURE`) + enrichissement IA optionnel (Local Mac prioritaire ou Gemini avec masquage ICE).
  - **Validation 1-clic vers Reçus** (`POST /api/vault/{id}/apply-recu`) pré-remplissant automatiquement `recu_entries` (TVA, Paie/CNSS, Acomptes IS).
  - **Kit de test PDF intégré** (`Quittance_SIMPL_TVA_Juin2026.pdf`, `Bordereau_CNSS_Damancom_Juin2026.pdf`, `Acompte_IS_T3_2026.pdf`).
  - Nouvel onglet **Coffre & OCR PDF** dans **Données & Audit**.
- **Cache-busting frontend** : passage à `?v=14`.
- **Tests unitaires** : ajout de `test_document_vault_hybrid_ocr_quota_apply_recu_and_zip` (`21/21`).

## [2.6.0] — 2026-12-27 (PR #5)
### Ajouté
- **Livrables Exécutifs : Pack Conseil `.pptx` (8 slides) & Classeur CGNC `.xlsx` (7 onglets avec formules)** (`backend/exporters.py`, `backend/main.py`, `requirements.txt`, `frontend/api.js`, `frontend/app.js`, `frontend/index.html`) :
  - **Excel CGNC `.xlsx` (`GET /api/export/cgnc.xlsx`)** : 7 onglets mis en forme (`Synthèse`, `CPC`, `Bilan`, `ESG & TFR`, `Trésorerie 13S`, `Ratios`, `Postes à Suivre`) avec formules Excel dynamiques (`=SUM`, marges, VA/EBE/RN, FR/BFG/TN, CCC, écarts TVA).
  - **PowerPoint Conseil `.pptx` (`GET` & `POST /api/export/conseil.pptx`)** : 8 slides exécutives 16:9 aux couleurs Menara Holding (Couverture, KPIs 2026P, CPC 2024–2028, Bilan/BFR/Ratios, Trésorerie 13S & Stress Tests, Conformité Fiscale Maroc, Plan d'Actions & Gouvernance, Synthèse & Recommandations DAF).
  - **Synthèse IA éditable (Slide 8)** (`POST /api/export/conseil/draft-summary`, exclusif `DAF`) : génère une synthèse exécutive via le fournisseur IA actif (Local Mac ou Gemini) avec repli déterministe chiffré hors-ligne.
  - **Studio Livrables Exécutifs** accessible depuis le bouton **Pack Conseil** de la barre supérieure.
- **Cache-busting frontend** : passage à `?v=13`.
- **Tests unitaires** : ajout de `test_executive_exports_xlsx_formulas_and_pptx_8_slides` (`20/20`).

## [2.5.0] — 2026-12-27 (PR #4)
### Ajouté
- **Banques AWB / BCP & Rapprochement Quotidien** (`backend/banks.py`, `backend/db.py`, `backend/main.py`, `frontend/api.js`, `frontend/app.js`) :
  - **Import multi-formats** : CSV AWB/BCP (séparateur `;`/`,`, décimales FR), SWIFT MT940 (`.sta`/`.mt940`), OFX et relevés PDF (`POST /api/banks/import`).
  - **Déduplication stricte par empreinte SHA-256** (`dedup_hash UNIQUE`) empêchant toute double importation d'écritures.
  - **Rapprochement assisté S1 & Loi 69-21** (`score_bank_matches`, `POST /api/banks/reconcile`, `POST /api/banks/reconcile/bulk`) : score de confiance `0–100 %` (montant, banque, reconnaissance tiers), validation unitaire ou en masse `≥ 90 %`, soldage automatique de l'échéancier S1 et extinction des alertes Loi 69-21.
  - **Synchronisation 1-clic de la position matinale** (`POST /api/banks/apply-morning-position`) mettant à jour `awb_matin` / `bcp_matin` depuis les derniers soldes de clôture importés, plus indicateurs **Réalisé vs Prévu S1**.
  - **Kit de test bancaire intégré** (`Releve_AWB_MenaraPrefa_S1.csv` avec 1 doublon délibéré + `Releve_BCP_MenaraPrefa_S1.mt940`).
  - **RBAC dédié** (`require_treasury_write`) : écriture réservée `DAF` et `TRESORIER`, lecture seule pour `COMPTABLE` et `LECTURE`.
- **Cache-busting frontend** : passage à `?v=12`.
- **Tests unitaires** : ajout de `test_banks_import_dedup_assisted_reconciliation_and_rbac` (`19/19`).

## [2.4.1] — 2026-12-27 (PR #3)
### Ajouté & Corrigé
- **Installation à distance de modèles Ollama depuis iPhone / navigateur** (`POST /api/copilot/local/pull` + `GET /api/copilot/local/pull/status`, exclusif `DAF`, garde anti-SSRF) :
  - Téléchargement asynchrone en arrière-plan (évite tout timeout proxy) avec barre de progression en direct (`%` et `Go`) et détection automatique à la fin.
  - Raccourcis 1-clic Mac 16 Go (`qwen3.5:9b`, `ministral-3:14b`, `gemma4:12b`, `qwen3.5:4b`).
- **Tri & distinction `💻 100% Local` vs `☁ Ollama Cloud (abo)`** : les modèles locaux gratuits apparaissent toujours en tête de liste.
- **Correctif d'affichage mobile iPhone (`390px`)** : suppression du léger débordement horizontal à droite dans le tiroir Copilot (`max-w-full`, `overflow-x-hidden`, `max-h-[60vh] overflow-y-auto` sur le panneau Réglages).
- **Cache-busting frontend** : passage à `?v=11`.
- **Tests unitaires** : ajout de `test_copilot_ollama_pull_and_local_cloud_sorting` (`18/18`).

## [2.4.0] — 2026-12-27 (PR #2)
### Ajouté
- **Support LLM Local sur Mac (Ollama / LM Studio / OpenAI-compatible via Tailscale)** dans le Copilot IA DAF (`backend/db.py`, `backend/copilot.py`, `backend/main.py`, `frontend/api.js`, `frontend/copilot.js`, `frontend/app.js`) :
  - **Détection universelle automatique** (`POST /api/copilot/local/models`) : Ollama natif (`/api/tags` avec taille en Go) + repli universel OpenAI-compatible (`/v1/models` — LM Studio, MLX-LM, llama.cpp).
  - **Sécurité anti-SSRF stricte** (`validate_local_base_url`) : autorise uniquement les IP/noms Tailscale (`100.64.0.0/10`, `*.ts.net`), réseaux privés LAN (`10.x`, `172.16–31.x`, `192.168.x`) et `localhost`. Bloque toute adresse publique, `169.254.x.x` et identifiants intégrés.
  - **Jeton Bearer optionnel chiffré** en SQLite (`v1:`) et préservé lors des restaurations / réinitialisations démo.
  - **Confidentialité maîtrisée** : contexte anonymisé par défaut + interrupteur opt-in **Mode Privé Local** (tiers Loi 69-21 / flux S1 et soldes par banque AWB/BCP inclus uniquement en local, **jamais** envoyés vers Gemini Cloud).
  - **Repli strictement hors-ligne** si le Mac est éteint ou hors Tailscale (aucun envoi involontaire vers Gemini Cloud).
  - **Outils Python CGNC** (`simulate_what_if`, `propose_action`) + suppression automatique des balises `<think>` + repli gracieux automatique sans outils (`· sans outils`) pour les modèles locaux ne supportant pas le tool calling.
  - **Bascule 1-clic `☁ Gemini` | `💻 Local`** dans l'en-tête Copilot, onglets dédiés dans **⚙ Réglages**, presets Ollama/LM Studio et aide-mémoire Mac 16 Go (`qwen3.5:9b`, `ministral-3:14b`, `gemma4:12b`).
- **Migration SQLite idempotente** : ajout de 5 colonnes dans `copilot_settings` (`provider`, `local_base_url`, `local_model`, `local_api_key_enc`, `local_private_context`).
- **Cache-busting frontend** : passage à `?v=10`.
- **Tests unitaires** : ajout de `test_copilot_local_llm_detection_ssrf_tools_and_privacy` (`17/17`).

## [2.3.0] — 2026-12-27 (PR #1)
### Ajouté
- **Repli automatique Gemini (`503` / `429`)** dans le Copilot IA DAF :
  - Chaîne de basculement automatique `gemini-3.8-flash` → `gemini-3.6-flash` → `gemini-3.5-flash-lite` avec 1 nouvelle tentative rapide sur le modèle préféré avant repli.
  - Aucun repli aveugle sur les erreurs de configuration (`401`, `403`, `400`, `404`).
  - La préférence enregistrée en base SQLite reste intacte ; la réponse affiche clairement le modèle réellement utilisé avec un badge ambre `(repli auto · <modèle> saturé)` et trace `requested_model` / `failover_used` dans `audit_logs`.
  - Seule la réponse réussie est comptabilisée dans le plafond quotidien.
- **Workflow GitHub Pull Request documenté** :
  - Ajout de `.github/pull_request_template.md` et de ce `CHANGELOG.md`.
  - Mise à jour de `README.md`, `docs/RELEASE_PROCEDURE.md` et `scripts/release.sh` pour supporter le cycle **branche → PR documentée → CI verte → merge squash → déploiement VPS Hostinger (`960023`)**.
- **Cache-busting frontend** : passage à `?v=9`.
- **Tests unitaires** : ajout de `test_copilot_automatic_failover_on_503_and_no_failover_on_401` (`16/16`).

## [2.2.2] — 2026-12-25 (`77c6f39`)
### Corrigé
- Migration des modèles Gemini dépréciés (`2.0-flash`, `2.5-flash`, `2.5-pro`) vers les modèles actifs **`gemini-3.8-flash`**, **`gemini-3.5-flash-lite`** et **`gemini-3.6-flash`** avec migration automatique en base SQLite sans perte de la clé API chiffrée.
- Compatibilité REST Gemini 3.x : `thinkingConfig`/`thinkingLevel`, suppression de `temperature` dépréciée, `maxOutputTokens` relevé (`256` test / `4096` chat), filtrage des blocs internes `thought` et propagation exacte de `functionCall.id` → `functionResponse.id`.
- Cache-busting frontend : passage à `?v=8`.

## [2.2.1] — 2026-12-24 (`a82edcb`)
### Amélioré
- Bouton direct **`✦ IA`** dans la barre du haut (exclusif `DAF`), masquage du libellé *Menara Préfa* sous `430px` pour confort iPhone `390px`.
- Raccourcis 1-clic vers **Réglages Gemini** dans la modale de profil **`DAF`** et dans **`⌘K`**.
- En-tête Copilot sur **2 lignes** adapté au mobile avec bandeau ambre **`Configurer clé →`** tant qu'aucune clé API n'est enregistrée.
- Cache-busting frontend : passage à `?v=7`.

## [2.2.0] — 2026-12-24 (`1fb0a8a`)
### Ajouté
- **Copilot IA DAF** (exclusif rôle `DAF`, `403` pour les autres profils) :
  - Chiffrement authentifié local de la clé API Google AI Studio (`v1:<nonce>:<ct>:<mac>`, secret `0600`).
  - Contexte strictement anonymisé **zéro fuite** (agrégats et ratios uniquement : aucun nom de tiers, ICE, banque ni e-mail).
  - Tool calling exact sur le moteur Python CGNC (`simulate_what_if`, `propose_action` avec cartes `Appliquer` / `Annuler`).
  - Historique borné (`5` fils / `40` messages), suivi de quota quotidien, copie & export `.md`, mode secours hors-ligne déterministe.
- Cache-busting frontend : passage à `?v=6`.

## [2.1.1] — 2026-12-24 (`299d0a9`, `27005f9`, `8f1124b`)
### Ajouté & Optimisé
- Pipeline CI/CD GitHub Actions (`.github/workflows/deploy-hostinger.yml`), ESLint v10 (`eslint.config.mjs`), `scripts/verify.sh` (incluant smoke test HTTP réel), `scripts/release.sh` et `docs/RELEASE_PROCEDURE.md`.
- Optimisation disque VPS stricte : **`MENARA_MAX_SNAPSHOTS=1`** (1 seul fallback), purge orphelins `.db`, `PRAGMA wal_checkpoint(TRUNCATE)`, purge `_staging > 1h`, rotation logs Docker `5m × 2` et `.dockerignore` allégé.
- QA obligatoire sur navigateur intégré (Desktop `1440×900` + Mobile `390×844`).

## [2.1.0] — 2026-12-24 (`c18ce13`, `f298ec7`)
### Ajouté
- **Authentification obligatoire** avec session `HttpOnly` (7 jours), écran de connexion complet, alerte changement de mot de passe initial et modale Profil & Équipe RBAC.
- **Assistant d'import guidé 3 étapes** + Kit de test CGNC Maroc réaliste (4 fichiers) et garde-fous d'équilibre (`422`).
- **Sauvegardes & restaurations SQLite** depuis **Données & Audit**.
- Correction du bug `testKitId` dans `previewTestKit`.

## [2.0.0] — 2026-12-20–23
### Ajouté
- MVP complet **Menara Préfa Global** (CGNC v2, Loi de Finances 50-25, Loi 69-21, CNSS Damancom, SIMPL-TVA, 60 mois `2024R–2028P`, Trésorerie directe `13S` + 5 stress tests, 20 Ratios catégorisés avec comparateur & tiroir d'interprétation, 88 contrôles, Pack Conseil imprimable).
- Déploiement en production derrière Caddy + Tailscale sur `https://cfo.tariqvps.com` (VPS Hostinger `960023`).
