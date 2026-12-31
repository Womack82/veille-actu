# Veille actu : procédure de mise à jour

Site : https://womack82.github.io/veille-actu/ (GitHub Pages, dépôt public Womack82/veille-actu, branche main)
Dossier : la racine du dépôt (la tâche tourne dans le cloud, sur une copie fraîche du dépôt).
Heure de référence : Montréal. `TZ=EST5EDT,M3.2.0,M11.1.0 date '+%H'` donne l'heure locale (ne pas écrire `America/Toronto` : sous Windows, Git Bash répond alors en UTC).

## Étapes (à chaque collecte)

1. À la racine du dépôt : `PYTHONIOENCODING=utf-8 python collect.py 14` (Bash).
   Cela écrit `nouveaux.json` : les articles des 14 dernières heures pas encore vus (`seen.json`, versionné).
   Si 0 nouveau et que le résumé du jour existe déjà (voir étape 5), arrêter.
2. Lire `nouveaux.json` (index, source, langue, titre, résumé) :
   `PYTHONIOENCODING=utf-8 python -c "import json;a=json.load(open('nouveaux.json',encoding='utf-8'));[print(i,'|',x['source'],x['rubrique'],'|',x['langue'],'|',x['titre'],'|',x['resume'][:160]) for i,x in enumerate(a)]"`
3. Écrire `classif.txt` (le remplacer entièrement) : une ligne par article, champs séparés par `§` :
   `index§thème§région§importance§groupe§titre FR§résumé FR`
   - **Thème** : inter, poli, eco, soc, tech, sci, clim, sante, cult, jeux, sport, fd (faits divers).
     `inter` = géopolitique et conflits ; `poli` = politique intérieure (Québec, Canada, France, US…).
   - **Région** : monde, qc, ca, fr, us. Un fait québécois = qc, canadien hors Québec = ca.
   - **Importance** de 1 à 5 :
     5 = événement majeur que tout le monde doit connaître (guerre, catastrophe très meurtrière, élection décisive, sommet mondial, décès d'une figure historique) ;
     4 = nouvelle importante du jour ;
     3 = notable ;
     2 = mineure ;
     1 = anecdotique, guide de jeu, potin.
     Sois exigeant : quelques 5 par jour au plus.
   - **Groupe** : un même identifiant court (ex. `g20`, `seisme-chine`) pour les articles sur le même événement précis ; vide sinon.
     L'app affiche alors un seul article et liste les autres sources sous « Aussi ». Ne regroupe pas deux articles qui partagent seulement un sujet (ex. un test et un guide du même jeu).
     Si `articles.json` contient déjà un groupe pour cet événement (collecte précédente), réutilise le même identifiant.
   - **Titre FR et résumé FR** : toujours vides. Les articles anglais (Kotaku) restent en anglais, sans traduction.
   - Omettre les publicités, les doublons exacts et tout contenu de sites d'extrême droite.
4. `PYTHONIOENCODING=utf-8 python build.py` : fusionne dans `articles.json` (garde 3 jours).
   Puis `PYTHONIOENCODING=utf-8 python doublons.py` : liste les nouveaux articles dont le titre ressemble à un autre
   (même collecte ou collecte précédente) sans être dans le même groupe. Pour chaque paire sur le même événement précis,
   ranger les articles ensemble : `python doublons.py ID=groupe ID=groupe` (plusieurs à la fois possible).
   Réutiliser le groupe de l'un des deux s'il existe, sinon en créer un pour les deux. Ignorer les paires qui
   partagent seulement un sujet ou une rubrique (ex. « Le monde en images » de deux jours différents).
   Puis `PYTHONIOENCODING=utf-8 python images.py` : note l'adresse du visuel de chaque nouvel article (aucune image n'est copiée,
   le site l'affiche depuis le média).
   Puis `PYTHONIOENCODING=utf-8 python textes.py` : récupère le texte complet des nouveaux articles, chiffré dans `txt/`
   (mode lecture de l'app). Ordre obligatoire : build.py, doublons.py, images.py, textes.py.
   Kotaku, Konbini et Le Monde bloquent les robots : ils sont exclus volontairement, ne jamais contourner un blocage.
   Ne jamais importer `build.py` depuis un autre script : il s'exécute à l'import.
5. **Première collecte de la journée, quelle que soit l'heure** : écrire le résumé du jour.
   - Le faire si le champ `date` de `matin.json` n'est pas la date du jour à Montréal (`TZ=EST5EDT,M3.2.0,M11.1.0 date '+%F'`).
     S'il est déjà à cette date, sauter cette étape. L'ordinateur est parfois éteint le matin : ne pas se fier à l'heure.
   - Les réglages de l'utilisateur restent dans son navigateur : rédiger avec niveau 3 partout, bonus +1 pour Québec et France,
     sauf préférences notées dans `preferences.txt` (s'il existe).
   - Lire `articles.json` (dernières 24 h).
   - Écrire `brief_src.json` : `{"date":"AAAA-MM-JJ","intro":"Nouvelle 1.\nNouvelle 2.\nNouvelle 3.","sections":[{"titre":"…","points":[{"texte":"…","u":"https://…","s":"Source","th":"inter"}]}]}`
     L'introduction présente 2 ou 3 nouvelles, une par ligne, séparées par `\n` : l'app passe à la ligne entre chacune.
     Chaque point a son thème `th` (mêmes codes que la classification) : l'app l'affiche en pastille de couleur.
     Sections : « À savoir absolument », « Québec et Canada », « France », « Monde », puis les thèmes où le niveau est à 4 ou 5 (ex. « Tech, culture et jeux vidéo »).
     Respecter les niveaux : un thème à 1 n'apparaît que pour les importances 5. Mettre en avant les mots-clés suivis, exclure les bannis.
     En français, phrases courtes et factuelles, 15 à 25 points au total.
   - `PYTHONIOENCODING=utf-8 python brief.py` (accepte `u`/`s` directs).
6. Publier sur GitHub Pages (Bash, dans le dossier) :
   `git add articles.json matin.json seen.json && git add -A txt && git commit -m "Collecte du <date heure>" && git push origin HEAD:main`
   Ne rien ajouter d'autre au commit. Ne JAMAIS committer `cle.txt` ni `lien-activation.txt`, et ne jamais écrire la valeur de `VEILLE_CLE` dans un fichier ou un message.
   Si le push est refusé parce que main a avancé : `git pull --rebase origin main` puis repousser, une seule fois. Si rien n'a changé, ne pas committer. Ne jamais forcer un push :
   en cas d'échec, le noter dans `journal.txt` et s'arrêter. Le site se met à jour une minute environ après le push.
7. Si un flux est en erreur plusieurs fois de suite, le noter dans `journal.txt`.

## Sources (feeds.json)

Radio-Canada, La Presse, Le Devoir, Le Monde, Franceinfo, Konbini, Jeuxvideo.com, et Kotaku (en anglais, non traduit).
Aucune source d'extrême droite (CNews, etc.).
