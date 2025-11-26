import socket
import time

def listen_for_lidar(interface_ip='192.168.1.100', port=56000, timeout=10):
    print(f"Listening for LiDAR data on {interface_ip}:{port}...")
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    
    try:
        sock.bind((interface_ip, port))
    except Exception as e:
        print(f"Error binding to {interface_ip}:{port}: {e}")
        return

    start_time = time.time()
    packets_received = 0
    senders = set()

    try:
        while time.time() - start_time < timeout:
            try:
                data, addr = sock.recvfrom(2048)
                packets_received += 1
                senders.add(addr[0])
                
                if packets_received == 1:
                    print(f"SUCCESS! Received packet from {addr[0]}")
                    print(f"Packet size: {len(data)} bytes")
                
                if packets_received >= 5:
                    break
            except socket.timeout:
                continue
            except Exception as e:
                print(f"Error receiving: {e}")
                break
    finally:
        sock.close()

    print("-" * 40)
    if packets_received > 0:
        print(f"Total packets: {packets_received}")
        print(f"Senders found: {', '.join(senders)}")
        return list(senders)[0]
    else:
        print("No packets received.")
        return None

if __name__ == "__main__":
    # Try data port
    print("Checking Data Port (56000)...")
    lidar_ip = listen_for_lidar(port=56000)
    
    # Try command port (broadcasts heartbeats)
    if not lidar_ip:
        print("\nChecking Command Port (56100)...")
        lidar_ip = listen_for_lidar(port=56100)
    
    if lidar_ip:
        print(f"\nFOUND LIDAR AT IP: {lidar_ip}")
        # Save to file for other scripts to use
        with open("lidar_ip.txt", "w") as f:
            f.write(lidar_ip)
    else:
        print("\nCould not detect LiDAR IP.")
