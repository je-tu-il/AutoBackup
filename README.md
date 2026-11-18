# AutoBackup Suite

Outil complet et modulaire de sauvegarde avec interface graphique utilisateur (Tkinter) et moteur d'exécution en Python.

---

## 🚀 Fonctionnalités incluses

1. **Conversations Antigravity (.gemini)** :
   - Sauvegarde les bases de données `.db`, historiques, index et dossiers de session (`brain`, `conversations`).
2. **Automatisations Antigravity** :
   - Sauvegarde les compétences personnalisées (`skills`), plugins, scripts d'automatisation et démons de tâches.
3. **Sauvegardes de Jeux** :
   - Détection automatique des jeux installés ou téléchargés depuis le dossier `Downloads` (Beltmatic, Geometry Dash, JSB, Tetris Effect, etc.) ainsi que ceux déjà répertoriés dans `E:\App\Backup\Saves` (Hollow Knight, Silksong, PvZ, Viewfinder, etc.).
   - Possibilité de cocher/décocher chaque jeu individuellement.
   - Sauvegarde du fichier d'index `Memorizer.csv`.
4. **Applications installées (hors composants Windows)** :
   - Analyse le registre Windows (32-bit et 64-bit, machine et utilisateur).
   - Filtre strictement les mises à jour Windows (`KB...`, Windows SDK, redistribuables, runtimes système).
   - Génère un fichier texte propre et trié : `installed_applications.txt` avec le nom, la version, l'éditeur et l'emplacement.
5. **Configuration locale Syncthing** :
   - Sauvegarde automatique de `config.xml` et des clés de sécurité (`cert.pem`, `key.pem`, `https-cert.pem`, etc.) depuis `AppData\Local\Syncthing`.
6. **Sauvegarde Google Calendar** :
   - Téléchargement automatisé des calendriers Google au format standardisé `.ics` (iCal) via leur URL secrète d'accès.
7. **Contacts Téléphone (Raccourcis iOS / Android)** :
   - Guide pas-à-pas et automatisation via Apple Shortcuts (Raccourcis) pour exporter automatiquement les contacts en `.vcf` vers un dossier suivi par Syncthing ou le PC.
8. **Interface Graphique Complète** :
   - Cases à cocher pour chaque élément et pour chaque jeu.
   - Sélecteur de dossiers (emplacement source / emplacement de récupération et de stockage).
   - Option d'écrasement configurable (cochée par défaut).
   - Journal de logs en direct dans la fenêtre.
   - Sauvegarde des préférences dans `backup_config.json`.

---

## 📂 Structure du projet

- [backup_core.py](file:///e:/Reste/PROJET_PERSO/AutoBackup/backup_core.py) : Moteur d'extraction, registre, copie, parsing et sauvegarde.
- [backup_gui.py](file:///e:/Reste/PROJET_PERSO/AutoBackup/backup_gui.py) : Interface graphique Tkinter moderne.
- [run_backup.bat](file:///e:/Reste/PROJET_PERSO/AutoBackup/run_backup.bat) : Lanceur rapide 1-clic pour Windows.

---

## 🛠️ Utilisation

Double-cliquez simplement sur `run_backup.bat` ou exécutez dans un terminal :
```bash
python backup_gui.py
```
