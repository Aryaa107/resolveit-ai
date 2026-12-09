# Deployment Guide

This guide covers deploying ResolveIT AI to production environments.

## Prerequisites

- Linux server (Ubuntu 22.04+ recommended)
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Nginx
- SSL certificate (Let's Encrypt or purchased)
- Domain name

## Server Setup

### 1. System Updates
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.11 python3.11-venv nodejs npm nginx postgresql postgresql-contrib certbot python3-certbot-nginx
```

### 2. Create Application User
```bash
sudo useradd -m -s /bin/bash resolveit
sudo usermod -aG sudo resolveit
```

### 3. PostgreSQL Setup
```bash
sudo -u postgres psql
CREATE DATABASE resolveit_db;
CREATE USER resolveit_user WITH ENCRYPTED PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE resolveit_db TO resolveit_user;
\q
```

### 4. Configure PostgreSQL for Remote Access (if needed)
```bash
# Edit postgresql.conf
sudo nano /etc/postgresql/14/main/postgresql.conf
# listen_addresses = '*'

# Edit pg_hba.conf
sudo nano /etc/postgresql/14/main/pg_hba.conf
# host    all             all             0.0.0.0/0               md5

sudo systemctl restart postgresql
```

## Application Deployment

### 1. Clone Repository
```bash
cd /home/resolveit
git clone https://github.com/yourusername/resolveit-ai.git
cd resolveit-ai
```

### 2. Backend Setup
```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn

# Create production .env
cp .env.example .env
nano .env
```

### 3. Configure Production .env
```env
DATABASE_URL=postgresql://resolveit_user:secure_password@localhost:5432/resolveit_db
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20

JWT_SECRET_KEY=your-very-long-random-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

CORS_ORIGINS=https://yourdomain.com

SMTP_HOST=smtp.yourprovider.com
SMTP_PORT=587
SMTP_USERNAME=your-email@domain.com
SMTP_PASSWORD=your-smtp-password
SMTP_FROM_EMAIL=noreply@yourdomain.com
SMTP_USE_TLS=true

S3_ENDPOINT_URL=https://s3.amazonaws.com
S3_ACCESS_KEY=your-access-key
S3_SECRET_KEY=your-secret-key
S3_BUCKET=resolveit-backups
S3_REGION=us-east-1

BACKUP_DIR=/home/resolveit/backups

APP_ENV=production
APP_NAME=ResolveIT AI
```

### 4. Run Migrations
```bash
alembic upgrade head
```

### 5. Create Systemd Service for Backend
```bash
sudo nano /etc/systemd/system/resolveit-backend.service
```

```ini
[Unit]
Description=ResolveIT AI Backend
After=network.target postgresql.service

[Service]
Type=exec
User=resolveit
Group=resolveit
WorkingDirectory=/home/resolveit/resolveit-ai/backend
Environment=PATH=/home/resolveit/resolveit-ai/backend/venv/bin
ExecStart=/home/resolveit/resolveit-ai/backend/venv/bin/gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 127.0.0.1:8001
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable resolveit-backend
sudo systemctl start resolveit-backend
sudo systemctl status resolveit-backend
```

### 6. Frontend Build
```bash
cd ../frontend
npm ci
npm run build
```

### 7. Nginx Configuration
```bash
sudo nano /etc/nginx/sites-available/resolveit
```

```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    # Frontend
    location / {
        root /home/resolveit/resolveit-ai/frontend/dist;
        try_files $uri $uri/ /index.html;

        # Cache static assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }

    # Backend API
    location /api/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }

    # Uploads
    location /uploads/ {
        alias /home/resolveit/resolveit-ai/backend/uploads/;
        expires 1d;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/resolveit /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 8. SSL Certificate
```bash
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
# Select option 2 (redirect HTTP to HTTPS)
```

### 9. Create Backup Directory
```bash
sudo mkdir -p /home/resolveit/backups
sudo chown resolveit:resolveit /home/resolveit/backups
```

## Post-Deployment Verification

1. **Health Check**: `curl https://yourdomain.com/health`
2. **API Docs**: Visit `https://yourdomain.com/docs`
3. **Frontend**: Visit `https://yourdomain.com`
4. **Test Login**: Use admin credentials

## Monitoring & Maintenance

### Logs
```bash
# Backend logs
sudo journalctl -u resolveit-backend -f

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### Database Backups
The application has built-in backup functionality. For additional PostgreSQL backups:
```bash
pg_dump -U resolveit_user resolveit_db > backup_$(date +%Y%m%d).sql
```

### Log Rotation
```bash
sudo nano /etc/logrotate.d/resolveit
```

```
/home/resolveit/resolveit-ai/backend/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 644 resolveit resolveit
}
```

## Troubleshooting

### Backend Won't Start
```bash
# Check logs
sudo journalctl -u resolveit-backend -n 50

# Check if port is in use
sudo netstat -tlnp | grep 8001

# Check database connectivity
cd /home/resolveit/resolveit-ai/backend && source venv/bin/activate && python -c "from app.database import engine; print(engine.connect().execute('SELECT 1').scalar())"
```

### Nginx 502 Bad Gateway
```bash
# Check if backend is running
sudo systemctl status resolveit-backend

# Check nginx error log
sudo tail -f /var/log/nginx/error.log
```

### Database Connection Issues
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Test connection
psql -U resolveit_user -h localhost -d resolveit_db -c "SELECT 1;"
```

## Rollback Procedure

1. Stop services: `sudo systemctl stop resolveit-backend`
2. Restore database from backup
3. Deploy previous version
4. Run migrations if needed: `alembic downgrade -1`
4. Start services: `sudo systemctl start resolveit-backend`

## Scaling Considerations

- Increase Gunicorn workers based on CPU cores
- Use Redis for session storage and rate limiting
- Configure PostgreSQL connection pooling (PgBouncer)
- Use CDN for static assets
- Consider load balancer for multiple backend instances

## Security Hardening

- Disable root SSH login
- Configure firewall (ufw)
- Use fail2ban for SSH protection
- Regular security updates
- Monitor audit logs
- Rotate JWT secrets periodically
