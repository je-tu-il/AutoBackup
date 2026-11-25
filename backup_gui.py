"""
AutoBackup - Interface Graphique Moderne (Tkinter / TTK)
Permet de choisir :
- Ce qui est à sauvegarder ou non (cases à cocher par module et par jeu)
- L'option d'écrasement (Overwrite)
- L'emplacement de stockage / destination personnalisable
- Gestion de Google Calendar (saisie de l'adresse iCal / URL secrète)
- Synchronisation / Guide Contacts Smartphone
- Affichage des logs en temps réel
"""

import os
import sys
import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import backup_core

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backup_config.json")

class AutoBackupGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AutoBackup · Sauvegardes")
        self.geometry("900x800")
        self.minsize(820, 680)
        
        # Style
        self.style = ttk.Style(self)
        try:
            self.style.theme_use('vista')
        except:
            pass
            
        # Variables d'état
        self.var_antigravity_conv = tk.BooleanVar(value=True)
        self.var_antigravity_auto = tk.BooleanVar(value=True)
        self.var_games = tk.BooleanVar(value=True)
        self.var_apps = tk.BooleanVar(value=True)
        self.var_syncthing = tk.BooleanVar(value=True)
        self.var_gcal = tk.BooleanVar(value=False)
        self.var_contacts = tk.BooleanVar(value=True)
        
        self.var_overwrite = tk.BooleanVar(value=True)
        self.var_backup_dest = tk.StringVar(value=backup_core.DEFAULT_DESTINATION)
        self.var_saves_dest = tk.StringVar(value=backup_core.DEFAULT_SAVES_DEST)
        self.var_gcal_url = tk.StringVar(value="")
        
        self.game_vars = {}
        self.load_saved_config()
        
        self.build_ui()

    def load_saved_config(self):
        """Charge la configuration précédente si existante."""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    self.var_antigravity_conv.set(cfg.get("antigravity_conv", True))
                    self.var_antigravity_auto.set(cfg.get("antigravity_auto", True))
                    self.var_games.set(cfg.get("games", True))
                    self.var_apps.set(cfg.get("apps", True))
                    self.var_syncthing.set(cfg.get("syncthing", True))
                    self.var_gcal.set(cfg.get("gcal", False))
                    self.var_contacts.set(cfg.get("contacts", True))
                    self.var_overwrite.set(cfg.get("overwrite", True))
                    self.var_backup_dest.set(cfg.get("backup_dest", backup_core.DEFAULT_DESTINATION))
                    self.var_saves_dest.set(cfg.get("saves_dest", backup_core.DEFAULT_SAVES_DEST))
                    self.var_gcal_url.set(cfg.get("gcal_url", ""))
            except Exception as e:
                print(f"Erreur chargement config: {e}")

    def save_current_config(self):
        """Sauvegarde les préférences utilisateur dans un fichier JSON."""
        cfg = {
            "antigravity_conv": self.var_antigravity_conv.get(),
            "antigravity_auto": self.var_antigravity_auto.get(),
            "games": self.var_games.get(),
            "apps": self.var_apps.get(),
            "syncthing": self.var_syncthing.get(),
            "gcal": self.var_gcal.get(),
            "contacts": self.var_contacts.get(),
            "overwrite": self.var_overwrite.get(),
            "backup_dest": self.var_backup_dest.get(),
            "saves_dest": self.var_saves_dest.get(),
            "gcal_url": self.var_gcal_url.get()
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=4)
        except Exception as e:
            print(f"Erreur enregistrement config: {e}")

    def build_ui(self):
        # Header
        header_frame = ttk.Frame(self, padding=(18, 14, 18, 8))
        header_frame.pack(fill=tk.X)
        
        lbl_title = ttk.Label(header_frame, text="AutoBackup", font=("Segoe UI", 22, "bold"))
        lbl_title.pack(anchor=tk.W)
        
        lbl_sub = ttk.Label(header_frame, text="Choisissez les données et les dossiers de destination.", font=("Segoe UI", 10))
        lbl_sub.pack(anchor=tk.W, pady=(2, 0))

        # Onglets ou Panneau principal divisé
        main_paned = ttk.PanedWindow(self, orient=tk.VERTICAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # --- Haut : Configuration des modules & dossiers ---
        top_frame = ttk.Frame(main_paned, padding="5")
        main_paned.add(top_frame, weight=3)
        
        # 1. Dossiers de destination & Options
        dest_group = ttk.LabelFrame(top_frame, text="Destinations", padding="10")
        dest_group.pack(fill=tk.X, pady=5)
        
        # Destination principale
        row1 = ttk.Frame(dest_group)
        row1.pack(fill=tk.X, pady=3)
        ttk.Label(row1, text="Dossier de Stockage Principal :", width=26).pack(side=tk.LEFT)
        entry_dest = ttk.Entry(row1, textvariable=self.var_backup_dest)
        entry_dest.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(row1, text="Parcourir...", command=self.browse_backup_dest).pack(side=tk.RIGHT)
        
        # Destination Saves
        row2 = ttk.Frame(dest_group)
        row2.pack(fill=tk.X, pady=3)
        ttk.Label(row2, text="Dossier Sauvegardes Jeux :", width=26).pack(side=tk.LEFT)
        entry_saves = ttk.Entry(row2, textvariable=self.var_saves_dest)
        entry_saves.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(row2, text="Parcourir...", command=self.browse_saves_dest).pack(side=tk.RIGHT)
        
        # Option écraser
        row_opt = ttk.Frame(dest_group)
        row_opt.pack(fill=tk.X, pady=4)
        chk_ow = ttk.Checkbutton(row_opt, text="Écraser les sauvegardes existantes si déjà présentes (Overwrite)", variable=self.var_overwrite)
        chk_ow.pack(side=tk.LEFT)
        
        # 2. Sélection des éléments à sauvegarder
        sel_group = ttk.LabelFrame(top_frame, text="Données à sauvegarder", padding="10")
        sel_group.pack(fill=tk.BOTH, expand=True, pady=5)
        
        col1 = ttk.Frame(sel_group)
        col1.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        col2 = ttk.Frame(sel_group)
        col2.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Col 1 : Modules principaux
        ttk.Checkbutton(col1, text="Conversations Antigravity (.gemini / brain)", variable=self.var_antigravity_conv).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(col1, text="Automatisations Antigravity & Skills", variable=self.var_antigravity_auto).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(col1, text="Configuration locale Syncthing (config.xml, clés)", variable=self.var_syncthing).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(col1, text="Liste des Applications installées (.txt sans apps Windows)", variable=self.var_apps).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(col1, text="Contacts Téléphone (Procédure & Export Automatisé)", variable=self.var_contacts).pack(anchor=tk.W, pady=2)
        
        # Google Calendar
        gcal_sub = ttk.Frame(col1)
        gcal_sub.pack(anchor=tk.W, fill=tk.X, pady=4)
        ttk.Checkbutton(gcal_sub, text="Google Calendar (.ics)", variable=self.var_gcal).pack(side=tk.LEFT)
        self.entry_gcal = ttk.Entry(gcal_sub, textvariable=self.var_gcal_url, width=35)
        self.entry_gcal.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Label(gcal_sub, text="(URL secrète iCal)", font=("Segoe UI", 8)).pack(side=tk.LEFT)
        
        # Col 2 : Jeux détectés
        games_frame = ttk.LabelFrame(col2, text="Sauvegardes de jeux", padding="5")
        games_frame.pack(fill=tk.BOTH, expand=True)
        
        chk_all_games = ttk.Checkbutton(games_frame, text="Activer la sauvegarde des Jeux", variable=self.var_games, command=self.toggle_games)
        chk_all_games.pack(anchor=tk.W, pady=2)
        
        # Scrollable list for games
        canvas = tk.Canvas(games_frame, height=130, borderwidth=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(games_frame, orient="vertical", command=canvas.yview)
        self.games_canvas = canvas
        self.games_scrollable_frame = ttk.Frame(canvas)
        
        self.games_scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all") or (0, 0, 0, 0))
        )
        self.games_canvas_window = canvas.create_window((0, 0), window=self.games_scrollable_frame, anchor="nw")
        canvas.bind(
            "<Configure>",
            lambda e: canvas.itemconfigure(self.games_canvas_window, width=e.width)
        )
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.populate_games()

        # 3. Bas : Logs & Bouton d'action
        bottom_frame = ttk.Frame(main_paned, padding="5")
        main_paned.add(bottom_frame, weight=2)
        
        action_bar = ttk.Frame(bottom_frame)
        action_bar.pack(fill=tk.X, pady=5)
        
        self.btn_run = ttk.Button(action_bar, text="Lancer la sauvegarde", command=self.start_backup_thread)
        self.btn_run.pack(side=tk.LEFT, padx=5, ipady=4)
        
        self.progress = ttk.Progressbar(action_bar, mode='indeterminate')
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        
        # Zone de logs
        log_frame = ttk.LabelFrame(bottom_frame, text="Journal d'exécution", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.txt_log = tk.Text(log_frame, wrap=tk.WORD, height=8, bg="#202b3b", fg="#edf2fa", insertbackground="#edf2fa", padx=8, pady=6, font=("Consolas", 10))
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.txt_log.yview)
        self.txt_log.configure(yscrollcommand=log_scroll.set)
        self.txt_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.log("AutoBackup prêt. Configurez vos options et cliquez sur 'Lancer la sauvegarde'.")

    def populate_games(self):
        """Remplit la liste des jeux détectés avec case à cocher pour chacun."""
        for child in self.games_scrollable_frame.winfo_children():
            child.destroy()
        self.game_vars.clear()

        detected = backup_core.detect_game_save_candidates()
        if not detected:
            placeholder = ttk.Label(
                self.games_scrollable_frame,
                text="Aucun jeu détecté dans Downloads ou Saves."
            )
            placeholder.pack(anchor=tk.W, padx=5, pady=6)
            return

        for gname in sorted(detected.keys()):
            var = tk.BooleanVar(value=True)
            self.game_vars[gname] = var
            chk = ttk.Checkbutton(self.games_scrollable_frame, text=gname, variable=var)
            chk.pack(anchor=tk.W, padx=5, pady=1)

    def toggle_games(self):
        """Active ou désactive toutes les cases de jeux."""
        val = self.var_games.get()
        for var in self.game_vars.values():
            var.set(val)

    def browse_backup_dest(self):
        folder = filedialog.askdirectory(initialdir=self.var_backup_dest.get(), title="Sélectionner le dossier de stockage")
        if folder:
            self.var_backup_dest.set(folder)

    def browse_saves_dest(self):
        folder = filedialog.askdirectory(initialdir=self.var_saves_dest.get(), title="Sélectionner le dossier de sauvegarde des jeux")
        if folder:
            self.var_saves_dest.set(folder)

    def log(self, message):
        """Affiche un message dans la zone de texte."""
        self.txt_log.insert(tk.END, message + "\n")
        self.txt_log.see(tk.END)

    def start_backup_thread(self):
        """Lance la sauvegarde dans un thread séparé pour ne pas geler l'interface."""
        self.save_current_config()
        self.btn_run.config(state=tk.DISABLED)
        self.progress.start(10)
        
        thread = threading.Thread(target=self.run_backup, daemon=True)
        thread.start()

    def run_backup(self):
        try:
            self.log("=" * 60)
            self.log("DÉBUT DU PROCESSUS DE SAUVEGARDE")
            self.log("=" * 60)
            
            dest = self.var_backup_dest.get().strip()
            saves_dest = self.var_saves_dest.get().strip()
            overwrite = self.var_overwrite.get()
            
            self.log(f"Destination principale : {dest}")
            self.log(f"Destination jeux : {saves_dest}")
            self.log(f"Mode écrasement (Overwrite) : {'OUI' if overwrite else 'NON'}")
            self.log("-" * 60)
            
            # 1. Antigravity conversations
            if self.var_antigravity_conv.get():
                self.log("[Module] Sauvegarde des conversations Antigravity...")
                c = backup_core.backup_antigravity_conversations(dest, overwrite=overwrite, log_cb=self.log)
                self.log(f"  -> Terminé ({c} fichiers traités)")
                
            # 2. Antigravity automations
            if self.var_antigravity_auto.get():
                self.log("[Module] Sauvegarde des automatisations Antigravity...")
                c = backup_core.backup_antigravity_automations(dest, overwrite=overwrite, log_cb=self.log)
                self.log(f"  -> Terminé ({c} fichiers traités)")
                
            # 3. Jeux
            if self.var_games.get():
                selected = [g for g, v in self.game_vars.items() if v.get()]
                self.log(f"[Module] Sauvegarde des jeux ({len(selected)} sélectionnés)...")
                c = backup_core.backup_game_saves(target_dir=saves_dest, selected_games=selected, overwrite=overwrite, log_cb=self.log)
                self.log(f"  -> Terminé ({c} fichiers traités)")
                
            # 4. Applications installées
            if self.var_apps.get():
                self.log("[Module] Génération de la liste des applications installées...")
                p, n = backup_core.export_installed_apps_txt(dest, log_cb=self.log)
                self.log(f"  -> Fichier créé : {p} ({n} apps)")
                
            # 5. Syncthing
            if self.var_syncthing.get():
                self.log("[Module] Sauvegarde de la configuration Syncthing...")
                c = backup_core.backup_syncthing_config(dest, overwrite=overwrite, log_cb=self.log)
                self.log(f"  -> Terminé ({c} fichiers copiés)")
                
            # 6. Google Calendar
            if self.var_gcal.get():
                url = self.var_gcal_url.get().strip()
                if url:
                    self.log("[Module] Téléchargement du calendrier Google Calendar...")
                    cal_dest = os.path.join(dest, "GoogleCalendar")
                    c = backup_core.backup_google_calendar_ical(url, cal_dest, log_cb=self.log)
                    self.log(f"  -> Calendriers sauvegardés : {c}")
                else:
                    self.log("  [!] Option Google Calendar activée mais aucune URL iCal renseignée.")
                    
            # 7. Contacts
            if self.var_contacts.get():
                self.log("[Module] Génération du guide & structure contacts...")
                cont_dest = os.path.join(dest, "Contacts")
                guide = backup_core.generate_contacts_backup_guide(cont_dest, log_cb=self.log)
                self.log(f"  -> Guide généré : {guide}")
                
            self.log("=" * 60)
            self.log("TOUTES LES SAUVEGARDES DEMANDÉES SONT TERMINÉES AVEC SUCCÈS !")
            self.log("=" * 60)
            messagebox.showinfo("AutoBackup", "Sauvegarde terminée avec succès !")
        except Exception as e:
            self.log(f"[ERREUR CRITIQUE] {e}")
            messagebox.showerror("Erreur", f"Une erreur est survenue pendant la sauvegarde :\n{e}")
        finally:
            self.progress.stop()
            self.btn_run.config(state=tk.NORMAL)

if __name__ == "__main__":
    app = AutoBackupGUI()
    app.mainloop()
