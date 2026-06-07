import socket

# 1. Provide ONLY the clean domain endpoint to socket.connect()
host = "/url"
port = 5432


sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.settimeout(5)

print(f"⏳ Testing TCP connection path to {host} on port {port}...")

try:
    sock.connect((host, port))
    print("✨ SUCCESS: Port reachable! The network channel is open.")
except socket.timeout:
    print("❌ FAILED: Connection timed out. (Network is secure/private; run this from your EC2 server instead.)")
except Exception as e:
    print("❌ FAILED:", e)
finally:
    sock.close()