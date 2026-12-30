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

CURRENT_VERSION = "12.0"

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

# UnlockTool Inspired Dark Pro Theme
BG_DARK = "#080C14"
PANEL_DARK = "#0E1522"
CARD_DARK = "#131C2E"
HEADER_DARK = "#0B111D"
ACCENT_BLUE = "#0088CC"
ACCENT_HOVER = "#00A8E8"
ACCENT_CYAN = "#38BDF8"
ACCENT_ORANGE = "#E65100"
ACCENT_RED = "#C62828"
ACCENT_GREEN = "#2E7D32"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTED = "#94A3B8"

# Brand-wise Model Database (UnlockTool Left Panel Style)
BRAND_MODELS = {
    "SAMSUNG": [
        "Galaxy A10 / A10s (MTP / ADB)",
        "Galaxy A12 / A13 / A14 (MTP / ADB)",
        "Galaxy A20 / A20s / A21s (MTP / ADB)",
        "Galaxy A30 / A30s / A31 / A32 (MTP)",
        "Galaxy A50 / A51 / A52 (MTP / ADB)",
        "Galaxy M11 / M12 / M21 / M31 (MTP)",
        "All Samsung Android 10-14 (ADB Mode)",
    ],
    "XIAOMI": [
        "Redmi Note 7 / 7S (Lavender) [EDL 9008]",
        "Redmi Note 8 / 8T (Ginkgo) [EDL 9008]",
        "Redmi Note 8 Pro (Begonia) [MTK BROM]",
        "Redmi 9 / 9A / 9C (Lancelot/Dandelion) [MTK]",
        "Redmi Note 9 / 9S / 9 Pro [MTK / EDL]",
        "Redmi Note 10 / 10S / 10 Pro [MTK / EDL]",
        "POCO X3 / X3 Pro / M3 [EDL 9008]",
        "All Xiaomi Fastboot / Sideload Mode",
    ],
    "OPPO": [
        "Oppo A12 / A15 / A15s [MTK BROM]",
        "Oppo A16 / A16k / A17 [MTK BROM]",
        "Oppo A5s / A7 / A3s [MTK / EDL]",
        "Oppo A31 / A53 / A54 / A55 [MTK / EDL]",
        "Oppo F9 / F11 / F11 Pro [MTK BROM]",
        "Realme C11 / C12 / C15 / C21 [MTK BROM]",
        "Realme 5 / 5i / 6 / 7 / 8 [MTK / EDL]",
    ],
    "VIVO": [
        "Vivo Y11 / Y12 / Y12s / Y15 [MTK / EDL]",
        "Vivo Y17 / Y19 / Y20 / Y20G [MTK / EDL]",
        "Vivo Y21 / Y21s / Y33s [MTK BROM]",
        "Vivo Y91 / Y91i / Y93 / Y95 [MTK / EDL]",
        "Vivo V15 / V15 Pro / V17 / V19 [EDL / MTK]",
    ],
    "HUAWEI": [
        "Huawei Y9 2019 (JKM-LX1) [Kirin / FB]",
        "Huawei Y9 Prime 2019 [Kirin / FB]",
        "Huawei Y6s / Y6p / Y7p [MTK / Kirin]",
        "Huawei Nova 3i / Nova 5T [Fastboot]",
        "Honor 8X / 9X / 10 Lite [Fastboot]",
    ],
    "MEDIATEK": [
        "Universal MTK BROM Mode (Auto DA)",
        "Universal MTK Preloader Mode",
        "MTK Helio G35 / G80 / G85 / G90T",
        "MTK Helio P22 / P35 / P60 / P70",
        "MTK Dimensity 700 / 800 / 900",
    ],
    "QUALCOMM": [
        "Qualcomm Snapdragon 660 / 665 [9008]",
        "Qualcomm Snapdragon 625 / 636 [9008]",
        "Qualcomm Snapdragon 710 / 720G / 730G",
        "Qualcomm Snapdragon 845 / 855 / 860",
        "Universal Qualcomm HS-USB QDLoader 9008",
    ],
    "RECOVERY": [
        "SD Card / MicroSD (Raw Carving)",
        "USB Flash Drive / Pendrive (Raw)",
        "Android Internal Photos (DCIM ADB)",
        "Android WhatsApp Media (ADB Pull)",
        "MTK Userdata Partition Dump (.img)",
    ],
}

TESTPOINT_GUIDES = {
    "Redmi Note 7": "Short 2 gold dots near Battery & Fingerprint flex -> Connect USB for Qualcomm 9008.",
    "Redmi Note 8": "Disconnect battery -> Short 2 test points above battery connector -> Plug USB.",
    "Redmi 9": "Power off -> Hold Vol Up + Vol Down -> Plug USB for MTK BROM Mode (No disassembly).",
    "Oppo": "Power off 10s -> Click operation first -> Hold Vol Up + Vol Down -> Insert USB.",
    "Vivo": "MTK: Hold Vol Up+Down & connect USB | Qualcomm: Short 2 EDL dots near battery flex.",
    "Huawei": "Fastboot: Hold Vol Down + Plug USB | TestPoint: Short TP dot to GND shield.",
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
        self.title(f"SUnlocker v{CURRENT_VERSION} - Login")
        self.geometry("460x480")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)
        self.current_process = None
        self.stop_scan_flag = False
        self.logged_user = ""
        self.user_expiry = "Permanent"
        self.is_admin = False
        self.pc_hwid = get_hwid()
        self.active_brand = "SAMSUNG"
        self.selected_model = BRAND_MODELS["SAMSUNG"]

        icon_path = os.path.join(BASE_DIR, "app.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        self.build_auth_ui()

    def build_auth_ui(self):
        self.auth_frame = ctk.CTkFrame(
            self, fg_color=PANEL_DARK, border_width=2, border_color=ACCENT_BLUE, corner_radius=12
        )
        self.auth_frame.pack(fill="both", expand=True, padx=20, pady=(20, 8))

        title_row = ctk.CTkFrame(self.auth_frame, fg_color="transparent")
        title_row.pack(pady=(15, 2))
        ctk.CTkLabel(
            title_row, text="S", font=ctk.CTkFont(size=28, weight="bold"), text_color=ACCENT_CYAN
        ).pack(side="left")
        ctk.CTkLabel(
            title_row, text="Unlocker", font=ctk.CTkFont(size=28, weight="bold"), text_color="white"
        ).pack(side="left")

        ctk.CTkLabel(
            self.auth_frame,
            text=f"PC HWID: {self.pc_hwid}",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=ACCENT_CYAN,
        ).pack(pady=(0, 8))

        self.tabview = ctk.CTkTabview(
            self.auth_frame,
            width=390,
            height=275,
            fg_color=BG_DARK,
            segmented_button_fg_color=HEADER_DARK,
            segmented_button_selected_color=ACCENT_BLUE,
            segmented_button_selected_hover_color=ACCENT_HOVER,
        )
        self.tabview.pack(padx=12, pady=5)
        self.tabview.add("User Login")
        self.tabview.add("Request Access")

        login_tab = self.tabview.tab("User Login")
        self.login_user_entry = ctk.CTkEntry(
            login_tab, placeholder_text="Enter Username", width=280, height=38, border_color=ACCENT_BLUE
        )
        self.login_user_entry.pack(pady=(20, 8))

        self.login_pass_entry = ctk.CTkEntry(
            login_tab, placeholder_text="Enter Password", show="*", width=280, height=38, border_color=ACCENT_BLUE
        )
        self.login_pass_entry.pack(pady=8)

        self.login_msg = ctk.CTkLabel(login_tab, text="", text_color="#FF5252", font=ctk.CTkFont(size=12))
        self.login_msg.pack(pady=4)

        self.login_btn = ctk.CTkButton(
            login_tab,
            text="LOGIN TO SUNLOCKER",
            width=280,
            height=40,
            fg_color=ACCENT_BLUE,
            hover_color=ACCENT_HOVER,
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
            border_color=ACCENT_BLUE,
        )
        self.req_user_entry.pack(pady=(16, 8))

        self.req_pass_entry = ctk.CTkEntry(
            req_tab, placeholder_text="Create Password", width=280, height=38, border_color=ACCENT_BLUE
        )
        self.req_pass_entry.pack(pady=8)

        self.req_msg = ctk.CTkLabel(
            req_tab,
            text="Admin will set your license duration after approval.",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=11),
        )
        self.req_msg.pack(pady=4)

        self.req_btn = ctk.CTkButton(
            req_tab,
            text="SEND REQUEST TO ADMIN",
            width=280,
            height=40,
            fg_color="#0077B6",
            hover_color=ACCENT_HOVER,
            font=ctk.CTkFont(weight="bold"),
            command=self.start_request,
        )
        self.req_btn.pack(pady=8)

        self.auth_footer = ctk.CTkLabel(
            self, text="Developer by Sajith", font=ctk.CTkFont(size=12, weight="bold"), text_color=ACCENT_CYAN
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
            self.launch_unlocktool_ui()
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
                self.after(0, self.launch_unlocktool_ui)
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

    # ================= UNLOCKTOOL STYLE MAIN INTERFACE =================
    def launch_unlocktool_ui(self):
        self.auth_frame.destroy()
        self.auth_footer.destroy()
        self.title(
            f"SUnlocker v{CURRENT_VERSION} Pro  |  User: {self.logged_user}  |  License: {self.user_expiry}"
        )
        self.geometry("1240x740")
        self.resizable(True, True)

        # 1. TOP HEADER BAR (Brand Logo + Live USB Status + User Info)
        self.top_header = ctk.CTkFrame(
            self, height=44, fg_color=HEADER_DARK, corner_radius=0, border_width=1, border_color="#1E293B"
        )
        self.top_header.pack(side="top", fill="x")

        logo_box = ctk.CTkFrame(self.top_header, fg_color="transparent")
        logo_box.pack(side="left", padx=15, pady=4)
        ctk.CTkLabel(
            logo_box, text="S", font=ctk.CTkFont(size=22, weight="bold"), text_color=ACCENT_CYAN
        ).pack(side="left")
        ctk.CTkLabel(
            logo_box, text="Unlocker", font=ctk.CTkFont(size=22, weight="bold"), text_color="white"
        ).pack(side="left")
        ctk.CTkLabel(
            logo_box,
            text=f" v{CURRENT_VERSION}",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=ACCENT_ORANGE,
        ).pack(side="left", pady=(4, 0))

        self.status_label = ctk.CTkLabel(
            self.top_header,
            text="  Waiting for USB Device / COM Port...  ",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#FBBF24",
            fg_color=CARD_DARK,
            corner_radius=6,
        )
        self.status_label.pack(side="left", padx=25, pady=6, ipady=3)

        ctk.CTkLabel(
            self.top_header,
            text=f"User: {self.logged_user} ({self.user_expiry})",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#2ECC71",
        ).pack(side="right", padx=15)

        # 2. HORIZONTAL BRAND RIBBON TABS (UnlockTool Top Brand Bar)
        self.brand_ribbon = ctk.CTkFrame(self, height=42, fg_color=PANEL_DARK, corner_radius=0)
        self.brand_ribbon.pack(side="top", fill="x", pady=(1, 2))

        self.brand_buttons = {}
        brands = [
            "SAMSUNG",
            "XIAOMI",
            "OPPO",
            "VIVO",
            "HUAWEI",
            "MEDIATEK",
            "QUALCOMM",
            "RECOVERY",
            "DRIVERS",
        ]
        for b in brands:
            btn = ctk.CTkButton(
                self.brand_ribbon,
                text=b,
                width=102,
                height=32,
                corner_radius=4,
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=CARD_DARK,
                hover_color=ACCENT_HOVER,
                command=lambda br=b: self.switch_brand(br),
            )
            btn.pack(side="left", padx=3, pady=5)
            self.brand_buttons[b] = btn

        if self.is_admin:
            ctk.CTkButton(
                self.brand_ribbon,
                text="ADMIN",
                width=85,
                height=32,
                corner_radius=4,
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=ACCENT_RED,
                hover_color="#E53935",
                command=self.open_admin_panel,
            ).pack(side="right", padx=8, pady=5)

        ctk.CTkButton(
            self.brand_ribbon,
            text="DevMgmt",
            width=80,
            height=32,
            corner_radius=4,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#1E293B",
            command=self.open_devmgmt,
        ).pack(side="right", padx=4, pady=5)

        # 3. BOTTOM STATUS FOOTER
        self.footer_bar = ctk.CTkFrame(self, height=26, fg_color=HEADER_DARK, corner_radius=0)
        self.footer_bar.pack(side="bottom", fill="x")
        ctk.CTkLabel(
            self.footer_bar, text="Developer by Sajith", font=ctk.CTkFont(size=11, weight="bold"), text_color=ACCENT_CYAN
        ).pack(side="right", padx=15, pady=2)
        ctk.CTkLabel(
            self.footer_bar,
            text=f"HWID: {self.pc_hwid}  |  SUnlocker Cloud Server: Connected",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_MUTED,
        ).pack(side="left", padx=15, pady=2)

        # 4. THREE-COLUMN WORKSPACE (Left Models | Center Operations | Right Console & Info)
        self.workspace = ctk.CTkFrame(self, fg_color=BG_DARK)
        self.workspace.pack(fill="both", expand=True, padx=6, pady=4)

        # --- LEFT COLUMN: SEARCH & MODEL LIST ---
        self.left_panel = ctk.CTkFrame(
            self.workspace, width=265, fg_color=PANEL_DARK, border_width=1, border_color="#1E293B", corner_radius=6
        )
        self.left_panel.pack(side="left", fill="y", padx=(0, 5))
        self.left_panel.pack_propagate(False)

        ctk.CTkLabel(
            self.left_panel,
            text="SELECT MODEL / MODE",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=ACCENT_CYAN,
        ).pack(pady=(8, 4), padx=10, anchor="w")

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.populate_model_list())
        self.search_entry = ctk.CTkEntry(
            self.left_panel,
            textvariable=self.search_var,
            placeholder_text="Search model (e.g. Note 7)...",
            height=30,
            fg_color=BG_DARK,
            border_color=ACCENT_BLUE,
        )
        self.search_entry.pack(fill="x", padx=8, pady=(0, 6))

        self.model_scroll = ctk.CTkScrollableFrame(self.left_panel, fg_color=BG_DARK, corner_radius=4)
        self.model_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # --- CENTER COLUMN: OPERATIONS & FUNCTIONS ---
        self.center_panel = ctk.CTkFrame(
            self.workspace, fg_color=PANEL_DARK, border_width=1, border_color="#1E293B", corner_radius=6
        )
        self.center_panel.pack(side="left", fill="both", expand=True, padx=(0, 5))

        self.selected_model_banner = ctk.CTkLabel(
            self.center_panel,
            text="Selected: Samsung Galaxy A10 / A10s (MTP / ADB)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white",
            fg_color=CARD_DARK,
            height=30,
            corner_radius=4,
        )
        self.selected_model_banner.pack(fill="x", padx=8, pady=(8, 4))

        self.center_ops_container = ctk.CTkScrollableFrame(self.center_panel, fg_color="transparent")
        self.center_ops_container.pack(fill="both", expand=True, padx=6, pady=4)

        # --- RIGHT COLUMN: DEVICE INFO + LIVE LOG CONSOLE ---
        self.right_panel = ctk.CTkFrame(
            self.workspace, width=410, fg_color=PANEL_DARK, border_width=1, border_color="#1E293B", corner_radius=6
        )
        self.right_panel.pack(side="right", fill="y")
        self.right_panel.pack_propagate(False)

        # Device Info Sub-Box
        self.info_box = ctk.CTkFrame(
            self.right_panel, fg_color=CARD_DARK, border_width=1, border_color=ACCENT_BLUE, corner_radius=6
        )
        self.info_box.pack(fill="x", padx=8, pady=(8, 6))

        info_hdr = ctk.CTkFrame(self.info_box, fg_color="transparent")
        info_hdr.pack(fill="x", padx=8, pady=(6, 2))
        ctk.CTkLabel(
            info_hdr, text="DEVICE INFORMATION", font=ctk.CTkFont(size=12, weight="bold"), text_color=ACCENT_CYAN
        ).pack(side="left")
        ctk.CTkButton(
            info_hdr,
            text="Read Info",
            width=80,
            height=24,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=ACCENT_BLUE,
            hover_color=ACCENT_HOVER,
            command=self.read_full_phone_info,
        ).pack(side="right")

        self.info_labels = {}
        for field in ["Mode", "Product", "Bootloader", "Android/Anti", "Serial", "Battery"]:
            row = ctk.CTkFrame(self.info_box, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=1)
            ctk.CTkLabel(
                row, text=f"{field}:", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED, width=85, anchor="w"
            ).pack(side="left")
            val_lbl = ctk.CTkLabel(row, text="---", font=ctk.CTkFont(size=11), text_color="white", anchor="w")
            val_lbl.pack(side="left", fill="x", expand=True)
            self.info_labels[field] = val_lbl

        # Progress Bar
        self.progress = ctk.CTkProgressBar(self.right_panel, mode="indeterminate", height=7, progress_color=ACCENT_CYAN)
        self.progress.pack(fill="x", padx=8, pady=4)
        self.progress.set(0)

        # Console Toolbar
        log_bar = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        log_bar.pack(fill="x", padx=8, pady=(2, 2))
        ctk.CTkLabel(
            log_bar, text="OPERATION LOG", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED
        ).pack(side="left")

        ctk.CTkButton(
            log_bar, text="Save", width=52, height=22, font=ctk.CTkFont(size=11), fg_color="#1E293B", command=self.save_log
        ).pack(side="right", padx=(3, 0))
        ctk.CTkButton(
            log_bar, text="Clear", width=52, height=22, font=ctk.CTkFont(size=11), fg_color="#1E293B", command=self.clear_log
        ).pack(side="right", padx=(3, 0))
        ctk.CTkButton(
            log_bar,
            text="STOP",
            width=60,
            height=22,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=ACCENT_RED,
            command=self.stop_process,
        ).pack(side="right")

        self.log_box = ctk.CTkTextbox(
            self.right_panel,
            fg_color=BG_DARK,
            border_width=1,
            border_color="#1E293B",
            text_color="#E2E8F0",
            font=ctk.CTkFont(family="Consolas", size=11),
        )
        self.log_box.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        self.log(f"SUnlocker v{CURRENT_VERSION} Pro Initialized.\nUser: {self.logged_user} | License: {self.user_expiry}\n")

        self.switch_brand("SAMSUNG")
        threading.Thread(target=self.device_scanner_loop, daemon=True).start()

    # ---------------- BRAND & MODEL SELECTION ----------------
    def switch_brand(self, brand):
        self.active_brand = brand
        for b_name, btn in self.brand_buttons.items():
            if b_name == brand:
                btn.configure(fg_color=ACCENT_BLUE)
            else:
                btn.configure(fg_color=CARD_DARK)

        self.search_var.set("")
        self.populate_model_list()
        models = BRAND_MODELS.get(brand, [f"{brand} Default Mode"])
        self.on_model_click(models)
        self.build_center_functions(brand)

    def populate_model_list(self):
        for w in self.model_scroll.winfo_children():
            w.destroy()

        query = self.search_var.get().strip().lower()
        models = BRAND_MODELS.get(self.active_brand, [f"{self.active_brand} Standard Mode"])

        for m in models:
            if query and query not in m.lower():
                continue
            ctk.CTkButton(
                self.model_scroll,
                text=m,
                anchor="w",
                height=28,
                font=ctk.CTkFont(size=11),
                fg_color=CARD_DARK,
                hover_color=ACCENT_BLUE,
                command=lambda mod=m: self.on_model_click(mod),
            ).pack(fill="x", pady=2, padx=2)

    def on_model_click(self, model_name):
        self.selected_model = model_name
        self.selected_model_banner.configure(text=f"Target: {model_name}")
        for key, guide in TESTPOINT_GUIDES.items():
            if key.lower() in model_name.lower():
                self.log(f"\n[Model Guide - {model_name}]\n  -> {guide}\n")
                break

    def add_section_card(self, title, buttons_list):
        card = ctk.CTkFrame(
            self.center_ops_container, fg_color=CARD_DARK, border_width=1, border_color="#1E293B", corner_radius=6
        )
        card.pack(fill="x", pady=5, padx=2)

        ctk.CTkLabel(
            card, text=title, font=ctk.CTkFont(size=12, weight="bold"), text_color=ACCENT_CYAN
        ).pack(anchor="w", padx=10, pady=(6, 4))

        grid_frame = ctk.CTkFrame(card, fg_color="transparent")
        grid_frame.pack(fill="x", padx=6, pady=(0, 8))

        for idx, (btn_text, btn_color, btn_cmd) in enumerate(buttons_list):
            r = idx // 2
            c = idx % 2
            grid_frame.columnconfigure(c, weight=1)
            ctk.CTkButton(
                grid_frame,
                text=btn_text,
                height=34,
                corner_radius=5,
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=btn_color,
                hover_color=ACCENT_HOVER,
                command=btn_cmd,
            ).grid(row=r, column=c, padx=5, pady=4, sticky="ew")

    def build_center_functions(self, brand):
        for w in self.center_ops_container.winfo_children():
            w.destroy()

        if brand == "SAMSUNG":
            self.add_section_card(
                "SECURITY & FRP OPERATIONS",
                [
                    (
                        "[ADB] Erase FRP (New Security)",
                        ACCENT_ORANGE,
                        lambda: self.run_cmd(
                            [ADB_PATH, "shell", "settings", "put", "secure", "user_setup_complete", "1"]
                        ),
                    ),
                    (
                        "[ADB] Open Settings Menu",
                        ACCENT_BLUE,
                        lambda: self.run_cmd([ADB_PATH, "shell", "am", "start", "-a", "android.settings.SETTINGS"]),
                    ),
                    (
                        "[ADB] Factory Reset Device",
                        ACCENT_RED,
                        lambda: self.run_cmd(
                            [ADB_PATH, "shell", "am", "broadcast", "-a", "android.intent.action.MASTER_CLEAR"]
                        ),
                    ),
                    (
                        "[ADB] Read CSC & Carrier Code",
                        "#1E293B",
                        lambda: self.run_cmd([ADB_PATH, "shell", "getprop", "ro.csc.sales_code"]),
                    ),
                ],
            )
            self.add_section_card(
                "REBOOT & UTILITY",
                [
                    ("[ADB] Reboot Download Mode", ACCENT_BLUE, lambda: self.run_cmd([ADB_PATH, "reboot", "download"])),
                    ("[ADB] Reboot Recovery Mode", "#1E293B", lambda: self.run_cmd([ADB_PATH, "reboot", "recovery"])),
                    ("[ADB] Install APK Package", ACCENT_GREEN, self.install_apk),
                    ("[ADB] Reboot Normal System", "#1E293B", lambda: self.run_cmd([ADB_PATH, "reboot"])),
                ],
            )

        elif brand == "XIAOMI":
            self.add_section_card(
                "SECURITY / MI CLOUD / FRP",
                [
                    (
                        "[ADB] Disable Mi Cloud Service",
                        ACCENT_RED,
                        lambda: self.run_cmd(
                            [ADB_PATH, "shell", "pm", "disable-user", "--user", "0", "com.xiaomi.finddevice"]
                        ),
                    ),
                    (
                        "[EDL] Erase FRP (Qualcomm 9008)",
                        ACCENT_ORANGE,
                        lambda: self.run_cmd(["python", EDL_PATH, "e", "frp"]),
                    ),
                    (
                        "[MTK] Erase FRP (BROM Mode)",
                        ACCENT_ORANGE,
                        lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"]),
                    ),
                    (
                        "[MTK] Format Userdata (Screen Lock)",
                        ACCENT_RED,
                        lambda: self.run_cmd(["python", MTK_PATH, "e", "userdata"]),
                    ),
                ],
            )
            self.add_section_card(
                "FASTBOOT & FIRMWARE FLASHER",
                [
                    ("[FB] Read Full Device Info", ACCENT_BLUE, lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "all"])),
                    ("[FB] Check Anti-Rollback", "#1E293B", lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "anti"])),
                    ("[FB] Reboot to EDL (9008)", ACCENT_ORANGE, lambda: self.run_cmd([FASTBOOT_PATH, "oem", "edl"])),
                    ("[FB] Flash Fastboot ROM (.bat)", ACCENT_GREEN, self.flash_fastboot_bat),
                    ("[FB] Flash Single Partition (.img)", ACCENT_BLUE, self.flash_single_partition),
                    ("[FB] Exit Fastboot / Reboot", "#1E293B", lambda: self.run_cmd([FASTBOOT_PATH, "reboot"])),
                ],
            )

        elif brand in ("OPPO", "VIVO"):
            self.add_section_card(
                f"{brand} / REALME UNLOCK & FRP",
                [
                    (
                        f"[{brand} MTK] Erase FRP Lock",
                        ACCENT_ORANGE,
                        lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"]),
                    ),
                    (
                        f"[{brand} MTK] Safe Format (Keep Data)",
                        ACCENT_BLUE,
                        lambda: self.run_cmd(["python", MTK_PATH, "e", "misc,para"]),
                    ),
                    (
                        f"[{brand} MTK] Factory Reset (Userdata)",
                        ACCENT_RED,
                        lambda: self.run_cmd(["python", MTK_PATH, "e", "userdata"]),
                    ),
                    (
                        f"[{brand} EDL] Format Data (Qualcomm)",
                        ACCENT_RED,
                        lambda: self.run_cmd(["python", EDL_PATH, "e", "userdata"]),
                    ),
                ],
            )
            self.add_section_card(
                "BOOTLOADER & PARTITION TOOLS",
                [
                    ("[MTK] Read Partition Table (GPT)", "#1E293B", lambda: self.run_cmd(["python", MTK_PATH, "printgpt"])),
                    (
                        "[MTK] Unlock Bootloader",
                        ACCENT_BLUE,
                        lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "unlock"]),
                    ),
                    ("[EDL] Erase FRP (Qualcomm 9008)", ACCENT_ORANGE, lambda: self.run_cmd(["python", EDL_PATH, "e", "frp"])),
                    ("[Pinout] Open Test Point Folder", ACCENT_GREEN, self.open_pinouts_folder),
                ],
            )

        elif brand == "HUAWEI":
            self.add_section_card(
                "HUAWEI / HONOR FASTBOOT & SERVICE",
                [
                    (
                        "[FB] Read Build & Firmware Info",
                        ACCENT_BLUE,
                        lambda: self.run_cmd([FASTBOOT_PATH, "oem", "get-build-number"]),
                    ),
                    (
                        "[FB] Check Bootloader Lock State",
                        "#1E293B",
                        lambda: self.run_cmd([FASTBOOT_PATH, "oem", "device-info"]),
                    ),
                    ("[FB] Erase Cache Partition", ACCENT_ORANGE, lambda: self.run_cmd([FASTBOOT_PATH, "erase", "cache"])),
                    ("[FB] Reboot System Normal", ACCENT_GREEN, lambda: self.run_cmd([FASTBOOT_PATH, "reboot"])),
                ],
            )

        elif brand == "MEDIATEK":
            self.add_section_card(
                "MEDIATEK BROM UNIVERSAL FUNCTIONS",
                [
                    ("[MTK] Read Device & GPT Info", ACCENT_BLUE, lambda: self.run_cmd(["python", MTK_PATH, "printgpt"])),
                    ("[MTK] Erase FRP Partition", ACCENT_ORANGE, lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"])),
                    ("[MTK] Format Userdata", ACCENT_RED, lambda: self.run_cmd(["python", MTK_PATH, "e", "userdata"])),
                    (
                        "[MTK] Unlock Bootloader",
                        ACCENT_BLUE,
                        lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "unlock"]),
                    ),
                    (
                        "[MTK] Relock Bootloader",
                        "#1E293B",
                        lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "lock"]),
                    ),
                    ("[MTK] Dump Userdata (.img)", ACCENT_GREEN, lambda: self.dump_userdata_partition("MTK")),
                ],
            )

        elif brand == "QUALCOMM":
            self.add_section_card(
                "QUALCOMM EDL (9008) FUNCTIONS",
                [
                    ("[EDL] Read Partition Table (GPT)", ACCENT_BLUE, lambda: self.run_cmd(["python", EDL_PATH, "printgpt"])),
                    ("[EDL] Erase FRP Partition", ACCENT_ORANGE, lambda: self.run_cmd(["python", EDL_PATH, "e", "frp"])),
                    ("[EDL] Format Userdata", ACCENT_RED, lambda: self.run_cmd(["python", EDL_PATH, "e", "userdata"])),
                    ("[EDL] Flash XML Firmware", ACCENT_GREEN, self.flash_edl_xml),
                    ("[EDL] Dump Userdata (.img)", "#1E293B", lambda: self.dump_userdata_partition("EDL")),
                    ("[EDL] Reset / Reboot Phone", ACCENT_BLUE, lambda: self.run_cmd(["python", EDL_PATH, "reset"])),
                ],
            )

        elif brand == "RECOVERY":
            drives = self.get_removable_drives()
            drive_box = ctk.CTkFrame(
                self.center_ops_container, fg_color=CARD_DARK, border_width=1, border_color="#1E293B", corner_radius=6
            )
            drive_box.pack(fill="x", pady=5, padx=2)
            ctk.CTkLabel(
                drive_box,
                text="SD CARD / USB PENDRIVE RAW RECOVERY (JPG / PNG / PDF)",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=ACCENT_CYAN,
            ).pack(anchor="w", padx=10, pady=(6, 4))

            row_f = ctk.CTkFrame(drive_box, fg_color="transparent")
            row_f.pack(fill="x", padx=10, pady=(0, 8))
            drive_menu = ctk.CTkOptionMenu(row_f, values=drives, width=140, height=32, fg_color=ACCENT_BLUE)
            drive_menu.pack(side="left", padx=(0, 8))
            ctk.CTkButton(
                row_f,
                text="Start Deep Scan",
                height=32,
                fg_color=ACCENT_GREEN,
                command=lambda: self.start_raw_drive_recovery(drive_menu.get()),
            ).pack(side="left", padx=4)
            ctk.CTkButton(
                row_f,
                text="Open Recovered Folder",
                height=32,
                fg_color=ACCENT_BLUE,
                command=self.open_recovery_folder,
            ).pack(side="left", padx=4)

            self.add_section_card(
                "ANDROID PHONE DATA EXTRACTION",
                [
                    ("[ADB] Pull Camera Photos (DCIM)", ACCENT_BLUE, lambda: self.adb_pull_media("DCIM_Photos")),
                    ("[ADB] Pull WhatsApp (Android 11+)", ACCENT_BLUE, lambda: self.adb_pull_media("WhatsApp_New")),
                    ("[ADB] Pull WhatsApp (Old Android)", "#1E293B", lambda: self.adb_pull_media("WhatsApp_Legacy")),
                    ("[MTK] Dump Full Userdata (.img)", ACCENT_ORANGE, lambda: self.dump_userdata_partition("MTK")),
                ],
            )

        elif brand == "DRIVERS":
            self.add_section_card(
                "ENGINE DIAGNOSTICS & CLOUD DRIVER INSTALLER",
                [
                    ("Check All Engines Status", ACCENT_GREEN, self.check_engine_status),
                    ("List Active COM Ports", ACCENT_BLUE, self.list_com_ports),
                    (
                        "Install Qualcomm 9008 Driver",
                        ACCENT_ORANGE,
                        lambda: self.download_and_install_driver(
                            QUALCOMM_URL, "qualcomm_9008_driver_x64.exe", "Qualcomm 9008 Driver"
                        ),
                    ),
                    ("Install MTK VCOM Driver", ACCENT_ORANGE, self.install_mtk_cab_driver),
                    (
                        "Install UsbDk (x64) Driver",
                        ACCENT_ORANGE,
                        lambda: self.download_and_install_driver(
                            USBDK_URL, "UsbDk_1.0.22_x64.msi", "UsbDk x64 Driver"
                        ),
                    ),
                    ("Open Local Drivers Folder", "#1E293B", self.open_drivers_folder),
                ],
            )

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
                block_size = 1024 * 1024
                buffer = b""
                scanned_mb = 0
                recovered_count = 0

                while not self.stop_scan_flag:
                    chunk = disk.read(block_size)
                    if not chunk:
                        break
                    buffer += chunk
                    scanned_mb += 1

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
                        self.log(f"  ... Scanned {scanned_mb} MB | Recovered {recovered_count} files ...\n")

            self.log(f"\n> Deep Scan Finished! Total Files Recovered: {recovered_count}\n")
            os.startfile(out_dir)

        except PermissionError:
            self.log(
                "\n[!] ACCESS DENIED: Run SUnlocker.exe as Administrator for Raw Drive Access.\n"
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

        self.log(f"\n> Extracting {media_type} to: {dest_dir}\n")
        self.run_cmd([ADB_PATH, "pull", remote_path, dest_dir])

    def dump_userdata_partition(self, mode):
        os.makedirs(RECOVERY_DIR, exist_ok=True)
        out_img = os.path.join(RECOVERY_DIR, f"userdata_dump_{datetime.now().strftime('%Y%m%d_%H%M%S')}.img")
        if messagebox.askyesno(
            "Confirm Partition Dump",
            f"Extract full Userdata partition in {mode} mode?\n\nThis may take 10-30 minutes.",
        ):
            if mode == "MTK":
                self.run_cmd(["python", MTK_PATH, "r", "userdata", out_img])
            else:
                self.run_cmd(["python", EDL_PATH, "r", "userdata", out_img])

    def open_recovery_folder(self):
        os.makedirs(RECOVERY_DIR, exist_ok=True)
        os.startfile(RECOVERY_DIR)

    # ---------------- DEVICE INFO & FLASHER ----------------
    def read_full_phone_info(self):
        def task():
            self.progress.start()
            self.log("\n> Reading Connected Device Information...\n")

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
                    self.log(f"  [ADB] {brand} {model} | Android {android} | Bat: {bat_level}\n")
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
                    self.after(0, lambda: self.info_labels["Mode"].configure(text="Fastboot Mode"))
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
                    self.after(0, lambda: self.info_labels["Android/Anti"].configure(text=f"Anti: {anti}"))
                    self.after(0, lambda: self.info_labels["Battery"].configure(text="Fastboot"))
                    self.log(f"  [FASTBOOT] Product: {prod} | BL: {bl_status} | Anti: {anti}\n")
                    self.progress.stop()
                    self.progress.set(0)
                    return
            except Exception:
                pass

            self.log("[!] No ADB or Fastboot device detected!\n")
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
            "Confirm Firmware Flash", f"Flash {os.path.basename(bat_file)}?\nEnsure phone is in Fastboot Mode."
        ):
            return
        fw_dir = os.path.dirname(bat_file)
        env = os.environ.copy()
        env["PATH"] = os.path.dirname(FASTBOOT_PATH) + os.pathsep + env.get("PATH", "")

        def task():
            self.progress.start()
            self.log(f"\n> Flashing: {os.path.basename(bat_file)}...\n")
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
                self.log("> Fastboot Flash Completed!\n")
            except Exception as e:
                self.log(f"[!] Flash Error: {e}\n")
            finally:
                self.progress.stop()
                self.progress.set(0)

        threading.Thread(target=task, daemon=True).start()

    def flash_single_partition(self):
        part_name = ctk.CTkInputDialog(
            text="Enter Partition Name (e.g. boot, recovery, vbmeta):", title="Single Partition Flash"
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
              raw_xml = filedialog.askopenfilename(
            title="Select rawprogram0.xml", filetypes=[("XML Files", "*.xml")]
        )
        if not raw_xml:
            return
        patch_xml = filedialog.askopenfilename(
            title="Select patch0.xml", filetypes=[("XML Files", "*.xml")]
        )
        if not patch_xml:
            return
        fw_images_dir = os.path.dirname(raw_xml)
        if messagebox.askyesno("Confirm EDL Flash", "Connect phone in Qualcomm 9008 Mode.\nStart XML Flash?"):
            self.run_cmd(["python", EDL_PATH, "qfil", raw_xml, patch_xml, fw_images_dir])

    def open_pinouts_folder(self):
        os.makedirs(PINOUTS_DIR, exist_ok=True)
        os.startfile(PINOUTS_DIR)

    # ---------------- DRIVERS & ADMIN ----------------
    def download_and_install_driver(self, url, filename, label_name):
        def task():
            os.makedirs(DRIVERS_DIR, exist_ok=True)
            dest_path = os.path.join(DRIVERS_DIR, filename)

            if not os.path.exists(dest_path):
                self.progress.start()
                self.log(f"\n> Downloading {label_name}...\n")
                try:
                    res = requests.get(url, stream=True, timeout=40)
                    res.raise_for_status()
                    with open(dest_path, "wb") as f:
                        for chunk in res.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                    self.log(f"  [OK] Downloaded: {filename}\n")
                except Exception as e:
                    self.log(f"  [!] Download Failed: {e}\n")
                    self.progress.stop()
                    self.progress.set(0)
                    return
                finally:
                    self.progress.stop()
                    self.progress.set(0)

            self.log(f"> Launching {label_name}...\n")
            try:
                os.startfile(dest_path)
            except Exception as e:
                self.log(f"  [!] Error: {e}\n")

        threading.Thread(target=task, daemon=True).start()

    def install_mtk_cab_driver(self):
        def task():
            os.makedirs(DRIVERS_DIR, exist_ok=True)
            cab_path = os.path.join(DRIVERS_DIR, "mtk_vcom_win10.cab")
            extract_dir = os.path.join(DRIVERS_DIR, "MTK_VCOM_Extracted")
            os.makedirs(extract_dir, exist_ok=True)

            self.progress.start()
            if not os.path.exists(cab_path):
                self.log("\n> Downloading MediaTek VCOM Driver...\n")
                try:
                    res = requests.get(MTK_CAB_URL, stream=True, timeout=40)
                    res.raise_for_status()
                    with open(cab_path, "wb") as f:
                        for chunk in res.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                except Exception as e:
                    self.log(f"  [!] Download Failed: {e}\n")
                    self.progress.stop()
                    self.progress.set(0)
                    return

            self.log("> Installing MTK VCOM Driver...\n")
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
                self.log(proc.stdout + proc.stderr + "\n> MTK VCOM Finished!\n")
            except Exception as e:
                self.log(f"  [!] Error: {e}\n")
            finally:
                self.progress.stop()
                self.progress.set(0)

        threading.Thread(target=task, daemon=True).start()

    def open_drivers_folder(self):
        os.makedirs(DRIVERS_DIR, exist_ok=True)
        os.startfile(DRIVERS_DIR)

    def check_engine_status(self):
        self.log("\n=== ENGINE STATUS CHECK ===\n")
        checks = {
            "ADB Engine": os.path.exists(ADB_PATH),
            "Fastboot Engine": os.path.exists(FASTBOOT_PATH),
            "MediaTek Engine": os.path.exists(MTK_PATH),
            "Qualcomm EDL Engine": os.path.exists(EDL_PATH),
        }
        for name, exists in checks.items():
            status = "[READY]" if exists else "[MISSING]"
            self.log(f"  {name}: {status}\n")

        try:
            import usb.core
            self.log("  PyUSB Library: [INSTALLED]\n")
        except ImportError:
            self.log("  PyUSB Library: [MISSING]\n")

    def open_admin_panel(self):
        admin_win = ctk.CTkToplevel(self)
        admin_win.title("SUnlocker Admin Control - Users & License Expiry")
        admin_win.geometry("880x550")
        admin_win.configure(fg_color=BG_DARK)
        admin_win.attributes("-topmost", True)

        admin_tabs = ctk.CTkTabview(
            admin_win, width=850, height=480, fg_color=CARD_DARK, segmented_button_selected_color=ACCENT_BLUE
        )
        admin_tabs.pack(padx=12, pady=8, fill="both", expand=True)
        admin_tabs.add("Pending Requests")
        admin_tabs.add("Active Users & Expiry")

        req_tab = admin_tabs.tab("Pending Requests")
        req_scroll = ctk.CTkScrollableFrame(req_tab, width=810, height=400, fg_color=BG_DARK)
        req_scroll.pack(padx=10, pady=8, fill="both", expand=True)

        users_tab = admin_tabs.tab("Active Users & Expiry")
        users_scroll = ctk.CTkScrollableFrame(users_tab, width=810, height=400, fg_color=BG_DARK)
        users_scroll.pack(padx=10, pady=8, fill="both", expand=True)

        def load_all_admin_data():
            for w in req_scroll.winfo_children():
                w.destroy()
            try:
                reqs = requests.get(f"{FIREBASE_URL}/requests.json", timeout=8).json()
                if not reqs:
                    ctk.CTkLabel(req_scroll, text="No pending requests.", text_color="gray").pack(pady=20)
                else:
                    for uname, info in reqs.items():
                        card = ctk.CTkFrame(req_scroll, fg_color=CARD_DARK, border_width=1, border_color="#1E293B")
                        card.pack(fill="x", pady=5, padx=5)
                        txt = f"User: {uname}  |  HWID: {info.get('hwid')}  |  Date: {info.get('date')}"
                        ctk.CTkLabel(card, text=txt, font=ctk.CTkFont(size=12, weight="bold")).pack(
                            side="left", padx=10, pady=10
                        )
                        plan_menu = ctk.CTkOptionMenu(
                            card,
                            values=["Permanent", "30 Days", "90 Days", "1 Year"],
                            width=120,
                            height=28,
                            fg_color=ACCENT_BLUE,
                        )
                        plan_menu.pack(side="left", padx=8)
                        ctk.CTkButton(
                            card,
                            text="Reject",
                            width=70,
                            height=28,
                            fg_color=ACCENT_RED,
                            command=lambda u=uname: reject_user(u),
                        ).pack(side="right", padx=(4, 10))
                        ctk.CTkButton(
                            card,
                            text="Accept",
                            width=80,
                            height=28,
                            fg_color=ACCENT_GREEN,
                            command=lambda u=uname, i=info, pm=plan_menu: accept_user(u, i, pm.get()),
                        ).pack(side="right", padx=4)
            except Exception as e:
                ctk.CTkLabel(req_scroll, text=f"Error: {e}", text_color="red").pack(pady=20)

            for w in users_scroll.winfo_children():
                w.destroy()
            try:
                users = requests.get(f"{FIREBASE_URL}/users.json", timeout=8).json()
                if not users:
                    ctk.CTkLabel(users_scroll, text="No active users.", text_color="gray").pack(pady=20)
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
                        exp_entry = ctk.CTkEntry(ucard, width=115, height=28, border_color=ACCENT_BLUE)
                        exp_entry.insert(0, uinfo.get("expiry", "Permanent"))
                        exp_entry.pack(side="left", padx=6)
                        ctk.CTkButton(
                            ucard,
                            text="Save Exp",
                            width=75,
                            height=28,
                            fg_color=ACCENT_BLUE,
                            command=lambda u=uname, e=exp_entry: update_expiry(u, e.get().strip().replace("/", "-")),
                        ).pack(side="left", padx=4)
                        blk_txt = "Block" if is_active else "Unblock"
                        blk_col = ACCENT_ORANGE if is_active else ACCENT_GREEN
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
                            fg_color=ACCENT_RED,
                            command=lambda u=uname: delete_user(u),
                        ).pack(side="right", padx=(4, 10))
            except Exception as e:
                ctk.CTkLabel(users_scroll, text=f"Error: {e}", text_color="red").pack(pady=20)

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
            load_all_admin_data()

        def update_expiry(uname, new_exp):
            if not new_exp:
                new_exp = "Permanent"
            requests.patch(f"{FIREBASE_URL}/users/{uname}.json", json={"expiry": new_exp}, timeout=8)
            self.log(f"[ADMIN] Updated {uname} -> {new_exp}\n")
            load_all_admin_data()

        def toggle_block(uname, new_status):
            requests.patch(f"{FIREBASE_URL}/users/{uname}.json", json={"active": new_status}, timeout=8)
            load_all_admin_data()

        def delete_user(uname):
            if messagebox.askyesno("Confirm Delete", f"Remove user '{uname}'?", parent=admin_win):
                requests.delete(f"{FIREBASE_URL}/users/{uname}.json", timeout=8)
                load_all_admin_data()

        ctk.CTkButton(
            admin_win, text="Refresh Lists", width=150, fg_color=ACCENT_BLUE, command=load_all_admin_data
        ).pack(pady=(0, 8))
        threading.Thread(target=load_all_admin_data, daemon=True).start()

    def install_apk(self):
        apk_path = filedialog.askopenfilename(title="Select APK File", filetypes=[("Android Package", "*.apk")])
        if apk_path:
            self.run_cmd([ADB_PATH, "install", "-r", apk_path])

    def save_log(self):
        log_content = self.log_box.get("1.0", "end").strip()
        if not log_content:
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=f"SUnlocker_Log_{timestamp}.txt",
            filetypes=[("Text File", "*.txt")],
        )
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"=== SUNLOCKER REPORT (Developer by Sajith) ===\n{log_content}")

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
            self.log("\n[!] Operation Stopped.\n")

    def list_com_ports(self):
        self.log("\n> Active COM Ports:\n")
        ports = serial.tools.list_ports.comports()
        if not ports:
            self.log("  No COM ports found.\n")
        for p in ports:
            self.log(f"  {p.device} - {p.description}\n")

    def device_scanner_loop(self):
        while True:
            found_status = "  Waiting for USB Device / COM Port...  "
            status_color = "#FBBF24"

            ports = serial.tools.list_ports.comports()
            for port in ports:
                desc = port.description
                keywords = ["MEDIATEK", "PRELOADER", "VCOM", "QUALCOMM", "9008", "SAMSUNG", "MODEM", "USB SERIAL", "HUAWEI"]
                if any(k in desc.upper() for k in keywords):
                    found_status = f"  COM Connected: {desc}  "
                    status_color = "#2ECC71"
                    break

            if status_color == "#FBBF24" and os.path.exists(ADB_PATH):
                try:
                    res = subprocess.check_output(
                        [ADB_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True
                    )
                    lines = [line.strip() for line in res.splitlines() if "\tdevice" in line]
                    if lines:
                        dev_id = lines.split("\t")
                        found_status = f"  ADB Connected: {dev_id}  "
                        status_color = "#2ECC71"
                except Exception:
                    pass

            if status_color == "#FBBF24" and os.path.exists(FASTBOOT_PATH):
                try:
                    res = subprocess.check_output(
                        [FASTBOOT_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True
                    )
                    if res.strip():
                        fb_id = res.strip().split()
                        found_status = f"  Fastboot Connected: {fb_id}  "
                        status_color = ACCENT_CYAN
                except Exception:
                    pass

            self.status_label.configure(text=found_status, text_color=status_color)
            time.sleep(2)

    def run_cmd(self, cmd_list):
        threading.Thread(target=self._execute, args=(cmd_list,), daemon=True).start()

    def _execute(self, cmd_list):
        self.progress.start()
        self.log(f"\n> Executing: {' '.join(cmd_list)}\n")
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
            self.log("> Done.\n")
        except Exception as e:
            self.log(f"Error: {str(e)}\n")
        finally:
            self.progress.stop()
            self.progress.set(0)

if __name__ == "__main__":
    app = SUnlockerApp()
    app.mainloop()

ProUnlockTool = SUnlockerApp
