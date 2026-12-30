# Application de gestion des élections (Flask + MySQL)

Application pédagogique d'administration des élections. Elle gère les électeurs,
partis, élections, bureaux de vote, candidats, inscriptions, votes et résultats.

## 1. Pré-requis

- Python 3.10 ou plus récent
- Une base MySQL déjà créée avec le schéma SQL du projet
- Les tables `electeurs`, `partis`, `elections`, `bureaux_vote`, `candidats`,
  `inscriptions`, `votes` et la vue `resultats`

## 2. Installation locale sous Windows

Ouvre le terminal dans le dossier du projet :

```bash
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Configure les variables d'environnement avant de lancer l'application.

PowerShell (remplace les valeurs par celles de FreeDB) :

```powershell
$env:DB_HOST="hote-fourni-par-freedb"
$env:DB_PORT="3306"
$env:DB_NAME="nom_de_ta_base"
$env:DB_USER="utilisateur"
$env:DB_PASSWORD="mot_de_passe"
$env:SECRET_KEY="une-cle-longue-et-aleatoire"
$env:ADMIN_USERNAME="admin"
$env:ADMIN_PASSWORD_HASH="COLLER_ICI_LE_HASH"
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('MonMotDePasseFort!'))"
```

La dernière commande affiche un hash : copie-le dans `ADMIN_PASSWORD_HASH`.
Choisis ton propre mot de passe, ne réutilise pas l'exemple.

Lance ensuite :

```bash
python app.py
```

Ouvre http://127.0.0.1:5000

## 3. Connexion à FreeDB

Dans le tableau de bord FreeDB, récupère les informations MySQL exactes :
- Host / serveur
- Port
- Nom de la base
- Utilisateur
- Mot de passe

Ne mets jamais ces informations dans le code source. Utilise les variables
d'environnement comme ci-dessus.

## 4. Déploiement Render

1. Envoie ce dossier dans un dépôt GitHub.
2. Dans Render, choisis New > Blueprint et sélectionne le dépôt.
3. Ajoute les variables `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.
4. Génère un hash de mot de passe avec la commande ci-dessus et ajoute-le comme
   `ADMIN_PASSWORD_HASH`.
5. Déploie le service.

Render exécute `pip install -r requirements.txt` puis `gunicorn app:app`.

## 5. Important : limites de sécurité

Ce projet est une application pédagogique de gestion administrative. Il ne constitue
pas un système de vote officiel ou sécurisé : la table `votes` relie les votes aux
inscriptions et donc à l'identité des électeurs. Le secret du vote n'est pas garanti.
Pour une vraie élection, il faut une architecture auditée, des contrôles d'identité,
une séparation cryptographique entre identité et bulletin, des journaux d'audit,
des sauvegardes et une expertise juridique et de cybersécurité.

Avant une utilisation réelle, ajouter notamment CSRF, rôles et permissions,
journalisation d'audit, HTTPS obligatoire, sauvegardes et tests de sécurité.
