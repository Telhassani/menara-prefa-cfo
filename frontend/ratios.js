/**
 * Module Ratios par Catégorie, Studio Comparateur & Tiroir d'Interprétation DAF
 * Menara Préfa Global — CGNC v2
 */

export const YEARS = [2024, 2025, 2026, 2027, 2028];
export const RATIO_SERIES_COLORS = ['var(--chart-1)', 'var(--chart-2)', 'var(--chart-3)', 'var(--chart-4)'];

export const RATIO_CATEGORIES = [
  { id: 'marges',      label: 'Activité & Marges',               short: 'Marges',      desc: 'Formation de la marge industrielle préfabriqué béton' },
  { id: 'rentabilite', label: 'Rentabilité Financière',          short: 'Rentabilité', desc: 'Création de valeur Menara Holding & capital engagé' },
  { id: 'bfr',         label: 'Rotation & Cycle BFR',            short: 'Cycle BFR',   desc: 'Pilotage du cash opérationnel & conformité Loi 69-21' },
  { id: 'liquidite',   label: 'Liquidité & Covenants AWB / BCP', short: 'Liquidité',   desc: 'Surveillance structure financière & clauses bancaires' },
];

export const RATIO_PACKS = [
  { id: 'rentabilite', label: 'Pack Rentabilité', keys: ['margeEBE', 'margeNette', 'roe', 'roce'] },
  { id: 'bfr',         label: 'Pack BFR',         keys: ['dso', 'dio', 'dpo', 'ccc'] },
  { id: 'bancaire',    label: 'Pack Bancaire',    keys: ['levier', 'gearing', 'couvInt', 'liqGen'] },
];

export const RATIO_META = {
  growthCA: {
    cat: 'marges', label: 'Croissance CA HT', short: 'Croissance CA', unit: '%', higherIsBetter: true,
    target: '≥ 5,0 %', targetNum: 5, okFn: v => v >= 5, superFn: v => v >= 7, pilotesTab: 'scenarios',
    formula: '(CA HT N − CA HT N-1) / CA HT N-1', sources: ['CPC Ligne 712', 'Pilotes Scénarios'],
    calcFn: (tY, pT, rY, fm, fp) => `(${fm(tY.ca, true)} − ${fm(pT.ca, true)}) / ${fm(pT.ca, true)} = ${fp(rY.growthCA)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 7
      ? `Dynamique commerciale soutenue (${fp(v)}), portée par les commandes d'infrastructures et chantiers structurants de la région Marrakech-Safi. La cadence d'usine absorbe favorablement les charges fixes.`
      : v >= 5
      ? `Progression solide et maîtrisée (${fp(v)}), alignée sur la cible BTP Maroc (≥ 5 %). La visibilité carnet de commandes préfabriqué reste confortable sans tension capacitaire.`
      : `Croissance modérée (${fp(v)}), inférieure au seuil cible BTP de 5 %. Vigilance sur le carnet de commandes chantiers publics/privés et le taux d'utilisation des lignes de production.`,
    levers: ['Révision grille tarifaire produits préfabriqués à forte valeur (+1 à +2 %)', 'Accélération des appels d\'offres infrastructures (LGV, autoroutes, barrages)', 'Extension couverture commerciale hors axe Marrakech (Agadir, Casablanca)'],
  },
  margeBrute: {
    cat: 'marges', label: 'Marge Brute (après 612)', short: 'Marge Brute', unit: '%', higherIsBetter: true,
    target: '≥ 55,0 %', targetNum: 55, okFn: v => v >= 55, superFn: v => v >= 58, pilotesTab: 'cgnc',
    formula: '(CA HT − Achats Matières 612) / CA HT', sources: ['CPC 712', 'CPC 612'],
    calcFn: (tY, pT, rY, fm, fp) => `(${fm(tY.ca, true)} − ${fm(tY.achats, true)}) / ${fm(tY.ca, true)} = ${fp(rY.margeBrute)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 58
      ? `Excellente marge sur achats matières (${fp(v)}), reflétant un bon pricing power et une maîtrise des consommations ciment, granulats et aciers (61211–61213).`
      : v >= 55
      ? `Marge brute conforme aux standards industriels du préfabriqué (${fp(v)}). Maintenir la veille sur la volatilité des intrants ciment et armatures acier.`
      : `Compression de la marge brute (${fp(v)} < 55 %). L'inflation des matières premières (ciment, acier) ou un taux de rebut élevé pèse directement sur la rentabilité amont.`,
    levers: ['Renégociation contrats-cadres ciment (61211) et aciers/armatures (61212)', 'Réduction du taux de casse et rebut sur les bancs de préfabrication Marrakech', 'Arbitrage mix produits vers poutrelles & ouvrages techniques à plus forte marge'],
  },
  margeVA: {
    cat: 'marges', label: 'Marge de Valeur Ajoutée', short: 'Marge VA', unit: '%', higherIsBetter: true,
    target: '≥ 42,0 %', targetNum: 42, okFn: v => v >= 42, superFn: v => v >= 45, pilotesTab: 'cgnc',
    formula: 'Valeur Ajoutée (CA − 612 − 613/614) / CA HT', sources: ['ESG', 'CPC 613/614'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.va, true)} / ${fm(tY.ca, true)} = ${fp(rY.margeVA)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 45
      ? `Forte intégration industrielle (${fp(v)} de VA/CA) : la richesse créée en interne absorbe aisément la sous-traitance chantier et les coûts logistiques.`
      : v >= 42
      ? `Taux de valeur ajoutée conforme au secteur préfabriqué (${fp(v)}). Les charges externes (location engins, transport sur achats) restent maîtrisées.`
      : `Érosion de la valeur ajoutée (${fp(v)} < 42 %), signalant une dérive des charges externes (sous-traitance 6134, transport 6241 ou location d'engins 6132).`,
    levers: ['Optimisation des plans de tournées et du fret transport (compte 6241)', 'Internalisation sélective de la sous-traitance pose & chantier (6134)', 'Suivi mensuel des coûts d\'entretien préventif des centrales à béton (6141)'],
  },
  margeEBE: {
    cat: 'marges', label: 'Marge EBE / EBITDA', short: 'Marge EBE', unit: '%', higherIsBetter: true,
    target: '≥ 30,0 %', targetNum: 30, okFn: v => v >= 30, superFn: v => v >= 33, pilotesTab: 'cgnc',
    formula: 'Excédent Brut d\'Exploitation / CA HT', sources: ['ESG', 'CPC Ligne EBE'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.ebe, true)} / ${fm(tY.ca, true)} = ${fp(rY.margeEBE)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 33
      ? `Rentabilité opérationnelle brute remarquable (${fp(v)}), bien au-dessus de la cible BTP (30 %). Menara Préfa génère un cash d'exploitation très élevé permettant d'autofinancer le Capex et le service de la dette.`
      : v >= 30
      ? `Marge EBE conforme aux attentes du Groupe (${fp(v)}). L'équilibre entre valeur ajoutée et masse salariale (617) préserve la capacité d'autofinancement.`
      : `Marge EBE sous la cible de 30 % (${fp(v)}). Une pression combinée sur les intrants et la masse salariale réduit le coussin de trésorerie opérationnelle.`,
    levers: ['+1 % de prix de vente moyen → +0,7 à +1,0 pt de Marge EBE directe', 'Pilotage productivité équipes production (340 FTE) et heures supplémentaires', 'Sécurisation des achats ciment & acier pour stabiliser le coefficient matières'],
  },
  margeEBIT: {
    cat: 'marges', label: 'Marge Opérationnelle (EBIT)', short: 'Marge EBIT', unit: '%', higherIsBetter: true,
    target: '≥ 24,0 %', targetNum: 24, okFn: v => v >= 24, superFn: v => v >= 27, pilotesTab: 'cgnc',
    formula: 'Résultat d\'Exploitation (EBE − Dotations) / CA HT', sources: ['CPC REX', 'Dotations 619'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.rex, true)} / ${fm(tY.ca, true)} = ${fp(rY.margeEBIT)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 27
      ? `Performance opérationnelle nette d'amortissements très solide (${fp(v)}). L'outil industriel Marrakech est pleinement rentabilisé.`
      : v >= 24
      ? `Marge EBIT conforme (${fp(v)}) : les dotations aux amortissements des moules, centrales et engins sont bien absorbées par l'activité.`
      : `Marge EBIT sous pression (${fp(v)} < 24 %). Le poids des amortissements Capex exige une montée en charge plus rapide du chiffre d'affaires.`,
    levers: ['Maximiser le taux d\'utilisation des nouveaux équipements financés par Capex', 'Échelonner le plan Capex non critique si les volumes ralentissent', 'Améliorer la marge EBE amont pour compenser la charge d\'amortissement'],
  },
  margeNette: {
    cat: 'marges', label: 'Marge Nette', short: 'Marge Nette', unit: '%', higherIsBetter: true,
    target: '≥ 15,0 %', targetNum: 15, okFn: v => v >= 15, superFn: v => v >= 17.5, pilotesTab: 'cgnc',
    formula: 'Résultat Net / CA HT', sources: ['CPC Résultat Net', 'Tableau IS/CSS'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.rn, true)} / ${fm(tY.ca, true)} = ${fp(rY.margeNette)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 17.5
      ? `Excellente conversion du chiffre d'affaires en résultat net (${fp(v)}), malgré le passage au barème IS ${(tY.tauxIS * 100).toFixed(0)} % (LF 50-25) et la CSS.`
      : v >= 15
      ? `Marge nette conforme à la cible Groupe (${fp(v)}). La charge financière AWB/BCP et la fiscalité IS/CSS restent bien absorbées.`
      : `Marge nette inférieure à la cible de 15 % (${fp(v)}). Vérifier l'impact du franchissement du seuil IS 100 MDH (35 %), des réintégrations fiscales et des frais financiers.`,
    levers: ['Revue trimestrielle des réintégrations extra-comptables pour optimiser le RNF', 'Réduction de l\'encours court terme pour alléger les charges financières (631)', 'Préservation de la marge EBE pour absorber le taux IS 2026 (LF 50-25)'],
  },
  cafCA: {
    cat: 'marges', label: 'Taux de CAF', short: 'CAF / CA', unit: '%', higherIsBetter: true,
    target: '≥ 20,0 %', targetNum: 20, okFn: v => v >= 20, superFn: v => v >= 23, pilotesTab: 'cgnc',
    formula: '(Résultat Net + Dotations 619) / CA HT', sources: ['ESG (CAF)', 'CPC'],
    calcFn: (tY, pT, rY, fm, fp) => `(${fm(tY.rn, true)} + ${fm(tY.dot, true)}) / ${fm(tY.ca, true)} = ${fp(rY.cafCA)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 23
      ? `Très forte capacité d'autofinancement (${fp(v)} du CA), offrant une autonomie confortable pour financer le Capex, le BFR et les dividendes Menara Holding.`
      : v >= 20
      ? `Génération de CAF satisfaisante (${fp(v)}), suffisante pour couvrir les échéances d'emprunts bancaires et le renouvellement industriel.`
      : `Taux de CAF inférieur à 20 % (${fp(v)}) : surveiller la capacité à autofinancer simultanément les investissements et le remboursement de la dette.`,
    levers: ['Accélérer la conversion EBE → Résultat Net en maîtrisant l\'IS et les frais financiers', 'Arbitrer la politique de distribution de dividendes vis-à-vis de la Holding', 'Calibrer le Capex annuel sous le niveau de CAF disponible après service dette'],
  },
  roe: {
    cat: 'rentabilite', label: 'ROE (Capitaux Propres)', short: 'ROE', unit: '%', higherIsBetter: true,
    target: '≥ 15,0 %', targetNum: 15, okFn: v => v >= 15, superFn: v => v >= 20, pilotesTab: 'scenarios',
    formula: 'Résultat Net / Capitaux Propres (Fin d\'exercice)', sources: ['CPC RN', 'Bilan Passif (11)'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.rn, true)} / ${fm(tY.cp, true)} = ${fp(rY.roe)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 20
      ? `Rentabilité des fonds propres exceptionnelle (${fp(v)}), largement supérieure au coût des fonds propres au Maroc (~10–12 %). Création de valeur forte pour Menara Holding.`
      : v >= 15
      ? `ROE solide et conforme à l'exigence actionnariale (${fp(v)} ≥ 15 %), combinant bonne marge nette et structure financière équilibrée.`
      : `ROE en deçà du seuil de 15 % (${fp(v)}). Analyser la décomposition DuPont (marge nette × rotation actif × levier) pour identifier le maillon faible.`,
    levers: ['Améliorer la marge nette opérationnelle (levier principal du modèle DuPont)', 'Optimiser la rotation de l\'actif en réduisant les capitaux immobilisés en BFR', 'Ajuster la structure de financement (dette / fonds propres) avec AWB & BCP'],
  },
  roa: {
    cat: 'rentabilite', label: 'ROA (Actif Total)', short: 'ROA', unit: '%', higherIsBetter: true,
    target: '≥ 12,0 %', targetNum: 12, okFn: v => v >= 12, superFn: v => v >= 15, pilotesTab: 'cgnc',
    formula: 'Résultat Net / Total Actif Net', sources: ['CPC RN', 'Bilan Actif'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.rn, true)} / ${fm(tY.totalActif, true)} = ${fp(rY.roa)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 15
      ? `Efficience remarquable de l'ensemble des actifs (${fp(v)}), traduisant un outil industriel productif et un bilan léger en actifs improductifs.`
      : v >= 12
      ? `ROA satisfaisant (${fp(v)} ≥ 12 %) : l'actif économique (usines, stocks, créances) génère un rendement net robuste.`
      : `ROA inférieur à 12 % (${fp(v)}). Un gonflement des créances clients (DSO) ou des stocks alourdit le bilan et dilue le rendement de l'actif.`,
    levers: ['Réduire l\'encours clients (3421) et les stocks parcs préfabriqués (31)', 'Céder ou réaffecter les matériels et moules sous-utilisés', 'Accroître le CA par dirham d\'immobilisation industrielle'],
  },
  roce: {
    cat: 'rentabilite', label: 'ROCE (Capitaux Employés)', short: 'ROCE', unit: '%', higherIsBetter: true,
    target: '≥ 18,0 %', targetNum: 18, okFn: v => v >= 18, superFn: v => v >= 22, pilotesTab: 'cgnc',
    formula: 'EBIT × (1 − Taux IS) / (Capitaux Propres + Dettes Fin. − Tréso. Nette)', sources: ['CPC REX', 'Bilan / TFR'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.rex * (1 - tY.tauxIS), true)} / ${fm(Math.max(1, tY.cp + tY.dettesFin - tY.tn), true)} = ${fp(rY.roce)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 22
      ? `ROCE très élevé (${fp(v)}), démontrant une création de valeur économique nette (spread ROCE − WACC largement positif) indépendamment de l'effet de levier.`
      : v >= 18
      ? `Rentabilité des capitaux engagés conforme (${fp(v)} ≥ 18 %), validant la pertinence des investissements industriels de Menara Préfa.`
      : `ROCE sous la cible de 18 % (${fp(v)}). Priorité à la compression du BFR et à la discipline Capex pour relever la productivité du capital.`,
    levers: ['Compresser le BFG (DSO + DIO − DPO) pour réduire les capitaux employés', 'Sélectionner uniquement les projets Capex à TRI > 20 %', 'Améliorer la marge d\'exploitation (EBIT) par l\'efficience industrielle'],
  },
  dso: {
    cat: 'bfr', label: 'DSO — Délai Clients', short: 'DSO Clients', unit: 'j', higherIsBetter: false,
    target: '≤ 75 j', targetNum: 75, okFn: v => v <= 75, superFn: v => v <= 65, pilotesTab: 'cgnc',
    formula: 'Créances Clients (3421) / CA TTC × 365', sources: ['Bilan 3421', 'Balance Âgée AR'],
    calcFn: (tY, pT, rY, fm) => `${fm(tY.clients, true)} / ${fm(tY.ca * 1.2, true)} × 365 = ${Math.round(rY.dso)} j`,
    interpretFn: (v, pv, tY, rY, fm) => v <= 65
      ? `Recouvrement client exemplaire (${Math.round(v)} j) pour le secteur BTP marocain. Chaque jour gagné libère environ ${fm((tY.ca * 1.2) / 365, true)} de trésorerie.`
      : v <= 75
      ? `Délai clients maîtrisé (${Math.round(v)} j ≤ 75 j), en ligne avec les pratiques BTP. Rester vigilant sur les retenues de garantie et les clients publics.`
      : `Dérive du DSO (${Math.round(v)} j > 75 j) : tension directe sur la trésorerie 13S. ${Math.round(v - 75)} jours au-dessus de la cible immobilisent ${fm((tY.ca * 1.2 / 365) * (v - 75), true)}.`,
    levers: ['Relance systématique J-7 avant échéance et escompte LCN auprès d\'AWB/BCP', 'Négociation d\'acomptes 20–30 % à la commande sur préfabriqués sur-mesure', 'Suivi mensuel des retenues de garantie libérables sur chantiers achevés'],
  },
  dio: {
    cat: 'bfr', label: 'DIO — Rotation Stocks', short: 'DIO Stocks', unit: 'j', higherIsBetter: false,
    target: '≤ 35 j', targetNum: 35, okFn: v => v <= 35, superFn: v => v <= 28, pilotesTab: 'cgnc',
    formula: 'Stocks (31) / Achats Matières (612) × 365', sources: ['Bilan Classe 31', 'CPC 612'],
    calcFn: (tY, pT, rY, fm) => `${fm(tY.stocks, true)} / ${fm(tY.achats, true)} × 365 = ${Math.round(rY.dio)} j`,
    interpretFn: (v) => v <= 28
      ? `Rotation rapide des stocks (${Math.round(v)} j) : les parcs préfabriqués et silos matières tournent sans immobilisation excessive de cash.`
      : v <= 35
      ? `Niveau de stocks maîtrisé (${Math.round(v)} j ≤ 35 j), assurant la continuité de livraison chantiers sans sur-stockage coûteux.`
      : `Stocks lourds (${Math.round(v)} j > 35 j) : risque d'encombrement des parcs Marrakech et d'immobilisation de trésorerie en produits finis dormants.`,
    levers: ['Aligner le planning de préfabrication sur les appels de livraison chantiers (flux tiré)', 'Écouler les références préfabriquées à rotation lente (> 60 jours de parc)', 'Optimiser les stocks de sécurité ciment & armatures avec les fournisseurs clés'],
  },
  dpo: {
    cat: 'bfr', label: 'DPO — Délai Fournisseurs', short: 'DPO Fourn.', unit: 'j', higherIsBetter: true,
    target: '45–60 j', targetNum: 55, okFn: v => v >= 40 && v <= 60, superFn: v => v >= 45 && v <= 58, pilotesTab: 'cgnc',
    formula: 'Dettes Fournisseurs (4411) / (Achats 612 + Ext.) TTC × 365', sources: ['Bilan 4411', 'Registre Loi 69-21'],
    calcFn: (tY, pT, rY, fm) => `${fm(tY.fourn, true)} / ${fm((tY.achats + tY.externes) * 1.2, true)} × 365 = ${Math.round(rY.dpo)} j`,
    interpretFn: (v) => v > 60
      ? `Alerte réglementaire Loi 69-21 (${Math.round(v)} j > 60 j) : exposition aux pénalités DGI (taux directeur BAM + 0,85 % par mois de retard). Régularisation prioritaire.`
      : v >= 45
      ? `Zone optimale DAF (${Math.round(v)} j, entre 45 et 60 j) : le crédit fournisseur finance efficacement le BFR tout en respectant strictement la Loi 69-21.`
      : `Règlement fournisseurs très rapide (${Math.round(v)} j < 45 j) : marge de manœuvre disponible pour étirer les délais contractuels vers 55–60 j sans pénalité Loi 69-21.`,
    levers: ['Cibler 55 jours de délai moyen pour maximiser le cash sous le plafond légal de 60 j', 'Automatiser les alertes J+50 dans le module Postes à Suivre (Loi 69-21)', 'Négocier des escomptes pour règlement anticipé lorsque la trésorerie est excédentaire'],
  },
  ccc: {
    cat: 'bfr', label: 'Cycle Conversion Cash (CCC)', short: 'Cycle Cash CCC', unit: 'j', higherIsBetter: false,
    target: '≤ 65 j', targetNum: 65, okFn: v => v <= 65, superFn: v => v <= 55, pilotesTab: 'cgnc',
    formula: 'DSO Clients + DIO Stocks − DPO Fournisseurs', sources: ['RATIO!DSO/DIO/DPO', 'Trésorerie 13S'],
    calcFn: (tY, pT, rY) => `${Math.round(rY.dso)} j + ${Math.round(rY.dio)} j − ${Math.round(rY.dpo)} j = ${Math.round(rY.ccc)} j`,
    interpretFn: (v) => v <= 55
      ? `Cycle de conversion cash très performant (${Math.round(v)} j) : le décalage entre décaissements fournisseurs et encaissements clients est parfaitement contenu.`
      : v <= 65
      ? `Cycle cash équilibré (${Math.round(v)} j ≤ 65 j). Menara Préfa finance son cycle d'exploitation sans recours excessif aux lignes court terme.`
      : `Cycle cash tendu (${Math.round(v)} j > 65 j) : le BFR absorbe une part croissante de la trésorerie. Agir prioritairement sur le DSO et la rotation stocks.`,
    levers: ['Réduire le DSO de 5 jours pour gagner immédiatement 5 jours de CCC', 'Optimiser le DPO vers 55 j dans le strict respect du plafond Loi 69-21 (60 j)', 'Déployer le suivi hebdomadaire 13S pour anticiper les pics de BFR saisonniers'],
  },
  bfrPctCA: {
    cat: 'bfr', label: 'BFG en % du CA', short: 'BFG / CA', unit: '%', higherIsBetter: false,
    target: '≤ 18,0 %', targetNum: 18, okFn: v => v <= 18, superFn: v => v <= 14, pilotesTab: 'cgnc',
    formula: 'Besoin de Financement Global (BFG) / CA HT', sources: ['TFR (BFG)', 'CPC CA'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.bfg, true)} / ${fm(tY.ca, true)} = ${fp(rY.bfrPctCA)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v <= 14
      ? `Intensité en BFR très faible (${fp(v)} du CA) : la croissance du chiffre d'affaires consomme peu de trésorerie additionnelle.`
      : v <= 18
      ? `BFG sous contrôle (${fp(v)} ≤ 18 %). Le Fonds de Roulement couvre confortablement ce besoin opérationnel.`
      : `BFG élevé (${fp(v)} > 18 %) : chaque +100 MDH de CA supplémentaire nécessite une forte immobilisation de cash en BFR.`,
    levers: ['Réduire le crédit clients et accélérer la facturation des situations de travaux', 'Éviter les crédits de TVA dormants via le suivi mensuel SIMPL-TVA', 'Aligner la politique de stocks sur la saisonnalité réelle des chantiers'],
  },
  liqGen: {
    cat: 'liquidite', label: 'Liquidité Générale', short: 'Liquidité Gén.', unit: '×', higherIsBetter: true,
    target: '≥ 1,50×', targetNum: 1.5, okFn: v => v >= 1.5, superFn: v => v >= 1.8, pilotesTab: 'h13s',
    formula: '(Actif Circulant + Trésorerie Actif) / (Passif Circulant + Tréso. Passif)', sources: ['Bilan Actif/Passif', 'Banques AWB/BCP'],
    calcFn: (tY, pT, rY, fm) => `${fm(tY.acHT + tY.tnActif, true)} / ${fm(tY.passifCirc + tY.tresPassif, true)} = ${rY.liqGen.toFixed(2).replace('.', ',')}×`,
    interpretFn: (v) => v >= 1.8
      ? `Coussin de liquidité court terme très confortable (${v.toFixed(2).replace('.', ',')}×) : les actifs réalisables couvrent près de deux fois les dettes exigibles à moins d'un an.`
      : v >= 1.5
      ? `Liquidité générale saine (${v.toFixed(2).replace('.', ',')}× ≥ 1,50×), rassurante pour les comités de crédit Attijariwafa Bank et BCP.`
      : `Liquidité générale sous le seuil de 1,50× (${v.toFixed(2).replace('.', ',')}×) : risque de tension sur les échéances court terme. Activer la surveillance 13S.`,
    levers: ['Maintenir le plancher de trésorerie 13S et les lignes autorisées AWB/BCP', 'Convertir rapidement les créances clients > 60j en cash disponible', 'Éviter de financer du Capex long terme sur la trésorerie court terme'],
  },
  autonomie: {
    cat: 'liquidite', label: 'Autonomie Financière', short: 'Autonomie Fin.', unit: '%', higherIsBetter: true,
    target: '≥ 35,0 %', targetNum: 35, okFn: v => v >= 35, superFn: v => v >= 45, pilotesTab: 'scenarios',
    formula: 'Capitaux Propres / Total Passif', sources: ['Bilan Passif (11)', 'Total Bilan'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.cp, true)} / ${fm(tY.totalActif, true)} = ${fp(rY.autonomie)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v >= 45
      ? `Bilan extrêmement robuste (${fp(v)} de fonds propres) : Menara Préfa dispose d'une indépendance financière de premier ordre face aux banques.`
      : v >= 35
      ? `Autonomie financière conforme aux exigences bancaires marocaines (${fp(v)} ≥ 35 %), sécurisant la notation crédit.`
      : `Autonomie financière fragile (${fp(v)} < 35 %) : dépendance accrue aux financements externes. Renforcer les fonds propres par mise en réserve.`,
    levers: ['Mettre en réserve une part suffisante du Résultat Net annuel', 'Poursuivre le désendettement programmé (échéancier CMT)', 'Limiter le recours aux facilités de caisse court terme'],
  },
  gearing: {
    cat: 'liquidite', label: 'Gearing (Dette Nette / FP)', short: 'Gearing', unit: '%', higherIsBetter: false,
    target: '≤ 40,0 %', targetNum: 40, okFn: v => v <= 40, superFn: v => v <= 20, pilotesTab: 'cgnc',
    formula: '(Dettes Financières − Trésorerie Nette) / Capitaux Propres', sources: ['Bilan (14 / 51)', 'Covenants AWB/BCP'],
    calcFn: (tY, pT, rY, fm, fp) => `${fm(tY.detteNette, true)} / ${fm(tY.cp, true)} = ${fp(rY.gearing)}`,
    interpretFn: (v, pv, tY, rY, fm, fp) => v <= 20
      ? `Endettement net quasi nul ou très modéré (${fp(v)}), offrant une forte capacité de levier additionnel si Menara Holding lance une nouvelle usine.`
      : v <= 40
      ? `Gearing maîtrisé (${fp(v)} ≤ 40 %), parfaitement conforme aux standards bancaires marocains.`
      : `Gearing élevé (${fp(v)} > 40 %) : surveiller le rythme de désendettement et les conditions de renouvellement des lignes bancaires.`,
    levers: ['Accélérer la génération de cash libre (FCF) pour réduire la dette nette', 'Éviter tout nouvel emprunt non adossé à un EBE incrémental prouvé', 'Renforcer les capitaux propres par capitalisation des résultats'],
  },
  levier: {
    cat: 'liquidite', label: 'Levier (Dette Nette / EBE)', short: 'Levier DN/EBE', unit: '×', higherIsBetter: false,
    target: '< 2,50×', targetNum: 2.5, okFn: v => v < 2.5, superFn: v => v < 1.0, pilotesTab: 'cgnc',
    formula: 'Dette Financière Nette / EBE (Covenant bancaire AWB & BCP)', sources: ['Covenant AWB/BCP', 'Bilan & ESG'],
    calcFn: (tY, pT, rY, fm) => `${fm(tY.detteNette, true)} / ${fm(tY.ebe, true)} = ${rY.levier.toFixed(2).replace('.', ',')}×`,
    interpretFn: (v) => v < 1.0
      ? `Covenant bancaire largement respecté (${v.toFixed(2).replace('.', ',')}× vs plafond 2,50×) : la dette nette représente moins d'une année d'EBE. Position de force pour renégocier les taux.`
      : v < 2.5
      ? `Levier conforme au covenant AWB/BCP (${v.toFixed(2).replace('.', ',')}× < 2,50×). Marge de sécurité confortable en cas de choc conjoncturel.`
      : `Alerte Covenant (${v.toFixed(2).replace('.', ',')}× ≥ 2,50×) : risque de franchissement des clauses bancaires AWB/BCP. Plan d'action cash et waiver à anticiper.`,
    levers: ['Protéger l\'EBE (dénominateur) via le maintien des marges et des volumes', 'Réduire la dette nette par accélération des encaissements clients (DSO)', 'Renégocier les marges bancaires AWB/BCP en mettant en avant la solidité du ratio'],
  },
  couvInt: {
    cat: 'liquidite', label: 'Couverture Intérêts', short: 'Couv. Intérêts', unit: '×', higherIsBetter: true,
    target: '≥ 8,0×', targetNum: 8, okFn: v => v >= 8, superFn: v => v >= 15, pilotesTab: 'scenarios',
    formula: 'EBE / Charges Financières (631300)', sources: ['ESG EBE', 'CPC 631300'],
    calcFn: (tY, pT, rY, fm) => `${fm(tY.ebe, true)} / ${fm(tY.interets, true)} = ${rY.couvInt.toFixed(1).replace('.', ',')}×`,
    interpretFn: (v) => v >= 15
      ? `Couverture des frais financiers exceptionnelle (${v.toFixed(1).replace('.', ',')}×) : le coût de la dette est marginal au regard de la génération d'EBE.`
      : v >= 8
      ? `Couverture des intérêts confortable (${v.toFixed(1).replace('.', ',')}× ≥ 8,0×), immunisant Menara Préfa contre une hausse modérée des taux directeurs.`
      : `Couverture des intérêts tendue (${v.toFixed(1).replace('.', ',')}× < 8,0×) : le service des intérêts pèse trop lourdement sur l'exploitation.`,
    levers: ['Renégocier le taux moyen de la dette CMT auprès d\'AWB & BCP', 'Rembourser en priorité les facilités court terme les plus coûteuses', 'Soutenir la génération d\'EBE opérationnel'],
  },
};

export const ALL_RATIO_KEYS = Object.keys(RATIO_META);

export function fmtRatioVal(key, v, fmtPct) {
  const u = RATIO_META[key].unit;
  if (u === '%') return fmtPct(v);
  if (u === 'j') return `${Math.round(v)} j`;
  return `${Number(v).toFixed(2).replace('.', ',')}×`;
}

export function fmtRatioDelta(key, curr, prev) {
  const d = curr - prev;
  const u = RATIO_META[key].unit;
  const sign = d >= 0 ? '+' : '−';
  const abs = Math.abs(d);
  if (u === '%') return `${sign}${abs.toFixed(1).replace('.', ',')} pt`;
  if (u === 'j') return `${sign}${Math.round(abs)} j`;
  return `${sign}${abs.toFixed(2).replace('.', ',')}×`;
}

export function isDeltaFavorable(key, curr, prev) {
  if (key === 'dpo') return curr >= 40 && curr <= 60;
  return RATIO_META[key].higherIsBetter ? (curr >= prev) : (curr <= prev);
}

export function getRatioStatus(key, v) {
  const m = RATIO_META[key];
  if (m.superFn(v)) return { label: 'Surperforme', cls: 'tint-success' };
  if (m.okFn(v)) return { label: 'Conforme', cls: 'tint-primary' };
  return { label: 'Vigilance', cls: 'tint-warning' };
}

function renderRatioTrajectorySVG(key, model, selectedYear, fmtPct, escAttr) {
  const m = RATIO_META[key];
  const vals = YEARS.map(yr => model[String(yr)].ratios[key]);
  const allV = [...vals, m.targetNum];
  const rawMin = Math.min(...allV), rawMax = Math.max(...allV);
  const pad = Math.max(1, (rawMax - rawMin) * 0.28);
  const minV = rawMin - pad, maxV = rawMax + pad;
  const W = 460, H = 152, pL = 38, pR = 26, pT = 22, pB = 26;
  const cW = W - pL - pR, cH = H - pT - pB;
  const xAt = i => pL + (i / (YEARS.length - 1)) * cW;
  const yAt = v => pT + cH - ((v - minV) / Math.max(0.001, maxV - minV)) * cH;

  const pts = vals.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(' ');
  const areaPts = `${xAt(0).toFixed(1)},${(pT + cH).toFixed(1)} ${pts} ${xAt(YEARS.length - 1).toFixed(1)},${(pT + cH).toFixed(1)}`;
  const yTgt = yAt(m.targetNum);

  return `
    <svg viewBox="0 0 ${W} ${H}" class="w-full h-auto block" role="img" aria-label="Trajectoire ${escAttr(m.label)}">
      <line x1="${pL}" y1="${pT + cH}" x2="${W - pR}" y2="${pT + cH}" stroke="var(--card-border)" stroke-width="1"/>
      <line x1="${pL}" y1="${yTgt.toFixed(1)}" x2="${W - pR}" y2="${yTgt.toFixed(1)}" stroke="var(--success)" stroke-width="1.4" stroke-dasharray="5 4"/>
      <text x="${W - pR}" y="${Math.max(12, yTgt - 5).toFixed(1)}" text-anchor="end" font-size="11" font-weight="600" fill="var(--success)">Cible ${m.target}</text>
      <polygon points="${areaPts}" fill="var(--chart-1)" opacity="0.13"/>
      <polyline points="${pts}" fill="none" stroke="var(--chart-1)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
      ${vals.map((v, i) => {
        const x = xAt(i), yy = yAt(v);
        const active = YEARS[i] === selectedYear;
        return `
          <circle cx="${x.toFixed(1)}" cy="${yy.toFixed(1)}" r="${active ? 5 : 3.5}" fill="${active ? 'var(--primary)' : 'var(--card)'}" stroke="var(--chart-1)" stroke-width="2.2"/>
          <text x="${x.toFixed(1)}" y="${Math.max(12, yy - 9).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="${active ? '700' : '600'}" fill="var(--foreground)">${fmtRatioVal(key, v, fmtPct)}</text>
          <text x="${x.toFixed(1)}" y="${H - 6}" text-anchor="middle" font-size="11" font-weight="${active ? '700' : '500'}" fill="${active ? 'var(--primary)' : 'var(--muted-foreground)'}">${YEARS[i]}${YEARS[i] <= 2025 ? 'R' : 'P'}</text>`;
      }).join('')}
    </svg>`;
}

export function renderRatioDetailDrawerContent(ui, fmtMoney, fmtPct, escAttr) {
  const key = ui.ratioDetailKey;
  if (!key || !RATIO_META[key] || !ui.ws) return;
  const m = RATIO_META[key];
  const cat = RATIO_CATEGORIES.find(c => c.id === m.cat);
  const model = ui.ws.model;
  const y = ui.selectedYear;
  const prevYr = YEARS[Math.max(0, YEARS.indexOf(y) - 1)];
  const tY = model[String(y)].totals, pT = model[String(prevYr)].totals;
  const rY = model[String(y)].ratios, pR = model[String(prevYr)].ratios;
  const v = rY[key], pv = pR[key];
  const st = getRatioStatus(key, v);
  const fav = isDeltaFavorable(key, v, pv);
  const isSelected = ui.ratioSelected.includes(key);

  document.getElementById('ratioDetailHeader').innerHTML = `
    <div class="min-w-0">
      <span class="inline-block px-2 py-0.5 rounded-full border text-xs font-semibold tint-primary mb-1.5">${cat ? cat.label : ''}</span>
      <h2 class="text-base font-bold leading-snug">${m.label}</h2>
      <p class="text-xs text-[var(--muted-foreground)] mt-0.5">${cat ? cat.desc : ''}</p>
    </div>
    <button onclick="appActions.closeRatioDetail()" class="px-2.5 py-1 rounded-md border border-[var(--border)] bg-[var(--card)] hover:border-[var(--foreground)] text-xs font-semibold shrink-0" aria-label="Fermer la fiche ratio">✕</button>`;

  document.getElementById('ratioDetailBody').innerHTML = `
    <div class="surface-elevated rounded-xl p-3.5 flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-baseline gap-3">
        <span class="text-2xl font-bold font-mono tabular">${fmtRatioVal(key, v, fmtPct)}</span>
        <span class="text-xs font-mono font-semibold ${fav ? 'text-[var(--success)]' : 'text-[var(--warning)]'}">${y === 2024 ? 'Exercice base 2024R' : `${fmtRatioDelta(key, v, pv)} vs ${prevYr}${prevYr <= 2025 ? 'R' : 'P'}`}</span>
      </div>
      <span class="px-2.5 py-1 rounded-full border text-xs font-semibold ${st.cls}">${st.label} · Cible ${m.target}</span>
    </div>

    <div class="surface-elevated rounded-xl p-3.5 space-y-2">
      <div class="font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Formule CGNC &amp; Calcul (${y}${y <= 2025 ? 'R' : 'P'})</div>
      <div class="p-2.5 rounded-lg bg-[var(--background)] border border-[var(--card-border)] font-mono space-y-1">
        <div class="text-[var(--muted-foreground)]">${m.formula}</div>
        <div class="font-bold text-[var(--foreground)]">${m.calcFn(tY, pT, rY, fmtMoney, fmtPct)}</div>
      </div>
      <div class="flex flex-wrap gap-1.5 pt-0.5">
        ${m.sources.map(s => `<span class="px-2 py-0.5 rounded-md border border-[var(--border)] bg-[var(--background)] font-mono text-[var(--muted-foreground)]">${s}</span>`).join('')}
      </div>
    </div>

    <div class="surface-elevated rounded-xl p-3.5 space-y-1.5">
      <div class="font-bold uppercase tracking-wide text-[var(--primary)]">Interprétation DAF — Menara Préfa</div>
      <p class="leading-relaxed text-[var(--foreground)]">${m.interpretFn(v, pv, tY, rY, fmtMoney, fmtPct)}</p>
    </div>

    <div class="surface-elevated rounded-xl p-3.5 space-y-2">
      <div class="flex items-center justify-between gap-2">
        <span class="font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Trajectoire 2024R–2028P &amp; Seuil BTP</span>
        <span class="font-mono text-[var(--muted-foreground)]">Scénario : ${ui.ws.active_scenario.name}</span>
      </div>
      <div>${renderRatioTrajectorySVG(key, model, y, fmtPct, escAttr)}</div>
    </div>

    <div class="surface-elevated rounded-xl p-3.5 space-y-2">
      <div class="font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Leviers d'action DAF &amp; Sensibilité</div>
      <ul class="space-y-1.5">
        ${m.levers.map(lv => `<li class="flex items-start gap-2"><span class="text-[var(--primary)] font-bold">•</span><span class="leading-snug">${lv}</span></li>`).join('')}
      </ul>
    </div>`;

  document.getElementById('ratioDetailFooter').innerHTML = `
    <button onclick="${isSelected ? `appActions.closeRatioDetail();appActions.setRatioViewMode('compare')` : `appActions.toggleRatioSelect('${key}')`}" class="px-3 py-2 rounded-lg border border-[var(--border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold transition-colors">
      ${isSelected ? '✓ Dans le Comparateur — Ouvrir' : '+ Ajouter au Comparateur'}
    </button>
    <button onclick="appActions.closeRatioDetail();appActions.openPilotesTab('${m.pilotesTab}')" class="px-3.5 py-2 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold hover:opacity-95 transition-opacity">
      Simuler dans Atelier Pilotes →
    </button>`;
}

function renderRatioCompareChartSVG(keys, ui, fmtPct) {
  const mode = ui.ratioCompareMode;
  const y = ui.selectedYear;
  const model = ui.ws.model;
  const scenRatios = ui.ws.scenario_ratios || {};
  const W = 720, H = 268, pL = 52, pR = 24, pT = 24, pB = 34;
  const cW = W - pL - pR, cH = H - pT - pB;

  if (mode === 'scenarios') {
    const scenKeys = ['prudent', 'central', 'ambitieux'];
    const scenLabels = ['Prudent', 'Central', 'Ambitieux'];
    const scenColors = ['var(--chart-3)', 'var(--chart-1)', 'var(--chart-2)'];
    const getScVal = (sk, k) => scenRatios[sk]?.[String(y)]?.[k] ?? model[String(y)].ratios[k];
    const allVals = keys.flatMap(k => scenKeys.map(sk => getScVal(sk, k)));
    const minV = Math.min(0, ...allVals);
    const maxV = Math.max(1, ...allVals) * 1.18;
    const yAt = v => pT + cH - ((v - minV) / Math.max(0.001, maxV - minV)) * cH;
    const yZero = yAt(0);
    const grpW = cW / Math.max(1, keys.length);
    const barW = Math.min(28, (grpW - 26) / 3);

    const bars = keys.map((k, ki) => {
      const cx = pL + ki * grpW + grpW / 2;
      return `
        ${scenKeys.map((sk, si) => {
          const val = getScVal(sk, k);
          const x = cx - (1.5 * barW + 4) + si * (barW + 4);
          const top = Math.min(yAt(val), yZero);
          const h = Math.max(2, Math.abs(yZero - yAt(val)));
          return `
            <rect x="${x.toFixed(1)}" y="${top.toFixed(1)}" width="${barW.toFixed(1)}" height="${h.toFixed(1)}" rx="3" fill="${scenColors[si]}" opacity="0.9"/>
            <text x="${(x + barW / 2).toFixed(1)}" y="${Math.max(12, top - 5).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="600" fill="var(--foreground)">${fmtRatioVal(k, val, fmtPct)}</text>`;
        }).join('')}
        <text x="${cx.toFixed(1)}" y="${H - 10}" text-anchor="middle" font-size="11.5" font-weight="600" fill="var(--muted-foreground)">${RATIO_META[k].short}</text>`;
    }).join('');

    return `
      <div class="flex flex-wrap items-center gap-4 text-xs text-[var(--muted-foreground)] mb-2">
        ${scenLabels.map((l, i) => `<span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm inline-block" style="background:${scenColors[i]};"></span>${l} (${y}${y <= 2025 ? 'R' : 'P'})</span>`).join('')}
      </div>
      <svg viewBox="0 0 ${W} ${H}" class="w-full h-auto block" role="img" aria-label="Comparaison des ratios par scénario">
        ${[0, 0.25, 0.5, 0.75, 1].map(t => {
          const v = minV + t * (maxV - minV);
          const yy = yAt(v);
          return `<line x1="${pL}" y1="${yy.toFixed(1)}" x2="${W - pR}" y2="${yy.toFixed(1)}" stroke="var(--card-border)" stroke-dasharray="${t === 0 ? '' : '3 3'}"/>
                  <text x="${pL - 8}" y="${(yy + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="var(--muted-foreground)">${Math.round(v)}</text>`;
        }).join('')}
        ${bars}
      </svg>`;
  }

  const isBase100 = mode === 'base100';
  const series = keys.map((k, idx) => {
    const raw = YEARS.map(yr => model[String(yr)].ratios[k]);
    const b0 = Math.abs(raw[0]) < 0.001 ? 1 : raw[0];
    const vals = isBase100 ? raw.map(v => (v / b0) * 100) : raw;
    return { key: k, color: RATIO_SERIES_COLORS[idx % 4], vals, raw };
  });
  const allV = series.flatMap(s => s.vals);
  const rawMin = Math.min(...allV, isBase100 ? 100 : Infinity);
  const rawMax = Math.max(...allV, isBase100 ? 100 : -Infinity);
  const pad = Math.max(2, (rawMax - rawMin) * 0.22);
  const minV = rawMin - pad, maxV = rawMax + pad;
  const xAt = i => pL + (i / (YEARS.length - 1)) * cW;
  const yAt = v => pT + cH - ((v - minV) / Math.max(0.001, maxV - minV)) * cH;
  const activeIdx = YEARS.indexOf(y);

  return `
    <div class="flex flex-wrap items-center gap-4 text-xs text-[var(--muted-foreground)] mb-2">
      ${series.map(s => `<span class="inline-flex items-center gap-1.5 font-medium text-[var(--foreground)]"><span class="w-2.5 h-2.5 rounded-full inline-block" style="background:${s.color};"></span>${RATIO_META[s.key].short} (${isBase100 ? 'Base 100' : RATIO_META[s.key].unit})</span>`).join('')}
    </div>
    <svg viewBox="0 0 ${W} ${H}" class="w-full h-auto block" role="img" aria-label="Évolution comparative des ratios">
      ${[0, 0.25, 0.5, 0.75, 1].map(t => {
        const v = minV + t * (maxV - minV);
        const yy = yAt(v);
        return `<line x1="${pL}" y1="${yy.toFixed(1)}" x2="${W - pR}" y2="${yy.toFixed(1)}" stroke="var(--card-border)" stroke-dasharray="${t === 0 ? '' : '3 3'}"/>
                <text x="${pL - 8}" y="${(yy + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="var(--muted-foreground)">${isBase100 ? Math.round(v) : v.toFixed(0)}</text>`;
      }).join('')}
      ${isBase100 ? `<line x1="${pL}" y1="${yAt(100).toFixed(1)}" x2="${W - pR}" y2="${yAt(100).toFixed(1)}" stroke="var(--muted-foreground)" stroke-width="1.2" stroke-dasharray="5 4"/>` : ''}
      <line x1="${xAt(activeIdx).toFixed(1)}" y1="${pT}" x2="${xAt(activeIdx).toFixed(1)}" y2="${pT + cH}" stroke="var(--primary)" stroke-width="1.2" stroke-dasharray="4 3" opacity="0.65"/>
      ${series.map((s, si) => {
        const pts = s.vals.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(' ');
        const yOff = (si % 2 === 0 ? -9 : 16);
        return `
          <polyline points="${pts}" fill="none" stroke="${s.color}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
          ${s.vals.map((v, i) => {
            const x = xAt(i), yy = yAt(v);
            const lbl = isBase100 ? v.toFixed(0) : fmtRatioVal(s.key, s.raw[i], fmtPct);
            return `
              <circle cx="${x.toFixed(1)}" cy="${yy.toFixed(1)}" r="${i === activeIdx ? 5 : 3.5}" fill="${i === activeIdx ? s.color : 'var(--card)'}" stroke="${s.color}" stroke-width="2.2"/>
              ${i === activeIdx || i === YEARS.length - 1 ? `<text x="${x.toFixed(1)}" y="${Math.min(pT + cH - 4, Math.max(12, yy + yOff)).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="700" fill="${s.color}">${lbl}</text>` : ''}`;
          }).join('')}`;
      }).join('')}
      ${YEARS.map((yr, i) => `<text x="${xAt(i).toFixed(1)}" y="${H - 10}" text-anchor="middle" font-size="11.5" font-weight="${yr === y ? '700' : '500'}" fill="${yr === y ? 'var(--primary)' : 'var(--muted-foreground)'}">${yr}${yr <= 2025 ? 'R' : 'P'}</text>`).join('')}
    </svg>`;
}

export function renderRatiosModule(ui, fmtPct, escAttr) {
  const model = ui.ws.model;
  const y = ui.selectedYear;
  const prevYr = YEARS[Math.max(0, YEARS.indexOf(y) - 1)];
  const rY = model[String(y)].ratios, pR = model[String(prevYr)].ratios;
  const selected = ui.ratioSelected.filter(k => RATIO_META[k]);
  const scenRatios = ui.ws.scenario_ratios || {};

  if (ui.ratioViewMode === 'compare') {
    const activeKeys = selected.length ? selected : ['margeEBE', 'margeNette', 'roe'];
    const distinctUnits = [...new Set(activeKeys.map(k => RATIO_META[k].unit))];
    const mixedUnits = distinctUnits.length > 1 && ui.ratioCompareMode === 'evolution';

    const addMenuHtml = ui.ratioAddMenuOpen ? `
      <div class="absolute left-0 top-full mt-1.5 z-30 w-72 max-h-80 overflow-y-auto surface-elevated rounded-xl p-2 shadow-xl space-y-2 text-xs">
        ${RATIO_CATEGORIES.map(c => {
          const items = ALL_RATIO_KEYS.filter(k => RATIO_META[k].cat === c.id && !activeKeys.includes(k));
          if (!items.length) return '';
          return `<div>
            <div class="px-2 py-1 font-bold uppercase text-[var(--muted-foreground)]">${c.label}</div>
            ${items.map(k => `<button onclick="appActions.toggleRatioSelect('${k}')" class="w-full text-left px-2 py-1.5 rounded-lg hover:bg-[var(--background)] flex items-center justify-between gap-2"><span>${RATIO_META[k].label}</span><span class="font-mono text-[var(--muted-foreground)]">${fmtRatioVal(k, rY[k], fmtPct)}</span></button>`).join('')}
          </div>`;
        }).join('')}
      </div>` : '';

    return `
      <div class="space-y-4">
        <div class="surface-elevated rounded-2xl p-3.5 flex flex-wrap items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-2">
            <button onclick="appActions.setRatioViewMode('categories')" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--background)] hover:border-[var(--primary)] text-xs font-semibold">← Retour aux Catégories</button>
            <div class="flex flex-wrap items-center gap-1.5">
              ${activeKeys.map((k, idx) => `
                <span class="inline-flex items-center gap-1.5 pl-2.5 pr-1.5 py-1 rounded-full border border-[var(--border)] bg-[var(--background)] text-xs font-semibold">
                  <span class="w-2 h-2 rounded-full shrink-0" style="background:${RATIO_SERIES_COLORS[idx % 4]};"></span>
                  <button onclick="appActions.openRatioDetail('${k}')" class="hover:underline" title="Voir l'interprétation DAF">${RATIO_META[k].short}</button>
                  ${activeKeys.length > 1 ? `<button onclick="appActions.toggleRatioSelect('${k}')" class="ml-0.5 px-1 rounded hover:bg-[var(--card)] text-[var(--muted-foreground)]" aria-label="Retirer ${escAttr(RATIO_META[k].short)}">×</button>` : ''}
                </span>`).join('')}
            </div>
            ${activeKeys.length < 4 ? `
              <div class="relative">
                <button onclick="appActions.toggleRatioAddMenu()" class="px-2.5 py-1 rounded-full border border-dashed border-[var(--border)] hover:border-[var(--primary)] text-xs font-semibold text-[var(--primary)]">+ Ajouter ratio</button>
                ${addMenuHtml}
              </div>` : ''}
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <div class="inline-flex rounded-lg border border-[var(--border)] bg-[var(--background)] p-0.5 text-xs">
              ${[
                ['evolution', 'Évolution 2024–2028'],
                ['scenarios', 'Prudent / Central / Ambitieux'],
                ['base100',   'Base 100'],
              ].map(([mId, mLbl]) => `<button onclick="appActions.setRatioCompareMode('${mId}')" class="px-2.5 py-1 rounded-md font-semibold transition-colors ${ui.ratioCompareMode === mId ? 'bg-[var(--primary)] text-[var(--primary-foreground)]' : 'text-[var(--muted-foreground)] hover:text-[var(--foreground)]'}">${mLbl}</button>`).join('')}
            </div>
            <a href="/api/export/pack-conseil.html?ratios=${encodeURIComponent(activeKeys.join(','))}&mode=${encodeURIComponent(ui.ratioCompareMode)}&year=${ui.selectedYear}" target="_blank" class="px-3 py-1.5 rounded-lg border border-[var(--primary)] text-[var(--primary)] bg-[var(--card)] hover:bg-[var(--background)] text-xs font-semibold whitespace-nowrap">↗ Pack Conseil</a>
          </div>
        </div>

        ${mixedUnits ? `
          <div class="rounded-xl px-3.5 py-2.5 border text-xs flex flex-wrap items-center justify-between gap-2 tint-primary">
            <span>Unités différentes détectées (${distinctUnits.join(', ')}) : le mode <strong>Base 100 (2024R = 100)</strong> permet de comparer leurs dynamiques sur une échelle commune.</span>
            <button onclick="appActions.setRatioCompareMode('base100')" class="px-2.5 py-1 rounded-md bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold">Passer en Base 100</button>
          </div>` : ''}

        <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div class="lg:col-span-8 surface-elevated rounded-2xl p-4 min-w-0">
            <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
              <h2 class="text-xs font-bold uppercase tracking-wide">
                ${ui.ratioCompareMode === 'evolution' ? 'Comparaison Multi-Séries (2024R–2028P)' : ui.ratioCompareMode === 'scenarios' ? `Sensibilité Scénarios — Exercice ${y}${y <= 2025 ? 'R' : 'P'}` : 'Dynamique Comparée — Indice Base 100 (2024R = 100)'}
              </h2>
              <span class="text-xs font-mono text-[var(--muted-foreground)]">Scénario actif : ${ui.ws.active_scenario.name}</span>
            </div>
            <div class="overflow-x-auto">${renderRatioCompareChartSVG(activeKeys, ui, fmtPct)}</div>
          </div>

          <div class="lg:col-span-4 surface-elevated rounded-2xl p-4 space-y-3 min-w-0">
            <div class="flex items-center justify-between gap-2">
              <h2 class="text-xs font-bold uppercase tracking-wide">Écart vs Cibles BTP (${y}${y <= 2025 ? 'R' : 'P'})</h2>
              <span class="text-xs text-[var(--muted-foreground)]">Cliquer = interprétation</span>
            </div>
            <div class="space-y-2.5">
              ${activeKeys.map((k, idx) => {
                const m = RATIO_META[k], v = rY[k], st = getRatioStatus(k, v);
                const pctBar = m.higherIsBetter
                  ? Math.min(100, Math.max(10, (v / Math.max(0.1, m.targetNum * 1.25)) * 100))
                  : Math.min(100, Math.max(10, (m.targetNum / Math.max(0.1, Math.abs(v))) * 75));
                return `
                  <button onclick="appActions.openRatioDetail('${k}')" class="w-full text-left p-3 rounded-xl border border-[var(--card-border)] bg-[var(--background)] hover:border-[var(--primary)] transition-colors space-y-1.5">
                    <div class="flex items-center justify-between gap-2 text-xs">
                      <span class="font-semibold flex items-center gap-1.5 min-w-0 truncate"><span class="w-2 h-2 rounded-full shrink-0" style="background:${RATIO_SERIES_COLORS[idx % 4]};"></span><span class="truncate">${m.label}</span></span>
                      <span class="px-2 py-0.5 rounded-full border text-xs font-semibold shrink-0 ${st.cls}">${st.label}</span>
                    </div>
                    <div class="flex items-baseline justify-between gap-2 text-xs font-mono">
                      <span class="text-sm font-bold tabular">${fmtRatioVal(k, v, fmtPct)}</span>
                      <span class="text-[var(--muted-foreground)]">Cible ${m.target}</span>
                    </div>
                    <div class="h-2 rounded-full bg-[var(--card)] overflow-hidden">
                      <div class="h-full rounded-full" style="width:${pctBar.toFixed(0)}%;background:${RATIO_SERIES_COLORS[idx % 4]};"></div>
                    </div>
                  </button>`;
              }).join('')}
            </div>
          </div>
        </div>

        <div class="surface-elevated rounded-2xl overflow-hidden">
          <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap items-center justify-between gap-2 text-xs">
            <span class="font-bold uppercase tracking-wide">Tableau Comparatif Côte à Côte (Cliquer un ratio pour son interprétation DAF)</span>
            <a href="/api/export/cgnc.csv" class="font-semibold text-[var(--primary)] hover:underline">↓ Exporter CSV Excel</a>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-xs fin-table border-collapse min-w-[820px]">
              <thead>
                <tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]">
                  <th class="sticky-col bg-[var(--background)] py-2.5 px-3 text-left min-w-[210px]">Ratio sélectionné</th>
                  ${YEARS.map(yr => `<th class="py-2 px-3 text-right font-mono whitespace-nowrap ${yr === y ? 'year-pill-focus' : ''}">${yr}${yr <= 2025 ? 'R' : 'P'}</th>`).join('')}
                  <th class="py-2 px-3 text-right font-mono whitespace-nowrap">Δ ${String(y).slice(2)}/${String(prevYr).slice(2)}</th>
                  <th class="py-2 px-3 text-center whitespace-nowrap">Cible BTP</th>
                  <th class="py-2 px-3 text-center font-mono whitespace-nowrap">Prudent ↔ Ambitieux</th>
                </tr>
              </thead>
              <tbody>
                ${activeKeys.map((k, idx) => {
                  const m = RATIO_META[k], v = rY[k], pv = pR[k];
                  const fav = isDeltaFavorable(k, v, pv);
                  const vPru = scenRatios.prudent?.[String(y)]?.[k] ?? v;
                  const vAmb = scenRatios.ambitieux?.[String(y)]?.[k] ?? v;
                  return `
                    <tr onclick="appActions.openRatioDetail('${k}')" class="border-b border-[var(--card-border)] hover:bg-[var(--background)] cursor-pointer transition-colors">
                      <td class="sticky-col bg-[var(--card)] py-2.5 px-3 font-semibold whitespace-nowrap">
                        <span class="inline-flex items-center gap-2">
                          <span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:${RATIO_SERIES_COLORS[idx % 4]};"></span>
                          <span class="hover:text-[var(--primary)]">${m.label}</span>
                          <span class="text-[var(--muted-foreground)] font-normal">ⓘ</span>
                        </span>
                      </td>
                      ${YEARS.map(yr => `<td class="py-2.5 px-3 text-right font-mono tabular whitespace-nowrap ${yr === y ? 'font-bold bg-[var(--background)]' : ''}">${fmtRatioVal(k, model[String(yr)].ratios[k], fmtPct)}</td>`).join('')}
                      <td class="py-2.5 px-3 text-right font-mono font-semibold whitespace-nowrap ${fav ? 'text-[var(--success)]' : 'text-[var(--warning)]'}">${y === 2024 ? '—' : fmtRatioDelta(k, v, pv)}</td>
                      <td class="py-2.5 px-3 text-center font-mono text-[var(--muted-foreground)] whitespace-nowrap">${m.target}</td>
                      <td class="py-2.5 px-3 text-center font-mono tabular whitespace-nowrap text-[var(--muted-foreground)]">${fmtRatioVal(k, vPru, fmtPct)} ↔ <strong class="text-[var(--foreground)]">${fmtRatioVal(k, vAmb, fmtPct)}</strong></td>
                    </tr>`;
                }).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>`;
  }

  const visibleCats = ui.ratioCatFilter === 'all'
    ? RATIO_CATEGORIES
    : RATIO_CATEGORIES.filter(c => c.id === ui.ratioCatFilter);

  return `
    <div class="space-y-4 ${selected.length ? 'pb-16' : ''}">
      <div class="surface-elevated rounded-2xl p-3 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-1.5 text-xs">
          <button onclick="appActions.setRatioCatFilter('all')" class="px-2.5 py-1.5 rounded-lg border font-semibold transition-colors ${ui.ratioCatFilter === 'all' ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'border-[var(--border)] bg-[var(--background)] hover:border-[var(--primary)]'}">Toutes (20)</button>
          ${RATIO_CATEGORIES.map(c => {
            const cnt = ALL_RATIO_KEYS.filter(k => RATIO_META[k].cat === c.id).length;
            return `<button onclick="appActions.setRatioCatFilter('${c.id}')" class="px-2.5 py-1.5 rounded-lg border font-semibold transition-colors ${ui.ratioCatFilter === c.id ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'border-[var(--border)] bg-[var(--background)] hover:border-[var(--primary)]'}">${c.short} (${cnt})</button>`;
          }).join('')}
        </div>
        <div class="flex flex-wrap items-center gap-1.5 text-xs">
          <span class="text-[var(--muted-foreground)] font-medium mr-0.5">Packs DAF :</span>
          ${RATIO_PACKS.map(pk => {
            const isPackActive = pk.keys.length === selected.length && pk.keys.every(k => selected.includes(k));
            return `<button onclick="appActions.applyRatioPack('${pk.id}')" class="px-2.5 py-1.5 rounded-lg border font-semibold transition-colors ${isPackActive ? 'tint-primary' : 'border-[var(--border)] bg-[var(--background)] hover:border-[var(--primary)]'}">${pk.label}</button>`;
          }).join('')}
          <button onclick="appActions.setRatioViewMode('compare')" class="px-3 py-1.5 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold hover:opacity-95 ml-1">Comparateur (${selected.length}) →</button>
          <a href="/api/export/cgnc.csv" class="px-2.5 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--background)] hover:border-[var(--primary)] font-semibold text-[var(--primary)]">↓ CSV</a>
        </div>
      </div>

      <div class="grid grid-cols-1 ${visibleCats.length > 1 ? 'xl:grid-cols-2' : ''} gap-4">
        ${visibleCats.map(cat => {
          const keys = ALL_RATIO_KEYS.filter(k => RATIO_META[k].cat === cat.id);
          const selInCat = keys.filter(k => selected.includes(k)).length;
          return `
            <section class="surface-elevated rounded-2xl overflow-hidden flex flex-col">
              <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--background)] flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <div class="flex items-center gap-2">
                    <h2 class="text-xs font-bold uppercase tracking-wide truncate">${cat.label}</h2>
                    <span class="px-2 py-0.5 rounded-full border border-[var(--border)] bg-[var(--card)] text-xs font-mono font-semibold">${keys.length}</span>
                  </div>
                  <p class="text-xs text-[var(--muted-foreground)] mt-0.5 truncate">${cat.desc}</p>
                </div>
                ${selInCat ? `<span class="px-2 py-0.5 rounded-full border text-xs font-semibold tint-primary shrink-0">${selInCat} coché${selInCat > 1 ? 's' : ''}</span>` : `<span class="text-xs text-[var(--muted-foreground)] shrink-0">Cliquer = interprétation</span>`}
              </div>
              <div class="overflow-x-auto flex-1">
                <table class="w-full text-xs fin-table border-collapse">
                  <thead>
                    <tr class="border-b border-[var(--card-border)] text-[var(--muted-foreground)] bg-[var(--card)]">
                      <th class="py-2 pl-3 pr-1.5 w-8 text-center" title="Cocher pour comparer">✓</th>
                      <th class="py-2 px-2 text-left">Ratio</th>
                      <th class="py-2 px-2 text-right font-mono whitespace-nowrap">${y}${y <= 2025 ? 'R' : 'P'}</th>
                      <th class="py-2 px-2 text-right font-mono whitespace-nowrap">Δ N-1</th>
                      <th class="py-2 px-2 text-center whitespace-nowrap">Cible</th>
                      <th class="py-2 pr-3 pl-1.5 text-center whitespace-nowrap">Statut</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${keys.map(k => {
                      const m = RATIO_META[k], v = rY[k], pv = pR[k];
                      const isChecked = selected.includes(k);
                      const isDetail = ui.ratioDetailKey === k;
                      const fav = isDeltaFavorable(k, v, pv);
                      const st = getRatioStatus(k, v);
                      const rowStyle = isDetail || isChecked
                        ? 'background: color-mix(in srgb, var(--primary) 11%, var(--card));'
                        : '';
                      return `
                        <tr onclick="appActions.openRatioDetail('${k}')" style="${rowStyle}" class="border-b border-[var(--card-border)] last:border-b-0 hover:bg-[var(--background)] cursor-pointer transition-colors">
                          <td class="py-2.5 pl-3 pr-1.5 text-center" onclick="appActions.toggleRatioSelect('${k}', event)">
                            <input type="checkbox" ${isChecked ? 'checked' : ''} aria-label="Sélectionner ${escAttr(m.label)} pour comparer" class="w-4 h-4 rounded accent-[var(--primary)] cursor-pointer align-middle" />
                          </td>
                          <td class="py-2.5 px-2 font-medium">
                            <div class="flex items-center gap-1.5">
                              <span class="hover:text-[var(--primary)] transition-colors">${m.label}</span>
                              <span class="text-[var(--muted-foreground)] opacity-70" title="Cliquer pour voir l'interprétation DAF">ⓘ</span>
                            </div>
                          </td>
                          <td class="py-2.5 px-2 text-right font-mono font-bold tabular whitespace-nowrap">${fmtRatioVal(k, v, fmtPct)}</td>
                          <td class="py-2.5 px-2 text-right font-mono whitespace-nowrap ${y === 2024 ? 'text-[var(--muted-foreground)]' : fav ? 'text-[var(--success)]' : 'text-[var(--warning)]'}">${y === 2024 ? '—' : fmtRatioDelta(k, v, pv)}</td>
                          <td class="py-2.5 px-2 text-center font-mono text-[var(--muted-foreground)] whitespace-nowrap">${m.target}</td>
                          <td class="py-2 pr-3 pl-1.5 text-center"><span class="px-2 py-0.5 rounded-full border text-xs font-semibold whitespace-nowrap ${st.cls}">${st.label}</span></td>
                        </tr>`;
                    }).join('')}
                  </tbody>
                </table>
              </div>
            </section>`;
        }).join('')}
      </div>

      ${selected.length ? `
        <div class="sticky bottom-3 z-20 surface-elevated rounded-2xl px-4 py-3 border-2 border-[var(--primary)] shadow-xl flex flex-wrap items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-2 text-xs">
            <span class="font-bold text-[var(--primary)]">${selected.length} ratio${selected.length > 1 ? 's' : ''} sélectionné${selected.length > 1 ? 's' : ''} <span class="font-normal text-[var(--muted-foreground)]">(max 4)</span></span>
            <div class="flex flex-wrap items-center gap-1.5">
              ${selected.map((k, idx) => `
                <span class="inline-flex items-center gap-1.5 pl-2.5 pr-1.5 py-1 rounded-full border border-[var(--border)] bg-[var(--background)] font-semibold">
                  <span class="w-2 h-2 rounded-full shrink-0" style="background:${RATIO_SERIES_COLORS[idx % 4]};"></span>
                  <span>${RATIO_META[k].short}</span>
                  <button onclick="appActions.toggleRatioSelect('${k}')" class="px-1 rounded hover:bg-[var(--card)] text-[var(--muted-foreground)]" aria-label="Retirer ${escAttr(RATIO_META[k].short)}">×</button>
                </span>`).join('')}
            </div>
          </div>
          <div class="flex items-center gap-2 text-xs">
            <button onclick="appActions.clearRatioSelection()" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--background)] hover:border-[var(--foreground)] font-semibold">Tout effacer</button>
            <a href="/api/export/pack-conseil.html?ratios=${encodeURIComponent(selected.join(','))}&mode=${encodeURIComponent(ui.ratioCompareMode)}&year=${ui.selectedYear}" target="_blank" class="px-3 py-1.5 rounded-lg border border-[var(--primary)] text-[var(--primary)] bg-[var(--card)] hover:bg-[var(--background)] font-semibold whitespace-nowrap">↗ Pack Conseil</a>
            <button onclick="appActions.setRatioViewMode('compare')" class="px-4 py-1.5 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold hover:opacity-95">Ouvrir le Comparateur (${selected.length}) →</button>
          </div>
        </div>` : ''}
    </div>`;
}
