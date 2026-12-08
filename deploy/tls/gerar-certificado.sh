#!/usr/bin/env bash
# Gera um certificado autoassinado para servir o console por HTTPS (seção 7.1).
# Executar NO DEBIAN, como o usuário que roda o console (yuri), na raiz do repositório:
#   ./deploy/tls/gerar-certificado.sh
# Saída: backend/tls/console.key (0600) e backend/tls/console.crt — fora do Git (.gitignore).
set -euo pipefail
dir="$(cd "$(dirname "$0")/../.." && pwd)/backend/tls"
mkdir -p "$dir" && chmod 700 "$dir"
openssl req -x509 -newkey rsa:3072 -sha256 -days 365 -nodes \
  -keyout "$dir/console.key" -out "$dir/console.crt" \
  -subj "/CN=console.empresa.test/O=Console N2 - IFCE" \
  -addext "subjectAltName=DNS:console.empresa.test,IP:192.168.100.10,IP:192.168.56.10"
chmod 600 "$dir/console.key"
echo "Certificado criado em $dir"
openssl x509 -in "$dir/console.crt" -noout -subject -enddate -fingerprint -sha256
