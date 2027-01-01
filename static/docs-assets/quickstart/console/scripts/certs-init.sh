#!/bin/sh
set -eu

CERTS_DIR=/certs

fail() {
  printf 'certs-init: %s\n' "$*" >&2
  exit 1
}

if ! command -v openssl >/dev/null 2>&1; then
  apk add --no-cache openssl >/dev/null
fi

mkdir -p "$CERTS_DIR/server/CAs"

pair_valid() {
  cert=$1
  key=$2
  [ -s "$cert" ] && [ -s "$key" ] || return 1
  openssl verify -CAfile "$CERTS_DIR/ca.crt" "$cert" >/dev/null 2>&1 || return 1
  cert_pub=$(openssl x509 -in "$cert" -pubkey -noout 2>/dev/null) || return 1
  key_pub=$(openssl pkey -in "$key" -pubout 2>/dev/null) || return 1
  [ "$cert_pub" = "$key_pub" ]
}

if [ -s "$CERTS_DIR/ca.crt" ] && [ -s "$CERTS_DIR/ca.key" ] \
  && pair_valid "$CERTS_DIR/server/public.crt" "$CERTS_DIR/server/private.key"; then
  printf '%s\n' "certs-init: existing local development CA and certificate are valid; leaving them unchanged"
  exit 0
fi

work="$CERTS_DIR/.generate.$$"
rm -rf "$work"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/server"

openssl genrsa -out "$work/ca.key" 2048 >/dev/null 2>&1
openssl req -x509 -new -nodes -key "$work/ca.key" -sha256 -days 3650 \
  -subj "/CN=OpenStor Local Development CA" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign" \
  -out "$work/ca.crt" >/dev/null 2>&1

cat > "$work/leaf.ext" <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:localhost,IP:127.0.0.1,DNS:openstor
EOF

openssl genrsa -out "$work/server/private.key" 2048 >/dev/null 2>&1
openssl req -new -key "$work/server/private.key" -subj "/CN=openstor" -out "$work/leaf.csr" >/dev/null 2>&1
openssl x509 -req -in "$work/leaf.csr" -CA "$work/ca.crt" -CAkey "$work/ca.key" \
  -CAcreateserial -out "$work/server/public.crt" -days 365 -sha256 -extfile "$work/leaf.ext" >/dev/null 2>&1

chmod 600 "$work/ca.key" "$work/server/private.key"
chmod 644 "$work/ca.crt" "$work/server/public.crt"

cp "$work/ca.crt" "$CERTS_DIR/ca.crt"
cp "$work/ca.key" "$CERTS_DIR/ca.key"
cp "$work/server/public.crt" "$CERTS_DIR/server/public.crt"
cp "$work/server/private.key" "$CERTS_DIR/server/private.key"
chmod 600 "$CERTS_DIR/ca.key" "$CERTS_DIR/server/private.key"
chmod 644 "$CERTS_DIR/ca.crt" "$CERTS_DIR/server/public.crt"

printf '%s\n' "certs-init: generated local development CA and server certificate in $CERTS_DIR"
