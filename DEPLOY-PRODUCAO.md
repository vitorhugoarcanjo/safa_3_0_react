# Subir o SAFA 3 em produção

Pasta nova: `/var/www/safapf_3`  
Pasta atual, que permanece no ar: `/var/www/safapf`

Troque `SEU_DOMINIO` pelo domínio real antes de gravar o `.env` e o Nginx.

## 1. Clonar o repositório

```bash
cd /var/www
sudo git clone https://github.com/vitorhugoarcanjo/safa_3_0_react.git safapf_3
sudo chown -R www-data:www-data /var/www/safapf_3
```

## 2. Achar os bancos da produção atual

```bash
sudo find /var/www/safapf -type f \( -name '*.db' -o -name '*.gpkg' \)
```

Copie esses arquivos para a pasta nova. O teste usa a cópia. O arquivo que o `safapf` está usando continua onde está.

```bash
sudo mkdir -p /var/www/safapf_3/backend/instance
sudo cp -a /CAMINHO/DO/validacion.db /var/www/safapf_3/backend/instance/validacion.db
sudo cp -a /CAMINHO/DO/car.db /var/www/safapf_3/backend/instance/car.db
sudo cp -a /CAMINHO/DO/arquivo.gpkg /var/www/safapf_3/backend/instance/
sudo chown -R www-data:www-data /var/www/safapf_3/backend/instance
```

## 3. Criar o `.env` de produção

```bash
sudo -u www-data cp /var/www/safapf_3/backend/.env.example /var/www/safapf_3/backend/.env
sudo -u www-data nano /var/www/safapf_3/backend/.env
openssl rand -hex 32
```

Conteúdo do `.env`:

```env
FLASK_ENV=production
FLASK_APP=backend.app:create_app
FLASK_DEBUG=0
SECRET_KEY=cole-aqui-a-chave-gerada-pelo-openssl

TITULO_SISTEMA=SAFA
SUBTITULO_SISTEMA=Sistema de Análise Florestal e Ambiental
VERSAO_SISTEMA=3.0.0

VALIDACION_DB_PATH=instance/validacion.db
CAR_DB_PATH=instance/car.db
GPKG_DB_PATH=instance
DB_TIMEOUT=30

SESSION_MINUTES=60
SESSION_COOKIE_SECURE=true
CORS_ORIGINS=https://SEU_DOMINIO

SAFA_ALLOW_MAPA_REGENERATE=false
```

## 4. Instalar backend e buildar frontend

```bash
cd /var/www/safapf_3
sudo -u www-data python3 -m venv backend/venv
sudo -u www-data backend/venv/bin/pip install -r backend/requirements.txt

cd /var/www/safapf_3/frontend
sudo -u www-data npm ci
sudo -u www-data npm run build
```

O PDF usa `wkhtmltopdf`. Se ainda não existir no servidor:

```bash
which wkhtmltopdf
```

## 5. Serviço do backend na porta 5001

A produção antiga pode continuar na 5000. O SAFA 3 sobe na 5001 até a troca.

```bash
sudo nano /etc/systemd/system/safapf3.service
```

```ini
[Unit]
Description=SAFA 3
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/safapf_3
Environment=PYTHONPATH=/var/www/safapf_3
ExecStart=/var/www/safapf_3/backend/venv/bin/gunicorn --workers 1 --threads 8 --timeout 0 --bind 127.0.0.1:5001 backend.wsgi:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now safapf3
sudo systemctl status safapf3
curl -s http://127.0.0.1:5001/api/health
```

## 6. Nginx de teste

Crie um site separado, por exemplo `teste.SEU_DOMINIO`, apontando o frontend para `frontend/dist` e o `/api` para `127.0.0.1:5001`.

```nginx
server {
    listen 80;
    server_name teste.SEU_DOMINIO;

    root /var/www/safapf_3/frontend/dist;
    index index.html;
    client_max_body_size 32G;

    location /api/ {
        proxy_pass http://127.0.0.1:5001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

```bash
sudo nginx -t
sudo systemctl reload nginx
```

Quando o teste estiver certo, o site oficial passa a usar essa mesma raiz e essa mesma porta. A pasta `/var/www/safapf` fica de reserva.

## 7. Agendamento do CAR Automático

O cron antigo continua valendo enquanto o `safapf` estiver no ar. Ele chama o script da pasta antiga.

No SAFA 3 o arquivo está em outro caminho:

```bash
/var/www/safapf_3/backend/venv/bin/python /var/www/safapf_3/backend/deploy/envio_automatico_v2.py
```

Veja o cron atual:

```bash
sudo crontab -l
sudo crontab -u www-data -l
```

Enquanto as duas versões existirem, deixe o cron antigo como está. Na hora de virar a produção para o SAFA 3, troque a linha do cron para o comando novo e tire a linha antiga. Os dois juntos podem disparar o mesmo envio.

Para conferir o script novo sem esperar o horário:

```bash
cd /var/www/safapf_3
sudo -u www-data backend/venv/bin/python backend/deploy/envio_automatico_v2.py
```

## 8. Próximas atualizações

```bash
cd /var/www/safapf_3
sudo bash deploy.sh
```

O `deploy.sh` puxa o `main`, instala dependência nova, builda o frontend, reinicia só o `safapf3` e recarrega o Nginx. Ele não mexe em `/var/www/safapf`.
