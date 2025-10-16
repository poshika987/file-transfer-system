mkdir -p certs
cd certs

echo "Generating Certificate Authority (CA)..."
openssl genrsa -out ca.key 4096


cat > ca.cnf << EOF
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_ca
prompt = no

[req_distinguished_name]
C = US
ST = State
L = City
O = Organization
OU = Security
CN = FileServerCA

[v3_ca]
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer:always
basicConstraints = critical, CA:true
keyUsage = critical, digitalSignature, cRLSign, keyCertSign
EOF


openssl req -new -x509 -nodes -key ca.key -sha256 -days 1825 -out ca.pem -config ca.cnf -extensions v3_ca

echo "Generating Server Certificates..."
openssl genrsa -out server.key 2048

openssl req -new -key server.key -out server.csr \
  -subj "/C=US/ST=State/L=City/O=Organization/OU=Security/CN=fileserver.local"

cat > server.ext << EOF
authorityKeyIdentifier=keyid,issuer
basicConstraints=CA:FALSE
keyUsage = digitalSignature, nonRepudiation, keyEncipherment, dataEncipherment
subjectAltName = @alt_names

[alt_names]
DNS.1 = fileserver.local
DNS.2 = localhost
IP.1 = 127.0.0.1
# Add your server's actual IP address here
# IP.2 = 192.168.1.100
EOF

openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key \
  -CAcreateserial -out cert.pem -days 825 -sha256 \
  -extfile server.ext


cp server.key key.pem

echo "Generating Client Certificates (for mutual TLS)..."

openssl genrsa -out client.key 2048

openssl req -new -key client.key -out client.csr \
  -subj "/C=US/ST=State/L=City/O=Organization/OU=Security/CN=fileclient"


openssl x509 -req -in client.csr -CA ca.pem -CAkey ca.key \
  -CAcreateserial -out client.pem -days 825 -sha256


rm *.csr *.srl ca.cnf server.ext

echo "Certificate generation complete!"
echo "Files created:"
ls -la

echo ""
echo "Use these files in your configuration:"
echo "- ca.pem: CA certificate (distribute to clients)"
echo "- cert.pem: Server certificate (server only)"
echo "- key.pem: Server private key (server only, keep secure!)"
echo "- client.pem/client.key: Client certificates (optional, for mutual TLS)"