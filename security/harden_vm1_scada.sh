#!/usr/bin/env bash
set -euo pipefail

SCADA_USER="${1:-scadaadmin}"
SCADA_PASS="${2:?Usage: $0 <scada_user> <scada_password>}"

echo "=== [VM1: ics-scada-vm] Applying ICS SCADA Hardening ==="

# 1. Generate bcrypt password hash via Node-RED's built-in bcryptjs
PASS_HASH=$(node -e "
const bcrypt = require('/usr/lib/node_modules/node-red/node_modules/bcryptjs');
console.log(bcrypt.hashSync(process.argv[1], 8));
" "$SCADA_PASS")

# 2. Deploy Hardened Node-RED settings.js (adminAuth + httpNodeAuth enabled)
cat <<EOF > /home/icsadmin/.node-red/settings.js
module.exports = {
    flowFile: 'flows.json',
    flowFilePretty: true,
    uiPort: process.env.PORT || 1880,
    uiHost: "0.0.0.0",
    adminAuth: {
        type: "credentials",
        users: [{
            username: "${SCADA_USER}",
            password: "${PASS_HASH}",
            permissions: "*"
        }]
    },
    httpNodeAuth: {
        user: "${SCADA_USER}",
        pass: "${PASS_HASH}"
    },
    logging: {
        console: {
            level: "info",
            metrics: false,
            audit: true
        }
    },
    editorTheme: {
        page: {
            title: "ICS SCADA Control Center (Secured)"
        },
        header: {
            title: "ICS SCADA Server [HARDENED TLS + AUTH]"
        }
    },
    ui: {
        path: "ui"
    }
};
EOF
chown icsadmin:icsadmin /home/icsadmin/.node-red/settings.js
chmod 600 /home/icsadmin/.node-red/settings.js

sudo systemctl restart nodered
sleep 4

# 3. Generate TLS Certificate & Configure Nginx HTTPS Reverse Proxy (Port 443)
sudo mkdir -p /etc/nginx/ssl
if [ ! -f /etc/nginx/ssl/scada.crt ]; then
  sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/nginx/ssl/scada.key \
    -out /etc/nginx/ssl/scada.crt \
    -subj "/C=US/ST=ICS/L=Plant/O=ICS-SCADA-Lab/CN=ics-scada-vm.ics.local" \
    -addext "subjectAltName=DNS:ics-scada-vm.ics.local,IP:10.10.50.10,IP:127.0.0.1"
  sudo chmod 600 /etc/nginx/ssl/scada.key
fi

sudo tee /etc/nginx/sites-available/ics-scada-tls >/dev/null <<'NGINX'
server {
    listen 443 ssl http2;
    server_name ics-scada-vm.ics.local 10.10.50.10 localhost;

    ssl_certificate     /etc/nginx/ssl/scada.crt;
    ssl_certificate_key /etc/nginx/ssl/scada.key;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_ciphers         HIGH:!aNULL:!MD5;

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;

    location / {
        proxy_pass http://127.0.0.1:1880;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 86400;
    }
}
NGINX

sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/ics-scada-tls /etc/nginx/sites-enabled/ics-scada-tls
sudo nginx -t
sudo systemctl enable nginx
sudo systemctl restart nginx

# 4. SSH Hardening + Fail2Ban
sudo tee /etc/ssh/sshd_config.d/99-ics-hardening.conf >/dev/null <<'EOF'
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
X11Forwarding no
ClientAliveInterval 300
ClientAliveCountMax 2
EOF
sudo sshd -t && sudo systemctl reload ssh

sudo tee /etc/fail2ban/jail.local >/dev/null <<'EOF'
[DEFAULT]
bantime = 1h
findtime = 10m
maxretry = 3

[sshd]
enabled = true
EOF
sudo systemctl enable fail2ban
sudo systemctl restart fail2ban

# 5. Strict UFW Firewall on VM1 SCADA
sudo ufw --force reset
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw logging medium

# Allow SSH, HTTPS (443), and Node-RED (1880) on management NIC (enp0s3) for authorized operator host
sudo ufw allow in on enp0s3 to any port 22 proto tcp comment 'SSH Mgmt only'
sudo ufw allow in on enp0s3 to any port 443 proto tcp comment 'SCADA HTTPS TLS Mgmt'
sudo ufw allow in on enp0s3 to any port 1880 proto tcp comment 'SCADA Node-RED Auth Mgmt'

# Block all unsolicited inbound connections on OT NIC (enp0s8) - SCADA initiates outbound Modbus to VM2 only
sudo ufw deny in on enp0s8 log to any port 1880 proto tcp comment 'Block OT access to Node-RED'
sudo ufw deny in on enp0s8 log to any port 443 proto tcp comment 'Block OT access to SCADA HTTPS'
sudo ufw deny in on enp0s8 log to any port 22 proto tcp comment 'Block OT SSH'

sudo ufw --force enable

echo "=== [VM1: ics-scada-vm] Hardening Verification ==="
sudo ufw status verbose
sudo fail2ban-client status sshd
sudo systemctl is-active nodered
sudo systemctl is-active nginx
curl -sk -o /dev/null -w "HTTPS unauth status (expect 401): %{http_code}\n" https://127.0.0.1/ui/
curl -sk -u "${SCADA_USER}:${SCADA_PASS}" -o /dev/null -w "HTTPS auth status (expect 200): %{http_code}\n" https://127.0.0.1/ui/
