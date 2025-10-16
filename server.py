import os
import socket
import ssl
import threading
import argparse
import json
import signal
import sys


DEFAULT_CONFIG_PATH = "server_config.json"
SIZE = 1024
FORMAT = "utf-8"


def create_default_config(config_path):
    default_config = {
        "servers": [
            {
                "id": "server1",
                "ip": "0.0.0.0", 
                "control_port": 4456,
                "data_port": 4457,
                "data_path": "server1_data",
                "cert_file": "cert.pem",
                "key_file": "key.pem",
                "ca_file": "ca.pem"  
            }
        ]
    }
    

    
 
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    
    with open(config_path, 'w') as f:
        json.dump(default_config, f, indent=4)
    
    print(f"Created default configuration at {config_path}")
    return default_config

def load_config(config_path):
    if not os.path.exists(config_path):
        return create_default_config(config_path)
    
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        return config
    except Exception as e:
        print(f"Error loading config: {e}")
        return create_default_config(config_path)


def setup_ssl_socket(ip, port, cert_file, key_file, ca_file=None):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
   
    context.load_cert_chain(certfile=cert_file, keyfile=key_file)
    
   
    if ca_file:
      
        context.verify_mode = ssl.CERT_OPTIONAL  
        context.load_verify_locations(cafile=ca_file)
    

    context.options |= ssl.OP_NO_TLSv1 | ssl.OP_NO_TLSv1_1
    context.set_ciphers('ECDHE+AESGCM:ECDHE+CHACHA20')
    
    raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    raw_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    raw_sock.bind((ip, port))
    raw_sock.listen()
    print(f"[LISTENING] SSL socket on {ip}:{port}")
    return context.wrap_socket(raw_sock, server_side=True)

def handle_client(control_conn, data_conn, addr, data_path):
    print(f"[NEW CONNECTION] {addr} connected.")
    control_conn.send("OK@Welcome to the SSL File Server.".encode(FORMAT))

    while True:
        try:
            data = control_conn.recv(SIZE).decode(FORMAT)
        except:
            break
        
        if not data:
            break
            
        data = data.split("@")
        cmd = data[0]

        if cmd == "LIST":
            files = os.listdir(data_path)
            send_data = "OK@"
            send_data += "\n".join(files) if files else "The server directory is empty"
            control_conn.send(send_data.encode(FORMAT))

        elif cmd == "UPLOAD":
            filename = data[1]
            filesize = int(data[2])
            filepath = os.path.join(data_path, filename)
            with open(filepath, "wb") as f:
                received = 0
                while received < filesize:
                    chunk = data_conn.recv(min(SIZE, filesize - received))
                    if not chunk:
                        break
                    f.write(chunk)
                    received += len(chunk)
            control_conn.send("OK@File uploaded successfully.".encode(FORMAT))

        elif cmd == "DOWNLOAD":
            filename = data[1]
            filepath = os.path.join(data_path, filename)

            if os.path.exists(filepath):
                filesize = os.path.getsize(filepath)
                control_conn.send(f"OK@{filesize}".encode(FORMAT))

                with open(filepath, "rb") as f:
                    while True:
                        bytes_read = f.read(SIZE)
                        if not bytes_read:
                            break
                        data_conn.sendall(bytes_read)
                control_conn.send("OK@File downloaded successfully.".encode(FORMAT))
            else:
                control_conn.send("OK@ERROR: File not found.".encode(FORMAT))

        elif cmd == "DELETE":
            filename = data[1]
            filepath = os.path.join(data_path, filename)
            if os.path.exists(filepath):
                os.remove(filepath)
                control_conn.send("OK@File deleted successfully.".encode(FORMAT))
            else:
                control_conn.send("OK@File not found.".encode(FORMAT))

        elif cmd == "HELP":
            msg = "OK@Available commands:\n"
            msg += "LIST: List all the files from the server.\n"
            msg += "UPLOAD <filename> <filesize>: Upload a file.\n"
            msg += "DOWNLOAD <filename>: Download a file.\n"
            msg += "DELETE <filename>: Delete a file from the server.\n"
            msg += "LOGOUT: Disconnect from the server.\n"
            msg += "HELP: Show available commands.\n"
            control_conn.send(msg.encode(FORMAT))

        elif cmd == "LOGOUT":
            control_conn.send("OK@Goodbye.".encode(FORMAT))
            break

    control_conn.close()
    data_conn.close()
    print(f"[DISCONNECTED] {addr} disconnected")

def server_worker(server_config):
    server_id = server_config["id"]
    ip = server_config["ip"]
    control_port = server_config["control_port"]
    data_port = server_config["data_port"]
    data_path = server_config["data_path"]
    cert_file = server_config["cert_file"]
    key_file = server_config["key_file"]
    ca_file = server_config.get("ca_file", None)
    
   
    if not os.path.exists(data_path):
        os.makedirs(data_path)
    
  
    try:
        control_socket = setup_ssl_socket(ip, control_port, cert_file, key_file, ca_file)
        data_socket = setup_ssl_socket(ip, data_port, cert_file, key_file, ca_file)
    except Exception as e:
        print(f"[ERROR] Server {server_id} failed to start: {e}")
        return
    
    print(f"[STARTED] Server {server_id} is running on {ip}:{control_port} (control) and {ip}:{data_port} (data)")
    
   
    while True:
        try:
            control_conn, ctrl_addr = control_socket.accept()
            data_conn, data_addr = data_socket.accept()
            
           
            if ctrl_addr[0] != data_addr[0]:
                print(f"[ERROR] Control/Data IP mismatch for {ctrl_addr} and {data_addr}.")
                control_conn.close()
                data_conn.close()
                continue
         
            client_thread = threading.Thread(
                target=handle_client, 
                args=(control_conn, data_conn, ctrl_addr, data_path)
            )
            client_thread.daemon = True
            client_thread.start()
            print(f"[SERVER {server_id}] Active connections: {threading.active_count() - 1}")
        
        except (KeyboardInterrupt, SystemExit):
            print(f"[SERVER {server_id}] Shutting down...")
            break
        except Exception as e:
            print(f"[SERVER {server_id}] Error: {e}")
            continue

def signal_handler(sig, frame):
    print('\n[SHUTDOWN] Shutting down all servers...')
    sys.exit(0)

def main():
    parser = argparse.ArgumentParser(description='Multi-server SSL File Transfer System')
    parser.add_argument('--config', default=DEFAULT_CONFIG_PATH, help='Path to server configuration file')
    args = parser.parse_args()
    

    config = load_config(args.config)
    
    print("[STARTING] File Transfer System is initializing...")
    
 
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    

    server_threads = []
    
    for server_config in config['servers']:
   
        server_thread = threading.Thread(target=server_worker, args=(server_config,))
        server_thread.daemon = True
        server_thread.start()
        server_threads.append(server_thread)
    
  
    for thread in server_threads:
        thread.join()

if __name__ == "__main__":
    main()