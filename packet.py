# packet.py
import json

class Packet:
    def __init__(self, seq, data):
        self.seq = seq
        self.data = data
        self.checksum = compute_checksum(seq, data)

    def to_bytes(self):
        return json.dumps({
            "seq": self.seq,
            "data": self.data,
            "checksum": self.checksum
        }).encode()

    @staticmethod
    def from_bytes(b):
        obj = json.loads(b.decode())
        pkt = Packet(obj["seq"], obj["data"])
        pkt.checksum = obj["checksum"]
        return pkt


def compute_checksum(seq, data):
    return seq + sum(ord(c) for c in data)
