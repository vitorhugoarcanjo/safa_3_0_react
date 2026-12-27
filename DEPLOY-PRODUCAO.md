# Subir o SAFA 3 em produção

Pasta nova: `/var/www/safapf_3`  
Pasta atual, que permanece no ar: `/var/www/safapf`

A versão antiga continua atendendo o cliente. Não altere `/var/www/safapf`, não pare o serviço antigo e não aponte o SAFA 3 para os bancos vivos dessa pasta.

Troque `SEU_DOMINIO` pelo domínio real. Nesta etapa o Nginx do servidor não deve ser reconfigurado por este guia sem uma janela própria. O bloco abaixo fica como referência do desenho esperado.

## 1. Isolamento e disco

O SAFA 3 usa cópias:

- `backend/instance/validacion.db`
- o `.gpkg` ativo, hoje `BASE_20250711_REV0.gpkg`

Não existe `car.db` separado. `CAR_DB_PATH` é configuração antiga e o código atual não abre esse arquivo.

O GeoPackage tem cerca de 21 GB. A pasta `instance` também guarda staging e 1 backup durante uma importação. Confira espaço livre antes de copiar ou importar:

```bash
df -h /var/www
```

Não copie o `.gpkg` enquanto a versão antiga estiver gravando nele. Faça a cópia com o arquivo estável.

## 2. Clonar o repositório

```bash
cd /var/www
sudo git clone https://github.com/vitorhugoarcanjo/safa_3_0_react.git safapf_3
```

No clone inicial ainda não há banco. Pode ajustar o dono do código:

```bash
sudo chown -R www-data:www-data /var/www/safapf_3
```

Depois que os bancos entrarem em `backend/instance`, não use mais `chown -R` na pasta inteira.

## 3. Copiar os bancos para a pasta nova

Leitura apenas na versão antiga:

```bash
sudo find /var/www/safapf -type f \( -name 'validacion.db' -o -name '*.gpkg' \)
```

Copie para a pasta nova. O original em `/var/www/safapf` permanece onde está.

```bash
sudo mkdir -p /var/www/safapf_3/backend/instance
sudo cp -a /CAMINHO/DO/validacion.db /var/www/safapf_3/backend/instance/validacion.db
sudo cp -a /CAMINHO/DO/BASE_20250711_REV0.gpkg /var/www/safapf_3/backend/instance/
sudo chown -R www-data:www-data /var/www/safapf_3/backend/instance
```

Esse `chown` da `instance` vale só na cópia inicial. Os deploys seguintes não percorrem esses arquivos.

Se `GPKG_DB_PATH=instance`, o sistema escolhe o `.gpkg` mais recente dentro de `backend/instance`.

## 4. Criar o `.env`

```bash
sudo -u www-data cp /var/www/safapf_3/backend/.env.example /var/www/safapf_3/backend/.env
sudo -u www-data nano /var/www/safapf_3/backend/.env
openssl rand -hex 32
```

Teste em HTTP, enquanto o site novo ainda não tiver HTTPS:

```env
FLASK_ENV=production
FLASK_APP=backend.app:create_app
FLASK_DEBUG=0
SECRET_KEY=cole-aqui-a-chave-gerada-pelo-openssl

TITULO_SISTEMA=SAFA
SUBTITULO_SISTEMA=Sistema de Análise Florestal e Ambiental
VERSAO_SISTEMA=3.0.0

VALIDACION_DB_PATH=instance/validacion.db
GPKG_DB_PATH=instance
DB_TIMEOUT=30

SESSION_MINUTES=60
SESSION_COOKIE_SECURE=false
CORS_ORIGINS=http://teste.SEU_DOMINIO

SAFA_ALLOW_MAPA_REGENERATE=false
```

`SESSION_COOKIE_SECURE=true` só funciona com HTTPS. Em HTTP o navegador descarta o cookie e o login não permanece.

Quando o site novo estiver em HTTPS:

```env
SESSION_COOKIE_SECURE=true
CORS_ORIGINS=https://SEU_DOMINIO
```

O `.env` não entra no Git. O `deploy.sh` não cria, não copia e não sobrescreve esse arquivo.

## 5. Instalar backend e buildar frontend

```bash
cd /var/www/safapf_3
sudo -u www-data python3 -m venv backend/venv
sudo -u www-data backend/venv/bin/pip install -r backend/requirements.txt

sudo -u www-data mkdir -p /var/www/safapf_3/frontend/.npm-cache
cd /var/www/safapf_3/frontend
sudo -u www-data npm ci --cache /var/www/safapf_3/frontend/.npm-cache
sudo -u www-data npm run build
test -f /var/www/safapf_3/frontend/dist/index.html
```

O PDF usa `wkhtmltopdf`:

```bash
which wkhtmltopdf
```

## 6. Gunicorn e systemd

SQLite e GeoPackage ficam com 1 processo. As threads só valem com `gthread`. Sem isso o Gunicorn atende uma request por vez.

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
ExecStart=/var/www/safapf_3/backend/venv/bin/gunicorn --worker-class gthread --workers 1 --threads 8 --timeout 0 --bind 127.0.0.1:5001 backend.wsgi:app
Restart=always

[Install]
WantedBy=multi-user.target
```

A porta 5001 deixa a versão antiga livre na porta que ela já usa.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now safapf3
sudo systemctl status safapf3
curl -fsS http://127.0.0.1:5001/api/health
```

A resposta esperada contém `"success": true`.

Logs do serviço:

```bash
sudo journalctl -u safapf3 -n 100 --no-pager
```

## 7. Nginx, HTTPS e CORS

Referência do site de teste. Não aplique esta seção se a mudança de Nginx ficou para outra etapa.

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

O `root` precisa ser `frontend/dist`. Se apontar para `/var/www/safapf_3`, o `.env` e os bancos ficam expostos.

Com front e `/api` no mesmo Nginx, a origem é a mesma. `CORS_ORIGINS` deve repetir a URL que o navegador usa. Em HTTPS, acrescente o certificado e então mude `SESSION_COOKIE_SECURE=true`.

## 8. Agendamento do CAR Automático

Não execute o cron do SAFA 3 durante os testes. O script envia e-mail de verdade quando a frequência do dia bate.

O cron antigo de `/var/www/safapf` continua como está enquanto essa versão atender o cliente.

O comando do SAFA 3, para usar só depois da virada, é:

```bash
/var/www/safapf_3/backend/venv/bin/python /var/www/safapf_3/backend/deploy/envio_automatico_v2.py
```

Na virada, troque a linha antiga por essa e remova a anterior. Os dois crons juntos podem disparar o mesmo envio.

## 9. Backup

Backup só da pasta nova. Não copie por cima de `/var/www/safapf` e não use os bancos vivos como destino.

```bash
STAMP=$(date +%Y%m%d_%H%M%S)
sudo mkdir -p "/var/backups/safapf_3/$STAMP"
sudo cp -a /var/www/safapf_3/backend/.env "/var/backups/safapf_3/$STAMP/.env"
sudo cp -a /var/www/safapf_3/backend/instance/validacion.db "/var/backups/safapf_3/$STAMP/validacion.db"
sudo cp -a /var/www/safapf_3/backend/instance/*.gpkg "/var/backups/safapf_3/$STAMP/"
```

O `.gpkg` ocupa cerca de 21 GB. Confira o espaço antes. Guarde o commit atual:

```bash
git -C /var/www/safapf_3 rev-parse HEAD
```

## 10. Atualização

```bash
sudo bash /var/www/safapf_3/deploy.sh
```

O script:

- interrompe se houver alteração local não commitada, sem sobrescrever nada
- puxa só o `main` de `/var/www/safapf_3`
- preserva `backend/instance`, `backend/.env` e os arquivos de dados
- ajusta dono só dos arquivos versionados, sem percorrer bancos, `.git`, `node_modules`, `dist` e o cache do npm
- usa `npm ci --cache /var/www/safapf_3/frontend/.npm-cache`
- exige `frontend/dist/index.html`
- atualiza `frontend/dist` antes de reiniciar o backend
- reinicia só `safapf3`
- só declara sucesso se o serviço estiver ativo e `/api/health` responder `"success": true`
- se o build, o restart ou o health check falhar depois do pull, volta o `main` ao commit anterior, rebuilda e reinicia de novo

`.deploy-state` guarda apenas o hash do commit anterior. Não guarda senha nem cópia de banco.

O Nginx entrega o `frontend/dist` direto do disco. Entre o fim do build e o restart do `safapf3`, o navegador pode receber o frontend novo enquanto a API ainda é a anterior. Essa janela é curta. Se o restart ou o health check falhar, o rollback rebuilda o `dist` da versão anterior e reinicia de novo.

## 11. Rollback

Se o deploy falhar depois do `git pull`, o próprio `deploy.sh` tenta o rollback. Ele não usa `git clean` nem `reset --hard`.

O rollback faz `git checkout -B main` no commit anterior. O repositório continua no branch `main`, agora apontando para esse commit. Em seguida reinstala as dependências desse commit, rebuilda o frontend, reinicia `safapf3` e confere `/api/health`. Os bancos e o `.env` da pasta nova permanecem. `/var/www/safapf` não entra nesse processo.

O próximo deploy segue normal: o script exige o branch `main` e faz `git pull --ff-only origin main`.

Dependências no rollback:

- `npm ci` apaga `frontend/node_modules` e reinstala pelo `package-lock.json` do commit restaurado. Se esse comando terminar, o frontend volta às dependências da versão anterior.
- `pip install -r backend/requirements.txt` reinstala as versões pinadas do commit restaurado. Pacote que a versão nova tenha acrescentado pode continuar no venv se a versão anterior não o lista. Isso em geral não impede o código antigo de subir.
- Se `pip install` ou `npm ci` falhar no meio, o venv ou o `node_modules` pode ficar incompleto. Aí o rollback automático não fecha e é preciso intervenção manual: repetir a instalação, ou recriar o venv, e só então rebuildar e reiniciar.

Não restaure banco por padrão. O código volta; `validacion.db` e o `.gpkg` da pasta nova ficam como estão.

Só restaure banco se a atualização tiver corrompido a cópia da pasta nova, e mesmo assim grave apenas em `/var/www/safapf_3/backend/instance`. Nunca restaure esses arquivos em `/var/www/safapf`.

Rollback manual, se o automático também falhar:

```bash
cd /var/www/safapf_3
COMMIT_ANTERIOR=$(sudo cat /var/www/safapf_3/.deploy-state/commit-anterior)
sudo git checkout -B main "$COMMIT_ANTERIOR"
sudo -u www-data backend/venv/bin/pip install -r backend/requirements.txt
sudo -u www-data npm --prefix frontend ci --cache /var/www/safapf_3/frontend/.npm-cache
sudo -u www-data npm --prefix frontend run build
sudo systemctl restart safapf3
curl -fsS http://127.0.0.1:5001/api/health
```
