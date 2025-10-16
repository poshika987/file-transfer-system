import os
import socket
import ssl
import threading
import tkinter as tk
from tkinter import filedialog, ttk, messagebox, simpledialog

class FileTransferClient:
    def __init__(self, root):
        self.root = root
        self.root.title("Secure File Transfer Client")
        self.root.geometry("900x600")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
       
        self.servers = {}  
        self.current_server = None
        

        self.create_frames()
        self.create_server_management_widgets()
        self.create_file_management_widgets()
        
       
        self.status_var = tk.StringVar()
        self.status_var.set("Not connected")
        
   
        self.status_bar = tk.Label(self.root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
    
        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(self.file_frame, variable=self.progress_var, mode='determinate')
        self.progress.pack(fill=tk.X, padx=10, pady=(5, 10))
        self.progress.pack_forget()  
    
    def create_frames(self):
       
        self.connection_frame = tk.LabelFrame(self.root, text="Server Management", padx=10, pady=10)
        self.connection_frame.pack(fill=tk.X, padx=10, pady=10)
        

        self.file_frame = tk.LabelFrame(self.root, text="File Management", padx=10, pady=10)
        self.file_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def create_server_management_widgets(self):
    
        connection_fields = tk.Frame(self.connection_frame)
        connection_fields.pack(fill=tk.X, pady=5)
        
        tk.Label(connection_fields, text="Server Name:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        self.server_name_var = tk.StringVar()
        self.server_name_entry = tk.Entry(connection_fields, textvariable=self.server_name_var)
        self.server_name_entry.grid(row=0, column=1, padx=5, pady=5, sticky=tk.W+tk.E)
        
        tk.Label(connection_fields, text="IP Address:").grid(row=0, column=2, padx=5, pady=5, sticky=tk.W)
        self.ip_var = tk.StringVar(value="127.0.0.1")
        self.ip_entry = tk.Entry(connection_fields, textvariable=self.ip_var)
        self.ip_entry.grid(row=0, column=3, padx=5, pady=5, sticky=tk.W+tk.E)
        
        tk.Label(connection_fields, text="Control Port:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)
        self.control_port_var = tk.StringVar(value="4456")
        self.control_port_entry = tk.Entry(connection_fields, textvariable=self.control_port_var)
        self.control_port_entry.grid(row=1, column=1, padx=5, pady=5, sticky=tk.W+tk.E)
        
        tk.Label(connection_fields, text="Data Port:").grid(row=1, column=2, padx=5, pady=5, sticky=tk.W)
        self.data_port_var = tk.StringVar(value="4457")
        self.data_port_entry = tk.Entry(connection_fields, textvariable=self.data_port_var)
        self.data_port_entry.grid(row=1, column=3, padx=5, pady=5, sticky=tk.W+tk.E)
        
  
        for i in range(4):
            connection_fields.grid_columnconfigure(i, weight=1)
 
        buttons_frame = tk.Frame(self.connection_frame)
        buttons_frame.pack(fill=tk.X, pady=5)
        
        self.connect_button = tk.Button(buttons_frame, text="Connect", command=self.connect_to_server)
        self.connect_button.pack(side=tk.LEFT, padx=5, pady=5)
        
        self.disconnect_button = tk.Button(buttons_frame, text="Disconnect", command=self.disconnect_current_server, state=tk.DISABLED)
        self.disconnect_button.pack(side=tk.LEFT, padx=5, pady=5)
    
        server_selection_frame = tk.Frame(self.connection_frame)
        server_selection_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(server_selection_frame, text="Active Servers:").pack(side=tk.LEFT, padx=5, pady=5)
        
        self.server_combobox = ttk.Combobox(server_selection_frame, state="readonly")
        self.server_combobox.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=5)
        self.server_combobox.bind("<<ComboboxSelected>>", self.select_server)
    
    def create_file_management_widgets(self):
    
        left_frame = tk.Frame(self.file_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        right_frame = tk.Frame(self.file_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)
        

        local_label = tk.Label(left_frame, text="Local Files")
        local_label.pack(fill=tk.X)
        
        self.local_path_var = tk.StringVar(value=os.getcwd())
        local_path_frame = tk.Frame(left_frame)
        local_path_frame.pack(fill=tk.X, pady=5)
        
        local_path_entry = tk.Entry(local_path_frame, textvariable=self.local_path_var)
        local_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        browse_button = tk.Button(local_path_frame, text="Browse", command=self.browse_local_directory)
        browse_button.pack(side=tk.RIGHT, padx=5)
        
      
        self.local_files_listbox = tk.Listbox(left_frame, selectmode=tk.SINGLE, height=15)
        self.local_files_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        
        local_scrollbar = tk.Scrollbar(self.local_files_listbox)
        local_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.local_files_listbox.config(yscrollcommand=local_scrollbar.set)
        local_scrollbar.config(command=self.local_files_listbox.yview)
        

        server_label = tk.Label(right_frame, text="Server Files")
        server_label.pack(fill=tk.X)
        
      
        self.server_files_listbox = tk.Listbox(right_frame, selectmode=tk.SINGLE, height=15)
        self.server_files_listbox.pack(fill=tk.BOTH, expand=True, pady=(35, 5))  
        
        server_scrollbar = tk.Scrollbar(self.server_files_listbox)
        server_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.server_files_listbox.config(yscrollcommand=server_scrollbar.set)
        server_scrollbar.config(command=self.server_files_listbox.yview)
        
      
        buttons_frame = tk.Frame(self.file_frame)
        buttons_frame.pack(fill=tk.X, pady=10)
        
        self.upload_button = tk.Button(buttons_frame, text="Upload", command=self.upload_file, state=tk.DISABLED)
        self.upload_button.pack(side=tk.LEFT, padx=5)
        
        self.download_button = tk.Button(buttons_frame, text="Download", command=self.download_file, state=tk.DISABLED)
        self.download_button.pack(side=tk.LEFT, padx=5)
        
        self.delete_button = tk.Button(buttons_frame, text="Delete from Server", command=self.delete_file, state=tk.DISABLED)
        self.delete_button.pack(side=tk.LEFT, padx=5)
        
        self.refresh_button = tk.Button(buttons_frame, text="Refresh", command=self.refresh_file_lists, state=tk.DISABLED)
        self.refresh_button.pack(side=tk.LEFT, padx=5)
        

        self.refresh_local_files()
    
    def browse_local_directory(self):
        directory = filedialog.askdirectory()
        if directory:
            self.local_path_var.set(directory)
            self.refresh_local_files()
    
    def refresh_local_files(self):
        local_path = self.local_path_var.get()
        self.local_files_listbox.delete(0, tk.END)
        
        try:

            files = [f for f in os.listdir(local_path) if os.path.isfile(os.path.join(local_path, f))]
          
            txt_files = [f for f in files if f.endswith('.txt')]
            
            for file in sorted(txt_files):
                self.local_files_listbox.insert(tk.END, file)
        except Exception as e:
            self.status_var.set(f"Error accessing local directory: {str(e)}")
    
    

    def connect_to_server(self):
        server_name = self.server_name_var.get().strip()
        ip = self.ip_var.get().strip()
        try:
            control_port = int(self.control_port_var.get().strip())
            data_port = int(self.data_port_var.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Ports must be valid integers")
            return
        
        if not server_name:
            server_name = f"{ip}:{control_port}"
    
        if server_name in self.servers:
            messagebox.showinfo("Info", f"Already connected to server {server_name}")
            return
        
        self.status_var.set(f"Connecting to {ip}:{control_port}...")
        self.root.update()
        
        try:

            context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
       
            ca_cert_path = "certs/ca.pem" 
            context.load_verify_locations(cafile=ca_cert_path)
            context.check_hostname = False
           
            control_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            control_conn = context.wrap_socket(control_socket)
            control_conn.connect((ip, control_port))
            

            data_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            data_conn = context.wrap_socket(data_socket)
            data_conn.connect((ip, data_port))
            
      
            welcome = control_conn.recv(1024).decode('utf-8')
            if not welcome.startswith("OK@"):
                raise Exception("Invalid server response")
            
          
            self.servers[server_name] = {
                'control_conn': control_conn,
                'data_conn': data_conn,
                'ip': ip,
                'control_port': control_port,
                'data_port': data_port
            }
          
            self.update_server_list()
            self.server_combobox.set(server_name)
            self.current_server = server_name
            
            self.status_var.set(f"Connected to {server_name}: {welcome.split('@')[1]}")
            self.disconnect_button.config(state=tk.NORMAL)
            self.upload_button.config(state=tk.NORMAL)
            self.download_button.config(state=tk.NORMAL)
            self.delete_button.config(state=tk.NORMAL)
            self.refresh_button.config(state=tk.NORMAL)
            
  
            self.list_server_files()
            
        except ssl.SSLCertVerificationError as e:
            self.status_var.set(f"SSL Certificate Verification Failed: {str(e)}")
            messagebox.showerror("Certificate Error", f"Server certificate verification failed: {str(e)}")
        except Exception as e:
            self.status_var.set(f"Connection failed: {str(e)}")
            messagebox.showerror("Connection Error", f"Could not connect to server: {str(e)}")

        
    
    def update_server_list(self):
        server_names = list(self.servers.keys())
        self.server_combobox['values'] = server_names
    
    def select_server(self, event):
        selected = self.server_combobox.get()
        if selected and selected in self.servers:
            self.current_server = selected
            self.status_var.set(f"Selected server: {selected}")
            self.list_server_files()
    
    def disconnect_current_server(self):
        if not self.current_server:
            return
        
        server_info = self.servers.get(self.current_server)
        if not server_info:
            return
        
        try:
         
            server_info['control_conn'].send("LOGOUT@".encode('utf-8'))
            response = server_info['control_conn'].recv(1024).decode('utf-8')
            
     
            server_info['control_conn'].close()
            server_info['data_conn'].close()
            
   
            del self.servers[self.current_server]
         
            self.update_server_list()
            self.server_files_listbox.delete(0, tk.END)
            
            if not self.servers:
                self.current_server = None
                self.disconnect_button.config(state=tk.DISABLED)
                self.upload_button.config(state=tk.DISABLED)
                self.download_button.config(state=tk.DISABLED)
                self.delete_button.config(state=tk.DISABLED)
                self.refresh_button.config(state=tk.DISABLED)
                self.status_var.set("Disconnected from all servers")
            else:
              
                next_server = list(self.servers.keys())[0]
                self.server_combobox.set(next_server)
                self.current_server = next_server
                self.status_var.set(f"Selected server: {next_server}")
                self.list_server_files()
            
        except Exception as e:
            self.status_var.set(f"Error during disconnect: {str(e)}")
    
    def list_server_files(self):
        if not self.current_server:
            return
        
        server_info = self.servers.get(self.current_server)
        if not server_info:
            return
        
        try:
      
            server_info['control_conn'].send("LIST@".encode('utf-8'))
            response = server_info['control_conn'].recv(1024).decode('utf-8')
            
            if response.startswith("OK@"):
                file_list = response.split("@")[1]
                
       
                self.server_files_listbox.delete(0, tk.END)
                
                if "The server directory is empty" in file_list:
                    self.status_var.set("Server directory is empty")
                else:
                    files = file_list.split("\n")
                    for file in files:
                        self.server_files_listbox.insert(tk.END, file)
                    self.status_var.set(f"Retrieved file list from {self.current_server}")
            else:
                self.status_var.set("Error: Could not retrieve file list")
                
        except Exception as e:
            self.status_var.set(f"Error listing files: {str(e)}")
    
    def upload_file(self):
        if not self.current_server:
            return
        
        selected_index = self.local_files_listbox.curselection()
        if not selected_index:
            messagebox.showinfo("Info", "Please select a file to upload")
            return
        
        filename = self.local_files_listbox.get(selected_index)
        filepath = os.path.join(self.local_path_var.get(), filename)
        
        try:
            filesize = os.path.getsize(filepath)
            
         
            if not filename.endswith('.txt'):
                messagebox.showinfo("Info", "Only text files can be uploaded")
                return
                
            server_info = self.servers.get(self.current_server)
            
          
            cmd = f"UPLOAD@{filename}@{filesize}"
            server_info['control_conn'].send(cmd.encode('utf-8'))
            
       
            self.progress_var.set(0)
            self.progress.pack(fill=tk.X, padx=10, pady=(5, 10))
            self.root.update()
            
          
            with open(filepath, 'rb') as f:
                bytes_sent = 0
                while bytes_sent < filesize:
                
                    chunk = f.read(1024)
                    if not chunk:
                        break
                    
             
                    server_info['data_conn'].sendall(chunk)
                    bytes_sent += len(chunk)
                    
                 
                    progress_pct = (bytes_sent / filesize) * 100
                    self.progress_var.set(progress_pct)
                    self.status_var.set(f"Uploading {filename}: {bytes_sent}/{filesize} bytes ({progress_pct:.1f}%)")
                    self.root.update()
            
    
            response = server_info['control_conn'].recv(1024).decode('utf-8')
            
      
            self.progress.pack_forget()
            
            if response.startswith("OK@"):
                self.status_var.set(f"Uploaded {filename}: {response.split('@')[1]}")
                self.list_server_files()
            else:
                self.status_var.set(f"Error uploading file: {response}")
                
        except Exception as e:
            self.status_var.set(f"Error uploading file: {str(e)}")
            self.progress.pack_forget()
    
    def download_file(self):
        if not self.current_server:
            return
        
        selected_index = self.server_files_listbox.curselection()
        if not selected_index:
            messagebox.showinfo("Info", "Please select a file to download")
            return
        
        filename = self.server_files_listbox.get(selected_index)
        server_info = self.servers.get(self.current_server)
        
        try:
          
            cmd = f"DOWNLOAD@{filename}"
            server_info['control_conn'].send(cmd.encode('utf-8'))
            
         
            response = server_info['control_conn'].recv(1024).decode('utf-8')
            
            if not response.startswith("OK@"):
                self.status_var.set(f"Error: {response}")
                return
            
            if "ERROR:" in response:
                self.status_var.set(f"Error: {response.split('@')[1]}")
                return
                
            filesize = int(response.split('@')[1])
            
         
            self.progress_var.set(0)
            self.progress.pack(fill=tk.X, padx=10, pady=(5, 10))
            self.root.update()
            
           
            local_filepath = os.path.join(self.local_path_var.get(), filename)
            
    
            with open(local_filepath, 'wb') as f:
                bytes_received = 0
                while bytes_received < filesize:
                   
                    chunk_size = min(1024, filesize - bytes_received)
                    if chunk_size <= 0:
                        break
                        
                 
                    chunk = server_info['data_conn'].recv(chunk_size)
                    if not chunk:
                        break
                        
                  
                    f.write(chunk)
                    bytes_received += len(chunk)
                    
             
                    progress_pct = (bytes_received / filesize) * 100
                    self.progress_var.set(progress_pct)
                    self.status_var.set(f"Downloading {filename}: {bytes_received}/{filesize} bytes ({progress_pct:.1f}%)")
                    self.root.update()
            
            
            completion_response = server_info['control_conn'].recv(1024).decode('utf-8')
            
      
            self.progress.pack_forget()
            
            if completion_response.startswith("OK@"):
                self.status_var.set(f"Downloaded {filename}: {completion_response.split('@')[1]}")
                self.refresh_local_files()
            else:
                self.status_var.set(f"Error: {completion_response}")
                
        except Exception as e:
            self.status_var.set(f"Error downloading file: {str(e)}")
            self.progress.pack_forget()
    
    def delete_file(self):
        if not self.current_server:
            return
        
        selected_index = self.server_files_listbox.curselection()
        if not selected_index:
            messagebox.showinfo("Info", "Please select a file to delete")
            return
        
        filename = self.server_files_listbox.get(selected_index)
        
      
        confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {filename} from the server?")
        if not confirm:
            return
        
        server_info = self.servers.get(self.current_server)
        
        try:
         
            cmd = f"DELETE@{filename}"
            server_info['control_conn'].send(cmd.encode('utf-8'))
            
        
            response = server_info['control_conn'].recv(1024).decode('utf-8')
            
            if response.startswith("OK@"):
                self.status_var.set(f"Delete {filename}: {response.split('@')[1]}")
                self.list_server_files()
            else:
                self.status_var.set(f"Error deleting file: {response}")
                
        except Exception as e:
            self.status_var.set(f"Error deleting file: {str(e)}")
    
    def refresh_file_lists(self):
        self.refresh_local_files()
        self.list_server_files()
    
    def on_closing(self):
        for server_name, server_info in list(self.servers.items()):
            try:
                server_info['control_conn'].send("LOGOUT@".encode('utf-8'))
                server_info['control_conn'].recv(1024)  
                server_info['control_conn'].close()
                server_info['data_conn'].close()
            except:
                pass
        
        self.root.destroy()

def main():
    root = tk.Tk()
    app = FileTransferClient(root)
    root.mainloop()

if __name__ == "__main__":
    main()