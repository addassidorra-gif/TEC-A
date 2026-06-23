# 📊 Power BI - Guide d'assurance qualité

Ce guide transforme les 7 points clés en actions concrètes pour sécuriser la fiabilité de vos rapports Power BI.

## 1) Source de données fiable
- Utiliser une source de référence unique (SQL, vue métier, fichier structuré validé).
- Éviter les exports manuels multiples pour un même indicateur.
- Vérifier la fraîcheur des données avant publication.

## 2) Modèle de données clair
- Définir un schéma propre (dimensions, faits, clés stables).
- Vérifier les relations (1-* attendues, pas de relation ambiguë).
- Supprimer/traiter les doublons en amont du modèle.

## 3) Mesures DAX robustes
- Préférer les mesures DAX aux colonnes calculées pour les KPI.
- Centraliser les formules critiques dans une table de mesures.
- Nommer les mesures de façon explicite (ex: `Taux_Service_%`).

## 4) Vérification des résultats
- Comparer chaque KPI avec la source d'origine (échantillon + total global).
- Contrôler les filtres (dates, périmètre, statut).
- Documenter les écarts détectés et leur correction.

## 5) Publication maîtrisée (Power BI Service)
- Publier dans un workspace dédié (dev/test/prod si possible).
- Garder un propriétaire et un backup owner du dataset.
- Valider le rapport publié (pas seulement le fichier local PBIX).

## 6) Sécurité et partage
- Configurer la sécurité RLS par rôle/métier.
- Tester les rôles avec "Afficher en tant que rôle".
- Partager selon le besoin réel (moindre privilège).

## 7) Maintenance continue
- Planifier l’actualisation automatique et surveiller les échecs.
- Versionner les PBIX (nommage + historique clair).
- Maintenir une documentation simple des KPI et règles de calcul.

---

## ✅ Checklist opérationnelle (quotidienne / hebdomadaire)

### Quotidien
- [ ] Actualisation réussie sans erreur.
- [ ] KPI critiques cohérents avec la source.
- [ ] Aucun visuel cassé (filtres, segments, interactions).
- [ ] Aucun accès non autorisé signalé.

### Hebdomadaire
- [ ] Revue des rôles RLS et des accès partagés.
- [ ] Contrôle des performances (temps de chargement, visuels lents).
- [ ] Vérification des changements de structure source (colonnes/types).
- [ ] Sauvegarde/version du PBIX avec note de changement.
- [ ] Revue de la documentation KPI (définitions toujours valides).

### Mensuel (recommandé)
- [ ] Audit qualité du modèle (relations, cardinalités, doublons).
- [ ] Revue des mesures DAX critiques avec un pair.
- [ ] Nettoyage des rapports/datasets obsolètes du workspace.
