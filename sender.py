# sender.py
import socket
import time
import random
from packet import Packet

WINDOW_SIZE = 4
TIMEOUT = 2

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.settimeout(0.5)

base = 0
next_seq = 0
total_packets = 10

sent_packets = {}

def send_packet(seq):
    pkt = Packet(seq, f"Message {seq}")
    sent_packets[seq] = pkt

    # Simulate 20% packet loss
    if random.random() < 0.2:
        print(f"🚫 Packet {seq} LOST intentionally!")
        return

    print(f"📤 Sending Packet {seq}")
    s.sendto(pkt.to_bytes(), ("localhost", 6000))


while base < total_packets:
    while next_seq < base + WINDOW_SIZE and next_seq < total_packets:
        send_packet(next_seq)
        next_seq += 1

    try:
        ack_data, _ = s.recvfrom(1024)
        ack_str = ack_data.decode()
        if ack_str.startswith("ACK"):
            ack_num = int(ack_str.split("|")[1])
            print(f"📥 Received ACK {ack_num}")

            base = ack_num + 1

    except socket.timeout:
        print("⏳ Timeout! Resending window...")
        for seq in range(base, next_seq):
            print(f"🔁 Resending Packet {seq}")
            s.sendto(sent_packets[seq].to_bytes(), ("localhost", 6000))

print("✅ All packets sent successfully!")
