import customtkinter as ctk
import subprocess
import threading
import serial.tools.list_ports
import requests
import hashlib
from datetime import datetime, timedelta
from tkinter import messagebox, filedialog
import time
import os
import sys

CURRENT_VERSION = "11.0"

# Firebase Realtime Database URL
FB_HOST = "proservicetool-default-rtdb" + ".firebaseio" + ".com"
FIREBASE_URL = f"https://{FB_HOST}"

# Admin Credentials
ADMIN_USER = "admin"
ADMIN_PASS = "12345"

# Direct Cloud Driver URLs
USBDK_URL = "https://github.com"
QUALCOMM_URL = "https://github.com"
MTK_CAB_URL = (
    "https://windowsupdate.com"
    "driver/drvs/2021/02/20410955_4518426f000018a8981131b467576e0470b150e5.cab"
)

# SUnlocker Logo Theme Colors
BG_DARK = "#060B14"
CARD_DARK = "#0D1626"
SIDEBAR_DARK = "#09101D"
CYAN_PRIMARY = "#0096C7"
CYAN_HOVER = "#00B4D8"
CYAN_GLOW = "#48CAE4"
SILVER_TEXT = "#E2E8F0"

# Built-in Test Point & Boot Key Database
TESTPOINT_DB = {
    "Redmi Note 7 / 7S (Lavender) - Qualcomm 9008": (
        "Chipset: Qualcomm Snapdragon 660\n"
        "Mode: Qualcomm HS-USB QDLoader 9008 (EDL)\n"
        "Steps:\n"
        "1. Power off phone & disconnect battery flex.\n"
        "2. Locate the 2 gold dots right next to the Battery Connector & Fingerprint flex.\n"
        "3. Short both gold dots with tweezers and plug USB cable.\n"
        "4. Check Status Bar for 'Qualcomm HS-USB QDLoader 9008'."
    ),
    "Redmi Note 8 / 8T (Ginkgo) - Qualcomm 9008": (
        "Chipset: Qualcomm Snapdragon 665\n"
        "Mode: Qualcomm HS-USB QDLoader 9008 (EDL)\n"
        "Steps:\n"
        "1. Disconnect battery connector.\n"
        "2. Short the 2 test points located just above the battery connector on the mainboard.\n"
        "3. Insert USB cable while holding tweezers."
    ),
    "Redmi 9 / Note 9 (Lancelot / Merlin) - MTK BROM": (
        "Chipset: MediaTek Helio G80 / G85\n"
        "Mode: MediaTek USB Port (BROM)\n"
        "Steps:\n"
        "1. No back cover opening required!\n"
        "2. Power off phone completely.\n"
        "3. Hold Volume Up + Volume Down together and insert USB cable.\n"
        "4. Click 'MTK Read Info' or 'MTK Erase FRP' first, then connect."
    ),
    "Oppo / Realme (MTK Models - A12, A15, A5s, C11, C21)": (
        "Chipset: MediaTek Helio P35 / G35\n"
        "Mode: MediaTek BROM / Preloader\n"
        "Steps:\n"
        "1. Switch off phone completely (wait 10 seconds).\n"
        "2. Start the operation in SUnlocker first.\n"
        "3. Hold Volume Up + Volume Down and plug USB cable."
    ),
    "Vivo (MTK Models - Y12, Y15, Y17, Y19, Y20G, Y21)": (
        "Chipset: MediaTek Helio P22 / P35 / G80\n"
        "Mode: MediaTek BROM\n"
        "Steps:\n"
        "1. Power off phone completely.\n"
        "2. Click 'Vivo MTK Erase FRP' or 'Format Userdata' in SUnlocker.\n"
        "3. Hold Volume Up + Volume Down (or Vol Down only on newer security) and connect USB."
    ),
    "Vivo (Qualcomm Models - Y20, Y11, Y91, V15 Pro)": (
        "Chipset: Qualcomm Snapdragon\n"
        "Mode: Qualcomm 9008 (EDL)\n"
        "Steps:\n"
        "1. Open back panel and disconnect battery.\n"
        "2. Short the 2 EDL points near the charging flex / battery connector.\n"
        "3. Plug USB cable to detect Qualcomm 9008 COM port."
    ),
    "Huawei Y9 2019 / Y9a / Honor (Kirin / MTK)": (
        "Chipset: Kirin 710 / MediaTek\n"
        "Fastboot Mode: Hold Volume Down + Plug USB cable (while powered off).\n"
        "Recovery / eRecovery: Hold Volume Up + Power button.\n"
        "Huawei USB COM 1.0 (Test Point): Short TP point near shield to Ground (GND) and connect USB."
    )
}

def get_base_path():
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        internal_dir = os.path.join(exe_dir, "_internal")
        if os.path.exists(os.path.join(internal_dir, "tools")):
            return internal_dir
        if os.path.exists(r"G:\MyUnlockTool\tools"):
            return r"G:\MyUnlockTool"
        return exe_dir
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_path()
ADB_PATH = os.path.join(BASE_DIR, "tools", "platform-tools", "adb.exe")
FASTBOOT_PATH = os.path.join(BASE_DIR, "tools", "platform-tools", "fastboot.exe")
MTK_PATH = os.path.join(BASE_DIR, "tools", "mtkclient", "mtk.py")
EDL_PATH = os.path.join(BASE_DIR, "tools", "edl", "edl.py")
DRIVERS_DIR = os.path.join(BASE_DIR, "drivers")
PINOUTS_DIR = os.path.join(BASE_DIR, "pinouts")
RECOVERY_DIR = os.path.join(BASE_DIR, "Recovered_Data")

def get_hwid():
    try:
        cmd = "wmic csproduct get uuid"
        lines = subprocess.check_output(
            cmd, shell=True, creationflags=subprocess.CREATE_NO_WINDOW, text=True
        ).splitlines()
        for line in lines:
            val = line.strip()
            if val and val.upper() != "UUID" and "FFFF" not in val:
                return hashlib.sha256(val.encode()).hexdigest()[:16].upper()
    except Exception:
        pass
    pc_info = (
        os.environ.get("COMPUTERNAME", "PC")
        + os.environ.get("USERNAME", "USER")
        + os.environ.get("PROCESSOR_IDENTIFIER", "CPU")
    )
    return hashlib.sha256(pc_info.encode()).hexdigest()[:16].upper()

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class SUnlockerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"SUnlocker v{CURRENT_VERSION} - Authentication")
        self.geometry("460x480")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)
        self.current_process = None
        self.stop_scan_flag = False
        self.logged_user = ""
        self.user_expiry = "Permanent"
        self.is_admin = False
        self.pc_hwid = get_hwid()

        icon_path = os.path.join(BASE_DIR, "app.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        self.build_auth_ui()

    def build_auth_ui(self):
        self.auth_frame = ctk.CTkFrame(
            self, fg_color=CARD_DARK, border_width=2, border_color=CYAN_PRIMARY, corner_radius=15
        )
        self.auth_frame.pack(fill="both", expand=True, padx=20, pady=(20, 8))

        title_row = ctk.CTkFrame(self.auth_frame, fg_color="transparent")
        title_row.pack(pady=(15, 2))
        ctk.CTkLabel(
            title_row, text="S", font=ctk.CTkFont(size=28, weight="bold"), text_color=CYAN_GLOW
        ).pack(side="left")
        ctk.CTkLabel(
            title_row, text="Unlocker", font=ctk.CTkFont(size=28, weight="bold"), text_color="white"
        ).pack(side="left")

        ctk.CTkLabel(
            self.auth_frame,
            text=f"PC HWID: {self.pc_hwid}",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=CYAN_GLOW,
        ).pack(pady=(0, 8))

        self.tabview = ctk.CTkTabview(
            self.auth_frame,
            width=390,
            height=275,
            fg_color=BG_DARK,
            segmented_button_fg_color=SIDEBAR_DARK,
            segmented_button_selected_color=CYAN_PRIMARY,
            segmented_button_selected_hover_color=CYAN_HOVER,
        )
        self.tabview.pack(padx=12, pady=5)
        self.tabview.add("User Login")
        self.tabview.add("Request Access")

        login_tab = self.tabview.tab("User Login")
        self.login_user_entry = ctk.CTkEntry(
            login_tab, placeholder_text="Enter Username", width=280, height=38, border_color=CYAN_PRIMARY
        )
        self.login_user_entry.pack(pady=(20, 8))

        self.login_pass_entry = ctk.CTkEntry(
            login_tab, placeholder_text="Enter Password", show="*", width=280, height=38, border_color=CYAN_PRIMARY
        )
        self.login_pass_entry.pack(pady=8)

        self.login_msg = ctk.CTkLabel(login_tab, text="", text_color="#FF5252", font=ctk.CTkFont(size=12))
        self.login_msg.pack(pady=4)

        self.login_btn = ctk.CTkButton(
            login_tab,
            text="LOGIN TO SUNLOCKER",
            width=280,
            height=40,
            fg_color=CYAN_PRIMARY,
            hover_color=CYAN_HOVER,
            font=ctk.CTkFont(weight="bold"),
            command=self.start_login,
        )
        self.login_btn.pack(pady=8)

        req_tab = self.tabview.tab("Request Access")
        self.req_user_entry = ctk.CTkEntry(
            req_tab,
            placeholder_text="Create Username (e.g. ravi_mobile)",
            width=280,
            height=38,
            border_color=CYAN_PRIMARY,
        )
        self.req_user_entry.pack(pady=(16, 8))

        self.req_pass_entry = ctk.CTkEntry(
            req_tab, placeholder_text="Create Password", width=280, height=38, border_color=CYAN_PRIMARY
        )
        self.req_pass_entry.pack(pady=8)

        self.req_msg = ctk.CTkLabel(
            req_tab,
            text="Admin will set your license duration after approval.",
            text_color="#94A3B8",
            font=ctk.CTkFont(size=11),
        )
        self.req_msg.pack(pady=4)

        self.req_btn = ctk.CTkButton(
            req_tab,
            text="SEND REQUEST TO ADMIN",
            width=280,
            height=40,
            fg_color="#0077B6",
            hover_color=CYAN_HOVER,
            font=ctk.CTkFont(weight="bold"),
            command=self.start_request,
        )
        self.req_btn.pack(pady=8)

        self.auth_footer = ctk.CTkLabel(
            self, text="Developer by Sajith", font=ctk.CTkFont(size=12, weight="bold"), text_color=CYAN_GLOW
        )
        self.auth_footer.pack(pady=(0, 8))

    def start_request(self):
        uname = self.req_user_entry.get().strip().lower()
        pwd = self.req_pass_entry.get().strip()
        if not uname or not pwd:
            self.req_msg.configure(text="Please enter Username & Password!", text_color="#FF5252")
            return
        if any(c in uname for c in [".", "#", "$", "[", "]", "/"]):
            self.req_msg.configure(text="Avoid special symbols in Username!", text_color="#FF5252")
            return
        self.req_btn.configure(state="disabled", text="Sending Request...")
        threading.Thread(target=self.send_firebase_request, args=(uname, pwd), daemon=True).start()

    def send_firebase_request(self, uname, pwd):
        try:
            check_user = requests.get(f"{FIREBASE_URL}/users/{uname}.json", timeout=8).json()
            if check_user is not None:
                self.after(0, lambda: self.req_done("Username already registered! Try Login.", "#FF5252"))
                return

            payload = {
                "password": pwd,
                "hwid": self.pc_hwid,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "status": "pending",
            }
            res = requests.put(f"{FIREBASE_URL}/requests/{uname}.json", json=payload, timeout=8)
            if res.status_code == 200:
                self.after(0, lambda: self.req_done("Request Sent! Wait for Admin Approval.", "#2ECC71"))
            else:
                self.after(0, lambda: self.req_done("Server Error! Try again.", "#FF5252"))
        except Exception:
            self.after(0, lambda: self.req_done("No Internet Connection!", "#FF5252"))

    def req_done(self, msg, color):
        self.req_msg.configure(text=msg, text_color=color)
        self.req_btn.configure(state="normal", text="SEND REQUEST TO ADMIN")

    def start_login(self):
        uname = self.login_user_entry.get().strip().lower()
        pwd = self.login_pass_entry.get().strip()
        if not uname or not pwd:
            self.login_msg.configure(text="Enter Username & Password!", text_color="#FF5252")
            return

        if uname == ADMIN_USER and pwd == ADMIN_PASS:
            self.logged_user = "ADMIN"
            self.user_expiry = "Permanent"
            self.is_admin = True
            self.launch_main_app()
            return

        self.login_btn.configure(state="disabled", text="Verifying...")
        threading.Thread(target=self.verify_user_login, args=(uname, pwd), daemon=True).start()

    def verify_user_login(self, uname, pwd):
        try:
            user_data = requests.get(f"{FIREBASE_URL}/users/{uname}.json", timeout=8).json()
            if user_data:
                if not user_data.get("active", True):
                    self.after(0, lambda: self.login_failed("Account Blocked by Admin!"))
                    return
                if user_data.get("password") != pwd:
                    self.after(0, lambda: self.login_failed("Incorrect Password!"))
                    return
                if user_data.get("hwid") != self.pc_hwid:
                    self.after(0, lambda: self.login_failed("HWID Mismatch! Registered to another PC."))
                    return

                expiry = user_data.get("expiry", "Permanent").replace("/", "-")
                if expiry and expiry.lower() != "permanent":
                    try:
                        exp_date = datetime.strptime(expiry, "%Y-%m-%d").date()
                        if datetime.now().date() > exp_date:
                            self.after(0, lambda: self.login_failed(f"License Expired on {expiry}! Contact Admin."))
                            return
                    except Exception:
                        pass

                self.logged_user = uname
                self.user_expiry = expiry if expiry else "Permanent"
                self.is_admin = False
                self.after(0, self.launch_main_app)
                return

            req_data = requests.get(f"{FIREBASE_URL}/requests/{uname}.json", timeout=8).json()
            if req_data:
                self.after(0, lambda: self.login_failed("Approval Pending! Contact Admin."))
            else:
                self.after(0, lambda: self.login_failed("User not found! Click 'Request Access'."))
        except Exception:
            self.after(0, lambda: self.login_failed("No Internet Connection!"))

    def login_failed(self, msg):
        self.login_msg.configure(text=msg, text_color="#FF5252")
        self.login_btn.configure(state="normal", text="LOGIN TO SUNLOCKER")

    def launch_main_app(self):
        self.auth_frame.destroy()
        self.auth_footer.destroy()
        self.title(f"SUnlocker v{CURRENT_VERSION} | User: {self.logged_user} | License: {self.user_expiry}")
        self.geometry("1130x725")
        self.resizable(True, True)

        self.footer_bar = ctk.CTkFrame(self, height=28, fg_color=SIDEBAR_DARK, corner_radius=0)
        self.footer_bar.pack(side="bottom", fill="x")
        ctk.CTkLabel(
            self.footer_bar, text="Developer by Sajith", font=ctk.CTkFont(size=12, weight="bold"), text_color=CYAN_GLOW
        ).pack(side="right", padx=20, pady=3)
        ctk.CTkLabel(
            self.footer_bar, text=f"SUnlocker Official v{CURRENT_VERSION}", font=ctk.CTkFont(size=11), text_color="#64748B"
        ).pack(side="left", padx=20, pady=3)

        self.sidebar = ctk.CTkFrame(self, width=220, fg_color=SIDEBAR_DARK, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        brand_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_box.pack(pady=(12, 2))
        ctk.CTkLabel(
            brand_box, text="S", font=ctk.CTkFont(size=24, weight="bold"), text_color=CYAN_GLOW
        ).pack(side="left")
        ctk.CTkLabel(
            brand_box, text="Unlocker", font=ctk.CTkFont(size=24, weight="bold"), text_color="white"
        ).pack(side="left")

        ctk.CTkLabel(
            self.sidebar,
            text=f"User: {self.logged_user}\nValid Till: {self.user_expiry}",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#2ECC71",
        ).pack(pady=(0, 6))

        nav_items = [
            ("ADB / App Manager", "ADB", CYAN_PRIMARY),
            ("Samsung Pro", "Samsung", CYAN_PRIMARY),
            ("Xiaomi / Redmi", "Xiaomi", CYAN_PRIMARY),
            ("Oppo / Vivo / Huawei", "OVH", CYAN_PRIMARY),
            ("MediaTek (MTK)", "MTK", CYAN_PRIMARY),
            ("Qualcomm (EDL)", "Qualcomm", CYAN_PRIMARY),
            ("Firmware Flasher", "Flasher", "#0077B6"),
            ("Data Recovery (NEW)", "Recovery", "#27AE60"),
            ("Test Point / Pinout", "TestPoint", "#0077B6"),
            ("Drivers & Engine", "Drivers", "#0077B6"),
        ]
        for label, tab_key, col in nav_items:
            ctk.CTkButton(
                self.sidebar,
                text=label,
                height=28,
                fg_color=col,
                hover_color=CYAN_HOVER,
                command=lambda t=tab_key: self.select_tab(t),
            ).pack(pady=2, padx=14, fill="x")

        if self.is_admin:
            ctk.CTkButton(
                self.sidebar,
                text="ADMIN CONTROL PANEL",
                height=28,
                fg_color="#D90429",
                hover_color="#EF233C",
                font=ctk.CTkFont(weight="bold"),
                command=self.open_admin_panel,
            ).pack(pady=(6, 2), padx=14, fill="x")

        ctk.CTkLabel(
            self.sidebar, text="Utilities & Reports", font=ctk.CTkFont(size=11, weight="bold"), text_color="#64748B"
        ).pack(pady=(6, 2))
        ctk.CTkButton(
            self.sidebar, text="Device Manager", height=26, fg_color="#1E293B", hover_color="#334155", command=self.open_devmgmt
        ).pack(pady=2, padx=14, fill="x")
        ctk.CTkButton(
            self.sidebar, text="Export Log Report", height=26, fg_color="#0077B6", hover_color=CYAN_HOVER, command=self.save_log
        ).pack(pady=2, padx=14, fill="x")

        self.main_frame = ctk.CTkFrame(self, fg_color=BG_DARK)
        self.main_frame.pack(side="right", fill="both", expand=True, padx=10, pady=8)

        self.status_bar = ctk.CTkFrame(
            self.main_frame, height=40, fg_color=CARD_DARK, border_width=1, border_color=CYAN_PRIMARY
        )
        self.status_bar.pack(fill="x", padx=10, pady=(4, 5))

        self.status_label = ctk.CTkLabel(
            self.status_bar,
            text="Scanning for USB Devices & COM Ports...",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#F39C12",
        )
        self.status_label.pack(side="left", padx=15, pady=7)

        ctk.CTkLabel(
            self.status_bar,
            text="SUnlocker Cloud: Online",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=CYAN_GLOW,
        ).pack(side="right", padx=15, pady=7)

        self.middle_container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.middle_container.pack(fill="x", padx=10, pady=4)

        self.action_frame = ctk.CTkFrame(
            self.middle_container, fg_color=CARD_DARK, border_width=1, border_color="#1E293B"
        )
        self.action_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.info_card = ctk.CTkFrame(
            self.middle_container, width=285, fg_color=CARD_DARK, border_width=1, border_color=CYAN_PRIMARY
        )
        self.info_card.pack(side="right", fill="y")
        self.info_card.pack_propagate(False)

        ctk.CTkLabel(
            self.info_card,
            text="AUTO DEVICE INFO (ADB / FB)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=CYAN_GLOW,
        ).pack(pady=(8, 4))

        self.info_labels = {}
        for field in ["Mode", "Product", "Bootloader", "Android/Anti", "Serial", "Battery"]:
            row = ctk.CTkFrame(self.info_card, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=2)
            ctk.CTkLabel(
                row,
                text=f"{field}:",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#94A3B8",
                width=85,
                anchor="w",
            ).pack(side="left")
            val_lbl = ctk.CTkLabel(row, text="---", font=ctk.CTkFont(size=11), text_color="white", anchor="w")
            val_lbl.pack(side="left", fill="x", expand=True)
            self.info_labels[field] = val_lbl

        ctk.CTkButton(
            self.info_card,
            text="Read Phone Info (Auto Mode)",
            height=30,
            fg_color=CYAN_PRIMARY,
            hover_color=CYAN_HOVER,
            command=self.read_full_phone_info,
        ).pack(pady=(8, 8), padx=15, fill="x")

        self.progress = ctk.CTkProgressBar(self.main_frame, mode="indeterminate", height=8, progress_color=CYAN_GLOW)
        self.progress.pack(fill="x", padx=10, pady=(4, 4))
        self.progress.set(0)

        self.log_header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.log_header.pack(fill="x", padx=10, pady=(2, 0))
        ctk.CTkLabel(
            self.log_header,
            text="Operation Console & Recovery Monitor:",
            font=ctk.CTkFont(weight="bold"),
            text_color=SILVER_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            self.log_header, text="Clear Log", width=80, height=26, fg_color="#334155", command=self.clear_log
        ).pack(side="right", padx=(5, 0))
        ctk.CTkButton(
            self.log_header,
            text="STOP PROCESS",
            width=110,
            height=26,
            fg_color="#D90429",
            hover_color="#EF233C",
            command=self.stop_process,
        ).pack(side="right")

        self.log_box = ctk.CTkTextbox(
            self.main_frame, fg_color=CARD_DARK, border_width=1, border_color="#1E293B", text_color=SILVER_TEXT
        )
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(4, 4))
        self.log(f"Welcome to SUnlocker v{CURRENT_VERSION} | User: {self.logged_user} | Valid Till: {self.user_expiry}\n")

        self.select_tab("ADB")
        threading.Thread(target=self.device_scanner_loop, daemon=True).start()

    # ---------------- DATA RECOVERY ENGINE ----------------
    def get_removable_drives(self):
        drives = []
        for letter in "DEFGHIJKLMNOPQRSTUVWXYZ":
            drive_path = f"{letter}:\\"
            if os.path.exists(drive_path):
                drives.append(f"{letter}:")
        return drives if drives else ["No Removable Drive"]

    def start_raw_drive_recovery(self, drive_letter):
        if "No Removable" in drive_letter:
            messagebox.showwarning("No Drive", "Please insert an SD Card or USB Pendrive first!")
            return

        if not messagebox.askyesno(
            "Confirm Deep Scan",
            f"Start Raw Sector Recovery on Drive {drive_letter}?\n\n"
            "Note: SUnlocker must be run as Administrator for Raw Drive Access.",
        ):
            return

        self.stop_scan_flag = False
        threading.Thread(target=self._raw_carving_worker, args=(drive_letter,), daemon=True).start()

    def _raw_carving_worker(self, drive_letter):
        raw_device = f"\\\\.\\{drive_letter}"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_dir = os.path.join(RECOVERY_DIR, f"Drive_{drive_letter[0]}_{timestamp}")
        os.makedirs(out_dir, exist_ok=True)

        self.progress.start()
        self.log(f"\n> Starting Raw File Carving on {drive_letter}...\n")
        self.log(f"  Output Folder: {out_dir}\n")

        try:
            with open(raw_device, "rb") as disk:
                block_size = 1024 * 1024  # 1 MB chunks
                buffer = b""
                scanned_mb = 0
                recovered_count = 0

                while not self.stop_scan_flag:
                    chunk = disk.read(block_size)
                    if not chunk:
                        break
                    buffer += chunk
                    scanned_mb += 1

                    # JPEG Carving (FF D8 FF ... FF D9)
                    while True:
                        jpg_start = buffer.find(b"\xff\xd8\xff")
                        if jpg_start == -1:
                            break
                        jpg_end = buffer.find(b"\xff\xd9", jpg_start + 3)
                        if jpg_end != -1:
                            jpg_data = buffer[jpg_start : jpg_end + 2]
                            if 5120 <= len(jpg_data) <= 15 * 1024 * 1024:
                                recovered_count += 1
                                fname = os.path.join(out_dir, f"IMG_{recovered_count:04d}.jpg")
                                with open(fname, "wb") as out_f:
                                    out_f.write(jpg_data)
                                self.log(f"  [+] Recovered Photo: IMG_{recovered_count:04d}.jpg ({len(jpg_data)//1024} KB)\n")
                            buffer = buffer[jpg_end + 2 :]
                        else:
                            if len(buffer) > 15 * 1024 * 1024:
                                buffer = buffer[jpg_start + 3 :]
                            break

                    # PNG Carving
                    while True:
                        png_start = buffer.find(b"\x89PNG\r\n\x1a\n")
                        if png_start == -1:
                            break
                        png_end = buffer.find(b"IEND\xaeB`\x82", png_start + 8)
                        if png_end != -1:
                            png_data = buffer[png_start : png_end + 8]
                            if 2048 <= len(png_data) <= 15 * 1024 * 1024:
                                recovered_count += 1
                                fname = os.path.join(out_dir, f"PNG_{recovered_count:04d}.png")
                                with open(fname, "wb") as out_f:
                                    out_f.write(png_data)
                                self.log(f"  [+] Recovered PNG: PNG_{recovered_count:04d}.png ({len(png_data)//1024} KB)\n")
                            buffer = buffer[png_end + 8 :]
                        else:
                            if len(buffer) > 15 * 1024 * 1024:
                                buffer = buffer[png_start + 8 :]
                            break

                    # PDF Carving
                    while True:
                        pdf_start = buffer.find(b"%PDF-")
                        if pdf_start == -1:
                            break
                        pdf_end = buffer.find(b"%%EOF", pdf_start + 5)
                        if pdf_end != -1:
                            pdf_data = buffer[pdf_start : pdf_end + 5]
                            if 1024 <= len(pdf_data) <= 25 * 1024 * 1024:
                                recovered_count += 1
                                fname = os.path.join(out_dir, f"DOC_{recovered_count:04d}.pdf")
                                with open(fname, "wb") as out_f:
                                    out_f.write(pdf_data)
                                self.log(f"  [+] Recovered PDF: DOC_{recovered_count:04d}.pdf ({len(pdf_data)//1024} KB)\n")
                            buffer = buffer[pdf_end + 5 :]
                        else:
                            if len(buffer) > 25 * 1024 * 1024:
                                buffer = buffer[pdf_start + 5 :]
                            break

                    if len(buffer) > 2 * 1024 * 1024 and b"\xff\xd8\xff" not in buffer and b"\x89PNG" not in buffer and b"%PDF-" not in buffer:
                        buffer = buffer[-1024:]

                    if scanned_mb % 250 == 0:
                        self.log(f"  ... Scanned {scanned_mb} MB | Recovered {recovered_count} files so far ...\n")

            self.log(f"\n> Deep Scan Finished! Total Files Recovered: {recovered_count}\n")
            os.startfile(out_dir)

        except PermissionError:
            self.log(
                "\n[!] ACCESS DENIED: Windows blocked raw drive reading.\n"
                "    -> Right-click SUnlocker.exe and select 'Run as administrator', then try again.\n"
            )
        except Exception as e:
            self.log(f"\n[!] Recovery Error: {e}\n")
        finally:
            self.progress.stop()
            self.progress.set(0)

    def adb_pull_media(self, media_type):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_dir = os.path.join(RECOVERY_DIR, f"ADB_{media_type}_{timestamp}")
        os.makedirs(dest_dir, exist_ok=True)

        if media_type == "DCIM_Photos":
            remote_path = "/sdcard/DCIM"
        elif media_type == "WhatsApp_Legacy":
            remote_path = "/sdcard/WhatsApp/Media"
        else:
            remote_path = "/sdcard/Android/media/com.whatsapp/WhatsApp/Media"

        self.log(f"\n> Extracting {media_type} from Phone to: {dest_dir}\n")
        self.run_cmd([ADB_PATH, "pull", remote_path, dest_dir])

    def dump_userdata_partition(self, mode):
        os.makedirs(RECOVERY_DIR, exist_ok=True)
        out_img = os.path.join(RECOVERY_DIR, f"userdata_dump_{datetime.now().strftime('%Y%m%d_%H%M%S')}.img")
        if messagebox.askyesno(
            "Confirm Partition Dump",
            f"Extract full Userdata partition in {mode} mode?\n\n"
            "Note: This can take 10-30 minutes depending on storage size (64GB/128GB).",
        ):
            if mode == "MTK":
                self.run_cmd(["python", MTK_PATH, "r", "userdata", out_img])
            else:
                self.run_cmd(["python", EDL_PATH, "r", "userdata", out_img])

    def open_recovery_folder(self):
        os.makedirs(RECOVERY_DIR, exist_ok=True)
        os.startfile(RECOVERY_DIR)

    # ------------------------------------------------------

    def read_full_phone_info(self):
        def task():
            self.progress.start()
            self.log("\n> Auto-Detecting Device Mode (ADB / Fastboot)...\n")

            try:
                adb_check = subprocess.check_output(
                    [ADB_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True
                )
                if "\tdevice" in adb_check:
                    self.after(0, lambda: self.info_labels["Mode"].configure(text="ADB Mode"))
                    brand = subprocess.check_output(
                        [ADB_PATH, "shell", "getprop", "ro.product.brand"],
                        creationflags=subprocess.CREATE_NO_WINDOW,
                        text=True,
                    ).strip()
                    model = subprocess.check_output(
                        [ADB_PATH, "shell", "getprop", "ro.product.model"],
                        creationflags=subprocess.CREATE_NO_WINDOW,
                        text=True,
                    ).strip()
                    android = subprocess.check_output(
                        [ADB_PATH, "shell", "getprop", "ro.build.version.release"],
                        creationflags=subprocess.CREATE_NO_WINDOW,
                        text=True,
                    ).strip()
                    serial_no = subprocess.check_output(
                        [ADB_PATH, "get-serialno"], creationflags=subprocess.CREATE_NO_WINDOW, text=True
                    ).strip()

                    bat_out = subprocess.check_output(
                        [ADB_PATH, "shell", "dumpsys", "battery"],
                        creationflags=subprocess.CREATE_NO_WINDOW,
                        text=True,
                    )
                    bat_level = "N/A"
                    for line in bat_out.splitlines():
                        if "level:" in line:
                            bat_level = line.split(":").strip() + "%"
                            break

                    self.after(0, lambda: self.info_labels["Product"].configure(text=f"{brand} {model}"))
                    self.after(0, lambda: self.info_labels["Bootloader"].configure(text="Normal Boot"))
                    self.after(0, lambda: self.info_labels["Android/Anti"].configure(text=f"Android {android}"))
                    self.after(0, lambda: self.info_labels["Serial"].configure(text=serial_no))
                    self.after(0, lambda: self.info_labels["Battery"].configure(text=bat_level))
                    self.log(f"  [ADB] Device: {brand} {model} | Android {android} | Battery: {bat_level}\n> Info Read Complete.\n")
                    self.progress.stop()
                    self.progress.set(0)
                    return
            except Exception:
                pass

            try:
                fb_check = subprocess.check_output(
                    [FASTBOOT_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True
                ).strip()
                if fb_check:
                    fb_serial = fb_check.split()
                    self.after(0, lambda: self.info_labels["Mode"].configure(text="Fastboot (Locked)"))
                    self.after(0, lambda: self.info_labels["Serial"].configure(text=fb_serial))

                    def get_fb_var(var_name):
                        proc = subprocess.run(
                            [FASTBOOT_PATH, "getvar", var_name],
                            capture_output=True,
                            text=True,
                            creationflags=subprocess.CREATE_NO_WINDOW,
                        )
                        out = proc.stderr + proc.stdout
                        for line in out.splitlines():
                            if f"{var_name}:" in line:
                                return line.split(":", 1).strip()
                        return "N/A"

                    prod = get_fb_var("product")
                    unlocked = get_fb_var("unlocked")
                    anti = get_fb_var("anti")

                    bl_status = "UNLOCKED" if unlocked.lower() == "yes" else ("LOCKED" if unlocked.lower() == "no" else unlocked)
                    self.after(0, lambda: self.info_labels["Product"].configure(text=prod))
                    self.after(0, lambda: self.info_labels["Bootloader"].configure(text=bl_status))
                    self.after(0, lambda: self.info_labels["Android/Anti"].configure(text=f"Anti-Rollback: {anti}"))
                    self.after(0, lambda: self.info_labels["Battery"].configure(text="Fastboot Mode"))

                    self.log(
                        f"  [FASTBOOT] Product: {prod} | Bootloader: {bl_status} | Anti: {anti} | Serial: {fb_serial}\n"
                        "> Fastboot Info Read Complete.\n"
                    )
                    self.progress.stop()
                    self.progress.set(0)
                    return
            except Exception:
                pass

            self.log(
                "[!] No ADB or Fastboot device detected!\n"
                "    -> Check 'Test Point / Pinout' tab for EDL / BROM / Fastboot key combinations.\n"
            )
            self.progress.stop()
            self.progress.set(0)

        threading.Thread(target=task, daemon=True).start()

    def flash_fastboot_bat(self):
        bat_file = filedialog.askopenfilename(
            title="Select Firmware Flash Script (flash_all.bat)", filetypes=[("Batch Script", "*.bat")]
        )
        if not bat_file:
            return
        if not messagebox.askyesno(
            "Confirm Firmware Flash",
            f"Are you sure you want to flash:\n{os.path.basename(bat_file)}?\n\nEnsure phone is in Fastboot Mode and battery > 50%.",
        ):
            return
        fw_dir = os.path.dirname(bat_file)
        env = os.environ.copy()
        env["PATH"] = os.path.dirname(FASTBOOT_PATH) + os.pathsep + env.get("PATH", "")

        def task():
            self.progress.start()
            self.log(f"\n> Starting Fastboot Firmware Flash: {os.path.basename(bat_file)}...\n")
            try:
                self.current_process = subprocess.Popen(
                    ["cmd.exe", "/c", bat_file],
                    cwd=fw_dir,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                for line in self.current_process.stdout:
                    self.log(line)
                self.current_process.wait()
                self.log("> Fastboot Firmware Flash Completed!\n")
            except Exception as e:
                self.log(f"[!] Flash Error: {e}\n")
            finally:
                self.progress.stop()
                self.progress.set(0)

        threading.Thread(target=task, daemon=True).start()

    def flash_single_partition(self):
        part_name = ctk.CTkInputDialog(
            text="Enter Partition Name (e.g. boot, recovery, vbmeta, system):", title="Single Partition Flash"
        ).get_input()
        if not part_name:
            return
        img_file = filedialog.askopenfilename(
            title=f"Select {part_name} Image (.img / .bin)",
            filetypes=[("Image Files", "*.img *.bin"), ("All Files", "*.*")],
        )
        if img_file:
            self.run_cmd([FASTBOOT_PATH, "flash", part_name.strip().lower(), img_file])

    def flash_edl_xml(self):
        raw_xml = filedialog.askopenfilename(title="Select rawprogram0.xml", filetypes=[("XML Files", "*.xml")])
        if not raw_xml:
            return
        patch_xml = filedialog.askopenfilename(title="Select patch0.xml", filetypes=[("XML Files", "*.xml")])
        if not patch_xml:
            return
        fw_images_dir = os.path.dirname(raw_xml)
        if messagebox.askyesno(
            "Confirm EDL Flash", "Connect phone in Qualcomm 9008 (EDL) Mode.\nStart XML Firmware Flash?"
        ):
            self.run_cmd(["python", EDL_PATH, "qfil", raw_xml, patch_xml, fw_images_dir])

    def show_testpoint_info(self, model_key):
        info = TESTPOINT_DB.get(model_key, "No details found.")
        self.log(f"\n================ {model_key} ================\n{info}\n==========================================================\n")

    def open_pinouts_folder(self):
        os.makedirs(PINOUTS_DIR, exist_ok=True)
        os.startfile(PINOUTS_DIR)

    def download_and_install_driver(self, url, filename, label_name):
        def task():
            os.makedirs(DRIVERS_DIR, exist_ok=True)
            dest_path = os.path.join(DRIVERS_DIR, filename)

            if not os.path.exists(dest_path):
                self.progress.start()
                self.log(f"\n> Downloading {label_name} from Cloud...\n")
                try:
                    res = requests.get(url, stream=True, timeout=40)
                    res.raise_for_status()
                    with open(dest_path, "wb") as f:
                        for chunk in res.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                    self.log(f"  [OK] Downloaded: {filename}\n")
                except Exception as e:
                    self.log(f"  [!] Cloud Download Failed: {e}\n")
                    self.progress.stop()
                    self.progress.set(0)
                    return
                finally:
                    self.progress.stop()
                    self.progress.set(0)

            self.log(f"> Launching {label_name} Installer...\n")
            try:
                os.startfile(dest_path)
            except Exception as e:
                self.log(f"  [!] Error opening installer: {e}\n")

        threading.Thread(target=task, daemon=True).start()

    def install_mtk_cab_driver(self):
        def task():
            os.makedirs(DRIVERS_DIR, exist_ok=True)
            cab_path = os.path.join(DRIVERS_DIR, "mtk_vcom_win10.cab")
            extract_dir = os.path.join(DRIVERS_DIR, "MTK_VCOM_Extracted")
            os.makedirs(extract_dir, exist_ok=True)

            self.progress.start()
            if not os.path.exists(cab_path):
                self.log("\n> Downloading Official MediaTek VCOM Driver from Microsoft Catalog...\n")
                try:
                    res = requests.get(MTK_CAB_URL, stream=True, timeout=40)
                    res.raise_for_status()
                    with open(cab_path, "wb") as f:
                        for chunk in res.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                    self.log("  [OK] Downloaded MTK VCOM Package.\n")
                except Exception as e:
                    self.log(f"  [!] Download Failed: {e}\n")
                    self.progress.stop()
                    self.progress.set(0)
                    return

            self.log("> Extracting & Installing MediaTek VCOM Driver into Windows...\n")
            try:
                subprocess.run(["expand", cab_path, "-F:*", extract_dir], creationflags=subprocess.CREATE_NO_WINDOW)
                inf_pattern = os.path.join(extract_dir, "*.inf")
                proc = subprocess.run(
                    f'pnputil /add-driver "{inf_pattern}" /install',
                    shell=True,
                    capture_output=True,
                    text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                self.log(proc.stdout + proc.stderr + "\n> MTK VCOM Driver Installation Finished!\n")
            except Exception as e:
                self.log(f"  [!] Installation Error (Run SUnlocker as Administrator): {e}\n")
            finally:
                self.progress.stop()
                self.progress.set(0)

        threading.Thread(target=task, daemon=True).start()

    def open_drivers_folder(self):
        os.makedirs(DRIVERS_DIR, exist_ok=True)
        os.startfile(DRIVERS_DIR)

    def check_engine_status(self):
        self.log("\n=== CHECKING SUNLOCKER ENGINE & DRIVERS ===\n")
        checks = {
            "ADB Engine (adb.exe)": os.path.exists(ADB_PATH),
            "Fastboot Engine (fastboot.exe)": os.path.exists(FASTBOOT_PATH),
            "MediaTek Engine (mtkclient/mtk.py)": os.path.exists(MTK_PATH),
            "Qualcomm EDL Engine (edl/edl.py)": os.path.exists(EDL_PATH),
        }
        for name, exists in checks.items():
            status = "[OK - READY]" if exists else "[MISSING - Check tools folder]"
            self.log(f"  {name}: {status}\n")

        try:
            import usb.core
            self.log("  Python PyUSB Library: [OK - INSTALLED]\n")
        except ImportError:
            self.log("  Python PyUSB Library: [MISSING - Run: pip install pyusb]\n")
        self.log("===========================================\n")

    def open_admin_panel(self):
        admin_win = ctk.CTkToplevel(self)
        admin_win.title("SUnlocker Admin Control - Users & License Expiry")
        admin_win.geometry("880x550")
        admin_win.configure(fg_color=BG_DARK)
        admin_win.attributes("-topmost", True)

        admin_tabs = ctk.CTkTabview(
            admin_win, width=850, height=480, fg_color=CARD_DARK, segmented_button_selected_color=CYAN_PRIMARY
        )
        admin_tabs.pack(padx=12, pady=8, fill="both", expand=True)
        admin_tabs.add("Pending Requests")
        admin_tabs.add("Active Users & Expiry")

        req_tab = admin_tabs.tab("Pending Requests")
        ctk.CTkLabel(
            req_tab,
            text="Select Duration (Permanent or Days) before clicking Accept:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=CYAN_GLOW,
        ).pack(pady=(2, 4))
        req_scroll = ctk.CTkScrollableFrame(req_tab, width=810, height=380, fg_color=BG_DARK)
        req_scroll.pack(padx=10, pady=5, fill="both", expand=True)

        users_tab = admin_tabs.tab("Active Users & Expiry")
        ctk.CTkLabel(
            users_tab,
            text="Admin Only: Edit Expiry Date (YYYY-MM-DD or Permanent) and click Save Exp",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=CYAN_GLOW,
        ).pack(pady=(2, 4))
        users_scroll = ctk.CTkScrollableFrame(users_tab, width=810, height=380, fg_color=BG_DARK)
        users_scroll.pack(padx=10, pady=5, fill="both", expand=True)

        def load_all_admin_data():
            for w in req_scroll.winfo_children():
                w.destroy()
            try:
                reqs = requests.get(f"{FIREBASE_URL}/requests.json", timeout=8).json()
                if not reqs:
                    ctk.CTkLabel(req_scroll, text="No pending user requests right now.", text_color="gray").pack(pady=20)
                else:
                    for uname, info in reqs.items():
                        card = ctk.CTkFrame(req_scroll, fg_color=CARD_DARK, border_width=1, border_color="#1E293B")
                        card.pack(fill="x", pady=6, padx=5)

                        txt = f"User: {uname}  |  HWID: {info.get('hwid')}  |  Date: {info.get('date')}"
                        ctk.CTkLabel(card, text=txt, font=ctk.CTkFont(size=12, weight="bold")).pack(
                            side="left", padx=10, pady=12
                        )

                        plan_menu = ctk.CTkOptionMenu(
                            card,
                            values=["Permanent", "30 Days", "90 Days", "1 Year"],
                            width=120,
                            height=30,
                            fg_color=CYAN_PRIMARY,
                        )
                        plan_menu.pack(side="left", padx=8)

                        ctk.CTkButton(
                            card,
                            text="Reject",
                            width=75,
                            height=30,
                            fg_color="#D90429",
                            hover_color="#EF233C",
                            command=lambda u=uname: reject_user(u),
                        ).pack(side="right", padx=(5, 10), pady=8)
                        ctk.CTkButton(
                            card,
                            text="Accept",
                            width=85,
                            height=30,
                            fg_color="#27AE60",
                            hover_color="#1E8449",
                            command=lambda u=uname, i=info, pm=plan_menu: accept_user(u, i, pm.get()),
                        ).pack(side="right", padx=5, pady=8)
            except Exception as e:
                ctk.CTkLabel(req_scroll, text=f"Error loading requests: {e}", text_color="red").pack(pady=20)

            for w in users_scroll.winfo_children():
                w.destroy()
            try:
                users = requests.get(f"{FIREBASE_URL}/users.json", timeout=8).json()
                if not users:
                    ctk.CTkLabel(users_scroll, text="No active users found.", text_color="gray").pack(pady=20)
                else:
                    for uname, uinfo in users.items():
                        ucard = ctk.CTkFrame(users_scroll, fg_color=CARD_DARK, border_width=1, border_color="#1E293B")
                        ucard.pack(fill="x", pady=5, padx=5)

                        is_active = uinfo.get("active", True)
                        st_txt = "ACTIVE" if is_active else "BLOCKED"
                        st_col = "#2ECC71" if is_active else "#FF5252"

                        ctk.CTkLabel(
                            ucard,
                            text=f"{uname} ({uinfo.get('hwid')})",
                            font=ctk.CTkFont(size=12, weight="bold"),
                            width=235,
                            anchor="w",
                        ).pack(side="left", padx=10, pady=10)
                        ctk.CTkLabel(
                            ucard, text=st_txt, font=ctk.CTkFont(size=11, weight="bold"), text_color=st_col, width=65
                        ).pack(side="left", padx=4)

                        exp_entry = ctk.CTkEntry(ucard, width=115, height=28, border_color=CYAN_PRIMARY)
                        exp_entry.insert(0, uinfo.get("expiry", "Permanent"))
                        exp_entry.pack(side="left", padx=6)

                        ctk.CTkButton(
                            ucard,
                            text="Save Exp",
                            width=75,
                            height=28,
                            fg_color=CYAN_PRIMARY,
                            hover_color=CYAN_HOVER,
                            command=lambda u=uname, e=exp_entry: update_expiry(u, e.get().strip().replace("/", "-")),
                        ).pack(side="left", padx=4)

                        blk_txt = "Block" if is_active else "Unblock"
                        blk_col = "#D35400" if is_active else "#27AE60"
                        ctk.CTkButton(
                            ucard,
                            text=blk_txt,
                            width=70,
                            height=28,
                            fg_color=blk_col,
                            command=lambda u=uname, st=not is_active: toggle_block(u, st),
                        ).pack(side="left", padx=4)
                        ctk.CTkButton(
                            ucard,
                            text="Delete",
                            width=65,
                            height=28,
                            fg_color="#D90429",
                            command=lambda u=uname: delete_user(u),
                        ).pack(side="right", padx=(4, 10))
            except Exception as e:
                ctk.CTkLabel(users_scroll, text=f"Error loading users: {e}", text_color="red").pack(pady=20)

        def accept_user(uname, info, plan):
            exp_val = "Permanent"
            if plan == "30 Days":
                exp_val = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
            elif plan == "90 Days":
                exp_val = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
            elif plan == "1 Year":
                exp_val = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")

            perm_data = {
                "password": info.get("password"),
                "hwid": info.get("hwid"),
                "active": True,
                "expiry": exp_val,
                "approved_on": datetime.now().strftime("%Y-%m-%d"),
            }
            requests.put(f"{FIREBASE_URL}/users/{uname}.json", json=perm_data, timeout=8)
            requests.delete(f"{FIREBASE_URL}/requests/{uname}.json", timeout=8)
            self.log(f"[ADMIN] Approved {uname} | License: {exp_val}\n")
            load_all_admin_data()

        def reject_user(uname):
            requests.delete(f"{FIREBASE_URL}/requests/{uname}.json", timeout=8)
            self.log(f"[ADMIN] Rejected request from {uname}\n")
            load_all_admin_data()

        def update_expiry(uname, new_exp):
            if not new_exp:
                new_exp = "Permanent"
            requests.patch(f"{FIREBASE_URL}/users/{uname}.json", json={"expiry": new_exp}, timeout=8)
            self.log(f"[ADMIN] Updated {uname} License -> {new_exp}\n")
            messagebox.showinfo("Updated", f"License updated for {uname}: {new_exp}", parent=admin_win)
            load_all_admin_data()

        def toggle_block(uname, new_status):
            requests.patch(f"{FIREBASE_URL}/users/{uname}.json", json={"active": new_status}, timeout=8)
            state_str = "Unblocked" if new_status else "Blocked"
            self.log(f"[ADMIN] User {uname} {state_str}\n")
            load_all_admin_data()

        def delete_user(uname):
            if messagebox.askyesno("Confirm Delete", f"Remove user '{uname}' permanently?", parent=admin_win):
                requests.delete(f"{FIREBASE_URL}/users/{uname}.json", timeout=8)
                self.log(f"[ADMIN] Deleted user {uname}\n")
                load_all_admin_data()

        ctk.CTkButton(
            admin_win,
            text="Refresh All Lists",
            width=160,
            fg_color=CYAN_PRIMARY,
            hover_color=CYAN_HOVER,
            command=load_all_admin_data,
        ).pack(pady=(0, 8))
        threading.Thread(target=load_all_admin_data, daemon=True).start()

    def install_apk(self):
        apk_path = filedialog.askopenfilename(title="Select APK File", filetypes=[("Android Package", "*.apk")])
        if apk_path:
            self.run_cmd([ADB_PATH, "install", "-r", apk_path])

    def save_log(self):
        log_content = self.log_box.get("1.0", "end").strip()
        if not log_content:
            messagebox.showinfo("Empty", "No logs to export.")
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=f"SUnlocker_Report_{timestamp}.txt",
            filetypes=[("Text File", "*.txt")],
        )
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(
                    f"=== SUNLOCKER MOBILE UTILITY REPORT ===\n"
                    f"Developer by Sajith\nTechnician: {self.logged_user}\nDate: {datetime.now()}\n"
                    f"=======================================\n\n"
                )
                f.write(log_content)
            messagebox.showinfo("Exported", "SUnlocker Log Report exported successfully!")

    def open_devmgmt(self):
        subprocess.Popen("devmgmt.msc", shell=True)

    def clear_log(self):
        self.log_box.delete("1.0", "end")

    def log(self, text):
        self.log_box.insert("end", text)
        self.log_box.see("end")

    def stop_process(self):
        self.stop_scan_flag = True
        if self.current_process and self.current_process.poll() is None:
            self.current_process.terminate()
            self.progress.stop()
            self.progress.set(0)
            self.log("\n[!] Process Stopped by User.\n")
        else:
            self.log("\n[i] Stop signal sent.\n")

    def device_scanner_loop(self):
        while True:
            found_status = "Waiting for USB Device / COM Port..."
            status_color = "#94A3B8"

            ports = serial.tools.list_ports.comports()
            for port in ports:
                desc = port.description
                keywords = ["MEDIATEK", "PRELOADER", "VCOM", "QUALCOMM", "9008", "SAMSUNG", "MODEM", "USB SERIAL", "HUAWEI"]
                if any(k in desc.upper() for k in keywords):
                    found_status = f"COM Port Connected: {desc}"
                    status_color = "#2ECC71"
                    break

            if status_color == "#94A3B8" and os.path.exists(ADB_PATH):
                try:
                    res = subprocess.check_output(
                        [ADB_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True
                    )
                    lines = [line.strip() for line in res.splitlines() if "\tdevice" in line]
                    if lines:
                        dev_id = lines.split("\t")
                        found_status = f"ADB Mode Connected: {dev_id}"
                        status_color = "#2ECC71"
                except Exception:
                    pass

            if status_color == "#94A3B8" and os.path.exists(FASTBOOT_PATH):
                try:
                    res = subprocess.check_output(
                        [FASTBOOT_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True
                    )
                    if res.strip():
                        fb_id = res.strip().split()
                        found_status = f"Fastboot Mode Connected: {fb_id}"
                        status_color = CYAN_GLOW
                except Exception:
                    pass

            self.status_label.configure(text=found_status, text_color=status_color)
            time.sleep(2)

    def select_tab(self, brand):
        for widget in self.action_frame.winfo_children():
            widget.destroy()

        titles = {
            "OVH": "Oppo / Vivo / Realme / Huawei Operations",
            "Flasher": "Fastboot & EDL Firmware Flasher",
            "Recovery": "SD Card, USB & Android Data Recovery",
            "TestPoint": "Built-in Test Point & Boot Key Guide",
            "Drivers": "Cloud Drivers & Engine Manager",
        }
        header_txt = titles.get(brand, f"{brand} Operations")
        ctk.CTkLabel(
            self.action_frame,
            text=header_txt,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=CYAN_GLOW,
        ).grid(row=0, column=0, columnspan=3, pady=(8, 8), padx=12, sticky="w")

        if brand == "ADB":
            ctk.CTkButton(
                self.action_frame,
                text="Check Devices",
                fg_color="#1E293B",
                hover_color=CYAN_PRIMARY,
                command=lambda: self.run_cmd([ADB_PATH, "devices"]),
            ).grid(row=1, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Install APK File",
                fg_color="#0077B6",
                hover_color=CYAN_HOVER,
                command=self.install_apk,
            ).grid(row=1, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Reboot Normal",
                fg_color="#1E293B",
                hover_color=CYAN_PRIMARY,
                command=lambda: self.run_cmd([ADB_PATH, "reboot"]),
            ).grid(row=1, column=2, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Reboot Recovery",
                fg_color="#1E293B",
                hover_color=CYAN_PRIMARY,
                command=lambda: self.run_cmd([ADB_PATH, "reboot", "recovery"]),
            ).grid(row=2, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Reboot Bootloader",
                fg_color="#1E293B",
                hover_color=CYAN_PRIMARY,
                command=lambda: self.run_cmd([ADB_PATH, "reboot", "bootloader"]),
            ).grid(row=2, column=1, padx=8, pady=7)

        elif brand == "Samsung":
            ctk.CTkButton(
                self.action_frame,
                text="Read CSC Code",
                fg_color="#1E293B",
                hover_color=CYAN_PRIMARY,
                command=lambda: self.run_cmd([ADB_PATH, "shell", "getprop", "ro.csc.sales_code"]),
            ).grid(row=1, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Reboot Download Mode",
                fg_color="#0077B6",
                hover_color=CYAN_HOVER,
                command=lambda: self.run_cmd([ADB_PATH, "reboot", "download"]),
            ).grid(row=1, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="ADB FRP Bypass",
                fg_color="#D35400",
                command=lambda: self.run_cmd(
                    [ADB_PATH, "shell", "settings", "put", "secure", "user_setup_complete", "1"]
                ),
            ).grid(row=1, column=2, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Open Settings (ADB)",
                fg_color="#0096C7",
                command=lambda: self.run_cmd([ADB_PATH, "shell", "am", "start", "-a", "android.settings.SETTINGS"]),
            ).grid(row=2, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Factory Reset (ADB)",
                fg_color="#D90429",
                command=lambda: self.run_cmd(
                    [ADB_PATH, "shell", "am", "broadcast", "-a", "android.intent.action.MASTER_CLEAR"]
                ),
            ).grid(row=2, column=1, padx=8, pady=7)

        elif brand == "Xiaomi":
            ctk.CTkButton(
                self.action_frame,
                text="Fastboot Read Info",
                fg_color="#0077B6",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "all"]),
            ).grid(row=1, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Bootloader Status",
                fg_color="#0077B6",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "device-info"]),
            ).grid(row=1, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Check Anti-Rollback",
                fg_color="#D35400",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "anti"]),
            ).grid(row=1, column=2, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Reboot to EDL (9008)",
                fg_color="#D90429",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "edl"]),
            ).grid(row=2, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Disable Mi Cloud",
                fg_color="#6A040F",
                command=lambda: self.run_cmd(
                    [ADB_PATH, "shell", "pm", "disable-user", "--user", "0", "com.xiaomi.finddevice"]
                ),
            ).grid(row=2, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Exit Fastboot",
                fg_color="#0077B6",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "reboot"]),
            ).grid(row=2, column=2, padx=8, pady=7)

        elif brand == "OVH":
            ctk.CTkButton(
                self.action_frame,
                text="Oppo/Realme MTK FRP",
                fg_color="#D90429",
                command=lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"]),
            ).grid(row=1, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Oppo/Realme Safe Format",
                fg_color="#D35400",
                command=lambda: self.run_cmd(["python", MTK_PATH, "e", "misc,userdata"]),
            ).grid(row=1, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Vivo MTK Erase FRP",
                fg_color="#D90429",
                command=lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"]),
            ).grid(row=1, column=2, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Vivo EDL Format Data",
                fg_color="#D35400",
                command=lambda: self.run_cmd(["python", EDL_PATH, "e", "userdata"]),
            ).grid(row=2, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Huawei Fastboot Info",
                fg_color="#0077B6",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "get-build-number"]),
            ).grid(row=2, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Huawei Reboot System",
                fg_color="#1E293B",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "reboot"]),
            ).grid(row=2, column=2, padx=8, pady=7)

        elif brand == "MTK":
            ctk.CTkButton(
                self.action_frame,
                text="MTK Read Info",
                fg_color="#D35400",
                command=lambda: self.run_cmd(["python", MTK_PATH, "printgpt"]),
            ).grid(row=1, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="MTK Erase FRP",
                fg_color="#D90429",
                command=lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"]),
            ).grid(row=1, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="MTK Format Userdata",
                fg_color="#D90429",
                command=lambda: self.run_cmd(["python", MTK_PATH, "e", "userdata"]),
            ).grid(row=1, column=2, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Unlock Bootloader",
                fg_color="#0077B6",
                command=lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "unlock"]),
            ).grid(row=2, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Relock Bootloader",
                fg_color="#1E293B",
                command=lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "lock"]),
            ).grid(row=2, column=1, padx=8, pady=7)

        elif brand == "Qualcomm":
            ctk.CTkButton(
                self.action_frame,
                text="EDL Read Info",
                fg_color="#0077B6",
                command=lambda: self.run_cmd(["python", EDL_PATH, "printgpt"]),
            ).grid(row=1, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="EDL Erase FRP",
                fg_color="#D90429",
                command=lambda: self.run_cmd(["python", EDL_PATH, "e", "frp"]),
            ).grid(row=1, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="EDL Format Userdata",
                fg_color="#D90429",
                command=lambda: self.run_cmd(["python", EDL_PATH, "e", "userdata"]),
            ).grid(row=1, column=2, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="EDL Reset / Reboot",
                fg_color="#0077B6",
                command=lambda: self.run_cmd(["python", EDL_PATH, "reset"]),
            ).grid(row=2, column=0, padx=8, pady=7)

        elif brand == "Flasher":
            ctk.CTkButton(
                self.action_frame,
                text="Flash Fastboot ROM (.bat)",
                fg_color="#27AE60",
                hover_color="#1E8449",
                command=self.flash_fastboot_bat,
            ).grid(row=1, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Flash Single Partition (.img)",
                fg_color="#0077B6",
                hover_color=CYAN_HOVER,
                command=self.flash_single_partition,
            ).grid(row=1, column=1, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Flash Qualcomm EDL (.xml)",
                fg_color="#D35400",
                hover_color="#E67E22",
                command=self.flash_edl_xml,
            ).grid(row=1, column=2, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Erase Cache (Fastboot)",
                fg_color="#1E293B",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "erase", "cache"]),
            ).grid(row=2, column=0, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Format Data (Fastboot)",
                fg_color="#D90429",
                command=lambda: self.run_cmd([FASTBOOT_PATH, "-w"]),
            ).grid(row=2, column=1, padx=8, pady=7)

        elif brand == "Recovery":
            drives = self.get_removable_drives()
            drive_menu = ctk.CTkOptionMenu(
                self.action_frame, values=drives, width=140, height=30, fg_color=CYAN_PRIMARY
            )
            drive_menu.grid(row=1, column=0, padx=8, pady=6, sticky="w")

            ctk.CTkButton(
                self.action_frame,
                text="Deep Scan SD/USB (JPG/PNG/PDF)",
                fg_color="#27AE60",
                hover_color="#1E8449",
                command=lambda: self.start_raw_drive_recovery(drive_menu.get()),
            ).grid(row=1, column=1, padx=8, pady=6)

            ctk.CTkButton(
                self.action_frame,
                text="Open Recovered Folder",
                fg_color="#0077B6",
                command=self.open_recovery_folder,
            ).grid(row=1, column=2, padx=8, pady=6)

            ctk.CTkButton(
                self.action_frame,
                text="ADB Pull Camera Photos",
                fg_color="#1E293B",
                hover_color=CYAN_PRIMARY,
                command=lambda: self.adb_pull_media("DCIM_Photos"),
            ).grid(row=2, column=0, padx=8, pady=6)

            ctk.CTkButton(
                self.action_frame,
                text="ADB Pull WhatsApp (Android 11+)",
                fg_color="#1E293B",
                hover_color=CYAN_PRIMARY,
                command=lambda: self.adb_pull_media("WhatsApp_New"),
            ).grid(row=2, column=1, padx=8, pady=6)

            ctk.CTkButton(
                self.action_frame,
                text="MTK Dump Userdata (.img)",
                fg_color="#D35400",
                command=lambda: self.dump_userdata_partition("MTK"),
            ).grid(row=2, column=2, padx=8, pady=6)

        elif brand == "TestPoint":
            model_list = list(TESTPOINT_DB.keys())
            tp_menu = ctk.CTkOptionMenu(
                self.action_frame, values=model_list, width=360, height=32, fg_color=CYAN_PRIMARY
            )
            tp_menu.grid(row=1, column=0, columnspan=2, padx=8, pady=7, sticky="w")
            ctk.CTkButton(
                self.action_frame,
                text="Show Guide",
                width=120,
                fg_color="#27AE60",
                hover_color="#1E8449",
                command=lambda: self.show_testpoint_info(tp_menu.get()),
            ).grid(row=1, column=2, padx=8, pady=7)
            ctk.CTkButton(
                self.action_frame,
                text="Open Pinouts Image Folder",
                fg_color="#0077B6",
                command=self.open_pinouts_folder,
            ).grid(row=2, column=0, padx=8, pady=7)
            self.show_testpoint_info(model_list)

        elif brand == "Drivers":
            ctk.CTkButton(
                self.action_frame,
                text="Check Engine Status",
                fg_color="#27AE60",
                hover_color="#1E8449",
                command=self.check_engine_status,
            ).grid(row=1, column=0, padx=8, pady=6)
            ctk.CTkButton(
                self.action_frame,
                text="Open Drivers Folder",
                fg_color="#0077B6",
                command=self.open_drivers_folder,
            ).grid(row=1, column=1, padx=8, pady=6)
            ctk.CTkButton(
                self.action_frame,
                text="List Active COM Ports",
                fg_color="#1E293B",
                command=self.list_com_ports,
            ).grid(row=1, column=2, padx=8, pady=6)
            ctk.CTkButton(
                self.action_frame,
                text="Install Qualcomm 9008",
                fg_color="#D35400",
                hover_color="#E67E22",
                command=lambda: self.download_and_install_driver(
                    QUALCOMM_URL, "qualcomm_9008_driver_x64.exe", "Qualcomm 9008 Driver"
                ),
            ).grid(row=2, column=0, padx=8, pady=6)
            ctk.CTkButton(
                self.action_frame,
                text="Install MTK VCOM",
                fg_color="#D35400",
                hover_color="#E67E22",
                command=self.install_mtk_cab_driver,
            ).grid(row=2, column=1, padx=8, pady=6)
            ctk.CTkButton(
                self.action_frame,
                text="Install UsbDk (x64)",
                fg_color="#D35400",
                hover_color="#E67E22",
                command=lambda: self.download_and_install_driver(
                    USBDK_URL, "UsbDk_1.0.22_x64.msi", "UsbDk x64 Driver"
                ),
            ).grid(row=2, column=2, padx=8, pady=6)

    def list_com_ports(self):
        self.log("\n> Scanning All Connected COM Ports:\n")
        ports = serial.tools.list_ports.comports()
        if not ports:
            self.log("  No COM ports found.\n")
        for p in ports:
            self.log(f"  {p.device} - {p.description}\n")

    def run_cmd(self, cmd_list):
        threading.Thread(target=self._execute, args=(cmd_list,), daemon=True).start()

    def _execute(self, cmd_list):
        self.progress.start()
        self.log(f"\n> Running: {' '.join(cmd_list)}\n")
        try:
            self.current_process = subprocess.Popen(
                cmd_list,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            for line in self.current_process.stdout:
                self.log(line)
            self.current_process.wait()
            self.log("> Operation Finished.\n")
        except Exception as e:
            self.log(f"Error: {str(e)}\n")
        finally:
            self.progress.stop()
            self.progress.set(0)

if __name__ == "__main__":
    app = SUnlockerApp()
    app.mainloop()

ProUnlockTool = SUnlockerApp
