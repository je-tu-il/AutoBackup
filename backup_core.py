"""
AutoBackup - Core Backup Engine
Gère l'extraction, la sélection, le filtrage et la copie/écrasement des modules de sauvegarde.
"""

import os
import sys
import shutil
import json
import tempfile
import winreg
import urllib.request
import urllib.error
from datetime import datetime

# --- CONFIGURATION DES CHEMINS SOURCES PAR DÉFAUT ---
USER_PROFILE = os.environ.get("USERPROFILE", os.path.expanduser("~"))
APPDATA_ROAMING = os.environ.get("APPDATA", os.path.join(USER_PROFILE, "AppData", "Roaming"))
APPDATA_LOCAL = os.environ.get("LOCALAPPDATA", os.path.join(USER_PROFILE, "AppData", "Local"))
APPDATA_LOCALLOW = os.path.join(USER_PROFILE, "AppData", "LocalLow")

DEFAULT_DESTINATION = os.path.join("E:", os.sep, "App", "Backup")
DEFAULT_SAVES_DEST = os.path.join("E:", os.sep, "App", "Backup", "Saves")

# Correspondance des chemins sources de sauvegardes de jeux
KNOWN_GAME_SOURCES = {
    "Beltmatic": [
        os.path.join(APPDATA_LOCALLOW, "Notional Games", "Beltmatic"),
        os.path.join(APPDATA_ROAMING, "Beltmatic")
    ],
    "Geometry Dash": [
        os.path.join(APPDATA_LOCAL, "GeometryDash")
    ],
    "JSB": [
        os.path.join(APPDATA_LOCALLOW, "Berzerk Studio", "JSB")
    ],
    "Tetris Effect": [
        os.path.join(APPDATA_LOCAL, "TetrisEffectConnected")
    ],
    "Dance of fire and ice": [
        os.path.join(APPDATA_LOCALLOW, "7th Beat Games", "A Dance of Fire and Ice")
    ],
    "Hollow Knight": [
        os.path.join(APPDATA_LOCALLOW, "Team Cherry", "Hollow Knight")
    ],
    "Hollow Knight Silksong": [
        os.path.join(APPDATA_LOCALLOW, "Team Cherry", "Hollow Knight Silksong"),
        os.path.join(APPDATA_LOCALLOW, "Team Cherry", "Silksong")
    ],
    "Viewfinder": [
        os.path.join(APPDATA_LOCALLOW, "Sad Owl Studios", "Viewfinder")
    ],
    "WHAT THE GOLF": [
        os.path.join(APPDATA_LOCALLOW, "Triband", "WHAT THE GOLF")
    ],
    "PvZ": [
        os.path.join(APPDATA_LOCAL, "PopCap Games", "PlantsVsZombies"),
        os.path.join(APPDATA_LOCALLOW, "PopCap Games", "PlantsVsZombies")
    ],
    "Duet": [
        os.path.join(APPDATA_LOCALLOW, "Kumobius", "Duet")
    ],
    "Replicube": [
        os.path.join(APPDATA_LOCALLOW, "Replicube")
    ]
}

def copy_directory(src, dst, overwrite=True, log_cb=None):
    """Copie récursivement un dossier vers une destination avec option d'écrasement."""
    if not os.path.exists(src):
        return 0, f"Source inexistante: {src}"
    
    if os.path.lexists(dst) and not overwrite:
        return 0, f"Dossier déjà existant (écrasement désactivé): {dst}"

    source = os.path.normcase(os.path.realpath(src))
    destination = os.path.normcase(os.path.realpath(dst))
    try:
        common = os.path.commonpath([source, destination])
    except ValueError:
        common = None  # Chemins situés sur des lecteurs différents.
    if common in (source, destination):
        raise ValueError("La source et la destination doivent être dans des dossiers distincts.")

    parent = os.path.dirname(os.path.abspath(dst))
    os.makedirs(parent, exist_ok=True)
    staging = tempfile.mkdtemp(prefix=".autobackup-", dir=parent)
    incoming = os.path.join(staging, "incoming")
    previous = os.path.join(staging, "previous")
    try:
        shutil.copytree(src, incoming)
        count = sum(len(files) for _, _, files in os.walk(incoming))
        if os.path.lexists(dst):
            if not overwrite:
                return 0, f"Dossier déjà existant (écrasement désactivé): {dst}"
            os.rename(dst, previous)
        try:
            os.rename(incoming, dst)
        except OSError:
            if os.path.lexists(previous):
                os.rename(previous, dst)
            raise
    finally:
        # Si la restauration a échoué, conserver l'ancienne sauvegarde sur disque.
        if os.path.lexists(incoming) and os.path.lexists(previous):
            if log_cb:
                log_cb(f"Ancienne sauvegarde conservée dans {previous}")
        else:
            shutil.rmtree(staging)
    return count, f"Copié {count} fichiers depuis {src}"

def copy_file(src, dst, overwrite=True):
    """Copie un fichier individuel."""
    if not os.path.exists(src):
        return False, f"Fichier source introuvable: {src}"
    if os.path.exists(dst) and not overwrite:
        return False, f"Fichier cible existant (écrasement désactivé): {dst}"
    dst_dir = os.path.dirname(dst)
    if dst_dir:
        os.makedirs(dst_dir, exist_ok=True)
    shutil.copy2(src, dst)
    return True, f"Fichier copié: {src} -> {dst}"

# --- MODULE 1 : ANTIGRAVITY CONVERSATIONS ---
def backup_antigravity_conversations(target_dir, overwrite=True, log_cb=print):
    """Sauvegarde les bases de données et transcripts de conversations Antigravity."""
    gemini_conversations = os.path.join(USER_PROFILE, ".gemini", "antigravity", "conversations")
    gemini_brain = os.path.join(USER_PROFILE, ".gemini", "antigravity", "brain")
    
    dest_conv = os.path.join(target_dir, "Antigravity", "conversations")
    dest_brain = os.path.join(target_dir, "Antigravity", "brain")
    
    files_copied = 0
    if os.path.exists(gemini_conversations):
        log_cb(f"[Antigravity] Sauvegarde de {gemini_conversations}...")
        c, msg = copy_directory(gemini_conversations, dest_conv, overwrite=overwrite, log_cb=log_cb)
        files_copied += c
        log_cb(f"  -> {msg}")
    else:
        log_cb("  [!] Dossier conversations introuvable.")

    if os.path.exists(gemini_brain):
        log_cb(f"[Antigravity] Sauvegarde des logs/transcripts {gemini_brain}...")
        # Copie sélective ou intégrale
        c, msg = copy_directory(gemini_brain, dest_brain, overwrite=overwrite, log_cb=log_cb)
        files_copied += c
        log_cb(f"  -> {msg}")

    return files_copied

# --- MODULE 2 : ANTIGRAVITY AUTOMATISATIONS ---
def backup_antigravity_automations(target_dir, overwrite=True, log_cb=print):
    """Sauvegarde la configuration d'automatisations / skills Antigravity."""
    dest_auto = os.path.join(target_dir, "Antigravity", "automations")
    os.makedirs(dest_auto, exist_ok=True)
    
    sources = [
        os.path.join(USER_PROFILE, ".gemini", "antigravity", "builtin", "skills", "automation"),
        os.path.join(USER_PROFILE, ".gemini", "antigravity", "daemon"),
        os.path.join(USER_PROFILE, ".gemini", "config", "skills"),
        os.path.join(USER_PROFILE, ".gemini", "config", "plugins")
    ]
    
    total = 0
    for s in sources:
        if os.path.exists(s):
            subname = os.path.basename(s)
            target_sub = os.path.join(dest_auto, subname)
            c, msg = copy_directory(s, target_sub, overwrite=overwrite, log_cb=log_cb)
            total += c
            log_cb(f"  -> Sauvegardé {subname}: {c} fichiers")
            
    # Sauvegarde des configs générales
    cfg = os.path.join(USER_PROFILE, ".gemini", "config", "config.json")
    if os.path.exists(cfg):
        copy_file(cfg, os.path.join(dest_auto, "config.json"), overwrite=overwrite)
        total += 1
        
    log_cb(f"[Automations] Total sauvegardé: {total} fichiers.")
    return total

# --- MODULE 3 : JEUX (TELECHARGEMENT & SAVES) ---
def detect_game_save_candidates():
    r"""Détecte les jeux présents dans Downloads et E:\App\Backup\Saves."""
    downloads_dir = os.path.join(USER_PROFILE, "Downloads")
    games = {}
    
    # 1. Vérifier E:\App\Backup\Saves pour les jeux déjà configurés
    if os.path.exists(DEFAULT_SAVES_DEST):
        for item in os.listdir(DEFAULT_SAVES_DEST):
            item_path = os.path.join(DEFAULT_SAVES_DEST, item)
            if os.path.isdir(item_path):
                games[item] = {
                    "dest_folder": item_path,
                    "source_found": False,
                    "source_path": None
                }
    
    # 2. Vérifier les dossiers dans Downloads
    if os.path.exists(downloads_dir):
        for item in os.listdir(downloads_dir):
            p = os.path.join(downloads_dir, item)
            if os.path.isdir(p):
                name_clean = item
                if "Just.Shapes.and.Beats" in item:
                    name_clean = "JSB"
                elif "Tetris.Effect" in item:
                    name_clean = "Tetris Effect"
                if name_clean not in games:
                    games[name_clean] = {
                        "dest_folder": os.path.join(DEFAULT_SAVES_DEST, name_clean),
                        "source_found": False,
                        "source_path": None
                    }
                    
    # Résoudre les sources réelles de sauvegarde sur la machine
    for gname, info in games.items():
        candidates = KNOWN_GAME_SOURCES.get(gname, [])
        for cand in candidates:
            if os.path.exists(cand):
                info["source_found"] = True
                info["source_path"] = cand
                break
        if not info["source_found"]:
            # Si pas de source directe trouvée dans AppData, la source peut être le dossier E:\App\Backup\Saves lui-même
            if os.path.exists(info["dest_folder"]):
                info["source_path"] = info["dest_folder"]
                
    return games

def backup_game_saves(target_dir=DEFAULT_SAVES_DEST, selected_games=None, overwrite=True, log_cb=print):
    """Sauvegarde les jeux sélectionnés vers le dossier cible."""
    all_games = detect_game_save_candidates()
    os.makedirs(target_dir, exist_ok=True)
    
    # Copier Memorizer.csv s'il existe dans E:\App\Backup\Saves
    memo = os.path.join(DEFAULT_SAVES_DEST, "Memorizer.csv")
    if os.path.exists(memo) and os.path.normcase(os.path.abspath(target_dir)) != os.path.normcase(os.path.abspath(DEFAULT_SAVES_DEST)):
        copy_file(memo, os.path.join(target_dir, "Memorizer.csv"), overwrite=overwrite)
        log_cb("[Jeux] Sauvegarde de Memorizer.csv")

    total_files = 0
    for gname, info in all_games.items():
        if selected_games is not None and gname not in selected_games:
            continue
        
        src = info["source_path"]
        if not src or not os.path.exists(src):
            log_cb(f"  [!] Aucune source active trouvée pour {gname}")
            continue
            
        dst = os.path.join(target_dir, gname)
        if os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(dst)):
            log_cb(f"  [-] {gname} est déjà dans le dossier de sauvegarde ({src})")
            continue
            
        log_cb(f"[Jeux] Sauvegarde {gname} -> {dst}")
        c, msg = copy_directory(src, dst, overwrite=overwrite, log_cb=log_cb)
        total_files += c
        log_cb(f"  -> {msg}")
        
    return total_files

# --- MODULE 4 : APPLICATIONS INSTALLÉES (HORS WINDOWS / PRÉ-INSTALLÉES) ---
def get_installed_applications():
    """Extrait la liste des applications installées du registre Windows en filtrant les composants système."""
    registry_keys = [
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Wow6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall")
    ]
    
    ignore_keywords = [
        "security update", "update for", "service pack", "hotfix", "kb[0-9]",
        "windows sdk", "redistributable", "microsoft visual c++", "windows app runtime",
        "windows desktop targeting", "directx", "windows subsystem"
    ]
    
    apps = {}
    for hkey, subkey in registry_keys:
        try:
            key = winreg.OpenKey(hkey, subkey)
            num_subkeys = winreg.QueryInfoKey(key)[0]
            for i in range(num_subkeys):
                try:
                    app_key_name = winreg.EnumKey(key, i)
                    app_key = winreg.OpenKey(key, app_key_name)
                    
                    try:
                        display_name = winreg.QueryValueEx(app_key, "DisplayName")[0].strip()
                    except (FileNotFoundError, OSError):
                        continue
                    
                    # Filtre SystemComponent
                    try:
                        if winreg.QueryValueEx(app_key, "SystemComponent")[0] == 1:
                            continue
                    except (FileNotFoundError, OSError):
                        pass

                    # Filtre ParentKeyName (sous-composants)
                    try:
                        if winreg.QueryValueEx(app_key, "ParentKeyName")[0]:
                            continue
                    except (FileNotFoundError, OSError):
                        pass
                        
                    # Filtre mots-clés Windows
                    low = display_name.lower()
                    if any(ig in low for ig in ignore_keywords):
                        continue
                        
                    version = ""
                    try:
                        version = winreg.QueryValueEx(app_key, "DisplayVersion")[0].strip()
                    except (FileNotFoundError, OSError):
                        pass

                    publisher = ""
                    try:
                        publisher = winreg.QueryValueEx(app_key, "Publisher")[0].strip()
                    except (FileNotFoundError, OSError):
                        pass
                        
                    install_loc = ""
                    try:
                        install_loc = winreg.QueryValueEx(app_key, "InstallLocation")[0].strip()
                    except (FileNotFoundError, OSError):
                        pass

                    # Éviter les doublons
                    if display_name not in apps:
                        apps[display_name] = {
                            "version": version,
                            "publisher": publisher,
                            "location": install_loc
                        }
                    winreg.CloseKey(app_key)
                except Exception:
                    pass
            winreg.CloseKey(key)
        except Exception:
            pass
            
    return apps

def export_installed_apps_txt(target_dir, filename="installed_applications.txt", log_cb=print):
    """Exporte la liste propre et triée des applications dans un fichier texte."""
    os.makedirs(target_dir, exist_ok=True)
    out_path = os.path.join(target_dir, filename)
    apps = get_installed_applications()
    
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("=" * 80 + "\n")
        f.write(f"LISTE DES APPLICATIONS INSTALLÉES - Généré le {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("Exclut les mises à jour Windows et composants pré-installés système\n")
        f.write("=" * 80 + "\n\n")
        
        sorted_names = sorted(apps.keys(), key=lambda s: s.lower())
        for name in sorted_names:
            info = apps[name]
            v_str = f" [v{info['version']}]" if info['version'] else ""
            p_str = f" - {info['publisher']}" if info['publisher'] else ""
            f.write(f"- {name}{v_str}{p_str}\n")
            if info['location']:
                f.write(f"    Emplacement: {info['location']}\n")
                
    log_cb(f"[Applications] {len(apps)} applications écrites dans {out_path}")
    return out_path, len(apps)

# --- MODULE 5 : CONFIGURATION SYNCTHING ---
def backup_syncthing_config(target_dir, overwrite=True, log_cb=print):
    """Sauvegarde le fichier config.xml et clés de Syncthing."""
    candidates = [
        os.path.join(APPDATA_LOCAL, "Syncthing"),
        os.path.join(APPDATA_ROAMING, "Syncthing"),
        os.path.join(USER_PROFILE, ".config", "syncthing")
    ]
    
    st_dir = None
    for cand in candidates:
        if os.path.exists(cand) and os.path.exists(os.path.join(cand, "config.xml")):
            st_dir = cand
            break
            
    if not st_dir:
        log_cb("  [!] Configuration Syncthing introuvable (config.xml manquant).")
        return 0
        
    dest_st = os.path.join(target_dir, "Syncthing")
    os.makedirs(dest_st, exist_ok=True)
    
    files_to_copy = ["config.xml", "cert.pem", "key.pem", "https-cert.pem", "https-key.pem"]
    copied = 0
    for fn in files_to_copy:
        src_f = os.path.join(st_dir, fn)
        if os.path.exists(src_f):
            dst_f = os.path.join(dest_st, fn)
            ok, msg = copy_file(src_f, dst_f, overwrite=overwrite)
            if ok:
                copied += 1
                
    log_cb(f"[Syncthing] {copied} fichiers de configuration copiés vers {dest_st}")
    return copied

# --- MODULE 6 : GOOGLE CALENDAR ---
def backup_google_calendar_ical(ical_urls, target_dir, log_cb=print):
    """Télécharge le/les calendriers Google via URL secrète iCal (.ics)."""
    os.makedirs(target_dir, exist_ok=True)
    saved = 0
    
    if isinstance(ical_urls, str):
        # Peut être une liste séparée par des retours à la ligne ou virgules
        urls = [u.strip() for u in ical_urls.replace(",", "\n").splitlines() if u.strip()]
    else:
        urls = ical_urls

    for idx, url in enumerate(urls):
        try:
            log_cb(f"[Google Calendar] Téléchargement depuis iCal #{idx+1}...")
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
                
            cal_file = os.path.join(target_dir, f"google_calendar_{idx+1}.ics")
            with open(cal_file, "wb") as f:
                f.write(data)
            log_cb(f"  -> Calendrier enregistré: {cal_file} ({len(data)} octets)")
            saved += 1
        except Exception as e:
            log_cb(f"  [!] Échec du téléchargement du calendrier #{idx+1}: {e}")
            
    return saved

# --- MODULE 7 : CONTACTS TELEPHONE ---
def generate_contacts_backup_guide(target_dir, log_cb=print):
    """Génère un fichier d'instructions et script de synchronisation des contacts téléphoniques."""
    os.makedirs(target_dir, exist_ok=True)
    guide_path = os.path.join(target_dir, "GUIDE_BACKUP_CONTACTS_SMARTPHONE.txt")
    
    content = """================================================================================
PROCÉDURES AUTOMATISÉES DE SAUVEGARDE DES CONTACTS SMARTPHONE
================================================================================

OPTION A : IPHONE (Via l'application "Raccourcis" / "Shortcuts")
---------------------------------------------------------------
1. Ouvrez l'application "Raccourcis" (Shortcuts) sur votre iPhone.
2. Créez un nouveau raccourci nommé "Backup Contacts".
3. Ajoutez l'action : "Obtenir les contacts" (Get Contacts) -> Sélectionner "Tous les contacts".
4. Ajoutez l'action : "Convertir en vCard" (ou "Partager les contacts").
5. Ajoutez l'action : "Enregistrer le fichier" (Save File) vers :
   - Soit un dossier synchronisé par Syncthing (ex: dossier partagé Syncthing/Contacts).
   - Soit Google Drive / iCloud / Serveur local (SMB).
6. Ajoutez une automatisation dans l'onglet "Automatisations" :
   - Déclencheur : "Chaque semaine" ou "Lorsque je charge mon téléphone la nuit".
   - Action : Exécuter le raccourci "Backup Contacts" (Désactiver "Demander avant d'exécuter").

OPTION B : ANDROID
------------------
1. Via Syncthing :
   - Utilisez l'application libre "OpenContacts" ou "Contacts VCF Backup".
   - Exportez automatiquement un fichier .vcf dans le dossier suivi par Syncthing.
2. Via Google Contacts :
   - Vos contacts sont déjà synchronisés sur https://contacts.google.com
   - Export en 1 clic : 'Exporter' -> Format vCard ou Google CSV.

Dossier cible local de récupération sur le PC :
""" + os.path.abspath(target_dir) + "\n"
    
    with open(guide_path, "w", encoding="utf-8") as f:
        f.write(content)
        
    log_cb(f"[Contacts] Guide et configuration générés dans {guide_path}")
    return guide_path
