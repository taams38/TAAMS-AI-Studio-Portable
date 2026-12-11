# TAAMS AI Studio Portable — v0.1

Laboratoire d'IA local pour Windows 10/11 x64. Interface web française servie uniquement sur 127.0.0.1, aucune bibliothèque Python externe, aucune clé API. Prototype indépendant de JARVIS et Hermes.

## Démarrer avec Ollama déjà installé

1. Décompresser le dossier sur le disque de votre choix. Ne pas déplacer les modèles existants.
2. S'assurer qu'Ollama fonctionne (port 11435, 11434 ou 11436). Dans votre cas : `$env:OLLAMA_HOST='127.0.0.1:11435'; ollama list`.
3. Double-cliquer sur `Demarrer.bat`. Si Python est absent, lancer `Preparer-Python.bat` (connexion Internet initiale, téléchargement officiel de Python 3.13.11 x64) puis relancer. Python 3.10+ déjà installé convient aussi.
4. Le navigateur s'ouvre sur le serveur local. Garder la fenêtre de commande ouverte. Ctrl+C pour arrêter uniquement TAAMS (et le moteur autonome qu'il a lancé, s'il y en a un).

## Mode portable autonome (préparation manuelle)

- Télécharger le ZIP Windows autonome x64 d'Ollama depuis https://github.com/ollama/ollama/releases et extraire **tout** son contenu dans `Engines/Ollama/` : `ollama.exe` doit se trouver directement dans ce dossier avec ses bibliothèques GPU.
- Exécuter `Preparer-Python.bat` pour embarquer Python, si nécessaire.
- Copier (ne pas déplacer) les dossiers `blobs` et `manifests` de votre stockage Ollama actuel dans `Models/`. Leur chemin est défini par `OLLAMA_MODELS` dans l'environnement du serveur d'origine, ou généralement `%USERPROFILE%\.ollama\models`. Vérifier l'espace disponible. Si les modèles sont déjà sur un disque externe, vous pouvez continuer d'utiliser le mode normal sans duplication.
- Lancer `Demarrer-autonome.bat` : démarre le moteur privé sur 11436 avec `OLLAMA_MODELS` pointant sur le dossier `Models` adjacent, demande la désactivation du cloud (`OLLAMA_NO_CLOUD=1`) et limite les modèles chargés à un. Les pilotes GPU restent nécessaires sur le PC hôte.
- Déplacer/copier l'ensemble du dossier pour changer de PC. Ne pas débrancher le disque pendant l'exécution.

## V0.1

Chat avec historique de session, choix automatique des modèles locaux, comparaison séquentielle (temps total et tokens/seconde renvoyés par Ollama), bibliothèque, contexte et température, raisonner ou non lorsque le modèle le signale, dictée et lecture via les moteurs Windows `System.Speech` installés. Les réponses sont enregistrées dans `Data/history.jsonl` sur le disque; l'écran historique affiche les 100 dernières. Pas de streaming, pas de téléchargement de modèles dans l'interface, pas d'avatar, pas de vision, pas de Whisper/Piper intégré. La dictée française exige une reconnaissance de bureau Windows compatible `System.Speech` et un micro; la lecture exige une voix française de bureau. Si elles sont absentes, le chat reste utilisable. La lecture est limitée à 4000 caractères par action. Les paramètres du modèle sont à régler à chaque lancement. En comparaison, le serveur existant gère lui-même le déchargement des modèles.

Le serveur TAAMS n'appelle que 127.0.0.1 et ignore les proxys système. Il écarte les modèles déclarés distants ou suffixés `:cloud`. Ce n'est pas un pare-feu : pour garantir l'absence de réseau externe, utiliser le moteur autonome et vérifier hors connexion. Le navigateur et Windows peuvent avoir leurs propres services réseau. Le serveur n'est pas prévu pour être exposé au réseau.

## GitHub

Créer un dépôt `TAAMS-AI-Studio-Portable` sur https://github.com/new, initialement privé si souhaité. Publier le code, le README, les scripts et `.gitignore` ; ne jamais publier `Models/`, `Engines/`, `Data/`, les clés ou journaux. Les gros modèles restent sur le disque. GitHub héberge le code, pas les calculs GPU de cette application. Pour publier via Git :

```powershell
git init
git add .
git commit -m "Initial prototype v0.1"
git branch -M main
git remote add origin https://github.com/VOTRE-COMPTE/TAAMS-AI-Studio-Portable.git
git push -u origin main
```

La licence du projet reste à choisir avant distribution publique ; respecter les licences des moteurs et des modèles tiers. Ne pas inclure leurs binaires dans le dépôt source.
