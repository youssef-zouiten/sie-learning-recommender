# Notebooks du projet

Mini-projet Systèmes de recommandation, Master 2 SIE, ENS Meknès (2026-2027).
Binôme 10 : Youssef Zouiten et Ibtissam Benamar. Encadrant : Pr. Abdelaaziz Hessane.

À lire dans cet ordre. Tous les notebooks sont enregistrés avec leurs résultats.

| Notebook | Contenu | Résultat principal (Test, K = 10) |
|---|---|---|
| `01_Preparation_des_donnees` | nettoyage, exploration, découpage temporel | 1 204 107 interactions, 10 000 étudiants |
| `03_Modeles_de_reference` | popularité, Item-CF, TF-IDF | meilleure nDCG : 0,0089 (Item-CF) |
| `04_SASRec_Standard_et_Enrichi` | deux versions de SASRec | nDCG : 0,0916 (Standard) |
| `04b_BERT4Rec_et_SASRec` | BERT4Rec comparé à SASRec | nDCG : 0,0856 (BERT4Rec) |
| `05_Hybride_Cascade_MMR` | modèle hybride et diversité | nDCG : 0,0890, ILD : 0,830 |
| `06_Audit_et_effet_bundle` | vérification des résultats | environ 88 % du score de SASRec vient des bundles |

Il n'y a pas de notebook 02 : le découpage temporel est fait dans le notebook 01.

Pour relancer un notebook, il faut placer dans le même dossier les archives indiquées au début. Elles ne sont pas incluses ici, car elles sont trop lourdes.
