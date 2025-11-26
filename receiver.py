# receiver.py
import socket
from packet import Packet, compute_checksum

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("localhost", 6000))

print("Receiver running...")

expected_seq = 0

while True:
    data, addr = s.recvfrom(1024)
    pkt = Packet.from_bytes(data)

    # Check for corruption
    if pkt.checksum != compute_checksum(pkt.seq, pkt.data):
        print(f"❌ Corrupted packet received (Seq={pkt.seq}). Sending ACK for {expected_seq - 1}")
        ack = f"ACK|{expected_seq - 1}".encode()
        s.sendto(ack, addr)
        continue

    # In-order packet
    if pkt.seq == expected_seq:
        print(f"✅ Received Packet {pkt.seq}: {pkt.data}")

        ack = f"ACK|{pkt.seq}".encode()
        s.sendto(ack, addr)

        expected_seq += 1

    else:
        print(f"⚠ Out-of-order packet {pkt.seq}. Expected {expected_seq}. Sending ACK {expected_seq - 1}")
        ack = f"ACK|{expected_seq - 1}".encode()
        s.sendto(ack, addr)
