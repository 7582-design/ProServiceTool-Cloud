import customtkinter as ctk
import subprocess
import threading
import serial.tools.list_ports
import requests
from datetime import datetime
from tkinter import messagebox, filedialog
import time
import os
import sys

CURRENT_VERSION = "5.0"
DOMAIN = "raw." + "githubusercontent" + ".com"
GITHUB_USER = "7582-design"
REPO_NAME = "ProServiceTool-Cloud"

CLOUD_VERSION_URL = f"https://{DOMAIN}/{GITHUB_USER}/{REPO_NAME}/main/version.json"
CLOUD_USERS_URL = f"https://{DOMAIN}/{GITHUB_USER}/{REPO_NAME}/main/users.json"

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

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class ProUnlockTool(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"ProService Mobile Utility v{CURRENT_VERSION} - Login")
        self.geometry("420x360")
        self.resizable(False, False)
        self.current_process = None
        self.logged_user = ""
        self.user_expiry = ""

        icon_path = os.path.join(BASE_DIR, "app.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        self.build_login_ui()

    # ================= 1. CLOUD LOGIN SCREEN =================
    def build_login_ui(self):
        self.login_frame = ctk.CTkFrame(self)
        self.login_frame.pack(fill="both", expand=True, padx=25, pady=25)

        ctk.CTkLabel(self.login_frame, text="PRO SERVICE TOOL", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(15, 5))
        ctk.CTkLabel(self.login_frame, text=f"Cloud License Authentication (v{CURRENT_VERSION})", text_color="gray").pack(pady=(0, 20))

        self.user_entry = ctk.CTkEntry(self.login_frame, placeholder_text="Username", width=260, height=36)
        self.user_entry.pack(pady=8)

        self.pass_entry = ctk.CTkEntry(self.login_frame, placeholder_text="Password / License Key", show="*", width=260, height=36)
        self.pass_entry.pack(pady=8)

        self.login_status = ctk.CTkLabel(self.login_frame, text="", text_color="#E74C3C", font=ctk.CTkFont(size=12))
        self.login_status.pack(pady=5)

        self.login_btn = ctk.CTkButton(self.login_frame, text="LOGIN TO SERVER", width=260, height=38, font=ctk.CTkFont(weight="bold"), command=self.start_login)
        self.login_btn.pack(pady=10)

    def start_login(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get().strip()
        if not username or not password:
            self.login_status.configure(text="Please enter Username & Password!")
            return
        self.login_btn.configure(state="disabled", text="Verifying License...")
        threading.Thread(target=self.verify_cloud_login, args=(username, password), daemon=True).start()

    def verify_cloud_login(self, username, password):
        try:
            res = requests.get(CLOUD_USERS_URL, timeout=8)
            if res.status_code == 200:
                users_db = res.json()
                if username in users_db:
                    user_info = users_db[username]
                    if not user_info.get("active", False):
                        self.after(0, lambda: self.login_failed("Account is Disabled / Blocked by Admin!"))
                        return
                    if user_info.get("password") == password:
                        expiry_str = user_info.get("expiry", "2099-12-31")
                        expiry_date = datetime.strptime(expiry_str, "%Y-%m-%d")
                        if datetime.now() > expiry_date:
                            self.after(0, lambda: self.login_failed(f"License Expired on {expiry_str}!"))
                            return
                        self.logged_user = username
                        self.user_expiry = expiry_str
                        self.after(0, self.launch_main_app)
                    else:
                        self.after(0, lambda: self.login_failed("Invalid Password!"))
                else:
                    self.after(0, lambda: self.login_failed("Username not found!"))
            else:
                self.after(0, lambda: self.login_failed("Cloud Server Error! Check users.json"))
        except Exception:
            self.after(0, lambda: self.login_failed("No Internet Connection!"))

    def login_failed(self, msg):
        self.login_status.configure(text=msg)
        self.login_btn.configure(state="normal", text="LOGIN TO SERVER")

    # ================= 2. MAIN UNLOCK TOOL UI =================
    def launch_main_app(self):
        self.login_frame.destroy()
        self.title(f"ProService Mobile Utility v{CURRENT_VERSION} | User: {self.logged_user} (Valid till: {self.user_expiry})")
        self.geometry("1050x640")
        self.resizable(True, True)

        # இடதுபுற மெனு (Sidebar)
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        ctk.CTkLabel(self.sidebar, text=f"PRO SERVICE\nv{CURRENT_VERSION}", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(20, 5))
        ctk.CTkLabel(self.sidebar, text=f"License: {self.logged_user}\nExp: {self.user_expiry}", font=ctk.CTkFont(size=11), text_color="#2ECC71").pack(pady=(0, 15))

        ctk.CTkButton(self.sidebar, text="ADB / App Manager", command=lambda: self.select_tab("ADB")).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Samsung Pro", command=lambda: self.select_tab("Samsung")).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Xiaomi / Redmi", command=lambda: self.select_tab("Xiaomi")).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="MediaTek (MTK)", command=lambda: self.select_tab("MTK")).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Qualcomm (EDL)", command=lambda: self.select_tab("Qualcomm")).pack(pady=5, padx=15, fill="x")

        ctk.CTkLabel(self.sidebar, text="Tools & Reports", font=ctk.CTkFont(size=13, weight="bold"), text_color="gray").pack(pady=(20, 5))
        ctk.CTkButton(self.sidebar, text="Device Manager", fg_color="#2E4053", hover_color="#1C2833", command=self.open_devmgmt).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Export Log Report", fg_color="#117864", hover_color="#0E6251", command=self.save_log).pack(pady=5, padx=15, fill="x")

        # வலதுபுறம் மெயின் பகுதி
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # Top Live Status Bar
        self.status_bar = ctk.CTkFrame(self.main_frame, height=40, fg_color="#1B2631")
        self.status_bar.pack(fill="x", padx=10, pady=(10, 5))
        
        self.status_label = ctk.CTkLabel(self.status_bar, text="Scanning for USB Devices & COM Ports...", font=ctk.CTkFont(size=13, weight="bold"), text_color="#F39C12")
        self.status_label.pack(side="left", padx=15, pady=8)

        ctk.CTkLabel(self.status_bar, text=f"Server: Online (v{CURRENT_VERSION})", font=ctk.CTkFont(size=12, weight="bold"), text_color="#2ECC71").pack(side="right", padx=15, pady=8)

        # நடுப்பகுதி: இடதுபுறம் பட்டன்கள் + வலதுபுறம் PHONE INFO CARD
        self.middle_container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.middle_container.pack(fill="x", padx=10, pady=5)

        self.action_frame = ctk.CTkFrame(self.middle_container)
        self.action_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))

        # ================= 3. PHONE INFO CARD =================
        self.info_card = ctk.CTkFrame(self.middle_container, width=270, fg_color="#17202A")
        self.info_card.pack(side="right", fill="y")
        self.info_card.pack_propagate(False)

        ctk.CTkLabel(self.info_card, text="PHONE INFO CARD", font=ctk.CTkFont(size=14, weight="bold"), text_color="#5DADE2").pack(pady=(10, 5))
        
        self.info_labels = {}
        fields = ["Brand", "Model", "Android", "Security", "Serial", "Battery"]
        for field in fields:
            row = ctk.CTkFrame(self.info_card, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=2)
            ctk.CTkLabel(row, text=f"{field}:", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray", width=65, anchor="w").pack(side="left")
            val_lbl = ctk.CTkLabel(row, text="---", font=ctk.CTkFont(size=12), text_color="white", anchor="w")
            val_lbl.pack(side="left", fill="x", expand=True)
            self.info_labels[field] = val_lbl

        ctk.CTkButton(self.info_card, text="Read Full Phone Info", height=28, fg_color="#2874A6", command=self.read_full_phone_info).pack(pady=(10, 10), padx=15, fill="x")

        # ================= 4. PROGRESS BAR & LOG =================
        self.progress = ctk.CTkProgressBar(self.main_frame, mode="indeterminate", height=8)
        self.progress.pack(fill="x", padx=10, pady=(4, 4))
        self.progress.set(0)

        self.log_header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.log_header.pack(fill="x", padx=10, pady=(2, 0))
        ctk.CTkLabel(self.log_header, text="Operation Log:", font=ctk.CTkFont(weight="bold")).pack(side="left")
        
        ctk.CTkButton(self.log_header, text="Clear Log", width=80, height=26, fg_color="#555555", command=self.clear_log).pack(side="right", padx=(5, 0))
        ctk.CTkButton(self.log_header, text="STOP PROCESS", width=110, height=26, fg_color="#C0392B", hover_color="#922B21", command=self.stop_process).pack(side="right")

        self.log_box = ctk.CTkTextbox(self.main_frame)
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(5, 10))
        self.log(f"Welcome {self.logged_user}! ProService v{CURRENT_VERSION} Ready.\n")

        self.select_tab("ADB")
        threading.Thread(target=self.device_scanner_loop, daemon=True).start()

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
        file_path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile=f"Service_Report_{timestamp}.txt", filetypes=[("Text File", "*.txt")])
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"=== PRO SERVICE MOBILE UTILITY REPORT ===\nTechnician: {self.logged_user}\nDate: {datetime.now()}\n=========================================\n\n")
                f.write(log_content)
            messagebox.showinfo("Exported", "Service Log Report exported successfully!")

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
            status_color = "#ABB2B9"

            ports = serial.tools.list_ports.comports()
            for port in ports:
                desc = port.description
                if any(k in desc.upper() for k in ["MEDIATEK", "PRELOADER", "VCOM", "QUALCOMM", "9008", "SAMSUNG", "MODEM", "USB SERIAL"]):
                    found_status = f"COM Port Connected: {desc}"
                    status_color = "#2ECC71"
                    break

            if status_color == "#ABB2B9" and os.path.exists(ADB_PATH):
                try:
                    res = subprocess.check_output([ADB_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True)
                    lines = [line.strip() for line in res.splitlines() if "\tdevice" in line]
                    if lines:
                        dev_id = lines[0].split("\t")[0]
                        found_status = f"ADB Mode Connected: {dev_id}"
                        status_color = "#2ECC71"
                except Exception:
                    pass

            if status_color == "#ABB2B9" and os.path.exists(FASTBOOT_PATH):
                try:
                    res = subprocess.check_output([FASTBOOT_PATH, "devices"], creationflags=subprocess.CREATE_NO_WINDOW, text=True)
                    if res.strip():
                        fb_id = res.strip().split()[0]
                        found_status = f"Fastboot Mode Connected: {fb_id}"
                        status_color = "#3498DB"
                except Exception:
                    pass

            self.status_label.configure(text=found_status, text_color=status_color)
            time.sleep(2)

    def select_tab(self, brand):
        for widget in self.action_frame.winfo_children():
            widget.destroy()

        ctk.CTkLabel(self.action_frame, text=f"{brand} Operations", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, columnspan=3, pady=(10, 10), padx=12, sticky="w")

        if brand == "ADB":
            ctk.CTkButton(self.action_frame, text="Check Devices", command=lambda: self.run_cmd([ADB_PATH, "devices"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Install APK File", fg_color="#117864", command=self.install_apk).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Normal", command=lambda: self.run_cmd([ADB_PATH, "reboot"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Recovery", command=lambda: self.run_cmd([ADB_PATH, "reboot", "recovery"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Bootloader", command=lambda: self.run_cmd([ADB_PATH, "reboot", "bootloader"])).grid(row=2, column=1, padx=8, pady=8)

        elif brand == "Samsung":
            ctk.CTkButton(self.action_frame, text="Read CSC Code", command=lambda: self.run_cmd([ADB_PATH, "shell", "getprop", "ro.csc.sales_code"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Download Mode", fg_color="#1F618D", command=lambda: self.run_cmd([ADB_PATH, "reboot", "download"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="ADB FRP Bypass", fg_color="#D35400", command=lambda: self.run_cmd([ADB_PATH, "shell", "settings", "put", "secure", "user_setup_complete", "1"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Open Settings (ADB)", fg_color="#2E86C1", command=lambda: self.run_cmd([ADB_PATH, "shell", "am", "start", "-a", "android.settings.SETTINGS"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Factory Reset (ADB)", fg_color="#C0392B", command=lambda: self.run_cmd([ADB_PATH, "shell", "am", "broadcast", "-a", "android.intent.action.MASTER_CLEAR"])).grid(row=2, column=1, padx=8, pady=8)

        elif brand == "Xiaomi":
            ctk.CTkButton(self.action_frame, text="Fastboot Read Info", fg_color="green", command=lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "product"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Bootloader Status", fg_color="green", command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "device-info"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Check Anti-Rollback", fg_color="#D35400", command=lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "anti"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot to EDL", fg_color="#C0392B", command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "edl"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Disable Mi Cloud", fg_color="#8E44AD", command=lambda: self.run_cmd([ADB_PATH, "shell", "pm", "disable-user", "--user", "0", "com.xiaomi.finddevice"])).grid(row=2, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Exit Fastboot", fg_color="green", command=lambda: self.run_cmd([FASTBOOT_PATH, "reboot"])).grid(row=2, column=2, padx=8, pady=8)

        elif brand == "MTK":
            ctk.CTkButton(self.action_frame, text="MTK Read Info", fg_color="#D35400", command=lambda: self.run_cmd(["python", MTK_PATH, "printgpt"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="MTK Erase FRP", fg_color="#C0392B", command=lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="MTK Format Userdata", fg_color="#C0392B", command=lambda: self.run_cmd(["python", MTK_PATH, "e", "userdata"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Unlock Bootloader", fg_color="#8E44AD", command=lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "unlock"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Relock Bootloader", fg_color="#2E4053", command=lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "lock"])).grid(row=2, column=1, padx=8, pady=8)

        elif brand == "Qualcomm":
            ctk.CTkButton(self.action_frame, text="EDL Read Info", fg_color="#2980B9", command=lambda: self.run_cmd(["python", EDL_PATH, "printgpt"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="EDL Erase FRP", fg_color="#C0392B", command=lambda: self.run_cmd(["python", EDL_PATH, "e", "frp"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="EDL Format Userdata", fg_color="#C0392B", command=lambda: self.run_cmd(["python", EDL_PATH, "e", "userdata"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="EDL Reset / Reboot", fg_color="#2980B9", command=lambda: self.run_cmd(["python", EDL_PATH, "reset"])).grid(row=2, column=0, padx=8, pady=8)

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
    app = ProUnlockTool()
    app.mainloop()
