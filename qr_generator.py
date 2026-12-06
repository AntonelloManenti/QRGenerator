import sys
import os
import logging
import threading
import tempfile
import subprocess
import webbrowser
import customtkinter as ctk
from tkinter import messagebox, filedialog
import qrcode
from PIL import Image, ImageDraw
import requests
from packaging.version import Version, InvalidVersion

try:
    import winreg
except ImportError:
    winreg = None


# ================================================
# ⚙️ CONFIGURAZIONE APPLICAZIONE E AUTO-UPDATE
# ================================================

# **IMPORTANTE: Incrementa questa versione (es. "1.0.1") prima di fare push su main
# per far generare automaticamente il nuovo setup e la release su GitHub.**
APP_NAME = "QRGenerator"
APP_VERSION = "1.0.3-beta.1"
APP_AUTHOR = "Antonello Manenti"
APP_LICENSE = "MIT License"

APP_CHANNEL = "beta" if Version(APP_VERSION).is_prerelease else "stable"
APP_DISPLAY_NAME = "QR Generator Beta" if APP_CHANNEL == "beta" else "QR Generator"
APP_ICON_FILE = "icona_beta.ico" if APP_CHANNEL == "beta" else "icona.ico"
APP_UNINSTALL_ID = (
    "{C4E2B7A1-3F59-4B8E-9D12-7A6E8C1F4B90}_is1"
    if APP_CHANNEL == "beta"
    else "{89D8ACF8-7B8A-4DAE-9E06-6AE662756972}_is1"
)

GITHUB_REPO = "AntonelloManenti/QRGenerator"
GITHUB_REPO_URL = f"https://github.com/{GITHUB_REPO}"
GITHUB_RELEASES_PAGE_URL = f"{GITHUB_REPO_URL}/releases"
GITHUB_RELEASES_URL = (
    GITHUB_RELEASES_PAGE_URL if APP_CHANNEL == "beta" else f"{GITHUB_REPO_URL}/releases/latest"
)
GITHUB_LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
GITHUB_ALL_RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases?per_page=20"

# Imposta a True se vuoi scaricare e installare gli aggiornamenti senza chiedere conferma
AUTO_INSTALL_UPDATES = False


# Funzione per gestire i percorsi in ambiente PyInstaller
def resource_path(relative_path):
    """Ottiene il percorso assoluto della risorsa, funziona sia in sviluppo che con PyInstaller."""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, relative_path)


# Configurazione logging
log = logging.getLogger(__name__)
log.setLevel(logging.INFO)


# ------------------------------------------------
# 🔄 AUTO-UPDATER VIA GITHUB RELEASES
# ------------------------------------------------


def _select_setup_asset(assets, channel):
    """Seleziona l'installer .exe corrispondente al canale ('stable' o 'beta')."""
    for asset in assets:
        name = (asset.get("name") or "").lower()
        url = asset.get("browser_download_url")
        if not url or not name.endswith(".exe"):
            continue
        is_beta_asset = "beta" in name
        if channel == "beta" and is_beta_asset:
            return url, asset["name"]
        if channel == "stable" and "setup" in name and not is_beta_asset:
            return url, asset["name"]

    if channel == "stable":
        for asset in assets:
            name = (asset.get("name") or "").lower()
            url = asset.get("browser_download_url")
            if url and name.endswith(".exe") and "beta" not in name:
                return url, asset["name"]

    return None


def fetch_latest_release():
    """Controlla l'ultima release compatibile col canale corrente e restituisce (version_str, download_url, asset_name) o None."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{APP_NAME}/{APP_VERSION}",
    }
    current_ver = Version(APP_VERSION)

    if APP_CHANNEL == "beta":
        response = requests.get(GITHUB_ALL_RELEASES_API, headers=headers, timeout=6)
        if response.status_code != 200:
            return None

        best_candidate = None
        best_version = current_ver
        for release in response.json() or []:
            if release.get("draft") or not release.get("prerelease"):
                continue
            tag_name = (release.get("tag_name") or "").strip()
            remote_version_str = tag_name.lstrip("vV")
            if not remote_version_str:
                continue
            try:
                remote_ver = Version(remote_version_str)
            except InvalidVersion:
                continue
            if remote_ver <= best_version:
                continue

            selected = _select_setup_asset(release.get("assets") or [], "beta")
            if selected:
                best_version = remote_ver
                best_candidate = (remote_version_str, selected[0], selected[1])

        return best_candidate

    response = requests.get(GITHUB_LATEST_RELEASE_API, headers=headers, timeout=6)
    if response.status_code != 200:
        return None

    data = response.json()
    if data.get("draft") or data.get("prerelease"):
        return None

    tag_name = (data.get("tag_name") or "").strip()
    remote_version_str = tag_name.lstrip("vV")
    if not remote_version_str:
        return None

    try:
        remote_ver = Version(remote_version_str)
        if remote_ver.is_prerelease or remote_ver <= current_ver:
            return None
    except InvalidVersion:
        return None

    selected = _select_setup_asset(data.get("assets") or [], "stable")
    if not selected:
        return None

    return remote_version_str, selected[0], selected[1]


# ------------------------------------------------
# 🖼️ CLASSE PRINCIPALE GENERATORE QR
# ------------------------------------------------


class QRGenerator(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Impostazione Icona Finestra e Taskbar ---
        try:
            # Questa linea imposta l'icona nella barra del titolo e taskbar su Windows
            self.iconbitmap(resource_path(APP_ICON_FILE))
        except Exception:
            pass  # Ignora se l'OS non supporta .iconbitmap() o l'icona non è trovata

        # --- Configurazione Base ---
        title_prefix = "QR Generator [BETA]" if APP_CHANNEL == "beta" else "QR Generator"
        self.title(f"{title_prefix} - Comune di Salò (v{APP_VERSION})")
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        self.geometry("1000x600")
        self.minsize(800, 500)

        # --- Variabili di Stato ---
        self.logo_image = None
        self.logo_filename = None
        self.generated_qr_img = None
        self.qr_ctk_image = None
        self.preloaded_logo = self._load_preloaded_logo()
        self.logo_source_var = ctk.StringVar(value="none")
        self.ui_dirty = False
        self.has_generated_once = False  # Flag essenziale per la logica "RIAGGIORNA"
        self.available_update = None
        self.menu_popup = None

        # --- Setup UI ---
        self._setup_ui()
        self.update_logo_ui_on_selection(initial_setup=True)  # Imposta l'UI senza marcare dirty
        self.bind("<Button-1>", self._on_root_click, add="+")

        # Forza lo stato iniziale del pulsante
        self.btn_generate.configure(text="GENERA QRCODE", fg_color="#3B8ED4")

        # --- Controllo Aggiornamenti in Background (solo eseguibile installato) ---
        if getattr(sys, "frozen", False):
            self.after(1500, self._start_update_check)

    # --- Auto-Update ---
    def _start_update_check(self):
        """Avvia il controllo aggiornamenti su un thread separato per non bloccare l'UI."""
        threading.Thread(target=self._check_for_updates_worker, daemon=True).start()

    def _check_for_updates_worker(self):
        try:
            release = fetch_latest_release()
            if release:
                self.available_update = release
                remote_version, download_url, asset_name = release
                self.after(0, self._mark_update_badge)
                self.after(0, self._prompt_update, remote_version, download_url, asset_name)
        except Exception as e:
            log.warning(f"Controllo aggiornamenti non riuscito: {e}")

    def _mark_update_badge(self):
        """Evidenzia nel pulsante Menu che è disponibile un aggiornamento."""
        if hasattr(self, "btn_menu") and self.btn_menu.winfo_exists():
            self.btn_menu.configure(text="🔔 Menu", fg_color="#D97706", hover_color="#B45309")

    def _prompt_update(self, remote_version, download_url, asset_name):
        if not AUTO_INSTALL_UPDATES:
            should_update = messagebox.askyesno(
                "Aggiornamento Disponibile",
                f"È disponibile la versione {remote_version} (attuale: {APP_VERSION}).\n"
                "Vuoi scaricare e installare l'aggiornamento ora?",
            )
            if not should_update:
                return

        self._download_and_install_update(remote_version, download_url, asset_name)

    def _download_and_install_update(self, remote_version, download_url, asset_name):
        progress_win = ctk.CTkToplevel(self)
        progress_win.title("Aggiornamento in corso")
        progress_win.geometry("420x140")
        progress_win.resizable(False, False)
        progress_win.transient(self)
        progress_win.grab_set()

        status_label = ctk.CTkLabel(
            progress_win,
            text=f"Download versione {remote_version} in corso...",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        status_label.pack(pady=(22, 12), padx=20)

        progress_bar = ctk.CTkProgressBar(progress_win, width=360)
        progress_bar.pack(pady=(0, 12), padx=20)
        progress_bar.set(0)

        def worker():
            temp_dir = tempfile.gettempdir()
            final_path = os.path.join(temp_dir, asset_name)
            part_path = final_path + ".part"
            try:
                headers = {"User-Agent": f"{APP_NAME}/{APP_VERSION}"}
                with requests.get(download_url, headers=headers, stream=True, timeout=30) as resp:
                    resp.raise_for_status()
                    total = int(resp.headers.get("content-length") or 0)
                    downloaded = 0
                    with open(part_path, "wb") as f:
                        for chunk in resp.iter_content(chunk_size=65536):
                            if chunk:
                                f.write(chunk)
                                downloaded += len(chunk)
                                if total > 0:
                                    ratio = min(downloaded / total, 1.0)
                                    self.after(0, progress_bar.set, ratio)

                os.replace(part_path, final_path)
                self.after(0, self._launch_installer_and_exit, final_path, progress_win)
            except Exception as e:
                if os.path.exists(part_path):
                    try:
                        os.remove(part_path)
                    except OSError:
                        pass
                self.after(0, self._handle_update_error, str(e), progress_win)

        threading.Thread(target=worker, daemon=True).start()

    def _launch_installer_and_exit(self, installer_path, progress_win):
        try:
            creationflags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0
            )
            subprocess.Popen(
                [
                    installer_path,
                    "/VERYSILENT",
                    "/SUPPRESSMSGBOXES",
                    "/NORESTART",
                    "/CLOSEAPPLICATIONS",
                ],
                creationflags=creationflags,
            )
            if progress_win.winfo_exists():
                progress_win.destroy()
            self.destroy()
            sys.exit(0)
        except Exception as e:
            self._handle_update_error(str(e), progress_win)

    def _handle_update_error(self, error_msg, progress_win):
        if progress_win.winfo_exists():
            progress_win.destroy()
        messagebox.showerror(
            "Errore Aggiornamento",
            f"Impossibile completare l'aggiornamento automatico:\n{error_msg}",
        )

    # --- Menu in alto a destra (Info / Disinstalla) ---
    def _toggle_menu(self):
        if self.menu_popup is not None and self.menu_popup.winfo_exists():
            self._close_menu()
            return

        self.menu_popup = ctk.CTkFrame(self, corner_radius=8, border_width=1)

        info_text = "ℹ️  Info (Aggiornamento!)" if self.available_update else "ℹ️  Info"
        btn_info = ctk.CTkButton(
            self.menu_popup,
            text=info_text,
            anchor="w",
            fg_color="transparent",
            text_color=("gray10", "gray90"),
            hover_color=("gray85", "gray25"),
            height=34,
            width=180,
            command=self._on_menu_info,
        )
        btn_info.pack(fill="x", padx=6, pady=(6, 3))

        btn_uninstall = ctk.CTkButton(
            self.menu_popup,
            text="🗑️  Disinstalla",
            anchor="w",
            fg_color="transparent",
            text_color=("#B91C1C", "#F87171"),
            hover_color=("#FEE2E2", "#450A0A"),
            height=34,
            width=180,
            command=self._on_menu_uninstall,
        )
        btn_uninstall.pack(fill="x", padx=6, pady=(3, 6))

        self.menu_popup.place(relx=1.0, x=-20, y=44, anchor="ne")
        self.menu_popup.lift()

    def _close_menu(self):
        if self.menu_popup is not None and self.menu_popup.winfo_exists():
            self.menu_popup.destroy()
        self.menu_popup = None

    def _on_root_click(self, event):
        if self.menu_popup is None or not self.menu_popup.winfo_exists():
            return
        widget = event.widget
        if widget is None:
            self._close_menu()
            return
        w_str = str(widget)
        if w_str.startswith(str(self.menu_popup)) or w_str.startswith(str(self.btn_menu)):
            return
        self._close_menu()

    def _on_menu_info(self):
        self._close_menu()
        self.show_info_dialog()

    def _on_menu_uninstall(self):
        self._close_menu()
        self.uninstall_app()

    def show_info_dialog(self):
        """Mostra le informazioni dell'app e lo stato aggiornamenti con opzione di aggiornamento forzato."""
        info_win = ctk.CTkToplevel(self)
        info_win.title(f"Informazioni - {APP_DISPLAY_NAME}")
        info_win.geometry("470x435")
        info_win.resizable(False, False)
        info_win.transient(self)
        info_win.grab_set()

        container = ctk.CTkFrame(info_win, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(
            container,
            text=APP_DISPLAY_NAME,
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            container,
            text="Comune di Salò — Generatore QR Code",
            font=ctk.CTkFont(size=12),
            text_color="gray60",
        ).pack(anchor="w", pady=(0, 14))

        details_frame = ctk.CTkFrame(container, corner_radius=8)
        details_frame.pack(fill="x", pady=(0, 14))

        channel_label = "Beta (Test / Pre-release)" if APP_CHANNEL == "beta" else "Stabile (Produzione)"
        rows = [
            ("Versione:", f"v{APP_VERSION}"),
            ("Canale:", channel_label),
            ("Autore:", APP_AUTHOR),
            ("Licenza:", APP_LICENSE),
        ]
        for label_text, value_text in rows:
            row = ctk.CTkFrame(details_frame, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=4)
            ctk.CTkLabel(row, text=label_text, font=ctk.CTkFont(size=13, weight="bold"), width=85, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=value_text, font=ctk.CTkFont(size=13), anchor="w").pack(side="left")

        gh_row = ctk.CTkFrame(details_frame, fg_color="transparent")
        gh_row.pack(fill="x", padx=14, pady=(4, 10))
        ctk.CTkLabel(gh_row, text="GitHub:", font=ctk.CTkFont(size=13, weight="bold"), width=85, anchor="w").pack(side="left")
        gh_link = ctk.CTkLabel(
            gh_row,
            text=GITHUB_REPO_URL,
            font=ctk.CTkFont(size=12, underline=True),
            text_color=("#1D4ED8", "#60A5FA"),
            cursor="hand2",
            anchor="w",
        )
        gh_link.pack(side="left")
        gh_link.bind("<Button-1>", lambda e: webbrowser.open(GITHUB_REPO_URL))

        # --- Sezione Stato Aggiornamenti ---
        update_frame = ctk.CTkFrame(container, corner_radius=8, border_width=1)
        update_frame.pack(fill="both", expand=True, pady=(0, 12))

        status_label = ctk.CTkLabel(
            update_frame,
            text="🔄 Controllo aggiornamenti su GitHub in corso...",
            font=ctk.CTkFont(size=13),
            wraplength=390,
            justify="left",
        )
        status_label.pack(anchor="w", padx=14, pady=(12, 8))

        action_box = ctk.CTkFrame(update_frame, fg_color="transparent")
        action_box.pack(fill="x", padx=14, pady=(0, 12))

        def render_update_state(release, error=None):
            if not info_win.winfo_exists():
                return
            for child in action_box.winfo_children():
                child.destroy()

            if error is not None:
                status_label.configure(
                    text="⚠️ Impossibile verificare gli aggiornamenti (offline o GitHub non raggiungibile).",
                    text_color=("#B45309", "#FBBF24"),
                )
                manual_link = ctk.CTkLabel(
                    action_box,
                    text="Apri pagina GitHub Releases",
                    font=ctk.CTkFont(size=12, underline=True),
                    text_color=("#1D4ED8", "#60A5FA"),
                    cursor="hand2",
                )
                manual_link.pack(anchor="w")
                manual_link.bind("<Button-1>", lambda e: webbrowser.open(GITHUB_RELEASES_URL))
                return

            if release:
                self.available_update = release
                self._mark_update_badge()
                remote_version, download_url, asset_name = release
                status_label.configure(
                    text=f"⚠️ È disponibile una nuova versione: v{remote_version} (attuale: v{APP_VERSION}).",
                    text_color=("#B45309", "#FBBF24"),
                )

                def force_update():
                    if info_win.winfo_exists():
                        info_win.destroy()
                    self._download_and_install_update(remote_version, download_url, asset_name)

                ctk.CTkButton(
                    action_box,
                    text=f"⬇️ Forza aggiornamento a v{remote_version}",
                    fg_color="#D97706",
                    hover_color="#B45309",
                    font=ctk.CTkFont(size=13, weight="bold"),
                    command=force_update,
                ).pack(fill="x", pady=(0, 6))

                manual_link = ctk.CTkLabel(
                    action_box,
                    text="Oppure scarica manualmente da GitHub Releases",
                    font=ctk.CTkFont(size=12, underline=True),
                    text_color=("#1D4ED8", "#60A5FA"),
                    cursor="hand2",
                )
                manual_link.pack(anchor="w")
                manual_link.bind("<Button-1>", lambda e: webbrowser.open(GITHUB_RELEASES_URL))
            else:
                status_label.configure(
                    text=f"✅ Applicazione aggiornata all'ultima versione disponibile (v{APP_VERSION}).",
                    text_color=("#15803D", "#4ADE80"),
                )

        def check_worker():
            try:
                rel = fetch_latest_release()
                self.after(0, render_update_state, rel, None)
            except Exception as exc:
                self.after(0, render_update_state, None, exc)

        threading.Thread(target=check_worker, daemon=True).start()

        ctk.CTkButton(container, text="Chiudi", width=110, command=info_win.destroy).pack(anchor="e")

    def _find_uninstaller(self):
        """Individua il percorso di unins000.exe dell'installazione corrente."""
        if getattr(sys, "frozen", False):
            local_unins = os.path.join(os.path.dirname(sys.executable), "unins000.exe")
            if os.path.isfile(local_unins):
                return local_unins

        if winreg is not None:
            reg_subkey = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_UNINSTALL_ID}"
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                try:
                    with winreg.OpenKey(hive, reg_subkey) as key:
                        unins_val, _ = winreg.QueryValueEx(key, "UninstallString")
                        unins_path = unins_val.strip().strip('"')
                        if os.path.isfile(unins_path):
                            return unins_path
                except OSError:
                    continue
        return None

    def uninstall_app(self):
        """Avvia la disinstallazione completa dell'applicazione installata."""
        if not getattr(sys, "frozen", False):
            messagebox.showinfo(
                "Modalità Sviluppo",
                "La disinstallazione completa è disponibile solo nella versione installata tramite setup Windows.",
            )
            return

        confirm = messagebox.askyesno(
            f"Disinstalla {APP_DISPLAY_NAME}",
            f"Sei sicuro di voler disinstallare completamente {APP_DISPLAY_NAME} da questo PC?\n"
            "L'applicazione verrà chiusa e tutti i suoi file installati saranno rimossi.",
        )
        if not confirm:
            return

        uninstaller_path = self._find_uninstaller()
        if not uninstaller_path:
            messagebox.showerror(
                "Disinstallazione non riuscita",
                "Impossibile trovare il file di disinstallazione (unins000.exe).\n"
                "Puoi rimuovere l'app da Impostazioni di Windows → App installate.",
            )
            return

        try:
            creationflags = (
                getattr(subprocess, "CREATE_NO_WINDOW", 0)
                | getattr(subprocess, "DETACHED_PROCESS", 0)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            )
            cmd = f'ping 127.0.0.1 -n 2 >nul & "{uninstaller_path}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
            subprocess.Popen(["cmd", "/c", cmd], creationflags=creationflags)
            self.destroy()
            sys.exit(0)
        except Exception as e:
            messagebox.showerror(
                "Errore Disinstallazione",
                f"Impossibile avviare la disinstallazione:\n{e}",
            )

    # --- Logica Logo ---
    def _load_preloaded_logo(self):
        """Carica il logo precaricato dal file logo.png incluso nella risorsa."""
        logo_path = resource_path("logo.png")
        try:
            if os.path.exists(logo_path):
                with Image.open(logo_path) as img:
                    return img.convert("RGBA")
        except Exception:
            messagebox.showwarning(
                "Attenzione Logo",
                "Errore nel caricamento del logo del Comune di Salò.",
            )
        return None

    def get_current_logo(self):
        """Restituisce l'oggetto PIL Image del logo attualmente selezionato."""
        source = self.logo_source_var.get()
        if source == "preloaded" and self.preloaded_logo:
            return self.preloaded_logo
        if source == "upload" and self.logo_image:
            return self.logo_image
        return None

    def load_logo(self):
        """Apre la finestra di dialogo per il caricamento del logo utente."""
        file_path = filedialog.askopenfilename(
            title="Seleziona logo",
            filetypes=[("Immagini", "*.png *.jpg *.jpeg")],
        )
        if file_path:
            try:
                self.logo_image = Image.open(file_path).convert("RGBA")
                self.logo_filename = os.path.basename(file_path)
                self.logo_label.configure(text=f"Upload: {self.logo_filename} ✓")
                self.logo_source_var.set("upload")
                self.mark_dirty()
            except Exception as e:
                messagebox.showerror("Errore", f"Impossibile caricare l'immagine:\n{str(e)}")
                self.logo_image = None
                self.logo_filename = None
                self.logo_source_var.set("none")
                self.update_logo_ui_on_selection()

    def update_logo_ui_on_selection(self, *args, initial_setup=False):
        """Aggiorna lo stato dei pulsanti e delle label in base alla selezione del logo."""
        source = self.logo_source_var.get()

        self.btn_browse.configure(state=ctk.NORMAL if source == "upload" else ctk.DISABLED)

        if source == "none":
            self.logo_label.configure(text="Nessun logo selezionato.")
        elif source == "preloaded":
            if self.preloaded_logo:
                self.logo_label.configure(text="Logo del Comune di Salò ✓")
            else:
                self.logo_label.configure(text="Nessun logo precaricato trovato.")
        elif source == "upload":
            if self.logo_image and self.logo_filename:
                self.logo_label.configure(text=f"Upload: {self.logo_filename} ✓")
            else:
                self.logo_label.configure(text="Nessun file caricato. Clicca 'Sfoglia'.")

        # Chiama mark_dirty solo se NON è la configurazione iniziale E la prima generazione è già avvenuta.
        if self.has_generated_once and not initial_setup:
            self.mark_dirty()

    # ------------------------------------------------
    # 🎨 SETUP INTERFACCIA UTENTE
    # ------------------------------------------------

    def _setup_ui(self):
        """Definisce il layout principale e chiama le sezioni."""
        self.top_bar = ctk.CTkFrame(self, fg_color="transparent")
        self.top_bar.pack(fill="x", padx=20, pady=(12, 0))

        self.btn_menu = ctk.CTkButton(
            self.top_bar,
            text="☰ Menu",
            width=95,
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._toggle_menu,
        )
        self.btn_menu.pack(side="right")

        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=20, pady=(8, 20))

        self.main_container.grid_columnconfigure(0, weight=0)
        self.main_container.grid_columnconfigure(1, weight=6)
        self.main_container.grid_rowconfigure(0, weight=1)

        self.controls_frame = ctk.CTkFrame(self.main_container, corner_radius=10)
        self.controls_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.controls_frame.grid_rowconfigure(0, weight=1)
        self.controls_frame.grid_rowconfigure(1, weight=0)

        self.controls_inner_frame = ctk.CTkFrame(self.controls_frame, fg_color="transparent")
        self.controls_inner_frame.grid(row=0, column=0, sticky="new", padx=10, pady=(10, 10))
        self.controls_inner_frame.grid_columnconfigure(0, weight=1)
        self.control_row_counter = 0

        self._create_url_section(self.controls_inner_frame)
        self._create_logo_section(self.controls_inner_frame)

        size_compacter = ctk.CTkFrame(self.controls_inner_frame, fg_color="transparent")
        size_compacter.grid(row=self.control_row_counter, column=0, sticky="ew", padx=10, pady=10)
        self.control_row_counter += 1

        self._create_qr_size_section(size_compacter)
        self._create_logo_size_section(size_compacter)

        self.btn_generate = ctk.CTkButton(
            self.controls_frame,
            text="GENERA QRCODE",
            command=self.generate_qr,
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.btn_generate.grid(row=1, column=0, pady=(10, 20), padx=20, sticky="sEW")

        self.preview_download_frame = ctk.CTkFrame(self.main_container, corner_radius=10)
        self.preview_download_frame.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        self.preview_download_frame.grid_rowconfigure(0, weight=1)
        self.preview_download_frame.grid_rowconfigure(1, weight=0)
        self.preview_download_frame.grid_columnconfigure(0, weight=1)

        self._create_preview_section(self.preview_download_frame)
        self._create_download_section(self.preview_download_frame)

    def _create_url_section(self, master):
        url_frame = ctk.CTkFrame(master, fg_color="transparent")
        url_frame.grid(row=self.control_row_counter, column=0, sticky="ew", padx=10, pady=(10, 15))
        self.control_row_counter += 1

        ctk.CTkLabel(
            url_frame, text="Inserisci il link:", font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        self.url_var = ctk.StringVar(value="")
        url_entry = ctk.CTkEntry(url_frame, textvariable=self.url_var, font=ctk.CTkFont(size=12))
        url_entry.pack(fill="x")

        self.url_var.trace_add("write", self.mark_dirty)

    def _create_logo_section(self, master):
        logo_frame = ctk.CTkFrame(master, border_width=1, corner_radius=10)
        logo_frame.grid(row=self.control_row_counter, column=0, sticky="ew", padx=10, pady=(10, 15))
        self.control_row_counter += 1

        ctk.CTkLabel(
            logo_frame, text="Opzioni Logo:", font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=15, pady=(10, 5))

        ctk.CTkRadioButton(
            logo_frame,
            text="Nessun logo",
            variable=self.logo_source_var,
            value="none",
            command=self.update_logo_ui_on_selection,
        ).pack(anchor="w", padx=25, pady=3)

        ctk.CTkRadioButton(
            logo_frame,
            text="Logo del Comune di Salò",
            variable=self.logo_source_var,
            value="preloaded",
            command=self.update_logo_ui_on_selection,
            state=ctk.NORMAL if self.preloaded_logo else ctk.DISABLED,
        ).pack(anchor="w", padx=25, pady=3)

        upload_frame = ctk.CTkFrame(logo_frame, fg_color="transparent")
        upload_frame.pack(fill="x", padx=25, pady=3)

        ctk.CTkRadioButton(
            upload_frame,
            text="Carica altro logo",
            variable=self.logo_source_var,
            value="upload",
            command=self.update_logo_ui_on_selection,
        ).pack(side="left")

        self.btn_browse = ctk.CTkButton(
            upload_frame, text="Sfoglia", width=100, command=self.load_logo
        )
        self.btn_browse.pack(side="left", padx=10)

        self.logo_label = ctk.CTkLabel(
            logo_frame, text="", font=ctk.CTkFont(size=11), text_color="gray50"
        )
        self.logo_label.pack(anchor="w", padx=25, pady=(5, 10))

    def _create_qr_size_section(self, master):
        qr_size_frame = ctk.CTkFrame(master, fg_color="transparent")
        qr_size_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        ctk.CTkLabel(
            qr_size_frame, text="Dimensione QRCode:", font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        qr_size_inner = ctk.CTkFrame(qr_size_frame, fg_color="transparent")
        qr_size_inner.pack(fill="x")
        self.qr_size_var = ctk.IntVar(value=500)
        ctk.CTkSlider(
            qr_size_inner,
            from_=300,
            to=1000,
            variable=self.qr_size_var,
            width=150,
            command=lambda e: self.mark_dirty(),
        ).pack(side="left", padx=(0, 15))
        self.qr_size_label = ctk.CTkLabel(
            qr_size_inner, text="500 px", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.qr_size_label.pack(side="left")
        self.qr_size_var.trace_add("write", self._update_qr_size_label)

    def _create_logo_size_section(self, master):
        logo_size_frame = ctk.CTkFrame(master, fg_color="transparent")
        logo_size_frame.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        master.grid_columnconfigure(0, weight=1)
        master.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(
            logo_size_frame, text="Dimensione Logo:", font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(5, 5))
        size_inner = ctk.CTkFrame(logo_size_frame, fg_color="transparent")
        size_inner.pack(fill="x")
        self.logo_size_var = ctk.IntVar(value=100)
        ctk.CTkSlider(
            size_inner,
            from_=30,
            to=250,
            variable=self.logo_size_var,
            width=150,
            command=lambda e: self.mark_dirty(),
        ).pack(side="left", padx=(0, 15))
        self.logo_size_label = ctk.CTkLabel(
            size_inner, text="100 px", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.logo_size_label.pack(side="left")
        self.logo_size_var.trace_add("write", self._update_logo_size_label)

    def _create_preview_section(self, master):
        self.preview_container = ctk.CTkFrame(master, border_width=1, corner_radius=10)
        self.preview_container.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 5))

        self.preview_container.grid_rowconfigure(1, weight=1)
        self.preview_container.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.preview_container, text="Anteprima", font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, pady=(10, 5))

        self.image_wrapper = ctk.CTkFrame(self.preview_container, fg_color="transparent")
        self.image_wrapper.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        self.preview_label = ctk.CTkLabel(
            self.image_wrapper,
            text="Clicca su 'GENERA QRCODE'",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="gray60",
        )
        self.preview_label.pack(expand=True, fill="both")

        self.image_wrapper.bind("<Configure>", self.resize_preview)

    def _create_download_section(self, master):
        download_frame = ctk.CTkFrame(master, border_width=1, corner_radius=10)
        download_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(5, 10))

        ctk.CTkLabel(
            download_frame, text="Download", font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(10, 5))

        self.btn_save = ctk.CTkButton(
            download_frame,
            text="⬇️ Salva QRCode (.png)",
            command=self.save_qr,
            state=ctk.DISABLED,
        )
        self.btn_save.pack(pady=(5, 10), padx=20)

    # --- Gestione Stato e Preview ---
    def mark_dirty(self, *args):
        """Marca l'interfaccia come 'sporca' se i parametri sono cambiati dopo la prima generazione."""
        if self.has_generated_once and not self.ui_dirty:
            self.btn_generate.configure(
                text="RIAGGIORNA ANTEPRIMA", fg_color="darkred", hover_color="#800000"
            )
            self.ui_dirty = True
        elif self.ui_dirty and self.has_generated_once:
            self.btn_generate.configure(
                text="RIAGGIORNA ANTEPRIMA", fg_color="darkred", hover_color="#800000"
            )

    def _update_qr_size_label(self, *args):
        """Aggiorna la label per la dimensione QR."""
        value = int(self.qr_size_var.get())
        self.qr_size_label.configure(text=f"{value} px")
        self.mark_dirty()

    def _update_logo_size_label(self, *args):
        """Aggiorna la label per la dimensione logo."""
        value = int(self.logo_size_var.get())
        self.logo_size_label.configure(text=f"{value} px")
        self.mark_dirty()

    def resize_preview(self, event=None):
        """Ricalcola e ridimensiona l'immagine di anteprima per adattarsi al contenitore."""
        if self.generated_qr_img is None:
            self.preview_label.configure(text="Clicca su 'GENERA QRCODE'", image=None)
            return

        current_width = self.image_wrapper.winfo_width()
        current_height = self.image_wrapper.winfo_height()

        if current_width < 100 or current_height < 100:
            return

        preview_dim_max = min(current_width, current_height)
        preview_size = int(preview_dim_max * 0.85)

        if preview_size < 1:
            return

        try:
            qr_preview_pil = self.generated_qr_img.resize(
                (preview_size, preview_size), Image.Resampling.LANCZOS
            )

            self.qr_ctk_image = ctk.CTkImage(
                light_image=qr_preview_pil,
                dark_image=qr_preview_pil,
                size=(preview_size, preview_size),
            )

            self.preview_label.configure(image=self.qr_ctk_image, text="")
            self.preview_label.image = self.qr_ctk_image

        except Exception as e:
            print(f"Errore durante il resize dell'anteprima: {e}")
            self.preview_label.configure(text="Errore nel caricamento dell'anteprima.")

    # ------------------------------------------------
    # 💡 LOGICA GENERAZIONE QR CODE
    # ------------------------------------------------

    def generate_qr(self):
        """Genera il QR code, inserisce il logo e aggiorna l'anteprima."""
        url = self.url_var.get().strip()

        if not url:
            messagebox.showerror(
                "Errore",
                "Inserisci un URL valido nel campo 'Inserisci il link:' prima di generare.",
            )
            return

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        original_text = self.btn_generate.cget("text")
        original_color = self.btn_generate.cget("fg_color")

        try:
            self.btn_generate.configure(state=ctk.DISABLED)

            size = self.qr_size_var.get()
            data_to_encode = url

            # --- [LOGICA DI GENERAZIONE QR CODE] ---
            qr = qrcode.QRCode(
                version=None,
                error_correction=qrcode.constants.ERROR_CORRECT_H,
                box_size=10,
                border=4,
            )

            try:
                qr.add_data(data_to_encode)
            except qrcode.exceptions.DataOverflowError:
                messagebox.showerror(
                    "Errore Dati",
                    "Il link è troppo lungo per essere codificato con il livello di correzione (H) "
                    "necessario per il logo. Riduci la lunghezza del link o usa un URL abbreviato.",
                )
                self.btn_generate.configure(
                    text=original_text, fg_color=original_color, state=ctk.NORMAL
                )
                return

            qr.make(fit=True)

            qr_img = qr.make_image(fill_color=(0, 0, 0), back_color=(255, 255, 255)).convert("RGBA")
            qr_img = qr_img.resize((size, size), Image.Resampling.NEAREST)

            logo_img = self.get_current_logo()
            if logo_img:
                self._insert_logo(qr_img, logo_img, size)

            self.generated_qr_img = qr_img
            self.update_idletasks()
            self.resize_preview()

            # --- GESTIONE SUCCESSO (STATO FINALE) ---
            self.btn_save.configure(state=ctk.NORMAL)
            self.ui_dirty = False
            self.has_generated_once = True

            # Imposta il pulsante su "QRCODE GENERATO" (Blu) senza timer
            self.btn_generate.configure(
                text="✅ QRCODE GENERATO",
                fg_color="#3B8ED4",
                hover_color="#36719F",
                state=ctk.NORMAL,
            )

            return

        except Exception as e:
            # --- GESTIONE ERRORE GENERICO ---
            messagebox.showerror(
                "Errore Generazione Grave",
                f"Errore imprevisto durante la creazione del QR Code.\nErrore: {type(e).__name__}: {str(e)}",
            )
            self.btn_generate.configure(
                text=original_text, fg_color=original_color, state=ctk.NORMAL
            )
            return

    def _insert_logo(self, qr_img, logo_img, qr_size):
        """Inserisce un'immagine del logo centrata all'interno del QR code, con un effetto arrotondato."""
        logo_size = self.logo_size_var.get()
        logo_resized = logo_img.resize((logo_size, logo_size), Image.Resampling.LANCZOS)

        margin_factor = 0.02
        margin = int(qr_size * margin_factor)

        final_logo_size = logo_size + (margin * 2)

        logo_with_margin = Image.new("RGBA", (final_logo_size, final_logo_size), (255, 255, 255, 255))
        logo_with_margin.paste(logo_resized, (margin, margin), logo_resized)

        mask = Image.new("L", (final_logo_size, final_logo_size), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse([0, 0, final_logo_size, final_logo_size], fill=255)

        pos = ((qr_size - final_logo_size) // 2, (qr_size - final_logo_size) // 2)

        qr_img.paste(logo_with_margin, pos, mask)

    def save_qr(self):
        """Salva il QR code generato nel file system."""
        if not self.generated_qr_img:
            messagebox.showwarning("Attenzione", "Genera prima un QR!")
            return

        initial_file = f"QR_{self.qr_size_var.get()}px.png"

        save_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
            initialfile=initial_file,
        )
        if save_path:
            try:
                self.generated_qr_img.save(save_path, "PNG", optimize=True)
                messagebox.showinfo("Successo", f"QR salvato:\n{os.path.basename(save_path)}")
            except Exception as e:
                messagebox.showerror("Errore", f"Salvataggio fallito:\n{str(e)}")


# ------------------------------------------------
# 🏁 AVVIO APPLICAZIONE
# ------------------------------------------------

if __name__ == "__main__":
    app = QRGenerator()
    app.mainloop()
