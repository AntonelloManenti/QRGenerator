import sys
import os
import logging
import threading
import tempfile
import subprocess
import customtkinter as ctk
from tkinter import messagebox, filedialog
import qrcode
from PIL import Image, ImageDraw
import requests
from packaging.version import Version, InvalidVersion


# ================================================
# ⚙️ CONFIGURAZIONE APPLICAZIONE E AUTO-UPDATE
# ================================================

# **IMPORTANTE: Incrementa questa versione (es. "1.0.1") prima di fare push su main
# per far generare automaticamente il nuovo setup e la release su GitHub.**
APP_NAME = "QRGenerator"
APP_VERSION = "1.0.0"

GITHUB_REPO = "AntonelloManenti/QRGenerator"
GITHUB_LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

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


def fetch_latest_release():
    """Controlla l'ultima release su GitHub e restituisce (version_str, download_url, asset_name) o None."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{APP_NAME}/{APP_VERSION}",
    }
    response = requests.get(GITHUB_LATEST_RELEASE_API, headers=headers, timeout=6)
    if response.status_code != 200:
        return None

    data = response.json()
    tag_name = (data.get("tag_name") or "").strip()
    remote_version_str = tag_name.lstrip("vV")
    if not remote_version_str:
        return None

    try:
        if Version(remote_version_str) <= Version(APP_VERSION):
            return None
    except InvalidVersion:
        return None

    assets = data.get("assets") or []
    setup_asset = None
    for asset in assets:
        name = (asset.get("name") or "").lower()
        if name.endswith(".exe") and "setup" in name:
            setup_asset = asset
            break
    if setup_asset is None:
        for asset in assets:
            name = (asset.get("name") or "").lower()
            if name.endswith(".exe"):
                setup_asset = asset
                break

    if not setup_asset or not setup_asset.get("browser_download_url"):
        return None

    return remote_version_str, setup_asset["browser_download_url"], setup_asset["name"]


# ------------------------------------------------
# 🖼️ CLASSE PRINCIPALE GENERATORE QR
# ------------------------------------------------


class QRGenerator(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Impostazione Icona Finestra e Taskbar ---
        try:
            # Questa linea imposta l'icona nella barra del titolo e taskbar su Windows
            self.iconbitmap(resource_path("icona.ico"))
        except Exception:
            pass  # Ignora se l'OS non supporta .iconbitmap() o l'icona non è trovata

        # --- Configurazione Base ---
        self.title(f"QR Generator - Comune di Salò (v{APP_VERSION})")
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

        # --- Setup UI ---
        self._setup_ui()
        self.update_logo_ui_on_selection(initial_setup=True)  # Imposta l'UI senza marcare dirty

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
                remote_version, download_url, asset_name = release
                self.after(0, self._prompt_update, remote_version, download_url, asset_name)
        except Exception as e:
            log.warning(f"Controllo aggiornamenti non riuscito: {e}")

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
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=20, pady=20)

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
