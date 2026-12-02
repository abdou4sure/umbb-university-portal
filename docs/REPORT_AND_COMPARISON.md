# Technical Report, Cloud Computing Analysis & Video Demonstration Guide

**Project**: UMBB – Université M’Hamed Bougara de Boumerdès Dynamic Web Application  
**Note**: Fill in items marked `[RECORD ACTUAL VALUE / CAPTURE SCREENSHOT]` with real observations collected when executing Phases 5–7. Never fabricate metrics or test outcomes.

---

## 1. Cloud Computing Theoretical & Architectural Analysis

### 1.1 Service Models (IaaS, PaaS, SaaS)

- **IaaS (Infrastructure as a Service)**: Provides virtualized compute, storage, and networking resources; the user manages the OS, runtime, middleware, and applications (e.g., AWS EC2, Google Compute Engine).
  - *Academic distinction for Environment 1*: Our **Oracle VirtualBox + Ubuntu Server + Docker** deployment runs locally on a physical student computer. It is **self-managed virtualized infrastructure** that *simulates* an infrastructure-level model (giving full control over the OS, network interfaces, Docker Engine, and storage volumes), **not** a commercial public-cloud IaaS provider.
- **PaaS (Platform as a Service)**: Provides a managed runtime, automated build/deploy pipeline, TLS termination, and managed database services so developers focus primarily on application code and data schema.
  - *Environment 2*: **Render Web Service + Render PostgreSQL** represents a genuine managed **PaaS** deployment.
- **SaaS (Software as a Service)**: Delivers complete end-user software over the internet with no infrastructure or platform administration by the customer (e.g., Google Workspace, Microsoft 365). Neither deployment turns our custom app into a third-party SaaS product, though end users consume our deployed UMBB portal as a web application.

### 1.2 Cloud Deployment Models

- **Public Cloud**: Services operated by a third-party provider over the public internet and shared multi-tenant infrastructure (implemented in **Environment 2: Render PaaS**).
- **Private Cloud**: Dedicated virtualized infrastructure operated exclusively for one organization (partially *simulated* locally by **Environment 1: VirtualBox + Ubuntu**, though a true university private cloud would run on dedicated campus servers/clusters such as OpenStack or VMware vSphere).
- **Hybrid Cloud**: Combines on-premises/private infrastructure with public cloud services—for example, keeping sensitive student records on an internal UMBB private cloud while bursting public portals or disaster-recovery replicas to a public cloud (*proposed future architecture*, not implemented in this project).

### 1.3 Responsibility Distribution Matrix

| Layer / Concern | Environment 1 (VirtualBox + Ubuntu + Docker) | Environment 2 (Render PaaS) |
| :--- | :--- | :--- |
| **Physical Hardware & Host OS** | Development Team (Physical Laptop/PC) | Cloud Provider / Render |
| **Hypervisor / Virtual Machine** | Development Team (VirtualBox VM sizing, NICs) | Managed by Render |
| **Operating System & OS Updates** | Development Team (Ubuntu Server `apt` updates) | Managed by Render |
| **Container Runtime / Platform** | Development Team (Docker Engine + Compose) | Managed by Render |
| **Web Server & App Code** | Development Team (Flask, Gunicorn, Dockerfile) | Development Team (Flask, Gunicorn, `render.yaml`) |
| **Database Engine Hosting** | Development Team (`postgres:16-alpine` container) | Managed by Render (Render PostgreSQL) |
| **Database Schema & Migrations** | Development Team (SQLAlchemy + Alembic) | Development Team (SQLAlchemy + Alembic) |
| **Persistent Storage** | Development Team (Named Docker Volume) | Managed by Render (Managed PG Disk) |
| **Networking & TLS/HTTPS** | Development Team (NAT + Host-Only + `umbb_network`) | Managed by Render (Public HTTPS URL + Internal DB URL) |
| **App Security, Auth & Credentials** | Development Team (`SECRET_KEY`, CSRF, Hashing, DB creds) | Development Team (`SECRET_KEY`, CSRF, Hashing, DB creds) |
| **Data Management & Backups** | Development Team | Development Team (alongside provider backup tools if enabled by plan) |

---

## 2. Architecture & Database Diagrams

### 2.1 Application Architecture

```mermaid
flowchart TB
    Browser["Visitor / Admin Browser"] --> Gunicorn["Gunicorn WSGI Server"]
    Gunicorn --> Factory["Flask App Factory (create_app)"]
    Factory --> PublicBP["Public Blueprint (/, /departments, /announcements)"]
    Factory --> AuthBP["Auth Blueprint (/auth/login, /auth/logout)"]
    Factory --> AdminBP["Admin Blueprint (/admin/*, @login_required)"]
    AuthBP & AdminBP --> Forms["Flask-WTF Forms & CSRF Protection"]
    PublicBP & AdminBP --> Service["Service Layer (announcement_service.py)"]
    Service --> ORM["SQLAlchemy Models (Administrator, Department, Announcement)"]
    ORM --> DB[("PostgreSQL Database")]
```

### 2.2 Database ER Diagram

```mermaid
erDiagram
    administrators ||--o{ announcements : creates
    administrators {
        int id PK
        string username UK
        string email UK
        string password_hash
        datetime created_at
        boolean is_active
    }
    announcements {
        int id PK
        string title
        string slug UK
        text content
        string category
        string status
        string featured_image_url
        datetime created_at
        datetime updated_at
        datetime published_at
        int admin_id FK
    }
    departments {
        int id PK
        string name
        string slug UK
        text description
        string image_url
        datetime created_at
    }
```

### 2.3 Environment 1 — VirtualBox + Ubuntu + Docker Architecture

```mermaid
flowchart TB
    Host["Physical Host (Windows)\nhttp://<VM_IP>:8000"]
    subgraph VBox["Oracle VirtualBox"]
        subgraph VM["Ubuntu Server VM (NAT + Host-Only)"]
            subgraph Docker["Docker Engine & Compose"]
                subgraph Net["umbb_network (Docker Bridge)"]
                    Web["umbb_web Container\nFlask + Gunicorn (:8000)"]
                    DB["umbb_postgres Container\nPostgreSQL 16 (:5432)"]
                end
                Vol[("umbb_postgres_data\nNamed Docker Volume")]
            end
        end
    end
    Host -->|"Host-Only Adapter (Port 8000)"| Web
    Web -->|"db:5432"| DB
    DB --- Vol
```

### 2.4 Environment 2 — Render PaaS Architecture

```mermaid
flowchart TB
    User["User Browser\nHTTPS Public URL"]
    subgraph Render["Render Managed PaaS"]
        Web["Render Web Service\nFlask + Gunicorn ($PORT)"]
        PG[("Render PostgreSQL\nManaged Database")]
    end
    User -->|"HTTPS (Managed TLS)"| Web
    Web -->|"DATABASE_URL"| PG
```

---

## 3. Technical Comparison Framework

*Fill in the observed values during Phases 6 and 7. Do not estimate or invent timings.*

| Dimension | VirtualBox + Ubuntu + Docker | Render PaaS |
| :--- | :--- | :--- |
| **Deployment Complexity** | Higher (VM setup, OS install, Docker install, network config) | Lower (connect GitHub repo, set build/start commands & env vars) |
| **Initial Configuration Time** | `[RECORD ACTUAL MINUTES]` | `[RECORD ACTUAL MINUTES]` |
| **Infrastructure Control** | Full (OS kernel, RAM/CPU allocation, Dockerfiles, networks) | Limited to platform configuration and environment variables |
| **Resource Management** | Static VM limits assigned in VirtualBox (`[RECORD vCPU/RAM]`) | Plan-managed container & DB quotas (`[RECORD RENDER PLAN]`) |
| **Networking** | NAT + Host-Only + internal Docker bridge (`umbb_network`) | Managed public HTTPS ingress + managed internal DB routing |
| **Database Persistence** | Named Docker volume (`umbb_postgres_data`) | Managed Render PostgreSQL storage |
| **Security Responsibilities** | Host + VM + OS + Docker + App + Data | App + Data + Secrets + Auth (Provider handles OS/TLS/infra) |
| **Updates & Maintenance** | Manual (`apt upgrade`, `docker compose pull/build`) | Git push auto-deploy / managed runtime updates |
| **Scalability** | Constrained by single physical host hardware | Vertical/horizontal scaling via Render plan configuration |
| **Accessibility** | Local host/LAN only (unless port-forwarded externally) | Globally accessible public HTTPS URL |
| **Operational Effort** | High (full stack troubleshooting) | Low-to-Moderate (application & DB schema focus) |
| **Key Advantages** | Full transparency, offline/campus control, no vendor lock-in | Fast time-to-production, managed TLS & DB, zero VM maintenance |
| **Key Limitations** | Hardware-bound, manual patching, no built-in public HTTPS | Vendor constraints, plan quotas/cold starts, recurring cloud cost |

### How to Collect Real Measurements (Optional Benchmark)
- **Cold/Warm Page Load Time**: Use browser DevTools (Network tab) or `curl -w "%{time_total}\n" -o /dev/null -s <URL>` over 5 requests and record the observed average.
- **VM Resource Usage**: Run `docker stats --no-stream` and `free -h` inside Ubuntu Server.
- **Render Plan Details**: Record the exact Render Web Service and PostgreSQL plan names and any observed sleep/wake behavior.

### Recommendation for University Needs
- **Choose Self-Managed Virtualization / On-Premises Docker** when the university requires strict local data residency, campus-only intranet availability, predictable one-time hardware costs, and full administrative control by IT staff.
- **Choose Managed PaaS (e.g., Render)** when rapid deployment, global public accessibility for students, automated HTTPS, and minimal operational overhead for a small engineering team are the priority.

---

## 4. Technical Report Structure (6–8 Page Academic Outline)

1. **Introduction & Project Objectives**: Context of **UMBB – Université M’Hamed Bougara de Boumerdès**, problem statement, and dual-environment evaluation goal.
2. **Requirements & Application Architecture**: Functional requirements (public portal + protected admin CRUD), non-functional security requirements, Application Factory + Blueprint architecture diagram.
3. **Technologies & Database Design**: Justification of Flask, SQLAlchemy, Alembic, Bootstrap 5, Gunicorn, PostgreSQL; ER diagram and schema constraints.
4. **VirtualBox & Ubuntu Server Environment**: VM hardware allocation, NAT + Host-Only networking rationale, host-to-VM connectivity screenshots (`ip addr`, `ping`/`ssh`).
5. **Docker Deployment & Persistent Storage**: `Dockerfile` & `docker-compose.yml` design, `umbb_network` isolation, container vs. named volume explanation, 5-step persistence verification screenshots (`psql` + UI).
6. **Render PaaS Deployment**: GitHub integration, Render PostgreSQL & Web Service configuration, environment variables, migrations, plan documentation, public URL verification screenshots.
7. **Comparison & Discussion**: Service/deployment model analysis, responsibility distribution, 13-dimension comparison table, encountered issues & resolutions, institutional recommendation.
8. **Conclusion**: Summary of lessons learned across software architecture, containerization, and cloud PaaS engineering.

---

## 5. Final Video Demonstration Sequence (3 Group Members)

| Step | Topic / Action | Presenter | What to Show on Screen |
| :--- | :--- | :--- | :--- |
| **1** | Intro & Application Architecture | Member 1 | UMBB project goal, ER diagram, Flask modular structure |
| **2** | VirtualBox & Ubuntu VM Setup | Member 1 | VirtualBox Manager (VM specs + NAT & Host-Only NICs), Ubuntu terminal (`ip addr`) |
| **3** | Docker Stack Inside Ubuntu | Member 2 | `docker compose ps`, `docker network ls`, `docker volume ls` inside Ubuntu |
| **4** | Host Browser Access & Public Pages | Member 2 | Physical host browser opening `http://<VM_IP>:8000` (Home, Departments, Announcements) |
| **5** | Admin Login & CRUD | Member 2 | Sign in at `/auth/login`, view Dashboard, create a new Published announcement |
| **6** | Volume Persistence Proof | Member 2 | `psql` check → `docker compose stop db && docker compose rm -f db` → `docker compose up -d` → refresh browser showing announcement intact |
| **7** | Render PaaS Deployment | Member 3 | Render Dashboard (Web Service + PostgreSQL + env vars + actual plan) and public `https://...onrender.com` URL |
| **8** | Live Test on Render | Member 3 | Public pages, `/auth/login`, create/edit/delete announcement on Render + refresh persistence |
| **9** | Cloud Comparison & Conclusion | All 3 | Brief summary of IaaS simulation vs. PaaS, responsibility split, and key takeaway |
