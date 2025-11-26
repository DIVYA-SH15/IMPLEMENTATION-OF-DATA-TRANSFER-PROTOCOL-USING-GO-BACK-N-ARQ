# IMPLEMENTATION-OF-DATA-TRANSFER-PROTOCOL-USING-GO-BACK-N-ARQ
This project demonstrates how reliable data transmission works in computer networks using the Go-Back-N Automatic Repeat reQuest (ARQ) protocol. It simulates packet sending, loss, corruption, delays, acknowledgments, retransmissions, and sliding-window mechanism using an interactive graphical interface.
# Go-Back-N ARQ Protocol Simulator (Python + Tkinter)

This project is a complete simulation of the **Go-Back-N ARQ (Automatic Repeat reQuest)** protocol used in computer networks for reliable data transmission.  
The simulator includes:

✅ Sender  
✅ Receiver  
✅ Network layer with packet loss/corruption  
✅ Sliding Window Mechanism  
✅ Timeouts & Retransmissions  
✅ Interactive Tkinter-based UI  
✅ Real-time logs & statistics

This tool is useful for:
- Computer Networks Lab  
- Mini/Final Year Projects  
- Understanding ARQ protocols  
- Teaching demonstrations  

##  Features

## 1. Graphical User Interface (Tkinter)
- Adjustable parameters:
  - Window Size (N)
  - Number of Packets
  - Packet Loss Probability
  - Corruption Probability
  - Network Delay
- Real-time log viewer
- Live statistics for:
  - Packets Sent  
  - ACKs Received  
  - Retransmissions  

### 2. Complete Go-Back-N Mechanism
- Sliding Window (Base & NextSeqNum)
- In-order packet delivery
- Timeout detection
- Retransmission of entire window on timeout
- ACK handling with corruption simulation
- Receiver sends cumulative ACKs

### 3. Network Simulation Layer
- Random packet **loss**
- Random packet **corruption**
- Random **delays**
- Simulated unreliable communication channel



## Technologies Used

 Component | Technology 

 Language : Python 
 GUI : Tkinter 
 Threading : Python `threading` 
 Data Structures :Queue, Dataclass 
 Protocol Simulated : Go-Back-N ARQ 

## Advantages

- Demonstrates actual working of ARQ protocols  
- Great for Computer Networks Practical / Viva  
- Adjustable network behavior  
- Easy to extend for Selective Repeat or Stop-and-Wait  


## Limitations

- Single-thread Tkinter limitations  
- Only Go-Back-N implemented  
- No real sockets; simulated network  




