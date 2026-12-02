# Deployment Guide — UMBB University Portal

This guide covers deploying the exact same application codebase and PostgreSQL schema in the two required Cloud Computing environments:

1. **Environment 1**: Self-managed virtualized infrastructure (`Oracle VirtualBox` → `Ubuntu Server` → `Docker Engine` + `Docker Compose` → `Flask/Gunicorn` + `PostgreSQL`).
2. **Environment 2**: Managed Platform as a Service (`Render Web Service` + `Render PostgreSQL`).

---

## Part 1 — Environment 1: VirtualBox + Ubuntu Server + Docker

### 1.1 Virtual Machine Creation & Recommended Resources

In **Oracle VirtualBox**, create a new Linux (Ubuntu 64-bit) virtual machine using an **Ubuntu Server 24.04 LTS (or 22.04 LTS)** ISO:

| Resource | Recommended Setting | Reason |
| :--- | :--- | :--- |
| **vCPU** | 2 CPU cores | Smooth Docker image builds and concurrent web + DB containers |
| **RAM** | 2048 MB – 4096 MB (2–4 GB) | Enough headroom for Ubuntu Server, Docker Engine, Gunicorn workers, and PostgreSQL |
| **Virtual Disk** | 25 GB – 30 GB (VDI, Dynamically Allocated) | Stores OS, Docker images, Python layers, and persistent PostgreSQL volumes |

### 1.2 VirtualBox Network Configuration (Why NAT + Host-Only?)

Configure **two** network adapters in VirtualBox (`Settings → Network`):

1. **Adapter 1 — NAT**:
   - **Purpose**: Gives the Ubuntu VM outbound internet access through the host's internet connection.
   - **Why needed**: Allows `apt update`, installing Docker Engine, pulling `python:3.12-slim` and `postgres:16-alpine` images, and cloning the GitHub repository.
2. **Adapter 2 — Host-Only Adapter** (e.g., `VirtualBox Host-Only Ethernet Adapter`):
   - **Purpose**: Creates an isolated private network between your physical host computer (Windows) and the Ubuntu VM.
   - **Why suitable**: Unlike NAT alone (which requires manual port-forwarding rules for every port), a Host-Only adapter assigns the VM a dedicated private IP (typically `192.168.56.x`) directly reachable from your physical host browser and SSH client, without exposing the VM to external LAN/Wi-Fi networks.

### 1.3 Identifying the VM IP & Testing Host-to-VM Connectivity

Inside the Ubuntu Server VM:

```bash
ip addr show
```

Look for the second interface (typically `enp0s8`) on the `192.168.56.0/24` subnet, e.g., `192.168.56.101`.

From your **physical host (Windows PowerShell)**:

```powershell
ping 192.168.56.101
ssh your_ubuntu_user@192.168.56.101
```

*(Ensure `openssh-server` is installed in Ubuntu if connecting via SSH: `sudo apt install -y openssh-server`.)*

### 1.4 Installing Docker Engine and Docker Compose inside Ubuntu Server

Run the official Docker repository installation steps inside the Ubuntu VM:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg

sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Allow your non-root user to run docker commands (log out and back in afterward)
sudo usermod -aG docker $USER
```

Verify installation:

```bash
docker --version
docker compose version
```

### 1.5 Deploying the Application with Docker Compose inside Ubuntu

1. Clone the repository inside the Ubuntu VM:
   ```bash
   git clone <YOUR_GITHUB_REPO_URL> umbb-portal
   cd umbb-portal
   ```
2. Create the `.env` file from `.env.example`:
   ```bash
   cp .env.example .env
   ```
   Generate a secure `SECRET_KEY`:
   ```bash
   python3 -c "import secrets; print(secrets.token_hex(32))"
   ```
   Edit `.env` (`nano .env`) and set:
   - `APP_CONFIG=production`
   - `SECRET_KEY=<generated-64-char-hex-string>`
   - `POSTGRES_DB=umbb_db`
   - `POSTGRES_USER=umbb_user`
   - `POSTGRES_PASSWORD=<strong-db-password>`
   - `DATABASE_URL=postgresql+psycopg://umbb_user:<strong-db-password>@db:5432/umbb_db`
   - `ADMIN_USERNAME=admin`
   - `ADMIN_EMAIL=admin@umbb-demo.local`
   - `ADMIN_PASSWORD=<strong-admin-password>`
   - `SESSION_COOKIE_SECURE=false` *(important when accessing the local VM over plain `http://192.168.56.x:8000`)*

   > **Important Networking Detail**: Inside `web`, `DATABASE_URL` uses `@db:5432` (the Docker Compose service name on `umbb_network`), **never** `localhost`. PostgreSQL port `5432` is intentionally *not* published to the host or VM interfaces.

3. Build and start the containers:
   ```bash
   docker compose up -d --build
   ```
4. Check running containers, network, and volume:
   ```bash
   docker compose ps
   docker compose logs -f web
   docker network ls
   docker volume ls
   ```
5. If Ubuntu's firewall (`ufw`) is enabled, allow port `8000` only from the Host-Only subnet or generally if needed:
   ```bash
   sudo ufw allow 8000/tcp
   ```
6. Open the application from your **physical host browser**:
   `http://<VM_HOST_ONLY_IP>:8000` (e.g., `http://192.168.56.101:8000`).

### 1.6 Persistent Storage Demonstration (Container vs. Named Volume)

- **Container**: An ephemeral, replaceable runtime instance created from an image. Any data written strictly inside a container's writable layer is lost when the container is removed (`docker rm`).
- **Named Docker Volume (`umbb_postgres_data`)**: Persistent storage managed by Docker outside the container lifecycle (`/var/lib/docker/volumes/umbb_postgres_data/_data`). Removing and recreating the `umbb_postgres` container does **not** erase the volume.

Follow this exact verification sequence (do **not** use `docker compose down -v`, as `-v` deletes volumes):

1. Open `http://<VM_IP>:8000/auth/login`, sign in as administrator, and create a new **Published** announcement (e.g., `"Persistence Verification Notice"`).
2. Confirm it appears on the public website and inside PostgreSQL:
   ```bash
   docker compose exec db psql -U umbb_user -d umbb_db -c "SELECT id, title, status, created_at FROM announcements ORDER BY id DESC LIMIT 5;"
   ```
3. Stop and **remove** the PostgreSQL container while retaining its named volume:
   ```bash
   docker compose stop db
   docker compose rm -f db
   ```
4. Recreate and start the stack again:
   ```bash
   docker compose up -d
   ```
5. Refresh `http://<VM_IP>:8000/announcements` and re-run the `psql` query—confirm that `"Persistence Verification Notice"` is still stored and displayed.

---

## Part 2 — Environment 2: Render PaaS Deployment

### 2.1 Plan & Limitation Verification Note

Render plans, free-tier availability, sleep/spin-down behavior, and PostgreSQL retention/expiration rules change over time. Before deploying, check Render's current pricing and documentation pages and record the **exact Render plan names and limits** used in your Technical Report (do not assume a tier is permanently free or always-on).

### 2.2 Step-by-Step Render Setup (Using the Exact Same Codebase)

1. **Push the repository to GitHub** (ensure `.env` is ignored by `.gitignore` and never committed).
2. **Create Render PostgreSQL**:
   - In the Render Dashboard, click **New + → PostgreSQL**.
   - Name: `umbb-postgres`, Database: `umbb_db`, User: `umbb_user`.
   - Select the region closest to you and choose the desired plan.
   - After provisioning, copy the **Internal Database URL**.
3. **Create Render Web Service**:
   - Click **New + → Web Service** and connect your GitHub repository.
   - Runtime: **Python 3**.
   - **Build Command**: `pip install -r requirements.txt`
   - **Pre-Deploy Command** *(if supported on your plan)*:
     `flask db upgrade && flask bootstrap-admin && flask seed-demo`
     *(If your plan does not provide a Pre-Deploy command or Shell tab, you can run `flask db upgrade && flask bootstrap-admin && flask seed-demo && gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 2 run:app` as the Start Command for initial setup, or trigger migrations safely at startup.)*
   - **Start Command**:
     `gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 2 --access-logfile - --error-logfile - run:app`
   - **Health Check Path**: `/health`
4. **Configure Environment Variables on Render**:
   - `PYTHON_VERSION`: `3.12.8`
   - `APP_CONFIG`: `production`
   - `FLASK_APP`: `run.py`
   - `SECRET_KEY`: generate a 64-character random string
   - `DATABASE_URL`: paste the **Internal Database URL** from Render PostgreSQL *(note: `config.py` automatically normalizes `postgres://` and `postgresql://` to `postgresql+psycopg://`)*
   - `SESSION_COOKIE_SECURE`: `true` *(Render terminates HTTPS automatically)*
   - `ADMIN_USERNAME`: `admin`
   - `ADMIN_EMAIL`: `admin@umbb-demo.local`
   - `ADMIN_PASSWORD`: `<strong-production-password>`
5. **Verify Live Deployment**:
   - Open your Render public URL `https://<your-service>.onrender.com`.
   - Test `/`, `/departments`, `/announcements`, `/health`.
   - Sign in at `/auth/login`, create/edit/delete a test announcement, refresh the public website, and verify data persists across page reloads and service restarts.

### 2.3 Render vs. Development Team Responsibilities

- **Managed by Render**: Underlying cloud VMs/hardware, OS patching, Python runtime provisioning, TLS/HTTPS certificate termination, public routing/load balancing, PostgreSQL hosting & storage provisioning.
- **Managed by Your Team**: Flask application code, SQLAlchemy schema & Alembic migrations, `SECRET_KEY` and credential hygiene, password hashing, CSRF protection, authorization rules, input validation, data backups/exports, and content moderation.
