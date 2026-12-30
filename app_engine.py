import customtkinter as ctk
import subprocess
import threading
import serial.tools.list_ports
import requests
import webbrowser
from tkinter import messagebox
import time
import os
import sys

# உங்கள் டூலின் தற்போதைய வெர்ஷன் மற்றும் GitHub Cloud URL
CURRENT_VERSION = "3.0"
DOMAIN = "raw." + "githubusercontent" + ".com"
GITHUB_USER = "7582-design"
REPO_NAME = "ProServiceTool-Cloud"
CLOUD_VERSION_URL = f"https://{DOMAIN}/{GITHUB_USER}/{REPO_NAME}/main/version.json"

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
        self.title(f"ProService Mobile Utility v{CURRENT_VERSION} - Cloud Edition")
        self.geometry("900x580")
        self.current_process = None

        icon_path = os.path.join(BASE_DIR, "app.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        # இடதுபுற மெனு (Sidebar)
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        self.logo = ctk.CTkLabel(self.sidebar, text=f"PRO SERVICE\nv{CURRENT_VERSION}", font=ctk.CTkFont(size=22, weight="bold"))
        self.logo.pack(pady=20)

        # பிராண்ட் தேர்வு பட்டன்கள்
        ctk.CTkButton(self.sidebar, text="ADB / General", command=lambda: self.select_tab("ADB")).pack(pady=7, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Samsung", command=lambda: self.select_tab("Samsung")).pack(pady=7, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Xiaomi / Redmi", command=lambda: self.select_tab("Xiaomi")).pack(pady=7, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="MediaTek (MTK)", command=lambda: self.select_tab("MTK")).pack(pady=7, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Qualcomm (EDL)", command=lambda: self.select_tab("Qualcomm")).pack(pady=7, padx=15, fill="x")

        # Quick Utilities & Cloud Check
        ctk.CTkLabel(self.sidebar, text="System & Cloud", font=ctk.CTkFont(size=13, weight="bold"), text_color="gray").pack(pady=(20, 5))
        ctk.CTkButton(self.sidebar, text="Device Manager", fg_color="#2E4053", hover_color="#1C2833", command=self.open_devmgmt).pack(pady=5, padx=15, fill="x")
        ctk.CTkButton(self.sidebar, text="Check Cloud Update", fg_color="#117864", hover_color="#0E6251", command=lambda: threading.Thread(target=self.check_cloud_update, args=(True,), daemon=True).start()).pack(pady=5, padx=15, fill="x")

        # வலதுபுறம் மெயின் பகுதி
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # Live Status Bar
        self.status_bar = ctk.CTkFrame(self.main_frame, height=40, fg_color="#1B2631")
        self.status_bar.pack(fill="x", padx=10, pady=(10, 5))
        
        self.status_label = ctk.CTkLabel(self.status_bar, text="Scanning for USB Devices & COM Ports...", font=ctk.CTkFont(size=13, weight="bold"), text_color="#F39C12")
        self.status_label.pack(side="left", padx=15, pady=8)

        self.cloud_status = ctk.CTkLabel(self.status_bar, text="Cloud: Checking...", font=ctk.CTkFont(size=12, weight="bold"), text_color="#85C1E9")
        self.cloud_status.pack(side="right", padx=15, pady=8)

        # பட்டன்கள் மாறும் பகுதி
        self.action_frame = ctk.CTkFrame(self.main_frame, height=170)
        self.action_frame.pack(fill="x", padx=10, pady=5)

        # Log திரை மற்றும் Control பட்டன்கள்
        self.log_header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.log_header.pack(fill="x", padx=10, pady=(5, 0))
        ctk.CTkLabel(self.log_header, text="Operation Log:", font=ctk.CTkFont(weight="bold")).pack(side="left")
        
        ctk.CTkButton(self.log_header, text="Clear Log", width=80, height=26, fg_color="#555555", command=self.clear_log).pack(side="right", padx=(5, 0))
        ctk.CTkButton(self.log_header, text="STOP PROCESS", width=110, height=26, fg_color="#C0392B", hover_color="#922B21", command=self.stop_process).pack(side="right")

        self.log_box = ctk.CTkTextbox(self.main_frame)
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(5, 10))
        self.log(f"ProService v{CURRENT_VERSION} Cloud Edition Ready.\n")

        self.select_tab("ADB")
        
        # Background Threads
        threading.Thread(target=self.device_scanner_loop, daemon=True).start()
        threading.Thread(target=self.check_cloud_update, args=(False,), daemon=True).start()

    def check_cloud_update(self, manual=False):
        try:
            response = requests.get(CLOUD_VERSION_URL, timeout=6)
            if response.status_code == 200:
                data = response.json()
                latest_version = str(data.get("version", CURRENT_VERSION))
                download_url = data.get("download_url", "")
                notes = data.get("notes", "")

                self.cloud_status.configure(text=f"Cloud: Online (v{latest_version})", text_color="#2ECC71")

                if latest_version > CURRENT_VERSION:
                    self.log(f"\n[CLOUD] New Update Available: v{latest_version}!\n")
                    ask = messagebox.askyesno(
                        "Cloud Update Available",
                        f"New Version v{latest_version} is available!\n\nWhat's New:\n{notes}\n\nDo you want to download it now?"
                    )
                    if ask and download_url:
                        webbrowser.open(download_url)
                else:
                    if manual:
                        messagebox.showinfo("Up to Date", f"You are using the latest version (v{CURRENT_VERSION}).")
            else:
                self.cloud_status.configure(text="Cloud: Offline", text_color="#E74C3C")
        except Exception:
            self.cloud_status.configure(text="Cloud: Offline Mode", text_color="#ABB2B9")
            if manual:
                messagebox.showwarning("Offline", "Cannot connect to Cloud Server. Check your internet connection.")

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

        ctk.CTkLabel(self.action_frame, text=f"{brand} Operations", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, columnspan=3, pady=(5, 10), padx=10, sticky="w")

        if brand == "ADB":
            ctk.CTkButton(self.action_frame, text="Check Connected Devices", command=lambda: self.run_cmd([ADB_PATH, "devices"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Read Device Model", command=lambda: self.run_cmd([ADB_PATH, "shell", "getprop", "ro.product.model"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Read Android Version", command=lambda: self.run_cmd([ADB_PATH, "shell", "getprop", "ro.build.version.release"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Recovery", command=lambda: self.run_cmd([ADB_PATH, "reboot", "recovery"])).grid(row=2, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Bootloader", command=lambda: self.run_cmd([ADB_PATH, "reboot", "bootloader"])).grid(row=2, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Normal", command=lambda: self.run_cmd([ADB_PATH, "reboot"])).grid(row=2, column=2, padx=8, pady=8)

        elif brand == "Samsung":
            ctk.CTkButton(self.action_frame, text="Read Info (ADB)", command=lambda: self.run_cmd([ADB_PATH, "shell", "getprop", "ro.csc.sales_code"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot Download Mode", fg_color="#1F618D", command=lambda: self.run_cmd([ADB_PATH, "reboot", "download"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="ADB FRP Bypass (Setup Wizard)", fg_color="#D35400", command=lambda: self.run_cmd([ADB_PATH, "shell", "settings", "put", "secure", "user_setup_complete", "1"])).grid(row=1, column=2, padx=8, pady=8)

        elif brand == "Xiaomi":
            ctk.CTkButton(self.action_frame, text="Fastboot Read Info", fg_color="green", command=lambda: self.run_cmd([FASTBOOT_PATH, "getvar", "product"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Check Bootloader Status", fg_color="green", command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "device-info"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Reboot to EDL (Fastboot)", fg_color="#C0392B", command=lambda: self.run_cmd([FASTBOOT_PATH, "oem", "edl"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="Exit Fastboot", fg_color="green", command=lambda: self.run_cmd([FASTBOOT_PATH, "reboot"])).grid(row=2, column=0, padx=8, pady=8)

        elif brand == "MTK":
            ctk.CTkButton(self.action_frame, text="MTK Read Info", fg_color="#D35400", command=lambda: self.run_cmd(["python", MTK_PATH, "printgpt"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="MTK Erase FRP", fg_color="#C0392B", command=lambda: self.run_cmd(["python", MTK_PATH, "e", "frp"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="MTK Format Userdata", fg_color="#C0392B", command=lambda: self.run_cmd(["python", MTK_PATH, "e", "userdata"])).grid(row=1, column=2, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="MTK Unlock Bootloader", fg_color="#8E44AD", command=lambda: self.run_cmd(["python", MTK_PATH, "da", "seccfg", "unlock"])).grid(row=2, column=0, padx=8, pady=8)

        elif brand == "Qualcomm":
            ctk.CTkButton(self.action_frame, text="EDL Read Info", fg_color="#2980B9", command=lambda: self.run_cmd(["python", EDL_PATH, "printgpt"])).grid(row=1, column=0, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="EDL Erase FRP", fg_color="#C0392B", command=lambda: self.run_cmd(["python", EDL_PATH, "e", "frp"])).grid(row=1, column=1, padx=8, pady=8)
            ctk.CTkButton(self.action_frame, text="EDL Reset / Reboot", fg_color="#2980B9", command=lambda: self.run_cmd(["python", EDL_PATH, "reset"])).grid(row=1, column=2, padx=8, pady=8)

    def run_cmd(self, cmd_list):
        threading.Thread(target=self._execute, args=(cmd_list,), daemon=True).start()

    def _execute(self, cmd_list):
        self.log(f"\n> Running: {' '.join(cmd_list)}\n")
        try:
            self.current_process = subprocess.Popen(cmd_list, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            for line in self.current_process.stdout:
                self.log(line)
            self.current_process.wait()
            self.log("> Operation Finished.\n")
        except Exception as e:
            self.log(f"Error: {str(e)}\n")

if __name__ == "__main__":
    app = ProUnlockTool()
    app.mainloop()
