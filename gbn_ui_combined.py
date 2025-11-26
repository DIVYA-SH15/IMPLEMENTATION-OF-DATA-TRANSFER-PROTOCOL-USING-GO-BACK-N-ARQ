# gbn_ui_combined.py
import tkinter as tk
from tkinter import scrolledtext
import threading
import time
import queue
import random
from dataclasses import dataclass, field

# -----------------------
# Packet class & helpers
# -----------------------
@dataclass
class Packet:
    seq: int
    data: str
    checksum: int = field(init=False)

    def __post_init__(self):
        self.checksum = self.compute_checksum()

    def compute_checksum(self):
        s = self.seq
        for ch in self.data:
            s += ord(ch)
        return s % 256

    def is_corrupt(self):
        return self.compute_checksum() != self.checksum

    def corrupt(self):
        # simulate corruption by changing checksum
        self.checksum = (self.checksum + 1) % 256

@dataclass
class Ack:
    ack: int
    checksum: int = field(init=False)

    def __post_init__(self):
        self.checksum = self.compute_checksum()

    def compute_checksum(self):
        return (self.ack * 7 + 3) % 256

    def is_corrupt(self):
        return self.compute_checksum() != self.checksum

    def corrupt(self):
        self.checksum = (self.checksum + 1) % 256

# -----------------------
# UI + Simulation class
# -----------------------
class GBN_UI_App:
    def __init__(self, root):
        self.root = root
        root.title("Go-Back-N Simulator (All-in-one)")
        root.geometry("900x700")

        # --- Controls frame ---
        ctrl = tk.Frame(root)
        ctrl.pack(padx=8, pady=6, anchor="nw")

        tk.Label(ctrl, text="Window Size (N):").grid(row=0, column=0, sticky="w")
        self.win_entry = tk.Entry(ctrl, width=6)
        self.win_entry.insert(0, "4")
        self.win_entry.grid(row=0, column=1, padx=6)

        tk.Label(ctrl, text="Packets:").grid(row=0, column=2, sticky="w")
        self.total_entry = tk.Entry(ctrl, width=6)
        self.total_entry.insert(0, "12")
        self.total_entry.grid(row=0, column=3, padx=6)

        tk.Label(ctrl, text="Loss Prob (0-1):").grid(row=0, column=4, sticky="w")
        self.loss_entry = tk.Entry(ctrl, width=6)
        self.loss_entry.insert(0, "0.2")
        self.loss_entry.grid(row=0, column=5, padx=6)

        tk.Label(ctrl, text="Corrupt Prob (0-1):").grid(row=0, column=6, sticky="w")
        self.corrupt_entry = tk.Entry(ctrl, width=6)
        self.corrupt_entry.insert(0, "0.05")
        self.corrupt_entry.grid(row=0, column=7, padx=6)

        tk.Label(ctrl, text="Max Delay (s):").grid(row=0, column=8, sticky="w")
        self.delay_entry = tk.Entry(ctrl, width=6)
        self.delay_entry.insert(0, "0.6")
        self.delay_entry.grid(row=0, column=9, padx=6)

        # Start/Stop/Clear
        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=6)
        tk.Button(btn_frame, text="Start Simulation", command=self.start_simulation, width=16, bg="green", fg="white").grid(row=0, column=0, padx=6)
        tk.Button(btn_frame, text="Stop Simulation", command=self.stop_simulation, width=16, bg="red", fg="white").grid(row=0, column=1, padx=6)
        tk.Button(btn_frame, text="Clear Log", command=self.clear_log, width=12).grid(row=0, column=2, padx=6)

        # Stats
        stats_frame = tk.Frame(root)
        stats_frame.pack(pady=4, anchor="w")
        self.lbl_sent = tk.Label(stats_frame, text="Sent: 0")
        self.lbl_sent.grid(row=0, column=0, padx=10)
        self.lbl_ack = tk.Label(stats_frame, text="ACKs: 0")
        self.lbl_ack.grid(row=0, column=1, padx=10)
        self.lbl_retx = tk.Label(stats_frame, text="Retransmissions: 0")
        self.lbl_retx.grid(row=0, column=2, padx=10)

        # Log area
        tk.Label(root, text="Live Log:").pack(anchor="w", padx=8)
        self.log_area = scrolledtext.ScrolledText(root, width=110, height=28, font=("Consolas", 10))
        self.log_area.pack(padx=8, pady=6)

        # Internal simulation state
        self.net_queue = queue.Queue()      # packets from sender -> network -> receiver
        self.ack_queue = queue.Queue()      # acks from receiver -> network -> sender
        self.stop_event = threading.Event()
        self.threads = []
        self.lock = threading.Lock()

        # stats counters
        self.sent_count = 0
        self.ack_count = 0
        self.retx_count = 0

    # ---------------- UI helpers ----------------
    def log(self, text):
        # called by any thread; schedule into tkinter mainloop
        self.root.after(0, self._append_log, text)

    def _append_log(self, text):
        self.log_area.insert(tk.END, f"{time.strftime('%H:%M:%S')}  {text}\n")
        self.log_area.see(tk.END)
        self.lbl_sent.config(text=f"Sent: {self.sent_count}")
        self.lbl_ack.config(text=f"ACKs: {self.ack_count}")
        self.lbl_retx.config(text=f"Retransmissions: {self.retx_count}")

    def clear_log(self):
        self.log_area.delete(1.0, tk.END)
        self.sent_count = self.ack_count = self.retx_count = 0
        self.lbl_sent.config(text="Sent: 0")
        self.lbl_ack.config(text="ACKs: 0")
        self.lbl_retx.config(text="Retransmissions: 0")

    # ---------------- Simulation control ----------------
    def start_simulation(self):
        # prevent double start
        if self.threads:
            self.log("Simulation already running.")
            return

        try:
            window_size = int(self.win_entry.get())
            total_packets = int(self.total_entry.get())
            loss_p = float(self.loss_entry.get())
            corrupt_p = float(self.corrupt_entry.get())
            max_delay = float(self.delay_entry.get())
        except Exception as e:
            self.log(f"Invalid input: {e}")
            return

        # reset
        self.stop_event.clear()
        self.net_queue = queue.Queue()
        self.ack_queue = queue.Queue()
        self.sent_count = self.ack_count = self.retx_count = 0
        self.clear_log()

        # components
        self.sender_state = {
            "BASE": 0,
            "NEXT_SEQ": 0,
            "WINDOW_SIZE": window_size,
            "TOTAL": total_packets,
            "PACKETS": [f"Message {i}" for i in range(total_packets)],
            "TIMERS": {},   # seq -> send_time
            "TIMEOUT": 1.2   # seconds (fixed)
        }

        self.receiver_state = {
            "EXPECTED_SEQ": 0
        }

        # Start threads: network, receiver, sender watchdog (timer)
        t_net = threading.Thread(target=self.network_thread, args=(loss_p, corrupt_p, max_delay), daemon=True)
        t_recv = threading.Thread(target=self.receiver_thread, daemon=True)
        t_sender = threading.Thread(target=self.sender_thread, daemon=True)
        t_watch = threading.Thread(target=self.sender_watchdog_thread, daemon=True)

        self.threads = [t_net, t_recv, t_sender, t_watch]
        for t in self.threads:
            t.start()

        self.log("Simulation started.")
        self.log(f"Window={window_size} Packets={total_packets} Loss={loss_p} Corrupt={corrupt_p} MaxDelay={max_delay}s")

    def stop_simulation(self):
        if not self.threads:
            self.log("Simulation is not running.")
            return
        self.stop_event.set()
        time.sleep(0.2)  # give threads time to stop
        self.threads = []
        self.log("Simulation stopped.")

    # ---------------- Network thread ----------------
    def network_thread(self, loss_p, corrupt_p, max_delay):
        """
        Moves packets and ACKs between sender and receiver,
        applying loss/corruption/delay.
        """
        while not self.stop_event.is_set():
            try:
                # prioritize ACKs (simulate ACKs traveling back)
                try:
                    ack = self.ack_queue.get_nowait()
                except queue.Empty:
                    ack = None

                if ack:
                    # simulate loss
                    if random.random() < loss_p:
                        self.log(f"[NET] ACK {ack.ack} DROPPED")
                        continue
                    # simulate corruption
                    if random.random() < corrupt_p:
                        ack.corrupt()
                        self.log(f"[NET] ACK {ack.ack} CORRUPTED")
                    # simulate delay
                    delay = random.random() * max_delay
                    time.sleep(delay)
                    # deliver ack to sender by placing into special queue
                    with self.lock:
                        # we deliver ack by setting a variable sender reads from
                        self.last_incoming_ack = ack
                    continue

                # now check data packets
                try:
                    pkt = self.net_queue.get(timeout=0.05)
                except queue.Empty:
                    continue

                if random.random() < loss_p:
                    self.log(f"[NET] Packet {pkt.seq} DROPPED")
                    continue

                if random.random() < corrupt_p:
                    pkt.corrupt()
                    self.log(f"[NET] Packet {pkt.seq} CORRUPTED")

                delay = random.random() * max_delay
                time.sleep(delay)
                # deliver to receiver
                with self.lock:
                    # deliver by pushing to receiver's internal input queue
                    if not hasattr(self, "recv_inbox"):
                        self.recv_inbox = queue.Queue()
                    self.recv_inbox.put(pkt)
                self.log(f"[NET] Packet {pkt.seq} DELIVERED after {delay:.2f}s")

            except Exception as e:
                self.log(f"[NET] Error: {e}")

    # ---------------- Receiver thread ----------------
    def receiver_thread(self):
        self.log("Receiver ready.")
        while not self.stop_event.is_set():
            try:
                if not hasattr(self, "recv_inbox"):
                    time.sleep(0.05)
                    continue
                pkt = None
                try:
                    pkt = self.recv_inbox.get(timeout=0.1)
                except queue.Empty:
                    continue

                rs = self.receiver_state
                if pkt.is_corrupt():
                    # corrupted: send ACK for last in-order (expected-1)
                    last = rs["EXPECTED_SEQ"] - 1
                    ack = Ack(last)
                    self.log(f"[R] Corrupt pkt {pkt.seq} -> re-ACK {last}")
                    self.ack_queue.put(ack)
                    continue

                if pkt.seq == rs["EXPECTED_SEQ"]:
                    # deliver to application
                    self.log(f"[R] Received in-order pkt {pkt.seq}: {pkt.data}")
                    ack = Ack(pkt.seq)
                    self.ack_queue.put(ack)
                    rs["EXPECTED_SEQ"] += 1
                    # optionally deliver buffered if implementing SR; GBN does not buffer
                else:
                    # out of order: resend last ack
                    last = rs["EXPECTED_SEQ"] - 1
                    self.log(f"[R] Out-of-order pkt {pkt.seq}. Expected {rs['EXPECTED_SEQ']}. Re-ACK {last}")
                    ack = Ack(last)
                    self.ack_queue.put(ack)

                time.sleep(0.01)
            except Exception as e:
                self.log(f"[R] Error: {e}")

    # ---------------- Sender thread ----------------
    def sender_thread(self):
        self.log("Sender ready.")
        ss = self.sender_state
        while not self.stop_event.is_set():
            # send while window not full
            while ss["NEXT_SEQ"] < ss["BASE"] + ss["WINDOW_SIZE"] and ss["NEXT_SEQ"] < ss["TOTAL"]:
                seq = ss["NEXT_SEQ"]
                pkt = Packet(seq, ss["PACKETS"][seq])
                ss["TIMERS"][seq] = time.time()
                self.net_queue.put(pkt)
                self.sent_count += 1
                self.log(f"[S] Sent pkt {seq}")
                ss["NEXT_SEQ"] += 1
                time.sleep(0.05)  # small pacing

            # check for incoming ACK injected by network thread
            ack = None
            with self.lock:
                if hasattr(self, "last_incoming_ack") and self.last_incoming_ack is not None:
                    ack = self.last_incoming_ack
                    self.last_incoming_ack = None

            if ack:
                if ack.is_corrupt():
                    self.log(f"[S] Received CORRUPT ACK -> ignored")
                else:
                    a = ack.ack
                    self.log(f"[S] Received ACK {a}")
                    self.ack_count += 1
                    # move base forward
                    if a >= ss["BASE"]:
                        ss["BASE"] = a + 1
                        # clear timers for acked packets
                        for seq in list(ss["TIMERS"].keys()):
                            if seq <= a:
                                ss["TIMERS"].pop(seq, None)

            # done?
            if ss["BASE"] >= ss["TOTAL"]:
                self.log("[S] All packets acknowledged. Sender finished.")
                self.stop_event.set()
                break

            time.sleep(0.02)

    # ---------------- Sender watchdog (timeout handler) ----------------
    def sender_watchdog_thread(self):
        ss = self.sender_state
        while not self.stop_event.is_set():
            now = time.time()
            timed_out = False
            # find earliest unacked timer (base)
            base = ss["BASE"]
            if base in ss["TIMERS"]:
                send_time = ss["TIMERS"][base]
                if now - send_time > ss["TIMEOUT"]:
                    timed_out = True

            if timed_out:
                # Go-Back-N: retransmit all from base to NEXT_SEQ-1
                self.retx_count += 1
                self.log(f"[TIMER] Timeout at base {base}. Retransmitting window {base} -> {ss['NEXT_SEQ']-1}")
                for seq in range(base, ss["NEXT_SEQ"]):
                    pkt = Packet(seq, ss["PACKETS"][seq])
                    # update timer
                    ss["TIMERS"][seq] = time.time()
                    self.net_queue.put(pkt)
                    self.sent_count += 1
                    self.log(f"[S] Retransmit pkt {seq}")
                    time.sleep(0.03)
            time.sleep(0.05)

# ---------------- Run the UI ---------------
if __name__ == "__main__":
    root = tk.Tk()
    app = GBN_UI_App(root)
    root.mainloop()
