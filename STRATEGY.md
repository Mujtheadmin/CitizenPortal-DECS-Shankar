# DESC Citizen Portal – Stateful Data & Security Strategy
**Tender Ref: DESC-MRD-2026-CNC-088**
**Prepared by:** Principal Cloud Architect

---

## 1. Externalised Relational Database (Managed RDS / Azure DB)

### Why the database must never run inside the cluster

Kubernetes worker nodes are ephemeral compute units. The node pool scales in and out in response to load; Spot Instances are terminated with 2 minutes' notice; rolling OS upgrades replace nodes entirely. Hosting PostgreSQL on a Kubernetes `StatefulSet` inside this fleet would introduce three critical failure modes:

- **Split-brain**: Under a network partition between two Availability Zones, two Postgres primary replicas could each accept writes, creating irreconcilable data divergence. A managed Multi-AZ service (AWS RDS Multi-AZ / Azure Database for PostgreSQL Flexible Server) uses synchronous replication with a single writer endpoint and automated failover — split-brain is architecturally impossible.
- **State loss on node eviction**: A `PersistentVolumeClaim` backed by a single-zone EBS volume cannot move to a different AZ. If the underlying node is replaced in AZ-B and the PVC is in AZ-A, the pod hangs. Managed databases replicate across AZs at the storage layer, making this scenario invisible to the application.
- **Operational burden**: Backups, point-in-time recovery, minor version patching, connection pooling (via PgBouncer), and performance insights are built into managed services at no extra engineering cost. Running these inside Kubernetes requires additional Operators, CronJobs, and persistent storage — a maintenance liability for a government portal with limited DevOps staffing.

**Implementation:** The Django backend reads `DB_HOST`, `DB_USER`, `DB_PASSWORD` from Kubernetes Secrets (backed by AWS Secrets Manager or Azure Key Vault via the Secrets Store CSI Driver). The application never holds database credentials in its image or environment files.

---

## 2. Unstructured Media Storage (Cloud Object Storage, not PVCs)

When citizens upload documents (CNIC scans, domicile supporting documents), those files must be durable, globally accessible, and decoupled from pod lifecycle. Kubernetes `PersistentVolumes` are unsuitable for this because:

- A PVC is bound to one AZ; files written by a pod in AZ-A are inaccessible to a pod in AZ-B, breaking load-balanced reads.
- PVC capacity must be pre-provisioned; sudden upload surges exhaust disk silently.
- PVCs do not provide CDN acceleration, lifecycle policies, or per-file access control.

**Solution:** The Django backend uses `django-storages` with the `S3Boto3Storage` backend (or `AzureStorage`). File upload views write directly to the object store bucket and return a pre-signed URL to the frontend. The application tier remains fully stateless — any pod can serve any request. Bucket policies enforce server-side encryption (AES-256), versioning for accidental-deletion recovery, and lifecycle rules that transition old uploads to Glacier/Archive tier after 90 days to control cost.

---

## 3. Cluster Compute Cost Optimisation: On-Demand + Spot Mix

The 99.99% SLA does not require that every pod run on On-Demand instances — it requires that the *service* is always available. These are different constraints, and exploiting that difference cuts compute costs by up to 60%.

### Node pool architecture

| Pool | Instance Type | Purpose | Spot? |
|------|---------------|---------|-------|
| `core-pool` | On-Demand m6i.xlarge | System components (CoreDNS, Ingress, ArgoCD, monitoring) | No |
| `app-pool` | Spot m6i.large / m5.large | Backend & Frontend Deployments | Yes |
| `burst-pool` | Spot Graviton (c7g.medium) | HPA overflow replicas during traffic spikes | Yes |

### Why Spot is safe here

The Kubernetes Deployment is configured with `replicas: 3` and hard pod anti-affinity across hostnames. When AWS reclaims a Spot instance, Kubernetes detects the node `NotReady` condition within 40 seconds (default `node-monitor-grace-period`) and reschedules the affected pod onto a surviving node or a new Spot instance. During this ~60-second window, two replicas continue serving traffic — the SLA is unaffected.

The HPA `scaleDown.stabilizationWindowSeconds: 300` prevents premature scale-in after a Spot termination burst, holding extra replicas alive long enough for Kubernetes to replenish the pool from a different Spot capacity pool.

### Cost model

A three-replica backend on On-Demand m6i.large costs approximately **$0.192/hr × 3 = $0.576/hr**. The same configuration on Spot averages **$0.058/hr × 3 = $0.174/hr** — a 70% reduction. Blended across the full cluster (core pool On-Demand, app pool Spot), the effective saving versus an all-On-Demand fleet is **55–65%** without relaxing any availability guarantee, because availability is enforced by replication and anti-affinity, not by instance durability.

---

*This strategy document is intended for presentation to the DESC-MRD evaluation board and is grounded in AWS and Azure production architecture patterns current as of 2026.*
