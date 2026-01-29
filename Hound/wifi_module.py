import subprocess
import time
import os
import select

HACK_INTERFACE = "wlan1"
discovered_networks = []  # Globālais saraksts uzbrukumam


def run_cmd(command):
    try:
        return subprocess.check_output(f"{command} 2>/dev/null", shell=True, stderr=subprocess.STDOUT).decode('utf-8',
                                                                                                              errors='ignore')
    except:
        return ""


def enable_monitor():
    """Ieslēdz monitora režīmu manuāli, lai neietekmētu wlan0."""
    try:
        run_cmd(f"sudo ip link set {HACK_INTERFACE} down")
        run_cmd(f"sudo iw dev {HACK_INTERFACE} set type monitor")
        run_cmd(f"sudo ip link set {HACK_INTERFACE} up")

        if "Mode:Monitor" in run_cmd(f"iwconfig {HACK_INTERFACE}"):
            return f"[+] Monitor Mode IESLĒGTS ({HACK_INTERFACE})"
        return f"[-] Neizdevās ieslēgt monitor mode uz {HACK_INTERFACE}."
    except Exception as e:
        return f"[-] Monitor mode kļūda: {e}"


def scan_wifi_live(sock, stop_event, duration=600):
    global discovered_networks
    # ANSI kodi: notīrīt ekrānu un novietot kursoru sākumā
    CLEAR_SCREEN = "\033[H\033[J"

    try:
        sock.send(f"[*] Sagatavoju {HACK_INTERFACE}...\n".encode('utf-8'))
        res = enable_monitor()
        if "[-] " in res:
            sock.send(f"{res}\n".encode('utf-8'))
            return

        csv_prefix = "/tmp/live_scan"
        target_file = f"{csv_prefix}-01.csv"
        run_cmd(f"sudo rm -f {csv_prefix}*")

        sock.send(f"[*] Skenēšana uzsākta uz {HACK_INTERFACE}...\n".encode('utf-8'))

        # Startējam airodump
        proc = subprocess.Popen(
            f"sudo airodump-ng -w {csv_prefix} --output-format csv --write-interval 1 --band bg {HACK_INTERFACE}",
            shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

        start_time = time.time()

        while time.time() - start_time < duration and not stop_event.is_set():
            time.sleep(2)

            if not os.path.exists(target_file):
                continue

            current_found = []
            try:
                with open(target_file, 'r', encoding='utf-8', errors='replace') as f:
                    lines = f.readlines()

                temp_discovered = []
                for line in lines:
                    row = line.split(',')
                    if len(row) < 14: continue
                    bssid = row[0].strip()
                    if ":" in bssid and len(bssid) == 17:
                        if "Station MAC" in line: break

                        chan = row[3].strip()
                        pwr = row[8].strip()
                        ssid = row[13].strip() or "<HIDDEN>"

                        temp_discovered.append({
                            "bssid": bssid,
                            "chan": chan,
                            "pwr": pwr,
                            "ssid": ssid
                        })

                # Atjaunojam globālo sarakstu attack komandai
                discovered_networks = temp_discovered

                if discovered_networks:
                    # Būvējam tabulu
                    output = CLEAR_SCREEN + f"--- WIFI LIVE SCAN ({len(discovered_networks)}) ---\n"
                    output += f"{'ID':<3} | {'BSSID':<17} | {'CH':<3} | {'PWR':<4} | {'SSID'}\n"
                    output += "-" * 55 + "\n"

                    for i, net in enumerate(discovered_networks, 1):
                        output += f"{i:<3} | {net['bssid']:<17} | {net['chan']:<3} | {net['pwr']:<4} | {net['ssid']}\n"

                    sock.sendall(output.encode('utf-8'))
                else:
                    sock.send(b"[.] Mekleju tiklus...\n")
            except Exception as e:
                print(f"Skenesanas kluda: {e}")
                continue

    finally:
        if 'proc' in locals():
            proc.terminate()
        run_cmd("sudo killall airodump-ng")
        sock.send(b"\n[*] Skenesana aptureta.\n")


