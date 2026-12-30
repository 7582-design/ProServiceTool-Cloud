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

CURRENT_VERSION = "8.0"

# Firebase Realtime Database URL
FB_HOST = "proservicetool-default-rtdb" + ".firebaseio" + ".com"
FIREBASE_URL = f"https://{FB_HOST}"

# Admin Credentials (அட்மின் மட்டுமே Expiry / Permanent மாற்ற முடியும்)
ADMIN_USER = "admin"
ADMIN_PASS = "12345"

# SUnlocker Logo Theme Colors
BG_DARK = "#060B14"
CARD_DARK = "#0D1626"
SIDEBAR_DARK = "#09101D"
CYAN_PRIMARY = "#0096C7"
CYAN_HOVER = "#00B4D8"
CYAN_GLOW = "#48CAE4"
SILVER_TEXT = "#E2E8F0"

def get_base_path():
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        internal_dir = os.path.join(exe_dir, "_internal")
        if os.path.exists(os.path.join(internal_dir, "tools")):
            return internal_dir
        return exe_dir
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_path()
ADB_PATH = os.path.join(BASE_DIR, "tools", "platform-tools", "adb.exe")
FASTBOOT_PATH = os.path.join(BASE_DIR, "tools", "platform-tools", "fastboot.exe")
MTK_PATH = os.path.join(BASE_DIR, "tools", "mtkclient", "mtk.py")
EDL_PATH = os.path.join(BASE_DIR, "tools", "edl", "edl.py")

def get_hwid():
    try:
        cmd = "wmic csproduct get uuid"
        lines = subprocess.check_output(cmd, shell=True, creationflags=subprocess.CREATE_NO_WINDOW, text=True).splitlines()
        for line in lines:
            val = line.strip()
            if val and val.upper() != "UUID" and "FFFF" not in val:
                return hashlib.sha256(val.encode()).hexdigest()[:16].upper()
    except Exception:
        pass
    pc_info = os.environ.get("COMPUTERNAME", "PC") + os.environ.get("USERNAME", "USER") + os.environ.get("PROCESSOR_IDENTIFIER", "CPU")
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

    # ================= 1. USER LOGIN & REQUEST ACCESS SCREEN =================
    def build_auth_ui(self):
        self.auth_frame = ctk.CTkFrame(self, fg_color=CARD_DARK, border_width=2, border_color=CYAN_PRIMARY, corner_radius=15)
        self.auth_frame.pack(fill="both", expand=True, padx=20, pady=(20, 8))

        title_row = ctk.CTkFrame(self.auth_frame, fg_color="transparent")
        title_row.pack(pady=(15, 2))
        ctk.CTkLabel(title_row, text="S", font=ctk.CTkFont(size=28, weight="bold"), text_color=CYAN_GLOW).pack(side="left")
        ctk.CTkLabel(title_row, text="Unlocker", font=ctk.CTkFont(size=28, weight="bold"), text_color="white").pack(side="left")

        ctk.CTkLabel(self.auth_frame, text=f"PC HWID: {self.pc_hwid}", font=ctk.CTkFont(size=11, weight="bold"), text_color=CYAN_GLOW).pack(pady=(0, 8))

        self.tabview = ctk.CTkTabview(
            self.auth_frame,
            width=390,
            height=275,
            fg_color=BG_DARK,
            segmented_button_fg_color=SIDEBAR_DARK,
            segmented_button_selected_color=CYAN_PRIMARY,
            segmented_button_selected_hover_color=CYAN_HOVER
        )
        self.tabview.pack(padx=12, pady=5)
        self.tabview.add("User Login")
        self.tabview.add("Request Access")

        # --- TAB 1: USER LOGIN ---
        login_tab = self.tabview.tab("User Login")
        self.login_user_entry = ctk.CTkEntry(login_tab, placeholder_text="Enter Username", width=280, height=38, border_color=CYAN_PRIMARY)
        self.login_user_entry.pack(pady=(20, 8))

        self.login_pass_entry = ctk.CTkEntry(login_tab, placeholder_text="Enter Password", show="*", width=280, height=38, border_color=CYAN_PRIMARY)
        self.login_pass_entry.pack(pady=8)

        self.login_msg = ctk.CTkLabel(login_tab, text="", text_color="#FF5252", font=ctk.CTkFont(size=12))
        self.login_msg.pack(pady=4)

        self.login_btn = ctk.CTkButton(login_tab, text="LOGIN TO SUNLOCKER", width=280, height=40, fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, font=ctk.CTkFont(weight="bold"), command=self.start_login)
        self.login_btn.pack(pady=8)

        # --- TAB 2: NEW USER REQUEST ACCESS (NO EXPIRY CHOICE FOR USER) ---
        req_tab = self.tabview.tab("Request Access")
        self.req_user_entry = ctk.CTkEntry(req_tab, placeholder_text="Create Username (e.g. ravi_mobile)", width=280, height=38, border_color=CYAN_PRIMARY)
        self.req_user_entry.pack(pady=(16, 8))

        self.req_pass_entry = ctk.CTkEntry(req_tab, placeholder_text="Create Password", width=280, height=38, border_color=CYAN_PRIMARY)
        self.req_pass_entry.pack(pady=8)

        self.req_msg = ctk.CTkLabel(req_tab, text="Admin will set your license duration after approval.", text_color="#94A3B8", font=ctk.CTkFont(size=11))
        self.req_msg.pack(pady=4)

        self.req_btn = ctk.CTkButton(req_tab, text="SEND REQUEST TO ADMIN", width=280, height=40, fg_color="#0077B6", hover_color=CYAN_HOVER, font=ctk.CTkFont(weight="bold"), command=self.start_request)
        self.req_btn.pack(pady=8)

        # Footer on Auth Screen
        self.auth_footer = ctk.CTkLabel(self, text="Developer by Sajith", font=ctk.CTkFont(size=12, weight="bold"), text_color=CYAN_GLOW)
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
                "status": "pending"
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

                expiry = user_data.get("expiry", "Permanent")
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

    # ================= 2. MAIN SUNLOCKER UI =================
    def launch_main_app(self):
        self.auth_frame.destroy()
        self.auth_footer.destroy()
        self.title(f"SUnlocker v{CURRENT_VERSION} | User: {self.logged_user} | License: {self.user_expiry}")
        self.geometry("1080x670")
        self.resizable(True, True)

        # Bottom Footer Bar ("Developer by Sajith")
        self.footer_bar = ctk.CTkFrame(self, height=28, fg_color=SIDEBAR_DARK, corner_radius=0)
        self.footer_bar.pack(side="bottom", fill="x")
        ctk.CTkLabel(self.footer_bar, text="Developer by Sajith", font=ctk.CTkFont(size=12, weight="bold"), text_color=CYAN_GLOW).pack(side="right", padx=20, pady=3)
        ctk.CTkLabel(self.footer_bar, text=f"SUnlocker Official v{CURRENT_VERSION}", font=ctk.CTkFont(size=11), text_color="#64748B").pack(side="left", padx=20, pady=3)

        # Left Sidebar
        self.sidebar = ctk.CTkFrame(self, width=215, fg_color=SIDEBAR_DARK, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        brand_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_box.pack(pady=(20, 4))
        ctk.CTkLabel(brand_box, text="S", font=ctk.CTkFont(size=26, weight="bold"), text_color=CYAN_GLOW).pack(side="left")
        ctk.CTkLabel(brand_box, text="Unlocker", font=ctk.CTkFont(size=26, weight="bold"), text_color="white").pack(side="left")

        ctk.CTkLabel(self.sidebar, text=f"User: {self.logged_user}\nValid Till: {self.user_expiry}", font=ctk.CTkFont(size=11, weight="bold"), text_color="#2ECC71").pack(pady=(0, 15))

        ctk.CTkButton(self.sidebar, text="ADB / App Manager", fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, command=lambda: self.select_tab("ADB")).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Samsung Pro", fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, command=lambda: self.select_tab("Samsung")).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Xiaomi / Redmi", fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, command=lambda: self.select_tab("Xiaomi")).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="MediaTek (MTK)", fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, command=lambda: self.select_tab("MTK")).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Qualcomm (EDL)", fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, command=lambda: self.select_tab("Qualcomm")).pack(pady=5, padx=15, fill="x")

        if self.is_admin:
            ctk.CTkButton(self.sidebar, text="ADMIN CONTROL PANEL", fg_color="#D90429", hover_color="#EF233C", font=ctk.CTkFont(weight="bold"), command=self.open_admin_panel).pack(pady=(16, 5), padx=15, fill="x")

        ctk.CTkLabel(self.sidebar, text="Utilities & Reports", font=ctk.CTkFont(size=12, weight="bold"), text_color="#64748B").pack(pady=(15, 5))
        ctk.CTkButton(self.sidebar, text="Device Manager", fg_color="#1E293B", hover_color="#334155", command=self.open_devmgmt).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Export Log Report", fg_color="#0077B6", hover_color=CYAN_HOVER, command=self.save_log).pack(pady=5, padx=15, fill="x")

        # Right Main Content Area
        self.main_frame = ctk.CTkFrame(self, fg_color=BG_DARK)
        self.main_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        self.status_bar = ctk.CTkFrame(self.main_frame, height=42, fg_color=CARD_DARK, border_width=1, border_color=CYAN_PRIMARY)
        self.status_bar.pack(fill="x", padx=10, pady=(6, 6))

        self.status_label = ctk.CTkLabel(self.status_bar, text="Scanning for USB Devices & COM Ports...", font=ctk.CTkFont(size=13, weight="bold"), text_color="#F39C12")
        self.status_label.pack(side="left", padx=15, pady=8)

        ctk.CTkLabel(self.status_bar, text="SUnlocker Cloud: Online", font=ctk.CTkFont(size=12, weight="bold"), text_color=CYAN_GLOW).pack(side="right", padx=15, pady=8)

        self.middle_container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.middle_container.pack(fill="x", padx=10, pady=5)

        self.action_frame = ctk.CTkFrame(self.middle_container, fg_color=CARD_DARK, border_width=1, border_color="#1E293B")
        self.action_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.info_card = ctk.CTkFrame(self.middle_container, width=275, fg_color=CARD_DARK, border_width=1, border_color=CYAN_PRIMARY)
        self.info_card.pack(side="right", fill="y")
        self.info_card.pack_propagate(False)

        ctk.CTkLabel(self.info_card, text="DEVICE INFO", font=ctk.CTkFont(size=14, weight="bold"), text_color=CYAN_GLOW).pack(pady=(10, 5))

        self.info_labels = {}
        for field in ["Brand", "Model", "Android", "Security", "Serial", "Battery"]:
            row = ctk.CTkFrame(self.info_card, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=2)
            ctk.CTkLabel(row, text=f"{field}:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#94A3B8", width=65, anchor="w").pack(side="left")
            val_lbl = ctk.CTkLabel(row, text="---", font=ctk.CTkFont(size=12), text_color="white", anchor="w")
            val_lbl.pack(side="left", fill="x", expand=True)
            self.info_labels[field] = val_lbl

        ctk.CTkButton(self.info_card, text="Read Phone Info", height=30, fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, command=self.read_full_phone_info).pack(pady=(10, 10), padx=15, fill="x")

        self.progress = ctk.CTkProgressBar(self.main_frame, mode="indeterminate", height=8, progress_color=CYAN_GLOW)
        self.progress.pack(fill="x", padx=10, pady=(4, 4))
        self.progress.set(0)

        self.log_header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.log_header.pack(fill="x", padx=10, pady=(2, 0))
        ctk.CTkLabel(self.log_header, text="Operation Console:", font=ctk.CTkFont(weight="bold"), text_color=SILVER_TEXT).pack(side="left")

        ctk.CTkButton(self.log_header, text="Clear Log", width=80, height=26, fg_color="#334155", command=self.clear_log).pack(side="right", padx=(5, 0))
        ctk.CTkButton(self.log_header, text="STOP PROCESS", width=110, height=26, fg_color="#D90429", hover_color="#EF233C", command=self.stop_process).pack(side="right")

        self.log_box = ctk.CTkTextbox(self.main_frame, fg_color=CARD_DARK, border_width=1, border_color="#1E293B", text_color=SILVER_TEXT)
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(5, 5))
        self.log(f"Welcome to SUnlocker v{CURRENT_VERSION} | User: {self.logged_user} | Valid Till: {self.user_expiry}\n")

        self.select_tab("ADB")
        threading.Thread(target=self.device_scanner_loop, daemon=True).start()

    # ================= 3. ADMIN PANEL (ONLY ADMIN SETS EXPIRY / PERMANENT) =================
    def open_admin_panel(self):
        admin_win = ctk.CTkToplevel(self)
        admin_win.title("SUnlocker Admin Control - Users & License Expiry")
        admin_win.geometry("880x550")
        admin_win.configure(fg_color=BG_DARK)
        admin_win.attributes("-topmost", True)

        admin_tabs = ctk.CTkTabview(
            admin_win,
            width=850,
            height=480,
            fg_color=CARD_DARK,
            segmented_button_selected_color=CYAN_PRIMARY
        )
        admin_tabs.pack(padx=12, pady=8, fill="both", expand=True)
        admin_tabs.add("Pending Requests")
        admin_tabs.add("Active Users & Expiry")

        # --- TAB 1: PENDING REQUESTS ---
        req_tab = admin_tabs.tab("Pending Requests")
        ctk.CTkLabel(req_tab, text="Select Duration (Permanent or Days) before clicking Accept:", font=ctk.CTkFont(size=12, weight="bold"), text_color=CYAN_GLOW).pack(pady=(2, 4))
        req_scroll = ctk.CTkScrollableFrame(req_tab, width=810, height=380, fg_color=BG_DARK)
        req_scroll.pack(padx=10, pady=5, fill="both", expand=True)

        # --- TAB 2: ACTIVE USERS & EXPIRY MANAGEMENT ---
        users_tab = admin_tabs.tab("Active Users & Expiry")
        ctk.CTkLabel(users_tab, text="Admin Only: Edit Expiry Date (YYYY-MM-DD or Permanent) and click Save Exp", font=ctk.CTkFont(size=12, weight="bold"), text_color=CYAN_GLOW).pack(pady=(2, 4))
        users_scroll = ctk.CTkScrollableFrame(users_tab, width=810, height=380, fg_color=BG_DARK)
        users_scroll.pack(padx=10, pady=5, fill="both", expand=True)

        def load_all_admin_data():
            # 1. Load Requests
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
                        ctk.CTkLabel(card, text=txt, font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=10, pady=12)

                        plan_menu = ctk.CTkOptionMenu(card, values=["Permanent", "30 Days", "90 Days", "1 Year"], width=120, height=30, fg_color=CYAN_PRIMARY)
                        plan_menu.pack(side="left", padx=8)

                        ctk.CTkButton(card, text="Reject", width=75, height=30, fg_color="#D90429", hover_color="#EF233C", command=lambda u=uname: reject_user(u)).pack(side="right", padx=(5, 10), pady=8)
                        ctk.CTkButton(card, text="Accept", width=85, height=30, fg_color="#27AE60", hover_color="#1E8449", command=lambda u=uname, i=info, pm=plan_menu: accept_user(u, i, pm.get())).pack(side="right", padx=5, pady=8)
            except Exception as e:
                ctk.CTkLabel(req_scroll, text=f"Error loading requests: {e}", text_color="red").pack(pady=20)

            # 2. Load Active Users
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

                        ctk.CTkLabel(ucard, text=f"{uname} ({uinfo.get('hwid')})", font=ctk.CTkFont(size=12, weight="bold"), width=235, anchor="w").pack(side="left", padx=10, pady=10)
                        ctk.CTkLabel(ucard, text=st_txt, font=ctk.CTkFont(size=11, weight="bold"), text_color=st_col, width=65).pack(side="left", padx=4)

                        exp_entry = ctk.CTkEntry(ucard, width=115, height=28, border_color=CYAN_PRIMARY)
                        exp_entry.insert(0, uinfo.get("expiry", "Permanent"))
                        exp_entry.pack(side="left", padx=6)

                        ctk.CTkButton(ucard, text="Save Exp", width=75, height=28, fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, command=lambda u=uname, e=exp_entry: update_expiry(u, e.get().strip())).pack(side="left", padx=4)

                        blk_txt = "Block" if is_active else "Unblock"
                        blk_col = "#D35400" if is_active else "#27AE60"
                        ctk.CTkButton(ucard, text=blk_txt, width=70, height=28, fg_color=blk_col, command=lambda u=uname, st=not is_active: toggle_block(u, st)).pack(side="left", padx=4)
                        ctk.CTkButton(ucard, text="Delete", width=65, height=28, fg_color="#D90429", command=lambda u=uname: delete_user(u)).pack(side="right", padx=(4, 10))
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
                "approved_on": datetime.now().strftime("%Y-%m-%d")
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

        ctk.CTkButton(admin_win, text="Refresh All Lists", width=160, fg_color=CYAN_PRIMARY, hover_color=CYAN_HOVER, command=load_all_admin_data).pack(pady=(0, 8))
        threading.Thread(target=load_all_admin_data, daemon=True).start()

    def read_full_phone_info(self):
        def task():
            self.progress.start()
            self.log("\n> Reading Full Device Information via ADB...\n")
            props = {
                "Brand": ["shell", "getprop", "ro.product.brand"],
                "Model": ["shell", "getprop", "ro.product.model"],
                "Android": ["shell", "getprop", "ro.build.version.release"],
                "Security": ["shell", "getprop", "ro.build.version.security_patch"],
                "Serial": ["get-serialno"]
            }
            try:
                for key, cmd in props.items():
                    out = subprocess.check_output([ADB_PATH] + cmd, creationflags=subprocess.CREATE_NO_WINDOW, text=True).strip()
                    val = out if out else "N/A"
                    self.after(0, lambda k=key, v=val: self.info_labels[k].configure(text=v))
                    self.log(f"  {key}: {val}\n")

                bat_out = subprocess.check_output([ADB_PATH, "shell", "dumpsys", "battery"], creationflags=subprocess.CREATE_NO_WINDOW, text=True)
                bat_level = "N/A"
                for line in bat_out.splitlines():
                    if "level:" in line:
                        bat_level = line.split(":")[1].strip() + "%"
                        break
                self.after(0, lambda: self.info_labels["Battery"].configure(text=bat_level))
                self.log(f"  Battery: {bat_level}\n> Info Read Complete.\n")
            except Exception:
                self.log("Error: Connect phone in ADB Mode with USB Debugging ON!\n")
            finally:
                self.progress.stop()
                self.progress.set(0)

        threading.Thread(target=task, daemon=True).start()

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
        file_path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile=f"SUnlocker_Report_{timestamp}.txt", filetypes=[("Text File", "*.txt")])
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"=== SUNLOCKER MOBILE UTILITY REPORT ===\nDeveloper by Sajith\nTechnician: {self.logged_user}\nDate: {datetime.now()}\n=======================================\n\n")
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
        if self.current_process and self.current_process.poll() is None:
            self.current_process.terminate()
            self.progress.stop()
            self.progress.set(0)
            self.log("\n[!] Process Stopped by User.\n")
        else:
            self.log("\n[i] No active process running.\n")

    def device_scanner_loop(self):
        while True:
            found_status = "Waiting for USB Device / COM Port..."
            status_color = "#94A3B8"

            ports = serial.tools.list_ports.comports()
            for port in ports:
                desc = port.description
                if any(k in desc.upper() for k in ["MEDIATEK", "PRELOADER", "VCOM", "QUALCOMM", "9008", "SAMSUNG", "MODEM", "USB SERIAL"]):
                    found_status = f"COM Port Connected: {desc}"
                    status_color = "#2ECC71"
                    break

            if status_color == "#94A3B8" and os.path.exists(ADB_PATH):
                try:
                    res = subprocess.check_output([ADB_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True)
                    lines = [line.strip() for line in res.splitlines() if "\tdevice" in line]
                    if lines:
                        dev_id = lines[0].split("\t")[0]
                        found_status = f"ADB Mode Connected: {dev_id}"
                        status_color = "#2ECC71"
                except Exception:
                    pass

            if status_color == "#94A3B8" and os.path.exists(FASTBOOT_PATH):
                try:
                    res = subprocess.check_output([FASTBOOT_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True)
                    if res.strip():
                        fb_id = res.strip().split()[0]
                        found_status = f"Fastboot Mode Connected: {fb_id}"
                        status_color = CYAN_GLOW
                except Exception:
                    pass

            self.status_label.configure(text=found_status, text_color=status_color)
            time.sleep(2)

    def select_tab(self, brand):
        for widget in self.action_frame.winfo_children():
            widget.destroy()

        ctk.CTkLabel(self.action_frame, text=f"{brand} Operations", font=ctk.CTkFont(size=16, weight="bold"), text_color=CYAN_GLOW).grid(row=0, column=0, columnspan=3, pady=(10, 10), padx=12, sticky="w")

        if brand == "ADB":
            ctk.CTkButton(self.action_frame, text="Check Devices", fg_color="#1E293B", hover_color=CYAN_PRIMARY, command=lambda: self.run_cmd([ADB_PATH, "devices"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Install APK File", fg_color="#0077B6", hover_color=CYAN_HOVER, command=self.install_apk).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Normal", fg_color="#1E293B", hover_color=CYAN_PRIMARY, command=lambda: self.run_cmd([ADB_PATH, "reboot"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Recovery", fg_color="#1E293B", hover_color=CYAN_PRIMARY, command=lambda: self.run_cmd([ADB_PATH, "reboot", "recovery"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Bootloader", fg_color="#1E293B", hover_color=CYAN_PRIMARY, command=lambda: self.run_cmd([ADB_PATH, "reboot", "bootloader"])).grid(row=2, column=1, padx=8, pady=8)

        elif brand == "Samsung":
            ctk.CTkButton(self.action_frame, text="Read CSC Code", fg_color="#1E293B", hover_color=CYAN_PRIMARY, command=lambda: self.run_cmd([ADB_PATH, "shell", "getprop", "ro.csc.sales_code"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Download Mode", fg_color="#0077B6", hover_color=CYAN_HOVER, command=lambda: self.run_cmd([ADB_PATH, "reboot", "download"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="ADB FRP Bypass", fg_color="#D35400", command=lambda: self.run_cmd([ADB_PATH, "shell", "settings", "put", "secure", "user_setup_complete", "1"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Open Settings (ADB)", fg_color="#0096C7", command=lambda: self.run_cmd([ADB_PATH, "shell", "am", "start", "-a", "android.settings.SETTINGS"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Factory Reset (ADB)", fg_color="#D90429", command=lambda: self.run_cmd([ADB_PATH, "shell", "am", "broadcast", "-a", "android.intent.action.MASTER_CLEAR"])).grid(row=2, column=1, padx=8, pady=8)

        elif brand == "Xiaomi":
            ctk.CTkButton(self.action_frame, text="Fastboot Read Info", fg_color="#0077B6", command=lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "product"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Bootloader Status", fg_color="#0077B6", command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "device-info"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Check Anti-Rollback", fg_color="#D35400", command=lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "anti"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot to EDL", fg_color="#D90429", command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "edl"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Disable Mi Cloud", fg_color="#6A040F", command=lambda: self.run_cmd([ADB_PATH, "shell", "pm", "disable-user", "--user", "0", "com.xiaomi.finddevice"])).grid(row=2, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Exit Fastboot", fg_color="#0077B6", command=lambda: self.run_cmd([FASTBOOT_PATH, "reboot"])).grid(row=2, column=2, padx=8, pady=8)

        elif brand == "MTK":
            ctk.CTkButton(self.action_frame, text="MTK Read Info", fg_color="#D35400", command=lambda: self.run_cmd(["python", MTK_PATH, "printgpt"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="MTK Erase FRP", fg_color="#D90429", command=lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="MTK Format Userdata", fg_color="#D90429", command=lambda: self.run_cmd(["python", MTK_PATH, "e", "userdata"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Unlock Bootloader", fg_color="#0077B6", command=lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "unlock"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Relock Bootloader", fg_color="#1E293B", command=lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "lock"])).grid(row=2, column=1, padx=8, pady=8)

        elif brand == "Qualcomm":
            ctk.CTkButton(self.action_frame, text="EDL Read Info", fg_color="#0077B6", command=lambda: self.run_cmd(["python", EDL_PATH, "printgpt"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="EDL Erase FRP", fg_color="#D90429", command=lambda: self.run_cmd(["python", EDL_PATH, "e", "frp"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="EDL Format Userdata", fg_color="#D90429", command=lambda: self.run_cmd(["python", EDL_PATH, "e", "userdata"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="EDL Reset / Reboot", fg_color="#0077B6", command=lambda: self.run_cmd(["python", EDL_PATH, "reset"])).grid(row=2, column=0, padx=8, pady=8)

    def run_cmd(self, cmd_list):
        threading.Thread(target=self._execute, args=(cmd_list,), daemon=True).start()

    def _execute(self, cmd_list):
        self.progress.start()
        self.log(f"\n> Running: {' '.join(cmd_list)}\n")
        try:
            self.current_process = subprocess.Popen(cmd_list, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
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
